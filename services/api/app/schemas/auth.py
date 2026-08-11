"""Authentication request and response schemas."""

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
)


class RegisterRequest(BaseModel):
    """Registration request."""

    email: EmailStr = Field(
        examples=["traveller@example.com"]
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
    """Sign-in request."""

    email: EmailStr = Field(
        examples=["traveller@example.com"]
    )

    password: str = Field(
        min_length=8,
        max_length=128,
        examples=["StrongPass123"],
    )


class RefreshTokenRequest(BaseModel):
    """Refresh-token request."""

    refresh_token: str = Field(
        min_length=20,
    )


class PublicUser(BaseModel):
    """User information safe to return."""

    model_config = ConfigDict(
        from_attributes=True
    )

    id: str
    email: str
    full_name: str | None = None
    is_active: bool
    is_verified: bool


class AuthTokenResponse(BaseModel):
    """Authentication response."""

    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    expires_in_seconds: int = Field(gt=0)
    user: PublicUser | None = None