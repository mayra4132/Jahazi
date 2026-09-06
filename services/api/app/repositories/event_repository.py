"""Database operations for public and administrative event workflows."""

from datetime import date, datetime, time, timedelta
from typing import Literal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Attraction, Event, Vendor


class EventRepository:
    """Own event discovery, CRUD and relationship lookup queries."""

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

    def _filters(
        self,
        *,
        search: str | None,
        category: str | None,
        date_from: date | None,
        date_to: date | None,
        vendor_id: str | None,
        attraction_id: str | None,
        publication: Literal["all", "published", "hidden"],
    ) -> list:
        filters = []
        search = self._normalised(search)
        category = self._normalised(category)
        vendor_id = self._normalised(vendor_id)
        attraction_id = self._normalised(attraction_id)

        if publication == "published":
            filters.append(Event.is_published.is_(True))
        elif publication == "hidden":
            filters.append(Event.is_published.is_(False))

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

        return filters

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
        publication: Literal["all", "published", "hidden"] = "published",
    ) -> tuple[list[Event], int]:
        """Return a stable filtered event page and total count."""

        filters = self._filters(
            search=search,
            category=category,
            date_from=date_from,
            date_to=date_to,
            vendor_id=vendor_id,
            attraction_id=attraction_id,
            publication=publication,
        )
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

    def get_public(self, event_id: str) -> Event | None:
        """Return one published event by ID."""

        identifier = event_id.strip()
        return self.db.scalar(
            select(Event).where(
                Event.id == identifier,
                Event.is_published.is_(True),
            )
        )

    def get(self, event_id: str) -> Event | None:
        """Return one event by ID regardless of publication state."""

        identifier = event_id.strip()
        return self.db.scalar(select(Event).where(Event.id == identifier))

    def create(self, **values) -> Event:
        """Create a hidden event draft."""

        event = Event(is_published=False, **values)
        self.db.add(event)
        self.db.flush()
        return event

    def delete(self, event: Event) -> None:
        """Delete an event already authorized by the service layer."""

        self.db.delete(event)
        self.db.flush()

    def vendor_exists(self, vendor_id: str) -> bool:
        return self.db.scalar(select(Vendor.id).where(Vendor.id == vendor_id)) is not None

    def attraction_exists(self, attraction_id: str) -> bool:
        return (
            self.db.scalar(select(Attraction.id).where(Attraction.id == attraction_id))
            is not None
        )

    def source_exists(
        self,
        *,
        source_name: str | None,
        source_identifier: str | None,
        excluding_id: str | None = None,
    ) -> bool:
        """Check the event source-key uniqueness constraint."""

        if not source_name or not source_identifier:
            return False

        filters = [
            Event.source_name == source_name,
            Event.source_identifier == source_identifier,
        ]
        if excluding_id is not None:
            filters.append(Event.id != excluding_id)
        return self.db.scalar(select(Event.id).where(*filters)) is not None
