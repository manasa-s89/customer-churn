import os
os.environ['TESTING'] = '1'
import uuid
from fastapi.testclient import TestClient
from main import app
from database import SessionLocal
from models_db import CustomerRecord, StreamNestEventReceipt


def test_streamnest_lifecycle_and_idempotence():
    cid = 'TEST-STREAM-' + uuid.uuid4().hex[:10]
    c = TestClient(app)
    def event(etype, payload, eid=None, rewrite=False):
        eid = eid or uuid.uuid4().hex
        target = '/api/index.py?__churniq_path=%2Fapi%2Ftelemetry%2Fevents' if rewrite else '/api/telemetry/events'
        r = c.post(target, json={'event_id':eid,'customer_id':cid,'event_type':etype,'payload':payload})
        assert r.status_code == 200, r.text
        assert r.json()['persisted'] is True and r.json()['event_id'] == eid
        return r.json(), eid
    event('user_registered', {'initial_plan':'Basic (₹99 Demo Trial)','email':'not-stored@example.test'})
    session = {'session_id':'test-session','content_id':'test-movie'}
    event('content_view_started', {**session, 'resumed_from_seconds':120}, rewrite=True)
    result, eid = event('watch_progress_tick', {**session,'watch_seconds':150}, rewrite=True)
    assert 'churn_probability' in result and isinstance(result['churn_probability'], float)
    repeated,_ = event('watch_progress_tick', {**session,'watch_seconds':150}, eid=eid)
    assert repeated['duplicate'] is True
    event('watch_progress_tick', {**session,'watch_seconds':140})
    event('watch_progress_tick', {**session,'watch_seconds':180})
    event('subscription_changed', {'new_tier':'Premium','price':299})
    with SessionLocal() as db:
        customer = db.get(CustomerRecord,cid)
        assert customer.subscription_plan == 'Premium'
        assert customer.monthly_price == 20.99
        assert abs(customer.watch_hours_last_30_days-60/3600)<1e-8
        assert db.query(StreamNestEventReceipt).filter_by(customer_id=cid).count()==6
    result = c.get('/customers/'+cid)
    assert result.status_code == 200
