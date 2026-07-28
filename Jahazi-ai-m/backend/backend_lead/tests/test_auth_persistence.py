"""Persistence tests for backend lead authentication endpoints."""

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select


BACKEND_LEAD_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_LEAD_ROOT))

TEST_DATABASE = BACKEND_LEAD_ROOT / "jahazi_backend_lead_pytest.sqlite"

if TEST_DATABASE.exists():
    TEST_DATABASE.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DATABASE.as_posix()}"
os.environ["APP_DEBUG"] = "false"

from app.db.base import Base  # noqa: E402
from app.db.session import engine, SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402


def test_register_stores_user_in_database_with_hashed_password():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    client = TestClient(app)

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "database-user@example.com",
            "password": "StrongPass123",
            "full_name": "Database User",
        },
    )

    assert response.status_code == 201
    assert response.json()["user"]["email"] == "database-user@example.com"

    with SessionLocal() as session:
        user = session.scalar(
            select(User).where(User.email == "database-user@example.com")
        )

    assert user is not None
    assert user.full_name == "Database User"
    assert user.password_hash.startswith("pbkdf2_sha256$")
    assert "StrongPass123" not in user.password_hash
