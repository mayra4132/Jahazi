"""Database operations for itinerary persistence and safe record selection."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Attraction, Event, Itinerary, ItineraryDay


class ItineraryRepository:
    """Own all itinerary persistence queries used by the HTTP service layer."""

    def __init__(self, db: Session):
        self.db = db

    def list_for_user(
        self,
        *,
        user_id: str,
        page: int,
        page_size: int,
    ) -> tuple[list[Itinerary], int]:
        """Return one stable page of itineraries owned by a user."""

        filters = [Itinerary.user_id == user_id]
        total = self.db.scalar(select(func.count(Itinerary.id)).where(*filters)) or 0
        offset = (page - 1) * page_size

        statement = (
            select(Itinerary)
            .where(*filters)
            .order_by(Itinerary.updated_at.desc(), Itinerary.id.asc())
            .offset(offset)
            .limit(page_size)
        )

        return list(self.db.scalars(statement)), total

    def get_for_user(self, *, itinerary_id: str, user_id: str) -> Itinerary | None:
        """Load one itinerary and its nested days/items only when owned by the user."""

        statement = (
            select(Itinerary)
            .where(
                Itinerary.id == itinerary_id,
                Itinerary.user_id == user_id,
            )
            .options(
                selectinload(Itinerary.days).selectinload(ItineraryDay.items),
            )
        )
        return self.db.scalar(statement)

    def create(self, itinerary: Itinerary) -> Itinerary:
        """Stage a new itinerary for persistence."""

        self.db.add(itinerary)
        self.db.flush()
        return itinerary

    def delete(self, itinerary: Itinerary) -> None:
        """Delete an already ownership-checked itinerary."""

        self.db.delete(itinerary)
        self.db.flush()

    def existing_active_attraction_ids(self, attraction_ids: set[str]) -> set[str]:
        """Return only active attraction IDs from the supplied candidate IDs."""

        if not attraction_ids:
            return set()

        statement = select(Attraction.id).where(
            Attraction.id.in_(attraction_ids),
            Attraction.is_active.is_(True),
        )
        return set(self.db.scalars(statement))

    def existing_event_ids(self, event_ids: set[str]) -> set[str]:
        """Return only published event IDs available to travellers."""

        if not event_ids:
            return set()

        statement = select(Event.id).where(
            Event.id.in_(event_ids),
            Event.is_published.is_(True),
        )
        return set(self.db.scalars(statement))

    def list_selectable_events(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
    ) -> tuple[list[Event], int]:
        """Expose a bounded, read-only event selection query for itinerary editors."""

        search = search.strip() if search else None
        filters = [Event.is_published.is_(True)]
        if search:
            escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            filters.append(Event.name.ilike(f"%{escaped}%", escape="\\"))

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
