"""Database operations for users."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


class UserRepository:
    """Access users without placing SQL inside routes."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_email(
        self,
        email: str,
    ) -> User | None:
        normalized_email = email.strip().lower()

        statement = select(User).where(
            User.email == normalized_email
        )

        return self.db.scalar(statement)

    def get_by_id(
        self,
        user_id: str,
    ) -> User | None:
        return self.db.get(
            User,
            user_id,
        )

    def create(
        self,
        *,
        email: str,
        password_hash: str,
        full_name: str | None,
    ) -> User:
        user = User(
            email=email.strip().lower(),
            password_hash=password_hash,
            full_name=full_name,
            is_active=True,
            is_verified=False,
        )

        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)

        return user