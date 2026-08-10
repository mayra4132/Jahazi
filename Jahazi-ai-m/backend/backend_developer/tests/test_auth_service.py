import pytest

from backend.backend_developer.auth_service import AuthService
from datetime import timedelta

from backend.backend_developer.jwt_service import (
    create_access_token,
    verify_access_token,
    create_refresh_token,
    verify_refresh_token,
)
from backend.backend_developer.user_repository import UserRepository


def create_service():
    repository = UserRepository()
    return AuthService(repository)


def test_register_user():
    service = create_service()

    user = service.register_user(
        "Herman",
        "herman@test.com",
        "Test12345"
    )

    assert user.username == "Herman"
    assert user.email == "herman@test.com"
    assert user.hashed_password != "Test12345"


def test_repository_does_not_store_plain_text_password():
    repository = UserRepository()
    service = AuthService(repository)

    service.register_user(
        "Herman",
        "herman@test.com",
        "Test12345"
    )

    stored_user = repository.get_by_email("herman@test.com")

    assert stored_user is not None
    assert stored_user.hashed_password != "Test12345"
    assert "Test12345" not in stored_user.hashed_password


def test_login_user_returns_bearer_token():
    service = create_service()

    service.register_user(
        "Herman",
        "herman@test.com",
        "Test12345"
    )

    token = service.login_user(
        "herman@test.com",
        "Test12345"
    )

    assert token["access_token"]
    assert token["token_type"] == "bearer"

    payload = verify_access_token(token["access_token"])

    assert payload["sub"] == "herman@test.com"
    assert payload["user_id"] == 1


def test_login_user_rejects_invalid_credentials():
    service = create_service()

    service.register_user(
        "Herman",
        "herman@test.com",
        "Test12345"
    )

    with pytest.raises(ValueError, match="Invalid email or password"):
        service.login_user(
            "herman@test.com",
            "WrongPassword"
        )


def test_login_user_rejects_unknown_email():
    service = create_service()

    with pytest.raises(ValueError, match="Invalid email or password"):
        service.login_user(
            "missing@test.com",
            "Test12345"
        )


def test_duplicate_email_registration():
    service = create_service()

    service.register_user(
        "Herman",
        "herman@test.com",
        "Test12345"
    )

    with pytest.raises(ValueError):
        service.register_user(
            "Another",
            "herman@test.com",
            "Password123"
        )


def test_register_rejects_weak_password():
    service = create_service()

    with pytest.raises(ValueError, match="Weak password"):
        service.register_user(
            "Herman",
            "weak@test.com",
            "123"
        )


def test_expired_access_token_is_rejected():
    token = create_access_token(
        {
            "sub": "herman@test.com",
            "user_id": 1,
        },
        expires_delta=timedelta(seconds=-1),
    )

    payload = verify_access_token(token)

    assert payload is None


def test_refresh_token_is_valid():
    token = create_refresh_token(
        {
            "sub": "herman@test.com",
            "user_id": 1,
        }
    )

    payload = verify_refresh_token(token)

    assert payload is not None
    assert payload["sub"] == "herman@test.com"
    assert payload["user_id"] == 1