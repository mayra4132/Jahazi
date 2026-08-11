"""Verify Alembic upgrade, downgrade, and re-upgrade on a safe MySQL test DB."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import SQLAlchemyError


# ---------------------------------------------------------------------------
# Make the FastAPI project importable when this script is executed directly.
# ---------------------------------------------------------------------------

API_ROOT = Path(__file__).resolve().parents[2]

if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))


from app.core.config import settings


def get_test_database_url() -> URL:
    """Return and validate the MySQL migration-test database URL."""

    raw_test_url = (settings.test_database_url or "").strip()

    if raw_test_url:
        url = make_url(raw_test_url)
    else:
        base_url = make_url(settings.database_url)

        if not base_url.drivername.startswith("mysql"):
            raise SystemExit(
                "DATABASE_URL must use MySQL for this migration-cycle test."
            )

        url = base_url.set(database="jahazi_migration_test")

    if not url.drivername.startswith("mysql+mysqlconnector"):
        raise SystemExit(
            "TEST_DATABASE_URL must use mysql+mysqlconnector://"
        )

    database_name = (url.database or "").lower()

    if not database_name:
        raise SystemExit(
            "TEST_DATABASE_URL must contain a database name."
        )

    if "test" not in database_name and "migration" not in database_name:
        raise SystemExit(
            "Refusing destructive migration test.\n"
            "The database name must contain 'test' or 'migration'."
        )

    return url


def verify_connection(url: URL) -> None:
    """Verify that the migration-test database can be reached."""

    safe_url = url.render_as_string(hide_password=True)

    print(f"\nTesting database connection: {safe_url}")

    engine = create_engine(
        url,
        pool_pre_ping=True,
    )

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

    except SQLAlchemyError as exc:
        raise SystemExit(
            "\nCannot connect to the migration-test MySQL database.\n"
            "Check:\n"
            "  - MySQL is running\n"
            "  - username is correct\n"
            "  - password is correct\n"
            "  - port is correct\n"
            "  - jahazi_migration_test exists\n\n"
            f"Database: {safe_url}\n"
            f"Original error: {exc}"
        ) from exc

    finally:
        engine.dispose()

    print("PASS: MySQL test database connection works.")


def run_alembic(
    *arguments: str,
    env: dict[str, str],
) -> None:
    """Run Alembic using the active Python interpreter."""

    command = [
        sys.executable,
        "-m",
        "alembic",
        *arguments,
    ]

    print("\nRunning:", " ".join(command))

    subprocess.run(
        command,
        cwd=API_ROOT,
        check=True,
        env=env,
    )


def main() -> None:
    """Execute upgrade -> downgrade -> re-upgrade verification."""

    test_url = get_test_database_url()

    verify_connection(test_url)

    env = os.environ.copy()

    # Alembic/config.py should use this URL for this subprocess only.
    env["DATABASE_URL"] = test_url.render_as_string(
        hide_password=False
    )

    print("\n======================================")
    print("JAHAZI ALEMBIC MIGRATION CYCLE")
    print("======================================")

    # 1. Upgrade an empty test database to the latest revision.
    run_alembic(
        "upgrade",
        "head",
        env=env,
    )

    print("\nRevision after first upgrade:")
    run_alembic(
        "current",
        env=env,
    )

    # 2. Downgrade all migrations.
    run_alembic(
        "downgrade",
        "base",
        env=env,
    )

    print("\nRevision after downgrade:")
    run_alembic(
        "current",
        env=env,
    )

    # 3. Re-upgrade to prove migrations are repeatable.
    run_alembic(
        "upgrade",
        "head",
        env=env,
    )

    print("\nRevision after re-upgrade:")
    run_alembic(
        "current",
        env=env,
    )

    print("\n======================================")
    print(
        "PASS: upgrade, downgrade and "
        "re-upgrade completed on MySQL."
    )
    print("======================================")


if __name__ == "__main__":
    main()