# JAHAZI FastAPI backend

JAHAZI uses FastAPI, SQLAlchemy/Alembic, and PostgreSQL 16.

## Recommended local run (Docker database + local backend)

From the repository root:

```powershell
Copy-Item .env.example .env
docker compose up -d db
cd services/api
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --port 8000
```

PostgreSQL is available to Windows at `localhost:3310`. Inside Docker it remains `db:5432`.

Verify:
- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/health/database`
- `http://127.0.0.1:8000/docs`

## Full Docker backend

From the repository root:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

The API container automatically runs `alembic upgrade head` before starting Uvicorn.

## Routes
- `GET /health`
- `GET /health/database`
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/sign-in`
- `POST /api/v1/auth/refresh`
- `GET /api/v1/attractions`
- `GET /api/v1/attractions/{attraction_id}`
- `GET /api/v1/vendors`
- `GET /api/v1/vendors/{vendor_id}`
- `POST /api/v1/vendors/applications`
- `GET /api/v1/events`
- `GET /api/v1/events/{event_id}`
- `POST /api/v1/assistant/chat`
- `POST /api/v1/itineraries/generate`

`AI_PROVIDER=fake` is recommended for local development until a real AI key is configured.

## Vendor and event API evidence

Implementation and verification evidence for the vendor/event discovery task is recorded in `docs/p2_vendor_event_api_evidence.md`.
