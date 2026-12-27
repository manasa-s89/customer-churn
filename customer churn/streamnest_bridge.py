"""Accept StreamNest demo telemetry without persisting its contact information."""
import math
from typing import Any, Literal

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from config import PLAN_PRICING
from database import get_db
from models_db import CustomerRecord, ChurnScoreRecord, StreamNestEventReceipt
from schemas import CustomerInput


class StreamNestEvent(BaseModel):
    event_id: str = Field(min_length=1, max_length=128)
    customer_id: str = Field(min_length=1, max_length=64, pattern=r"^(?:CUST-|TEST-STREAM-)[A-Za-z0-9_-]+$")
    event_type: Literal[
        "user_registered", "user_login", "user_logout", "content_view_started",
        "watch_progress_tick", "watch_completed", "watchlist_changed",
        "subscription_changed", "subscription_renewed", "subscription_canceled",
    ]
    payload: dict[str, Any] = Field(default_factory=dict)


def finite_seconds(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        return None
    return float(value) if math.isfinite(value) and 0 <= value <= 86400 else None


def event_session(payload):
    parts = [payload.get(k) or "" for k in ("session_id", "content_id", "episode_id")]
    if not parts[0] or any(not isinstance(p, str) or len(p) > 80 for p in parts):
        return None
    return "|".join(parts)


def chosen_plan(payload, default):
    for key in ("new_tier", "tier", "subscription_tier", "initial_plan"):
        value = payload.get(key)
        if isinstance(value, str):
            for plan in PLAN_PRICING:
                if value.lower() == plan.lower() or value.lower().startswith(plan.lower() + " ("):
                    return plan
    return default


def register_streamnest_routes(app, predict):
    @app.post("/telemetry/events", tags=["StreamNest Integration"])
    @app.post("/api/telemetry/events", include_in_schema=False)
    def receive_event(event: StreamNestEvent, db: Session = Depends(get_db)):
        def acknowledge(duplicate=False, prediction=None):
            return {
                "status": "success", "persisted": True,
                "event_id": event.event_id, "customer_id": event.customer_id,
                "duplicate": duplicate,
                "churn_probability": getattr(prediction, "churn_probability", None),
                "risk_tier": getattr(prediction, "risk_tier", None),
                "prediction_source": getattr(prediction, "prediction_source", None),
            }

        def existing_receipt():
            found = db.get(StreamNestEventReceipt, event.event_id)
            if not found:
                return None
            if found.customer_id != event.customer_id or found.event_type != event.event_type:
                raise HTTPException(409, "Event ID is already in use for another event")
            return acknowledge(True)

        already = existing_receipt()
        if already:
            return already
        try:
            customer = db.query(CustomerRecord).filter_by(customer_id=event.customer_id).with_for_update().first()
            features = customer.to_dict() if customer else {
                "customer_id": event.customer_id, "subscription_plan": "Basic",
                "monthly_price": PLAN_PRICING["Basic"], "watch_hours_last_30_days": 0.0,
                "days_since_last_watch": 0, "number_of_devices": 1, "number_of_profiles": 1,
                "downloads_count": 0, "customer_support_tickets": 0, "payment_failures": 0,
                "free_trial_converted": "No", "tenure_months": 0,
            }
            payload = event.payload
            etype = event.event_type
            session = event_session(payload) if etype in ("content_view_started", "watch_progress_tick", "watch_completed") else None
            progress = None
            delta = 0.0
            if session and etype == "content_view_started":
                progress = finite_seconds(payload.get("resumed_from_seconds", 0))
            elif session and etype in ("watch_progress_tick", "watch_completed"):
                if not payload.get("manual_override"):
                    progress = finite_seconds(payload.get("watch_seconds" if etype == "watch_progress_tick" else "duration_watched_seconds"))
                    if progress is not None:
                        previous = db.query(func.max(StreamNestEventReceipt.progress_seconds)).filter_by(
                            customer_id=event.customer_id, session_key=session).scalar()
                        # Without a start/tick baseline, avoid counting resumed content as new watch time.
                        if previous is not None:
                            delta = max(0.0, progress - float(previous))
                        if delta > 0:
                            features["watch_hours_last_30_days"] = float(features["watch_hours_last_30_days"]) + delta / 3600.0
                            features["days_since_last_watch"] = 0
            if etype in ("user_registered", "user_login", "subscription_changed", "subscription_renewed"):
                plan = chosen_plan(payload, features["subscription_plan"])
                if plan in PLAN_PRICING:
                    features["subscription_plan"] = plan
                    # CRM's model is trained in USD; use its own plan prices rather than raw INR.
                    features["monthly_price"] = PLAN_PRICING[plan]
                if etype in ("subscription_changed", "subscription_renewed"):
                    features["free_trial_converted"] = "Yes"
            # A cancellation is recorded as an event; it is not a failed free-trial conversion.
            db.add(StreamNestEventReceipt(event_id=event.event_id, customer_id=event.customer_id,
                       event_type=etype, session_key=session, progress_seconds=progress, delta_seconds=delta))
            db.flush()  # Claim the event ID within the same transaction as the prediction.
            result = predict(CustomerInput(**features), db, strict_persistence=True)
            return acknowledge(prediction=result)
        except IntegrityError:
            db.rollback()
            already = existing_receipt()
            if already:
                return already
            raise HTTPException(409, "Concurrent subscriber update; retry this event")
        except HTTPException:
            db.rollback()
            raise
        except Exception:
            db.rollback()
            raise HTTPException(503, "Telemetry was not persisted; retry later")
