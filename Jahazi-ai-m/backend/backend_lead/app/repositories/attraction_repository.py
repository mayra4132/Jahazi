"""Database operations for attractions."""

from sqlalchemy import (
    func,
    or_,
    select,
)
from sqlalchemy.orm import Session

from app.models import Attraction


class AttractionRepository:
    """All attraction database queries."""

    def __init__(
        self,
        db: Session,
    ):
        self.db = db

    def list_active(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        category: str | None = None,
        area: str | None = None,
    ) -> tuple[list[Attraction], int]:
        filters = [
            Attraction.is_active.is_(True)
        ]

        if search:
            search_term = (
                f"%{search.strip()}%"
            )

            filters.append(
                or_(
                    Attraction.name.ilike(
                        search_term
                    ),
                    Attraction
                    .short_description
                    .ilike(search_term),
                )
            )

        if category:
            filters.append(
                Attraction.category == category
            )

        if area:
            filters.append(
                Attraction.area == area
            )

        count_statement = (
            select(
                func.count(
                    Attraction.id
                )
            )
            .where(*filters)
        )

        total = (
            self.db.scalar(
                count_statement
            )
            or 0
        )

        offset = (
            page - 1
        ) * page_size

        list_statement = (
            select(Attraction)
            .where(*filters)
            .order_by(
                Attraction.name.asc(),
                Attraction.id.asc(),
            )
            .offset(offset)
            .limit(page_size)
        )

        items = list(
            self.db.scalars(
                list_statement
            )
        )

        return items, total

    def get_active(
        self,
        attraction_id: str,
    ) -> Attraction | None:
        statement = (
            select(Attraction)
            .where(
                Attraction.id
                == attraction_id,
                Attraction.is_active
                .is_(True),
            )
        )

        return self.db.scalar(
            statement
        )