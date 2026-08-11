# JAHAZI FastAPI backend

This directory is the single FastAPI backend for JAHAZI.

## Run locally

```bash
cd services/api
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m pip show alembic
python -m alembic current 
python -m alembic upgrade head
python -m pytest -q
python -m pip install pytest-asyncio # For fail
python scripts\verify_local_stack.py # Verify
python -m pip install uvicorn
python -m uvicorn app.main:app --reload --port 8000
deactivate # For deactivate

python -m pip install mysql-connector-python # For mysql connector

# For mysql
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p

DROP DATABASE jahazi_attraction_db;
CREATE DATABASE jahazi_attraction_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
USE jahazi_attraction_db;
SHOW TABLES;
EXIT;

python scripts\verify_local_stack.py # Verify mysql db
```

Open `http://127.0.0.1:8050/docs` for OpenAPI documentation.

## Implemented routes

- `GET /health`
- `GET /health/database`
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/sign-in`
- `POST /api/v1/auth/refresh`
- `GET /api/v1/attractions`
- `GET /api/v1/attractions/{attraction_id}`
- `POST /api/v1/assistant/chat`
- `POST /api/v1/itineraries/generate`

The assistant defaults to `AI_PROVIDER=fake` for deterministic local development. Set `AI_PROVIDER=gemini` and a real `GEMINI_API_KEY` to use Gemini.
