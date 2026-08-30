"""Database operations for event discovery."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Event


class EventRepository:
    """All event database queries."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _normalised(value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @staticmethod
    def _escaped_like(value: str) -> str:
        return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

    def list_events(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        category: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        vendor_id: str | None = None,
        attraction_id: str | None = None,
    ) -> tuple[list[Event], int]:
        """Return a stable filtered event page and total count."""

        filters = []
        search = self._normalised(search)
        category = self._normalised(category)
        vendor_id = self._normalised(vendor_id)
        attraction_id = self._normalised(attraction_id)

        if search:
            search_term = f"%{self._escaped_like(search)}%"
            filters.append(
                or_(
                    Event.name.ilike(search_term, escape="\\"),
                    Event.description.ilike(search_term, escape="\\"),
                    Event.category.ilike(search_term, escape="\\"),
                )
            )

        if category:
            filters.append(func.lower(Event.category) == category.casefold())

        if date_from is not None:
            start_boundary = datetime.combine(date_from, time.min)
            filters.append(func.coalesce(Event.end_at, Event.start_at) >= start_boundary)

        if date_to is not None:
            end_boundary = datetime.combine(date_to + timedelta(days=1), time.min)
            filters.append(Event.start_at < end_boundary)

        if vendor_id:
            filters.append(Event.vendor_id == vendor_id)

        if attraction_id:
            filters.append(Event.attraction_id == attraction_id)

        total = self.db.scalar(select(func.count(Event.id)).where(*filters)) or 0
        offset = (page - 1) * page_size
        statement = (
            select(Event)
            .where(*filters)
            .order_by(Event.start_at.asc(), Event.name.asc(), Event.id.asc())
            .offset(offset)
            .limit(page_size)
        )

        return list(self.db.scalars(statement)), total

    def get(self, event_id: str) -> Event | None:
        """Return one event by ID."""

        identifier = event_id.strip()
        return self.db.scalar(select(Event).where(Event.id == identifier))
