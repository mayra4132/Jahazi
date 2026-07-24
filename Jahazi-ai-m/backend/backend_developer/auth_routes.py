from fastapi import APIRouter, HTTPException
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


@router.post("/register")
def register(
    username: str,
    email: str,
    password: str
):
    try:
        user = auth_service.register_user(
            username,
            email,
            password
        )

        return {
            "message": "User created successfully",
            "user": user
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.post("/login")
def login(
    email: str,
    password: str
):
    try:
        return auth_service.login_user(
            email,
            password
        )

    except ValueError as error:
        raise HTTPException(
            status_code=401,
            detail=str(error)
        )