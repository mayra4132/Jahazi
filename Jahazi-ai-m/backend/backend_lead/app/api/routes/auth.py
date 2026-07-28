"""Authentication contract endpoints for the backend lead skeleton."""

import base64
import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.dependencies import DatabaseSession
from app.models import User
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
        _, iterations, salt_hex, expected_hash = password_hash.split("$", 3)
    except ValueError:
        return False

    if iterations != "600000":
        return False

    try:
        actual_hash = _derive_password_hash(password, salt_hex)
    except ValueError:
        return False

    return hmac.compare_digest(actual_hash, expected_hash)


def _base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _base64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)

    return base64.urlsafe_b64decode(data + padding)


def _sign(
    signing_input: bytes,
) -> str:
    secret_key = os.getenv(
        "JAHAZI_AUTH_SECRET_KEY",
        "change-this-development-secret",
    )
    signature = hmac.new(
        secret_key.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()

    return _base64url_encode(signature)


def _create_token(
    user: User,
    token_type: str,
    expires_delta: timedelta,
) -> str:
    now = datetime.now(timezone.utc)
    expires_at = now + expires_delta
    header = {
        "alg": "HS256",
        "typ": "JWT",
    }
    payload = {
        "sub": user.email,
        "user_id": user.id,
        "type": token_type,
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
    signature = _sign(signing_input)

    return f"{encoded_header}.{encoded_payload}.{signature}"


def _create_access_token(
    user: User,
) -> str:
    return _create_token(
        user=user,
        token_type="access",
        expires_delta=timedelta(
            minutes=int(os.getenv("JAHAZI_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
        ),
    )


def _create_refresh_token(
    user: User,
) -> str:
    return _create_token(
        user=user,
        token_type="refresh",
        expires_delta=timedelta(days=7),
    )


def _load_token_payload(
    token: str,
) -> dict[str, object] | None:
    parts = token.split(".")

    if len(parts) != 3:
        return None

    encoded_header, encoded_payload, signature = parts
    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    expected_signature = _sign(signing_input)

    if not hmac.compare_digest(signature, expected_signature):
        return None

    try:
        header = json.loads(_base64url_decode(encoded_header))
        payload = json.loads(_base64url_decode(encoded_payload))
    except (ValueError, json.JSONDecodeError):
        return None

    if header.get("alg") != "HS256":
        return None

    expires_at = payload.get("exp")

    if not isinstance(expires_at, int):
        return None

    if expires_at < int(datetime.now(timezone.utc).timestamp()):
        return None

    return payload


def _public_user(
    user: User,
) -> PublicUser:
    return PublicUser(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        is_verified=user.is_verified,
    )


def _token_response(
    user: User,
    include_refresh_token: bool,
) -> AuthTokenResponse:
    return AuthTokenResponse(
        access_token=_create_access_token(user),
        refresh_token=(
            _create_refresh_token(user)
            if include_refresh_token
            else None
        ),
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
    db: DatabaseSession,
) -> AuthTokenResponse:
    """Register a user and store the account in the configured database."""

    email = request.email.lower()
    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered.",
        )

    user = User(
        email=email,
        full_name=request.full_name,
        password_hash=_hash_password(request.password),
        is_active=True,
        is_verified=False,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return _token_response(user, include_refresh_token=True)


@router.post(
    "/sign-in",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign in a user",
)
def sign_in(
    request: SignInRequest,
    db: DatabaseSession,
) -> AuthTokenResponse:
    """Sign in a user stored in the configured database."""

    user = db.scalar(
        select(User).where(User.email == request.email.lower())
    )

    if not user or not _verify_password(
        request.password,
        user.password_hash,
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
    db: DatabaseSession,
) -> AuthTokenResponse:
    """Refresh an access token for a user stored in the configured database."""

    payload = _load_token_payload(request.refresh_token)

    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    email = payload.get("sub")
    user = None

    if isinstance(email, str):
        user = db.scalar(
            select(User).where(User.email == email)
        )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    return _token_response(user, include_refresh_token=False)
