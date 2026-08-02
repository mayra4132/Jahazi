from .password_hasher import hash_password, verify_password
from .jwt_service import (
    create_access_token,
    create_refresh_token,
)
from .password_validator import validate_password

class AuthService:
    """
    Handles user registration and authentication.
    """

    def __init__(self, user_repository):
        self.user_repository = user_repository


    def register_user(
        self,
        username: str,
        email: str,
        password: str
    ):
        """
        Register a new user.
        """

        existing_user = self.user_repository.get_by_email(email)

        if existing_user:
            raise ValueError("Email already registered")
        if not validate_password(password):
            raise ValueError("Weak password")

        hashed_password = hash_password(password)

        user = self.user_repository.create_user(
            username=username,
            email=email,
            hashed_password=hashed_password
        )

        return user


    def login_user(
        self,
        email: str,
        password: str
    ):
        """
        Authenticate user and create JWT token.
        """

        user = self.user_repository.get_by_email(email)

        if not user:
            raise ValueError("Invalid email or password")


        if not verify_password(
            password,
            user.hashed_password
        ):
            raise ValueError("Invalid email or password")


        access_token = create_access_token(
            {
                "sub": str(user.email),
                "user_id": user.id,
            }
        )

        refresh_token = create_refresh_token(
            {
                "sub": str(user.email),
                "user_id": user.id,
            }
        )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }
