"""Schemas for itinerary generation and authenticated persistence."""

from datetime import date as Date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models import ItineraryItemType, ItineraryStatus


class ItineraryRequest(BaseModel):
    """AI/rule-based itinerary preview request."""

    days: int = Field(default=1, ge=1, le=7)
    total_budget_tzs: int = Field(ge=0)
    interests: list[str] = Field(default_factory=list)
    budget_level: str | None = None
    location: str | None = None


class ItineraryActivityPreview(BaseModel):
    """One grounded activity in a generated recommendation preview."""

    start_time: str
    end_time: str
    place: str | None = None
    category: str | None = None
    location: str | None = None
    description: str | None = None
    known_cost_tzs: int = Field(ge=0)
    cost_status: str
    recommendation_reasons: list[str] = Field(default_factory=list)


class ItineraryDayPreview(BaseModel):
    """One day in a generated recommendation preview."""

    day: int = Field(ge=1)
    activities: list[ItineraryActivityPreview] = Field(default_factory=list)


class BudgetSummary(BaseModel):
    """Stable budget contract for generated recommendations."""

    total_budget_tzs: int = Field(ge=0)
    known_estimated_cost_tzs: int = Field(ge=0)
    remaining_budget_tzs: int
    has_unknown_costs: bool = False
    warning: str | None = None


class ItineraryResponse(BaseModel):
    """AI/rule-based itinerary preview response."""

    status: Literal["success", "no_matches"]
    days: list[ItineraryDayPreview]
    budget_summary: BudgetSummary
    message: str | None = None


class ItineraryItemWrite(BaseModel):
    """Safe item payload used for itinerary create/edit operations."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    item_type: ItineraryItemType
    title: str = Field(min_length=1, max_length=250)
    position: int = Field(ge=1)
    attraction_id: str | None = Field(default=None, min_length=1, max_length=36)
    event_id: str | None = Field(default=None, min_length=1, max_length=36)
    start_time: time | None = None
    end_time: time | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_item_rules(self) -> "ItineraryItemWrite":
        """Enforce reference and time rules before the ORM is touched."""

        if self.start_time is not None and self.end_time is not None:
            if self.end_time < self.start_time:
                raise ValueError("end_time must be on or after start_time")

        if self.item_type == ItineraryItemType.ATTRACTION:
            if not self.attraction_id or self.event_id is not None:
                raise ValueError(
                    "Attraction items require attraction_id and must not set event_id"
                )
        elif self.item_type == ItineraryItemType.EVENT:
            if not self.event_id or self.attraction_id is not None:
                raise ValueError("Event items require event_id and must not set attraction_id")
        elif self.attraction_id is not None or self.event_id is not None:
            raise ValueError(
                "Transport, meal and custom items must not reference attractions or events"
            )

        return self


class ItineraryDayWrite(BaseModel):
    """Nested itinerary day payload."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    day_number: int = Field(ge=1)
    date: Date | None = None
    title: str | None = Field(default=None, max_length=250)
    notes: str | None = None
    items: list[ItineraryItemWrite] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def validate_unique_positions(self) -> "ItineraryDayWrite":
        positions = [item.position for item in self.items]
        if len(positions) != len(set(positions)):
            raise ValueError("Item positions must be unique within each itinerary day")
        return self


class ItineraryCreate(BaseModel):
    """Create/replace payload; user ownership is derived only from the access token."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=1, max_length=250)
    description: str | None = None
    start_date: Date | None = None
    end_date: Date | None = None
    status: ItineraryStatus = ItineraryStatus.DRAFT
    days: list[ItineraryDayWrite] = Field(default_factory=list, max_length=30)

    @model_validator(mode="after")
    def validate_itinerary_rules(self) -> "ItineraryCreate":
        if self.start_date is not None and self.end_date is not None:
            if self.end_date < self.start_date:
                raise ValueError("end_date must be on or after start_date")

        day_numbers = [day.day_number for day in self.days]
        if len(day_numbers) != len(set(day_numbers)):
            raise ValueError("day_number values must be unique within an itinerary")
        return self


class ItineraryUpdate(BaseModel):
    """Partial itinerary update; nested days replace the previous day collection when supplied."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=250)
    description: str | None = None
    start_date: Date | None = None
    end_date: Date | None = None
    status: ItineraryStatus | None = None
    days: list[ItineraryDayWrite] | None = Field(default=None, max_length=30)

    @model_validator(mode="after")
    def validate_partial_rules(self) -> "ItineraryUpdate":
        if "title" in self.model_fields_set and self.title is None:
            raise ValueError("title cannot be null")
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("status cannot be null")

        if self.start_date is not None and self.end_date is not None:
            if self.end_date < self.start_date:
                raise ValueError("end_date must be on or after start_date")

        if self.days is not None:
            day_numbers = [day.day_number for day in self.days]
            if len(day_numbers) != len(set(day_numbers)):
                raise ValueError("day_number values must be unique within an itinerary")
        return self


class ItineraryItemRead(BaseModel):
    """Persisted itinerary item response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    attraction_id: str | None = None
    event_id: str | None = None
    item_type: ItineraryItemType
    title: str
    position: int
    start_time: time | None = None
    end_time: time | None = None
    notes: str | None = None
    created_at: datetime


class ItineraryDayRead(BaseModel):
    """Persisted itinerary day response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    day_number: int
    date: Date | None = None
    title: str | None = None
    notes: str | None = None
    created_at: datetime
    items: list[ItineraryItemRead]


class ItinerarySummary(BaseModel):
    """Compact user-owned itinerary list item."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str | None = None
    start_date: Date | None = None
    end_date: Date | None = None
    status: ItineraryStatus
    created_at: datetime
    updated_at: datetime


class ItineraryDetail(ItinerarySummary):
    """Complete persisted itinerary record."""

    user_id: str
    days: list[ItineraryDayRead]


class SelectableEvent(BaseModel):
    """Minimal event fields safe for itinerary record pickers."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    attraction_id: str | None = None
    start_at: datetime
    end_at: datetime | None = None
