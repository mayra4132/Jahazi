import pytest

from backend.backend_developer.auth_service import AuthService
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
