"""Shared isolated test fixtures."""

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_DATABASE_PATH = (
    PROJECT_ROOT / "jahazi_test.sqlite"
)


os.environ["DATABASE_URL"] = (
    f"sqlite:///{TEST_DATABASE_PATH.as_posix()}"
)

os.environ["APP_DEBUG"] = "false"

os.environ["JAHAZI_AUTH_SECRET_KEY"] = (
    "isolated-test-secret-key"
)


import pytest
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_database():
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
def client():
    """Provide a FastAPI test client."""

    with TestClient(app) as test_client:
        yield test_client