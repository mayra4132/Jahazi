# Backend Lead Phase 0

This folder contains the M0 technical foundation for the FastAPI backend,
database schema, Alembic migration, API contracts and local Docker stack.

Completion evidence:

- `docs/phase_0_1_completion_evidence.md`
- `docs/database/schema_er.md`
- `docs/m1_staging_runbook.md`

## Local Setup

From the repository root:

```powershell
python -m pip install -r requirements.txt
```

Run the backend lead app from `Jahazi-ai-m\backend\backend_lead`:

```powershell
$env:PYTHONPATH='.'
python -m uvicorn app.main:app --host 127.0.0.1 --port 6000
```

Open:

- `http://127.0.0.1:6000/docs`
- `http://127.0.0.1:6000/health`

## Migration Verification

From `Jahazi-ai-m\backend\backend_lead`:

```powershell
$env:PYTHONPATH='.'
$env:DATABASE_URL='sqlite:///C:/tmp/jahazi_migration_check.sqlite'
python -m alembic upgrade head
python -m alembic downgrade base
python -m alembic upgrade head
```

## M1 Staging Verification

See `docs/m1_staging_runbook.md` for the staging backup, migration,
double-upsert reconciliation, recovery and physical-phone proof steps.

From `Jahazi-ai-m\backend\backend_lead`:

```powershell
$env:DATABASE_URL='<staging-database-url>'
python scripts\verify_m1_load.py ..\data\places.json
```

## Docker Stack

From `Jahazi-ai-m`:

```powershell
docker compose up --build
```
