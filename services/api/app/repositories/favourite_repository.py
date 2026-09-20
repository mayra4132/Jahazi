"""Persistence operations for saved attractions."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Favourite


class FavouriteRepository:
    """Store and manage user-saved attractions."""

    def __init__(self, db: Session):
        self.db = db

    def get(
        self,
        *,
        user_id: str,
        attraction_id: str,
    ) -> Favourite | None:
        return self.db.scalar(
            select(Favourite).where(
                Favourite.user_id == user_id,
                Favourite.attraction_id == attraction_id,
            )
        )

    def create(
        self,
        *,
        user_id: str,
        attraction_id: str,
    ) -> Favourite:
        favourite = Favourite(
            user_id=user_id,
            attraction_id=attraction_id,
        )
        self.db.add(favourite)
        self.db.flush()
        return favourite

    def delete(self, favourite: Favourite) -> None:
        self.db.delete(favourite)
        self.db.flush()