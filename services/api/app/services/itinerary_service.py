"""Business rules for persisted user itineraries."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from app.models import Itinerary, ItineraryDay, ItineraryItem
from app.repositories.itinerary_repository import ItineraryRepository
from app.schemas.itinerary import ItineraryCreate, ItineraryDayWrite, ItineraryUpdate


class ItineraryError(Exception):
    """A safe itinerary business error that can be returned through the API."""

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


class ItineraryService:
    """Create, reopen, edit and delete itineraries with ownership enforcement."""

    def __init__(self, repository: ItineraryRepository):
        self.repository = repository

    @staticmethod
    def _collect_reference_ids(days: list[ItineraryDayWrite]) -> tuple[set[str], set[str]]:
        attraction_ids: set[str] = set()
        event_ids: set[str] = set()

        for day in days:
            for item in day.items:
                if item.attraction_id:
                    attraction_ids.add(item.attraction_id)
                if item.event_id:
                    event_ids.add(item.event_id)

        return attraction_ids, event_ids

    def _validate_references(self, days: list[ItineraryDayWrite]) -> None:
        """Reject stale, inactive or invented foreign-record IDs before saving."""

        attraction_ids, event_ids = self._collect_reference_ids(days)
        valid_attractions = self.repository.existing_active_attraction_ids(attraction_ids)
        valid_events = self.repository.existing_event_ids(event_ids)

        missing_attractions = sorted(attraction_ids - valid_attractions)
        missing_events = sorted(event_ids - valid_events)

        if missing_attractions or missing_events:
            raise ItineraryError(
                code="invalid_itinerary_reference",
                message="One or more itinerary records are unavailable for selection.",
                status_code=422,
                details={
                    "attraction_ids": missing_attractions,
                    "event_ids": missing_events,
                },
            )

    @staticmethod
    def _validate_date_range(start_date: date | None, end_date: date | None) -> None:
        if start_date is not None and end_date is not None and end_date < start_date:
            raise ItineraryError(
                code="invalid_itinerary_dates",
                message="end_date must be on or after start_date.",
                status_code=422,
            )

    def _replace_days(
        self,
        itinerary: Itinerary,
        days: list[ItineraryDayWrite],
    ) -> None:
        """Replace nested rows without colliding with unique day/position constraints."""

        itinerary.days.clear()
        self.repository.db.flush()
        itinerary.days = self._build_days(days)

    @staticmethod
    def _build_days(days: list[ItineraryDayWrite]) -> list[ItineraryDay]:
        result: list[ItineraryDay] = []

        for day_input in days:
            day = ItineraryDay(
                day_number=day_input.day_number,
                date=day_input.date,
                title=day_input.title,
                notes=day_input.notes,
            )
            day.items = [
                ItineraryItem(
                    attraction_id=item.attraction_id,
                    event_id=item.event_id,
                    item_type=item.item_type,
                    title=item.title,
                    position=item.position,
                    start_time=item.start_time,
                    end_time=item.end_time,
                    notes=item.notes,
                )
                for item in day_input.items
            ]
            result.append(day)

        return result

    def list_for_user(
        self,
        *,
        user_id: str,
        page: int,
        page_size: int,
    ) -> tuple[list[Itinerary], int]:
        return self.repository.list_for_user(
            user_id=user_id,
            page=page,
            page_size=page_size,
        )

    def get_for_user(self, *, itinerary_id: str, user_id: str) -> Itinerary:
        itinerary = self.repository.get_for_user(
            itinerary_id=itinerary_id,
            user_id=user_id,
        )
        if itinerary is None:
            # Deliberately return 404 for both missing and not-owned records to avoid ID probing.
            raise ItineraryError(
                code="itinerary_not_found",
                message="Itinerary not found.",
                status_code=404,
            )
        return itinerary

    def create_for_user(self, *, user_id: str, data: ItineraryCreate) -> Itinerary:
        self._validate_references(data.days)
        self._validate_date_range(data.start_date, data.end_date)

        itinerary = Itinerary(
            user_id=user_id,
            title=data.title,
            description=data.description,
            start_date=data.start_date,
            end_date=data.end_date,
            status=data.status,
        )
        itinerary.days = self._build_days(data.days)
        self.repository.create(itinerary)
        return itinerary

    def replace_for_user(
        self,
        *,
        itinerary_id: str,
        user_id: str,
        data: ItineraryCreate,
    ) -> Itinerary:
        itinerary = self.get_for_user(itinerary_id=itinerary_id, user_id=user_id)
        self._validate_references(data.days)
        self._validate_date_range(data.start_date, data.end_date)

        itinerary.title = data.title
        itinerary.description = data.description
        itinerary.start_date = data.start_date
        itinerary.end_date = data.end_date
        itinerary.status = data.status
        self._replace_days(itinerary, data.days)
        itinerary.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.repository.db.flush()
        return itinerary

    def update_for_user(
        self,
        *,
        itinerary_id: str,
        user_id: str,
        data: ItineraryUpdate,
    ) -> Itinerary:
        itinerary = self.get_for_user(itinerary_id=itinerary_id, user_id=user_id)
        changes = data.model_dump(exclude_unset=True)

        if "days" in data.model_fields_set:
            days = data.days or []
            self._validate_references(days)
            self._replace_days(itinerary, days)
            changes.pop("days", None)

        next_start = changes.get("start_date", itinerary.start_date)
        next_end = changes.get("end_date", itinerary.end_date)
        self._validate_date_range(next_start, next_end)

        for field, value in changes.items():
            setattr(itinerary, field, value)

        itinerary.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.repository.db.flush()
        return itinerary

    def delete_for_user(self, *, itinerary_id: str, user_id: str) -> None:
        itinerary = self.get_for_user(itinerary_id=itinerary_id, user_id=user_id)
        self.repository.delete(itinerary)
