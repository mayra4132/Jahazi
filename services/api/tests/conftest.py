"""Shared isolated test fixtures."""

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_DATABASE_PATH = PROJECT_ROOT / "jahazi_test.sqlite"

# Tests use a separate SQLite database.
# This prevents tests from modifying the real PostgreSQL database.
os.environ["DATABASE_URL"] = (
    f"sqlite:///{TEST_DATABASE_PATH.as_posix()}"
)

os.environ["APP_DEBUG"] = "false"
os.environ["JAHAZI_AUTH_SECRET_KEY"] = (
    "isolated-test-secret-key"
)
os.environ["JAHAZI_ADMIN_EMAILS"] = "admin@example.com"


from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None]:
    """Create an empty database for each test."""

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    yield

    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    """Provide a test database session."""

    session = SessionLocal()

    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client() -> Generator[TestClient]:
    """Provide a FastAPI test client."""

    with TestClient(app) as test_client:
        yield test_client