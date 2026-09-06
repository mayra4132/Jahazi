"""Administrative content-management business rules."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.models import Attraction, Event, Vendor
from app.repositories.attraction_repository import AttractionRepository
from app.repositories.event_repository import EventRepository
from app.repositories.vendor_repository import VendorRepository
from app.schemas.admin import AttractionCorrection, VendorCorrection
from app.schemas.event import EventCreate, EventReplace, EventUpdate


class AdminContentError(Exception):
    """Safe administrative content error exposed through the shared API shape."""

    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int,
        details: Any | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class AdminContentService:
    """Authorized event management and reviewed manual corrections."""

    def __init__(
        self,
        *,
        events: EventRepository,
        attractions: AttractionRepository,
        vendors: VendorRepository,
    ) -> None:
        self.events = events
        self.attractions = attractions
        self.vendors = vendors

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc).replace(tzinfo=None)

    @staticmethod
    def _not_found(entity: str) -> AdminContentError:
        return AdminContentError(
            code=f"{entity}_not_found",
            message=f"{entity.replace('_', ' ').title()} not found.",
            status_code=404,
        )

    def _validate_event_relationships(
        self,
        *,
        vendor_id: str | None,
        attraction_id: str | None,
    ) -> None:
        if vendor_id is not None and not self.events.vendor_exists(vendor_id):
            raise AdminContentError(
                code="invalid_event_vendor",
                message="The selected vendor does not exist.",
                status_code=422,
            )
        if attraction_id is not None and not self.events.attraction_exists(attraction_id):
            raise AdminContentError(
                code="invalid_event_attraction",
                message="The selected attraction does not exist.",
                status_code=422,
            )

    def _validate_event_source(
        self,
        *,
        source_name: str | None,
        source_identifier: str | None,
        excluding_id: str | None = None,
    ) -> None:
        if self.events.source_exists(
            source_name=source_name,
            source_identifier=source_identifier,
            excluding_id=excluding_id,
        ):
            raise AdminContentError(
                code="duplicate_event_source",
                message="An event with this source identifier already exists.",
                status_code=409,
            )

    def create_event(self, data: EventCreate) -> Event:
        values = data.model_dump()
        self._validate_event_relationships(
            vendor_id=values.get("vendor_id"),
            attraction_id=values.get("attraction_id"),
        )
        self._validate_event_source(
            source_name=values.get("source_name"),
            source_identifier=values.get("source_identifier"),
        )
        return self.events.create(publication_status="unpublished", **values)

    def get_event(self, event_id: str) -> Event:
        event = self.events.get(event_id)
        if event is None:
            raise self._not_found("event")
        return event

    def replace_event(self, *, event_id: str, data: EventReplace) -> Event:
        event = self.get_event(event_id)
        values = data.model_dump()
        self._validate_event_relationships(
            vendor_id=values.get("vendor_id"),
            attraction_id=values.get("attraction_id"),
        )
        self._validate_event_source(
            source_name=values.get("source_name"),
            source_identifier=values.get("source_identifier"),
            excluding_id=event.id,
        )
        for field, value in values.items():
            setattr(event, field, value)
        event.updated_at = self._now()
        self.events.db.flush()
        return event

    def update_event(self, *, event_id: str, data: EventUpdate) -> Event:
        event = self.get_event(event_id)
        values = data.model_dump(exclude_unset=True)

        next_start = values.get("start_at", event.start_at)
        next_end = values.get("end_at", event.end_at)
        if next_end is not None and next_end < next_start:
            raise AdminContentError(
                code="invalid_event_dates",
                message="end_at must be on or after start_at.",
                status_code=422,
            )

        self._validate_event_relationships(
            vendor_id=values.get("vendor_id", event.vendor_id),
            attraction_id=values.get("attraction_id", event.attraction_id),
        )
        self._validate_event_source(
            source_name=values.get("source_name", event.source_name),
            source_identifier=values.get("source_identifier", event.source_identifier),
            excluding_id=event.id,
        )

        for field, value in values.items():
            setattr(event, field, value)
        event.updated_at = self._now()
        self.events.db.flush()
        return event

    def delete_event(self, *, event_id: str) -> None:
        self.events.delete(self.get_event(event_id))

    def set_event_publication(self, *, event_id: str, published: bool) -> Event:
        event = self.get_event(event_id)
        event.is_published = published
        event.publication_status = "published" if published else "unpublished"
        event.updated_at = self._now()
        self.events.db.flush()
        return event

    def correct_attraction(
        self,
        *,
        attraction_id: str,
        data: AttractionCorrection,
    ) -> Attraction:
        attraction = self.attractions.get(attraction_id)
        if attraction is None:
            raise self._not_found("attraction")

        values = data.model_dump(exclude_unset=True)
        next_slug = values.get("slug", attraction.slug)
        if self.attractions.slug_exists(next_slug, excluding_id=attraction.id):
            raise AdminContentError(
                code="duplicate_attraction_slug",
                message="Another attraction already uses this slug.",
                status_code=409,
            )

        next_source_name = values.get("source_name", attraction.source_name)
        next_source_identifier = values.get("source_identifier", attraction.source_identifier)
        if self.attractions.source_exists(
            source_name=next_source_name,
            source_identifier=next_source_identifier,
            excluding_id=attraction.id,
        ):
            raise AdminContentError(
                code="duplicate_attraction_source",
                message="Another attraction already uses this source identifier.",
                status_code=409,
            )

        vendor_id = values.get("vendor_id", attraction.vendor_id)
        if vendor_id is not None and not self.events.vendor_exists(vendor_id):
            raise AdminContentError(
                code="invalid_attraction_vendor",
                message="The selected vendor does not exist.",
                status_code=422,
            )

        for field, value in values.items():
            setattr(attraction, field, value)
        attraction.updated_at = self._now()
        self.attractions.db.flush()
        return attraction

    def correct_vendor(self, *, vendor_id: str, data: VendorCorrection) -> Vendor:
        vendor = self.vendors.get(vendor_id)
        if vendor is None:
            raise self._not_found("vendor")

        values = data.model_dump(exclude_unset=True, mode="json")
        if "email" in values and values["email"] is not None:
            values["email"] = values["email"].casefold()
            if self.vendors.email_used_by_other(values["email"], vendor_id=vendor.id):
                raise AdminContentError(
                    code="duplicate_vendor_email",
                    message="Another vendor already uses this email.",
                    status_code=409,
                )

        for field, value in values.items():
            setattr(vendor, field, value)
        vendor.updated_at = self._now()
        self.vendors.db.flush()
        return vendor
