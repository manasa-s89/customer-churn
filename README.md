# StreamNest × ChurnIQ | OTT Customer Churn Intelligence

An end-to-end college project that connects a demo OTT streaming platform with a machine-learning CRM dashboard to predict subscriber churn, explain risk drivers, and recommend retention strategies.

## Live project

| Application | Demo link |
| --- | --- |
| **StreamNest** — subscriber-facing OTT platform | [Open StreamNest](https://stream-git-main-manasas99577-3932.vercel.app/) |
| **ChurnIQ** — churn prediction and retention dashboard | [Open ChurnIQ](https://behaviour-pridection-intervention.vercel.app/) |
| **FastAPI** — API health and documentation | [Health check](https://behaviour-pridection-intervention.vercel.app/health) · [Swagger UI](https://behaviour-pridection-intervention.vercel.app/docs) |

Both applications are deployed through Vercel. This repository contains the Python CRM backend and dashboard. StreamNest is maintained separately; its live demo is available above.

## Problem statement

OTT platforms need to identify subscribers who may cancel before they leave. ChurnIQ uses anonymized subscriber activity and subscription attributes to estimate churn probability, identify contributing features, and suggest suitable retention actions.

## What the system does

- **Streaming experience:** browse a demo catalog, manage watchlists and simulate subscription activity.
- **Telemetry integration:** send whitelisted activity fields to the CRM under a shared subscriber ID; verify acknowledgments, retry pending events and prevent duplicate event processing.
- **Churn prediction:** score subscriber profiles with a trained logistic regression pipeline and classify them into four risk tiers.
- **Explainability:** display feature contributions that help explain the prediction, rather than presenting only a probability.
- **Retention dashboard:** analyze risk distribution, revenue at risk, customer profiles and rule-based intervention suggestions.
- **Batch scoring:** upload compatible CSV subscriber data for cohort-level analysis.
- **Demo scenarios:** compare a clearly labeled active sample with live recorded activity using the same model.

## Architecture

```mermaid
flowchart LR
    A["StreamNest OTT<br/>React + TypeScript"] -->|"Anonymized activity events"| B["ChurnIQ API<br/>FastAPI"]
    B --> C["Validate events<br/>Deduplicate by event ID"]
    C --> D["Behavioral features<br/>scikit-learn model"]
    D --> E["Churn probability<br/>Risk tier and feature contributions"]
    E --> F["Retention recommendations"]
    C --> G[("PostgreSQL<br/>Subscriber & event records")]
    E --> G
    G --> H["ChurnIQ CRM Dashboard"]
    F --> H
    B -->|"Acknowledgment"| A
```

## Machine learning

The saved model is **Logistic Regression**, selected from a comparison with Random Forest and XGBoost. The pipeline uses numeric and categorical subscriber features including viewing hours, inactivity, tenure, subscription plan, payment failures, support tickets and downloads.

Reported holdout metrics from the [saved model metadata](customer%20churn/models/model_metadata.json), evaluated on synthetic OTT data:

| Metric | Result |
| --- | ---: |
| ROC-AUC | 0.872 |
| Recall | 81.6% |
| Precision | 29.4% |
| F1 score | 0.432 |
| Accuracy | 79.9% |

These results are from a synthetic dataset, not a real-world production evaluation. The higher recall helps flag potential churners, while the lower precision means some flagged subscribers may not actually cancel.

### Risk classification

| Risk level | Estimated churn probability |
| --- | --- |
| Critical | 80% or higher |
| High | 60% to below 80% |
| Moderate | 30% to below 60% |
| Low | Below 30% |

Probabilities are model estimates, not guaranteed outcomes. Retention suggestions are decision-support recommendations for demonstration.

## Walk through the demo

1. Open StreamNest and select **CRM Telemetry**.
2. Use **Test Ping** to verify the ChurnIQ connection.
3. In **ChurnIQ ML & CSV**, select **Active sample** and click **Score Churn Risk**. This uses hypothetical engagement inputs, not a modified live profile.
4. Switch to **Live subscriber** to score the current demo subscriber's recorded activity.
5. Add an item to a watchlist or simulate viewing activity, then open **Telemetry**. The pending/dispatched counts show whether ChurnIQ acknowledged the event.
6. Open the ChurnIQ dashboard to inspect customer risk, predictions, analytics and recommended interventions.

## Technology stack

| Layer | Tools |
| --- | --- |
| OTT frontend | React, TypeScript, Vite, Tailwind CSS |
| API | Python, FastAPI, Uvicorn, Pydantic |
| Machine learning | scikit-learn, Pandas, NumPy, joblib |
| Data storage | SQLAlchemy, PostgreSQL on Vercel; SQLite for local development |
| Deployment | GitHub, Vercel |
| Testing | Automated Python API and telemetry tests; TypeScript integration tests in the OTT project |

## Run ChurnIQ locally

From the repository root:

```bash
git clone https://github.com/manasa-s89/customer-churn.git
cd customer-churn
python -m venv .venv
# Activate the virtual environment for your operating system.
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

- Dashboard: `http://127.0.0.1:8000/`
- API docs: `http://127.0.0.1:8000/docs`

Use a Python version compatible with the pinned dependencies and model artifact. Local development uses SQLite by default. Production database credentials belong in deployment environment variables, never in source code.

### Test the integration

```bash
cd "customer churn"
python -m pip install pytest
python -m pytest -q test_streamnest_bridge.py test_vercel_route_dispatch.py
```

The tests cover event ingestion, deduplication, subscription updates and Vercel route handling.

## Project scope and limitations

This is an educational demonstration using synthetic subscriber records and simulated OTT activity. It does not represent a commercial streaming service, actual subscribers, real payments or automated outreach. A production deployment would require dedicated authentication, access controls, privacy safeguards, accurate rolling engagement metrics and validation using representative real-world data.
