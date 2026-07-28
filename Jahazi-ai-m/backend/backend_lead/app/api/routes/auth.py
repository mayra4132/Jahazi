"""Authentication contract endpoints for the backend lead skeleton."""

import base64
import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status

from app.schemas.auth import (
    AuthTokenResponse,
    PublicUser,
    RefreshTokenRequest,
    RegisterRequest,
    SignInRequest,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

_users_by_email: dict[str, dict[str, object]] = {}
_refresh_tokens: dict[str, str] = {}


def _derive_password_hash(
    password: str,
    salt_hex: str,
) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        600_000,
    ).hex()


def _hash_password(password: str) -> str:
    salt_hex = secrets.token_hex(16)
    password_hash = _derive_password_hash(password, salt_hex)

    return f"pbkdf2_sha256$600000${salt_hex}${password_hash}"


def _verify_password(
    password: str,
    password_hash: str,
) -> bool:
    try:
        _, _, salt_hex, expected_hash = password_hash.split("$", 3)
    except ValueError:
        return False

    actual_hash = _derive_password_hash(password, salt_hex)

    return hmac.compare_digest(actual_hash, expected_hash)


def _base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _create_access_token(
    user: dict[str, object],
) -> str:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(
        minutes=int(os.getenv("JAHAZI_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    )
    secret_key = os.getenv(
        "JAHAZI_AUTH_SECRET_KEY",
        "change-this-development-secret",
    )
    header = {
        "alg": "HS256",
        "typ": "JWT",
    }
    payload = {
        "sub": user["email"],
        "user_id": user["id"],
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    encoded_header = _base64url_encode(
        json.dumps(header, separators=(",", ":")).encode("utf-8")
    )
    encoded_payload = _base64url_encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    )
    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    signature = hmac.new(
        secret_key.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()

    return f"{encoded_header}.{encoded_payload}.{_base64url_encode(signature)}"


def _public_user(
    user: dict[str, object],
) -> PublicUser:
    return PublicUser(
        id=str(user["id"]),
        email=str(user["email"]),
        full_name=user["full_name"] if isinstance(user["full_name"], str) else None,
        is_active=bool(user["is_active"]),
        is_verified=bool(user["is_verified"]),
    )


def _token_response(
    user: dict[str, object],
    include_refresh_token: bool,
) -> AuthTokenResponse:
    refresh_token = None

    if include_refresh_token:
        refresh_token = secrets.token_urlsafe(32)
        _refresh_tokens[refresh_token] = str(user["email"])

    return AuthTokenResponse(
        access_token=_create_access_token(user),
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in_seconds=int(
            os.getenv("JAHAZI_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
        )
        * 60,
        user=_public_user(user),
    )


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a user",
)
def register_user(
    request: RegisterRequest,
) -> AuthTokenResponse:
    """Register a user in the Phase 0 in-memory auth store."""

    email = request.email.lower()

    if email in _users_by_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered.",
        )

    user = {
        "id": str(uuid4()),
        "email": email,
        "full_name": request.full_name,
        "password_hash": _hash_password(request.password),
        "is_active": True,
        "is_verified": False,
    }
    _users_by_email[email] = user

    return _token_response(user, include_refresh_token=True)


@router.post(
    "/sign-in",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign in a user",
)
def sign_in(
    request: SignInRequest,
) -> AuthTokenResponse:
    """Sign in a user from the Phase 0 in-memory auth store."""

    user = _users_by_email.get(request.email.lower())

    if not user or not _verify_password(
        request.password,
        str(user["password_hash"]),
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    return _token_response(user, include_refresh_token=True)


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh an access token",
)
def refresh_token(
    request: RefreshTokenRequest,
) -> AuthTokenResponse:
    """Refresh an access token from the Phase 0 in-memory auth store."""

    email = _refresh_tokens.get(request.refresh_token)
    user = _users_by_email.get(email or "")

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    return _token_response(user, include_refresh_token=False)
