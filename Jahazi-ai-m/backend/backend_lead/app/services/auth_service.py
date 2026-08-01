"""Authentication business logic."""

from datetime import timedelta
from typing import Any

from app.config import settings
from app.models import User
from app.repositories.user_repository import (
    UserRepository,
)
from app.security.passwords import (
    hash_password,
    validate_password_strength,
    verify_password,
)
from app.security.tokens import (
    TokenError,
    create_token,
    decode_token,
)


class AuthError(Exception):
    """Authentication business error."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int,
        details: Any | None = None,
    ):
        super().__init__(message)

        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class AuthService:
    """Registration, sign-in and token refresh."""

    def __init__(
        self,
        users: UserRepository,
    ):
        self.users = users

    def _create_response(
        self,
        user: User,
        *,
        include_refresh_token: bool = True,
    ) -> dict[str, Any]:
        access_token = create_token(
            user_id=str(user.id),
            email=user.email,
            token_type="access",
            expires_delta=timedelta(
                minutes=(
                    settings
                    .access_token_expire_minutes
                )
            ),
        )

        refresh_token: str | None = None

        if include_refresh_token:
            refresh_token = create_token(
                user_id=str(user.id),
                email=user.email,
                token_type="refresh",
                expires_delta=timedelta(
                    days=(
                        settings
                        .refresh_token_expire_days
                    )
                ),
            )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in_seconds": (
                settings.access_token_expire_minutes
                * 60
            ),
            "user": user,
        }

    def register(
        self,
        *,
        email: str,
        password: str,
        full_name: str | None,
    ) -> dict[str, Any]:
        password_errors = (
            validate_password_strength(password)
        )

        if password_errors:
            raise AuthError(
                code="weak_password",
                message=(
                    "Password does not meet "
                    "security requirements."
                ),
                status_code=422,
                details=password_errors,
            )

        existing_user = (
            self.users.get_by_email(email)
        )

        if existing_user is not None:
            raise AuthError(
                code="duplicate_email",
                message="Email already registered.",
                status_code=409,
            )

        user = self.users.create(
            email=email,
            password_hash=hash_password(
                password
            ),
            full_name=full_name,
        )

        return self._create_response(user)

    def sign_in(
        self,
        *,
        email: str,
        password: str,
    ) -> dict[str, Any]:
        user = self.users.get_by_email(email)

        valid_credentials = (
            user is not None
            and user.is_active
            and verify_password(
                password,
                user.password_hash,
            )
        )

        if not valid_credentials:
            raise AuthError(
                code="invalid_credentials",
                message=(
                    "Invalid email or password."
                ),
                status_code=401,
            )

        return self._create_response(user)

    def refresh(
        self,
        refresh_token: str,
    ) -> dict[str, Any]:
        try:
            payload = decode_token(
                refresh_token,
                expected_type="refresh",
            )
        except TokenError as exc:
            raise AuthError(
                code="invalid_refresh_token",
                message=str(exc),
                status_code=401,
            ) from exc

        user_id = payload.get("user_id")

        if user_id is None:
            raise AuthError(
                code="invalid_refresh_token",
                message=(
                    "Token does not contain "
                    "a user ID."
                ),
                status_code=401,
            )

        user = self.users.get_by_id(
            str(user_id)
        )

        if user is None or not user.is_active:
            raise AuthError(
                code="invalid_refresh_token",
                message="User is unavailable.",
                status_code=401,
            )

        return self._create_response(
            user,
            include_refresh_token=False,
        )