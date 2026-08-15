"""Non-destructive readiness check for the local PostgreSQL-backed JAHAZI API."""

from __future__ import annotations

from pathlib import Path
import sys

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

API_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_DIR))

from app.core.config import settings
from app.db.session import engine

REQUIRED_TABLES = {
    "users",
    "vendors",
    "attractions",
    "events",
    "favourites",
    "itineraries",
    "itinerary_days",
    "itinerary_items",
    "source_records",
    "alembic_version",
}


def fail(message: str) -> None:
    raise SystemExit(f"FAIL: {message}")


def main() -> None:
    url = make_url(settings.database_url)
    if url.get_backend_name() != "postgresql":
        fail(
            "DATABASE_URL must point to PostgreSQL for this runbook; "
            f"got {url.get_backend_name()!r}"
        )

    print(f"Database: postgresql://{url.host}:{url.port or 5432}/{url.database}")

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            context_revision = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one_or_none()
    except SQLAlchemyError as exc:
        fail(f"PostgreSQL connection/migration check failed: {exc}")

    config = Config(str(API_DIR / "alembic.ini"))
    script = ScriptDirectory.from_config(config)
    expected_heads = set(script.get_heads())
    if context_revision not in expected_heads:
        fail(
            f"database revision is {context_revision!r}, expected one of {sorted(expected_heads)}; "
            "run: python -m alembic upgrade head"
        )

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    missing = sorted(REQUIRED_TABLES - tables)
    if missing:
        fail(f"missing required tables: {', '.join(missing)}")

    attraction_indexes = {item["name"] for item in inspector.get_indexes("attractions")}
    required_indexes = {
        "ix_attractions_active_category_area_name",
        "ix_attractions_category_area",
        "ix_attractions_coordinates",
    }
    missing_indexes = sorted(required_indexes - attraction_indexes)
    if missing_indexes:
        fail(f"missing attraction indexes: {', '.join(missing_indexes)}")

    print(f"Alembic head: {context_revision}")
    print(f"Required tables: {len(REQUIRED_TABLES)}/{len(REQUIRED_TABLES)}")
    print("Attraction query indexes: OK")
    print("PASS: local PostgreSQL schema and migration state are ready.")


if __name__ == "__main__":
    main()
