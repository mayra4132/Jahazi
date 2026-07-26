import hashlib
import hmac
import secrets


HASH_NAME = "pbkdf2_sha256"
ITERATIONS = 600_000
SALT_BYTES = 16


def _derive_password_hash(
    password: str,
    salt_hex: str,
    iterations: int,
) -> str:
    salt = bytes.fromhex(salt_hex)
    password_bytes = password.encode("utf-8")

    return hashlib.pbkdf2_hmac(
        "sha256",
        password_bytes,
        salt,
        iterations,
    ).hex()


def hash_password(password: str) -> str:
    """
    Convert plain password into a secure hash.
    """
    salt_hex = secrets.token_hex(SALT_BYTES)
    password_hash = _derive_password_hash(
        password=password,
        salt_hex=salt_hex,
        iterations=ITERATIONS,
    )

    return f"{HASH_NAME}${ITERATIONS}${salt_hex}${password_hash}"


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """
    Check if entered password matches stored hash.
    """
    try:
        hash_name, iterations, salt_hex, expected_hash = (
            hashed_password.split("$", 3)
        )
    except ValueError:
        return False

    if hash_name != HASH_NAME:
        return False

    try:
        actual_hash = _derive_password_hash(
            password=plain_password,
            salt_hex=salt_hex,
            iterations=int(iterations),
        )
    except ValueError:
        return False

    return hmac.compare_digest(actual_hash, expected_hash)
