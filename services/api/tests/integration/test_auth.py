"""Isolated authentication tests."""

from datetime import timedelta

from app.models import User
from app.core.security import hash_password
from app.core.security import create_token


VALID_PASSWORD = "StrongPass123!"


def registration_payload(
    email: str = "user@example.com",
    password: str = VALID_PASSWORD,
) -> dict:
    return {
        "email": email,
        "password": password,
        "full_name": "Test User",
    }


def test_registration_succeeds(client):
    response = client.post(
        "/api/v1/auth/register",
        json=registration_payload(),
    )

    assert response.status_code == 201

    body = response.json()

    assert body["user"]["email"] == (
        "user@example.com"
    )
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"


def test_registration_stores_hashed_password(
    client,
    db,
):
    client.post(
        "/api/v1/auth/register",
        json=registration_payload(),
    )

    user = db.query(User).filter_by(
        email="user@example.com"
    ).one()

    assert user.password_hash != VALID_PASSWORD
    assert user.password_hash.startswith(
        "pbkdf2_sha256$"
    )


def test_duplicate_email_is_rejected(client):
    client.post(
        "/api/v1/auth/register",
        json=registration_payload(),
    )

    response = client.post(
        "/api/v1/auth/register",
        json=registration_payload(
            email="USER@example.com"
        ),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == (
        "duplicate_email"
    )


def test_weak_password_is_rejected(client):
    response = client.post(
        "/api/v1/auth/register",
        json=registration_payload(
            password="password"
        ),
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == (
        "weak_password"
    )


def test_valid_sign_in_succeeds(client):
    client.post(
        "/api/v1/auth/register",
        json=registration_payload(),
    )

    response = client.post(
        "/api/v1/auth/sign-in",
        json={
            "email": "USER@example.com",
            "password": VALID_PASSWORD,
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["refresh_token"]


def test_invalid_email_sign_in_fails(client):
    response = client.post(
        "/api/v1/auth/sign-in",
        json={
            "email": "missing@example.com",
            "password": VALID_PASSWORD,
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == (
        "invalid_credentials"
    )


def test_invalid_password_sign_in_fails(client):
    client.post(
        "/api/v1/auth/register",
        json=registration_payload(),
    )

    response = client.post(
        "/api/v1/auth/sign-in",
        json={
            "email": "user@example.com",
            "password": "WrongPass123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == (
        "invalid_credentials"
    )


def test_inactive_user_cannot_sign_in(
    client,
    db,
):
    user = User(
        email="inactive@example.com",
        password_hash=hash_password(
            VALID_PASSWORD
        ),
        is_active=False,
        is_verified=False,
    )

    db.add(user)
    db.commit()

    response = client.post(
        "/api/v1/auth/sign-in",
        json={
            "email": "inactive@example.com",
            "password": VALID_PASSWORD,
        },
    )

    assert response.status_code == 401


def test_valid_refresh_token_succeeds(client):
    registration = client.post(
        "/api/v1/auth/register",
        json=registration_payload(),
    ).json()

    response = client.post(
        "/api/v1/auth/refresh",
        json={
            "refresh_token": registration[
                "refresh_token"
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert response.json()["refresh_token"] is None


def test_expired_refresh_token_is_rejected(
    client,
    db,
):
    user = User(
        email="expired@example.com",
        password_hash=hash_password(
            VALID_PASSWORD
        ),
        is_active=True,
        is_verified=False,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_token(
        user_id=str(user.id),
        email=user.email,
        token_type="refresh",
        expires_delta=timedelta(seconds=-1),
    )

    response = client.post(
        "/api/v1/auth/refresh",
        json={
            "refresh_token": token
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == (
        "invalid_refresh_token"
    )


def test_access_token_cannot_be_used_as_refresh(
    client,
):
    registration = client.post(
        "/api/v1/auth/register",
        json=registration_payload(),
    ).json()

    response = client.post(
        "/api/v1/auth/refresh",
        json={
            "refresh_token": registration[
                "access_token"
            ]
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == (
        "invalid_refresh_token"
    )

def test_plaintext_password_is_never_logged(client, caplog):
    """Credentials must not be emitted to application logs."""
    caplog.clear()
    client.post(
        "/api/v1/auth/register",
        json=registration_payload(),
    )
    client.post(
        "/api/v1/auth/sign-in",
        json={
            "email": "user@example.com",
            "password": VALID_PASSWORD,
        },
    )

    assert VALID_PASSWORD not in caplog.text
