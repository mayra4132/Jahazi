import os
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt

SECRET_KEY_ENV = "JAHAZI_AUTH_SECRET_KEY"
DEFAULT_SECRET_KEY = "change-this-development-secret"

ALGORITHM = os.getenv("JAHAZI_AUTH_ALGORITHM", "HS256")

try:
    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("JAHAZI_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )
except ValueError as exc:
    raise RuntimeError(
        "JAHAZI_ACCESS_TOKEN_EXPIRE_MINUTES must be an integer."
    ) from exc


def get_secret_key() -> str:
    """
    Return the JWT signing key.

    In production, JAHAZI_AUTH_SECRET_KEY must be configured.
    """
    secret_key = os.getenv(SECRET_KEY_ENV)
    environment = os.getenv("JAHAZI_ENV", "development").lower()

    if secret_key:
        return secret_key

    if environment == "production":
        raise RuntimeError(
            f"{SECRET_KEY_ENV} must be configured in production."
        )

    return DEFAULT_SECRET_KEY


def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT access token.
    """
    now = datetime.now(timezone.utc)

    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    to_encode = data.copy()
    to_encode.update(
        {
            "iat": now,
            "exp": expire,
            "type": "access",
        }
    )

    return jwt.encode(
        to_encode,
        get_secret_key(),
        algorithm=ALGORITHM,
    )


def verify_access_token(token: str) -> dict[str, Any] | None:
    """
    Verify a JWT access token.

    Return the decoded payload when valid.
    Return None when invalid, malformed, or expired.
    """
    try:
        payload = jwt.decode(
            token,
            get_secret_key(),
            algorithms=[ALGORITHM],
        )

        if payload.get("type") != "access":
            return None

        if not payload.get("sub"):
            return None

        return payload

    except JWTError:
        return None