"""Verify Alembic upgrade, downgrade, and re-upgrade on a safe PostgreSQL test DB."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import SQLAlchemyError

API_ROOT = Path(__file__).resolve().parents[2]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.core.config import settings


def get_test_database_url() -> URL:
    """Return and validate the PostgreSQL migration-test database URL."""
    raw_test_url = (settings.test_database_url or "").strip()
    if raw_test_url:
        url = make_url(raw_test_url)
    else:
        base_url = make_url(settings.database_url)
        if not base_url.drivername.startswith("postgresql"):
            raise SystemExit("DATABASE_URL must use PostgreSQL for this migration-cycle test.")
        url = base_url.set(database="jahazi_migration_test")

    if not url.drivername.startswith("postgresql+psycopg"):
        raise SystemExit("TEST_DATABASE_URL must use postgresql+psycopg://")

    database_name = (url.database or "").lower()
    if not database_name:
        raise SystemExit("TEST_DATABASE_URL must contain a database name.")
    if "test" not in database_name and "migration" not in database_name:
        raise SystemExit(
            "Refusing destructive migration test.\n"
            "The database name must contain 'test' or 'migration'."
        )
    if not re.fullmatch(r"[A-Za-z0-9_]+", url.database or ""):
        raise SystemExit("Migration-test database name may contain only letters, numbers, and underscores.")
    return url


def ensure_database_exists(url: URL) -> None:
    """Create the disposable test database when it does not exist."""
    maintenance_url = url.set(database="postgres")
    engine = create_engine(maintenance_url, isolation_level="AUTOCOMMIT", pool_pre_ping=True)
    database_name = url.database
    assert database_name is not None
    try:
        with engine.connect() as connection:
            exists = connection.scalar(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": database_name},
            )
            if not exists:
                connection.execute(text(f'CREATE DATABASE "{database_name}"'))
                print(f"Created disposable PostgreSQL database: {database_name}")
    except SQLAlchemyError as exc:
        raise SystemExit(f"Could not create/check migration-test database: {exc}") from exc
    finally:
        engine.dispose()


def verify_connection(url: URL) -> None:
    """Verify that the migration-test database can be reached."""
    safe_url = url.render_as_string(hide_password=True)
    print(f"\nTesting database connection: {safe_url}")
    engine = create_engine(url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise SystemExit(
            "\nCannot connect to the migration-test PostgreSQL database.\n"
            "Check that PostgreSQL is running on port 3310 and the credentials are correct.\n\n"
            f"Database: {safe_url}\nOriginal error: {exc}"
        ) from exc
    finally:
        engine.dispose()
    print("PASS: PostgreSQL test database connection works.")


def run_alembic(*arguments: str, env: dict[str, str]) -> None:
    command = [sys.executable, "-m", "alembic", *arguments]
    print("\nRunning:", " ".join(command))
    subprocess.run(command, cwd=API_ROOT, check=True, env=env)


def main() -> None:
    """Execute upgrade -> downgrade -> re-upgrade verification."""
    test_url = get_test_database_url()
    ensure_database_exists(test_url)
    verify_connection(test_url)

    env = os.environ.copy()
    env["DATABASE_URL"] = test_url.render_as_string(hide_password=False)

    print("\n======================================")
    print("JAHAZI ALEMBIC MIGRATION CYCLE")
    print("======================================")

    run_alembic("upgrade", "head", env=env)
    print("\nRevision after first upgrade:")
    run_alembic("current", env=env)

    run_alembic("downgrade", "base", env=env)
    print("\nRevision after downgrade:")
    run_alembic("current", env=env)

    run_alembic("upgrade", "head", env=env)
    print("\nRevision after re-upgrade:")
    run_alembic("current", env=env)

    print("\n======================================")
    print("PASS: upgrade, downgrade and re-upgrade completed on PostgreSQL.")
    print("======================================")


if __name__ == "__main__":
    main()
