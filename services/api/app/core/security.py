"""Password validation, hashing and verification."""

import hashlib
import hmac
import re
import secrets


PBKDF2_ITERATIONS = 600_000


def validate_password_strength(password: str) -> list[str]:
    """Return all password-policy violations."""

    errors: list[str] = []

    if len(password) < 8:
        errors.append(
            "Password must contain at least 8 characters."
        )

    if not re.search(r"[A-Z]", password):
        errors.append(
            "Password must contain at least one uppercase letter."
        )

    if not re.search(r"[a-z]", password):
        errors.append(
            "Password must contain at least one lowercase letter."
        )

    if not re.search(r"\d", password):
        errors.append(
            "Password must contain at least one number."
        )

    if not re.search(r"[^A-Za-z0-9]", password):
        errors.append(
            "Password must contain at least one special character."
        )

    return errors


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256."""

    salt = secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        PBKDF2_ITERATIONS,
    ).hex()

    return (
        f"pbkdf2_sha256$"
        f"{PBKDF2_ITERATIONS}$"
        f"{salt}$"
        f"{digest}"
    )


def verify_password(
    password: str,
    encoded_password: str,
) -> bool:
    """Compare a plain password with a stored password hash."""

    try:
        scheme, iterations, salt, expected_digest = (
            encoded_password.split("$", 3)
        )
    except ValueError:
        return False

    if scheme != "pbkdf2_sha256":
        return False

    try:
        actual_digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            int(iterations),
        ).hex()
    except (TypeError, ValueError):
        return False

    return hmac.compare_digest(
        actual_digest,
        expected_digest,
    )



import base64
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.config import settings


class TokenError(ValueError):
    """Raised when a token is invalid or expired."""


def _base64_encode(data: bytes) -> str:
    return (
        base64.urlsafe_b64encode(data)
        .rstrip(b"=")
        .decode("utf-8")
    )


def _base64_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)

    return base64.urlsafe_b64decode(
        data + padding
    )


def _sign(value: bytes) -> str:
    signature = hmac.new(
        settings.auth_secret_key.encode("utf-8"),
        value,
        hashlib.sha256,
    ).digest()

    return _base64_encode(signature)


def create_token(
    *,
    user_id: str,
    email: str,
    token_type: str,
    expires_delta: timedelta,
) -> str:
    """Create a signed HS256 JWT."""

    now = datetime.now(timezone.utc)

    header_data = {
        "alg": "HS256",
        "typ": "JWT",
    }

    payload_data = {
        "sub": email,
        "user_id": str(user_id),
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int(
            (now + expires_delta).timestamp()
        ),
    }

    header = _base64_encode(
        json.dumps(
            header_data,
            separators=(",", ":"),
        ).encode("utf-8")
    )

    payload = _base64_encode(
        json.dumps(
            payload_data,
            separators=(",", ":"),
        ).encode("utf-8")
    )

    unsigned_token = f"{header}.{payload}"

    signature = _sign(
        unsigned_token.encode("utf-8")
    )

    return (
        f"{unsigned_token}.{signature}"
    )


def decode_token(
    token: str,
    *,
    expected_type: str,
) -> dict[str, Any]:
    """Verify and decode a JWT."""

    try:
        header, payload, supplied_signature = (
            token.split(".")
        )
    except ValueError as exc:
        raise TokenError(
            "Malformed token."
        ) from exc

    unsigned_token = f"{header}.{payload}"

    expected_signature = _sign(
        unsigned_token.encode("utf-8")
    )

    if not hmac.compare_digest(
        supplied_signature,
        expected_signature,
    ):
        raise TokenError(
            "Invalid token signature."
        )

    try:
        header_data = json.loads(
            _base64_decode(header)
        )

        payload_data = json.loads(
            _base64_decode(payload)
        )
    except Exception as exc:
        raise TokenError(
            "Malformed token payload."
        ) from exc

    if header_data.get("alg") != "HS256":
        raise TokenError(
            "Invalid token algorithm."
        )

    if payload_data.get("type") != expected_type:
        raise TokenError(
            "Invalid token type."
        )

    expiration = payload_data.get("exp")

    if not isinstance(expiration, int):
        raise TokenError(
            "Token expiration is missing."
        )

    current_timestamp = int(
        datetime.now(timezone.utc).timestamp()
    )

    if expiration <= current_timestamp:
        raise TokenError(
            "Token expired."
        )

    return payload_data