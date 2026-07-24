from passlib.context import CryptContext


# Password hashing configuration
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


def hash_password(password: str) -> str:
    """
    Convert plain password into a secure hash.
    """
    print("PASSWORD RECEIVED:", password)
    print("PASSWORD LENGTH:", len(password))
    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """
    Check if entered password matches stored hash.
    """
    return pwd_context.verify(
        plain_password,
        hashed_password
    )
