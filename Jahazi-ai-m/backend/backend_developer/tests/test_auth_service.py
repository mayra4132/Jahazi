import pytest

from backend.backend_developer.auth_service import AuthService
from backend.backend_developer.jwt_service import verify_access_token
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
