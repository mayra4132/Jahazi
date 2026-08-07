# JAHAZI API

FastAPI backend for authentication, attractions, users, favourites, itineraries, chat, vendors, events, analytics, media, and administration.

- Runtime: Python 3.12
- ORM and migrations: SQLAlchemy 2.0 and Alembic
- Database: PostgreSQL 16 with pgvector
- Authentication boundary: JWT with secure password hashing

The frontend never talks directly to PostgreSQL or an AI provider. Routes stay thin under `app/api/routes`; business rules belong in `app/services`.

## Foundation Commands

From the repository root:

```text
docker compose up --build
docker compose run --rm api alembic upgrade head
docker compose run --rm api pytest
```

The Phase 0 foundation exposes `GET /health`, OpenAPI at `/docs`, typed environment settings, SQLAlchemy models for users and attractions, and a reversible initial Alembic migration.

