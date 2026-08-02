import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any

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


def _base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _base64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _json_bytes(data: dict[str, Any]) -> bytes:
    return json.dumps(
        data,
        separators=(",", ":"),
        default=_json_default,
    ).encode("utf-8")


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return int(value.timestamp())

    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


def _sign(message: bytes) -> str:
    signature = hmac.new(
        get_secret_key().encode("utf-8"),
        message,
        hashlib.sha256,
    ).digest()

    return _base64url_encode(signature)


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
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
            "type": "access",
        }
    )

    header = {
        "alg": ALGORITHM,
        "typ": "JWT",
    }

    encoded_header = _base64url_encode(_json_bytes(header))
    encoded_payload = _base64url_encode(_json_bytes(to_encode))

    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    signature = _sign(signing_input)

    return f"{encoded_header}.{encoded_payload}.{signature}"


def create_refresh_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT refresh token.
    """
    now = datetime.now(timezone.utc)

    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(days=7)
    )

    to_encode = data.copy()

    to_encode.update(
        {
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
            "type": "refresh",
        }
    )

    header = {
        "alg": ALGORITHM,
        "typ": "JWT",
    }

    encoded_header = _base64url_encode(_json_bytes(header))
    encoded_payload = _base64url_encode(_json_bytes(to_encode))

    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    signature = _sign(signing_input)

    return f"{encoded_header}.{encoded_payload}.{signature}"


def _load_payload(token: str) -> dict[str, Any] | None:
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

    if header.get("alg") != ALGORITHM:
        return None

    return payload


def verify_access_token(token: str) -> dict[str, Any] | None:
    """
    Verify an access token.
    """
    payload = _load_payload(token)

    if payload is None:
        return None

    if payload.get("type") != "access":
        return None

    if not payload.get("sub"):
        return None

    expires_at = payload.get("exp")

    if not isinstance(expires_at, int):
        return None

    if expires_at < int(datetime.now(timezone.utc).timestamp()):
        return None

    return payload


def verify_refresh_token(token: str) -> dict[str, Any] | None:
    """
    Verify a refresh token.
    """
    payload = _load_payload(token)

    if payload is None:
        return None

    if payload.get("type") != "refresh":
        return None

    if not payload.get("sub"):
        return None

    expires_at = payload.get("exp")

    if not isinstance(expires_at, int):
        return None

    if expires_at < int(datetime.now(timezone.utc).timestamp()):
        return None

    return payload

import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any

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


def _base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _base64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _json_bytes(data: dict[str, Any]) -> bytes:
    return json.dumps(
        data,
        separators=(",", ":"),
        default=_json_default,
    ).encode("utf-8")


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return int(value.timestamp())

    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


def _sign(message: bytes) -> str:
    signature = hmac.new(
        get_secret_key().encode("utf-8"),
        message,
        hashlib.sha256,
    ).digest()

    return _base64url_encode(signature)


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
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
            "type": "access",
        }
    )

    header = {
        "alg": ALGORITHM,
        "typ": "JWT",
    }

    encoded_header = _base64url_encode(_json_bytes(header))
    encoded_payload = _base64url_encode(_json_bytes(to_encode))

    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    signature = _sign(signing_input)

    return f"{encoded_header}.{encoded_payload}.{signature}"


def create_refresh_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT refresh token.
    """
    now = datetime.now(timezone.utc)

    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(days=7)
    )

    to_encode = data.copy()

    to_encode.update(
        {
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
            "type": "refresh",
        }
    )

    header = {
        "alg": ALGORITHM,
        "typ": "JWT",
    }

    encoded_header = _base64url_encode(_json_bytes(header))
    encoded_payload = _base64url_encode(_json_bytes(to_encode))

    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    signature = _sign(signing_input)

    return f"{encoded_header}.{encoded_payload}.{signature}"


def _load_payload(token: str) -> dict[str, Any] | None:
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

    if header.get("alg") != ALGORITHM:
        return None

    return payload


def verify_access_token(token: str) -> dict[str, Any] | None:
    """
    Verify an access token.
    """
    payload = _load_payload(token)

    if payload is None:
        return None

    if payload.get("type") != "access":
        return None

    if not payload.get("sub"):
        return None

    expires_at = payload.get("exp")

    if not isinstance(expires_at, int):
        return None

    if expires_at < int(datetime.now(timezone.utc).timestamp()):
        return None

    return payload


def verify_refresh_token(token: str) -> dict[str, Any] | None:
    """
    Verify a refresh token.
    """
    payload = _load_payload(token)

    if payload is None:
        return None

    if payload.get("type") != "refresh":
        return None

    if not payload.get("sub"):
        return None

    expires_at = payload.get("exp")

    if not isinstance(expires_at, int):
        return None

    if expires_at < int(datetime.now(timezone.utc).timestamp()):
        return None

    return payload

    import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any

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


def _base64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _base64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _json_bytes(data: dict[str, Any]) -> bytes:
    return json.dumps(
        data,
        separators=(",", ":"),
        default=_json_default,
    ).encode("utf-8")


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return int(value.timestamp())

    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


def _sign(message: bytes) -> str:
    signature = hmac.new(
        get_secret_key().encode("utf-8"),
        message,
        hashlib.sha256,
    ).digest()

    return _base64url_encode(signature)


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
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
            "type": "access",
        }
    )

    header = {
        "alg": ALGORITHM,
        "typ": "JWT",
    }

    encoded_header = _base64url_encode(_json_bytes(header))
    encoded_payload = _base64url_encode(_json_bytes(to_encode))

    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    signature = _sign(signing_input)

    return f"{encoded_header}.{encoded_payload}.{signature}"


def create_refresh_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT refresh token.
    """
    now = datetime.now(timezone.utc)

    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(days=7)
    )

    to_encode = data.copy()

    to_encode.update(
        {
            "iat": int(now.timestamp()),
            "exp": int(expire.timestamp()),
            "type": "refresh",
        }
    )

    header = {
        "alg": ALGORITHM,
        "typ": "JWT",
    }

    encoded_header = _base64url_encode(_json_bytes(header))
    encoded_payload = _base64url_encode(_json_bytes(to_encode))

    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    signature = _sign(signing_input)

    return f"{encoded_header}.{encoded_payload}.{signature}"


def _load_payload(token: str) -> dict[str, Any] | None:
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

    if header.get("alg") != ALGORITHM:
        return None

    return payload


def verify_access_token(token: str) -> dict[str, Any] | None:
    """
    Verify an access token.
    """
    payload = _load_payload(token)

    if payload is None:
        return None

    if payload.get("type") != "access":
        return None

    if not payload.get("sub"):
        return None

    expires_at = payload.get("exp")

    if not isinstance(expires_at, int):
        return None

    if expires_at < int(datetime.now(timezone.utc).timestamp()):
        return None

    return payload


def verify_refresh_token(token: str) -> dict[str, Any] | None:
    """
    Verify a refresh token.
    """
    payload = _load_payload(token)

    if payload is None:
        return None

    if payload.get("type") != "refresh":
        return None

    if not payload.get("sub"):
        return None

    expires_at = payload.get("exp")

    if not isinstance(expires_at, int):
        return None

    if expires_at < int(datetime.now(timezone.utc).timestamp()):
        return None

    return payload