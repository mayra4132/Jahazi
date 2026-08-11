"""Authentication API routes."""

from fastapi import APIRouter, status
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import DatabaseSession
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    AuthTokenResponse,
    RefreshTokenRequest,
    RegisterRequest,
    SignInRequest,
)
from app.services.auth_service import (
    AuthError,
    AuthService,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a user",
    responses={
        409: {"description": "Email already registered"},
        422: {"description": "Validation or weak-password error"},
        503: {"description": "Database unavailable"},
    },
)
def register_user(
    request: RegisterRequest,
    db: DatabaseSession,
) -> AuthTokenResponse:
    """Register a user and return JWT tokens."""

    service = AuthService(
        UserRepository(db)
    )

    try:
        result = service.register(
            email=str(request.email),
            password=request.password,
            full_name=request.full_name,
        )

        db.commit()

        return result

    except IntegrityError as exc:
        db.rollback()

        raise AuthError(
            code="duplicate_email",
            message="Email already registered.",
            status_code=409,
        ) from exc


@router.post(
    "/sign-in",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Sign in",
    responses={
        401: {"description": "Invalid credentials"},
        422: {"description": "Request validation error"},
        503: {"description": "Database unavailable"},
    },
)
def sign_in(
    request: SignInRequest,
    db: DatabaseSession,
) -> AuthTokenResponse:
    """Validate credentials and return tokens."""

    service = AuthService(
        UserRepository(db)
    )

    return service.sign_in(
        email=str(request.email),
        password=request.password,
    )


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    responses={
        401: {"description": "Expired or invalid refresh token"},
        422: {"description": "Request validation error"},
        503: {"description": "Database unavailable"},
    },
)
def refresh_token(
    request: RefreshTokenRequest,
    db: DatabaseSession,
) -> AuthTokenResponse:
    """Exchange a refresh token for a new access token."""

    service = AuthService(
        UserRepository(db)
    )

    return service.refresh(
        request.refresh_token
    )