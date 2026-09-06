"""Aggregate queries for the administrative analytics dashboard."""

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Attraction, Event, Itinerary, User, Vendor


class AnalyticsRepository:
    """Compute bounded count-only operational summaries."""

    def __init__(self, db: Session):
        self.db = db

    def _count(self, model, *filters) -> int:
        return self.db.scalar(select(func.count(model.id)).where(*filters)) or 0

    def summary(self) -> dict:
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        attraction_total = self._count(Attraction)
        attraction_active = self._count(Attraction, Attraction.is_active.is_(True))
        event_total = self._count(Event)
        event_published = self._count(Event, Event.is_published.is_(True))
        vendor_total = self._count(Vendor)
        user_total = self._count(User)

        return {
            "attractions": {
                "total": attraction_total,
                "active": attraction_active,
                "hidden": attraction_total - attraction_active,
            },
            "events": {
                "total": event_total,
                "published": event_published,
                "hidden": event_total - event_published,
                "upcoming_published": self._count(
                    Event,
                    Event.is_published.is_(True),
                    Event.start_at >= now,
                ),
            },
            "vendors": {
                "total": vendor_total,
                "approved": self._count(Vendor, Vendor.application_status == "approved"),
                "pending": self._count(Vendor, Vendor.application_status == "pending"),
                "rejected": self._count(Vendor, Vendor.application_status == "rejected"),
            },
            "users": {
                "total": user_total,
                "active": self._count(User, User.is_active.is_(True)),
            },
            "itineraries": {
                "total": self._count(Itinerary),
            },
        }
