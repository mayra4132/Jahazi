# Backend Lead Phase 0

This folder contains the M0 technical foundation for the FastAPI backend,
database schema, Alembic migration, API contracts and local Docker stack.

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

## Docker Stack

From `Jahazi-ai-m`:

```powershell
docker compose up --build
```
