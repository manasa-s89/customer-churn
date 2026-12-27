# Persistent ChurnIQ database

ChurnIQ can use PostgreSQL with its existing SQLAlchemy models. The StreamNest frontend sends anonymous subscriber IDs and viewing activity to ChurnIQ; it does not need database credentials.

## Vercel setup

1. In the ChurnIQ (`behaviour-pridection-intervention`) Vercel project, connect a managed PostgreSQL database (such as Neon Free). Reuse an existing appropriate database if one is already connected. Do not enter a database password into source code or the frontend.
2. Set `DATABASE_URL` only for the Production environment to the production database's pooled PostgreSQL connection string. For Preview, create a separate database or isolated database branch and set `CHURNIQ_PREVIEW_DATABASE_URL` only in the Preview environment. Do not use the production connection for previews. A preview without that explicit variable continues to use disposable SQLite.
3. Redeploy the ChurnIQ preview and check `/health`: `status: healthy`, `database: connected`, `database_type: postgres`. Test a synthetic subscriber (ID prefix `TEST-STREAM-`) and verify it survives a later cold start or redeploy against the same database. The application initializes its schema and copies seed records only into an empty database.
4. After approval, deploy ChurnIQ production, check the same health endpoint, then deploy the StreamNest integration. StreamNest uses the ChurnIQ HTTP API, not the database connection string.

Neon Free has quotas; verify the selected plan in the provider account before provisioning. The application is a demo: restrict public data access and authenticate write endpoints before accepting real subscriber data.
