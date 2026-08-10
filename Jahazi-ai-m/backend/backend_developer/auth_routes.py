from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .auth_service import AuthService
from .user_repository import UserRepository


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


user_repository = UserRepository()

auth_service = AuthService(
    user_repository
)


class RegisterRequest(BaseModel):
    username: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=3, max_length=254, pattern=r"^.+@.+\..+$")
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^.+@.+\..+$")
    password: str = Field(min_length=8, max_length=128)


class PublicUser(BaseModel):
    id: int | None
    username: str
    email: str


class RegisterResponse(BaseModel):
    message: str
    user: PublicUser


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str

@router.post("/register")
def register(request: RegisterRequest) -> RegisterResponse:
    try:
        user = auth_service.register_user(
            request.username,
            str(request.email),
            request.password
        )

        return RegisterResponse(
            message="User created successfully",
            user=PublicUser(
                id=user.id,
                username=user.username,
                email=user.email,
            ),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.post("/login")
def login(request: LoginRequest) -> TokenResponse:
    try:
        token = auth_service.login_user(
            str(request.email),
            request.password
        )
        return TokenResponse(**token)

    except ValueError as error:
        raise HTTPException(
            status_code=401,
            detail=str(error)
        )
