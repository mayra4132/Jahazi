"""Authentication API contracts for M0."""

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    """Request body for user registration."""

    email: str = Field(
        min_length=3,
        max_length=320,
        pattern=r"^.+@.+\..+$",
        examples=["traveller@example.com"],
    )
    password: str = Field(
        min_length=8,
        max_length=128,
        examples=["StrongPass123"],
    )
    full_name: str | None = Field(
        default=None,
        max_length=150,
        examples=["Asha Mohamed"],
    )


class SignInRequest(BaseModel):
    """Request body for sign in."""

    email: str = Field(
        min_length=3,
        max_length=320,
        pattern=r"^.+@.+\..+$",
        examples=["traveller@example.com"],
    )
    password: str = Field(
        min_length=8,
        max_length=128,
        examples=["StrongPass123"],
    )


class RefreshTokenRequest(BaseModel):
    """Request body for refreshing an access token."""

    refresh_token: str = Field(
        min_length=20,
        examples=["refresh-token-issued-at-sign-in"],
    )


class PublicUser(BaseModel):
    """User fields safe to return to clients."""

    id: str
    email: str
    full_name: str | None = None
    is_active: bool
    is_verified: bool


class AuthTokenResponse(BaseModel):
    """Token response returned by sign-in and refresh."""

    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    expires_in_seconds: int = Field(gt=0)
    user: PublicUser | None = None
