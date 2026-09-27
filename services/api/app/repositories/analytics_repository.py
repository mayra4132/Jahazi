"""Aggregate queries for the administrative analytics dashboard."""

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Attraction, Event, Itinerary, User, Vendor


class AnalyticsRepository:
    """Compute bounded count-only operational summaries."""

    def __init__(self, db: Session):
        self.db = db

    def summary(self) -> dict:
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        attraction_total, attraction_active = self.db.execute(
            select(
                func.count(Attraction.id),
                func.count(Attraction.id).filter(
                    Attraction.is_active.is_(True)
                ),
            )
        ).one()

        event_total, event_published, event_upcoming = self.db.execute(
            select(
                func.count(Event.id),
                func.count(Event.id).filter(
                    Event.is_published.is_(True)
                ),
                func.count(Event.id).filter(
                    Event.is_published.is_(True),
                    Event.start_at >= now,
                ),
            )
        ).one()

        (
            vendor_total,
            vendor_approved,
            vendor_pending,
            vendor_rejected,
        ) = self.db.execute(
            select(
                func.count(Vendor.id),
                func.count(Vendor.id).filter(
                    Vendor.application_status == "approved"
                ),
                func.count(Vendor.id).filter(
                    Vendor.application_status == "pending"
                ),
                func.count(Vendor.id).filter(
                    Vendor.application_status == "rejected"
                ),
            )
        ).one()

        user_total, user_active = self.db.execute(
            select(
                func.count(User.id),
                func.count(User.id).filter(User.is_active.is_(True)),
            )
        ).one()

        itinerary_total = self.db.scalar(
            select(func.count(Itinerary.id))
        ) or 0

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
                "upcoming_published": event_upcoming,
            },
            "vendors": {
                "total": vendor_total,
                "approved": vendor_approved,
                "pending": vendor_pending,
                "rejected": vendor_rejected,
            },
            "users": {
                "total": user_total,
                "active": user_active,
            },
            "itineraries": {
                "total": itinerary_total,
            },
        }
