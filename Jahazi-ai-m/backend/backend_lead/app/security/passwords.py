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
