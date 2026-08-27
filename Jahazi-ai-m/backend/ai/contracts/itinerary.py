"""Structured itinerary boundary contracts."""

from datetime import date

from pydantic import Field

from .attraction import ContractModel, SourceReference


class ItineraryRequest(ContractModel):
    trip_days: int = Field(ge=1, le=30)
    start_date: date | None = None
    budget_tzs: int | None = Field(default=None, ge=0)
    interests: list[str] = Field(default_factory=list)
    preferred_areas: list[str] = Field(default_factory=list)
    travel_style: str | None = None
    language: str = Field(default="en", min_length=2)
    origin_latitude: float | None = Field(default=None, ge=-90, le=90)
    origin_longitude: float | None = Field(default=None, ge=-180, le=180)


class ItineraryItem(ContractModel):
    attraction_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    area: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    time_slot: str | None = None
    estimated_cost_tzs: int | None = Field(default=None, ge=0)


class ItineraryDay(ContractModel):
    day: int = Field(ge=1)
    items: list[ItineraryItem] = Field(default_factory=list)


class ItineraryResponse(ContractModel):
    days: list[ItineraryDay]
    total_known_cost_tzs: int | None = Field(default=None, ge=0)
    warnings: list[str] = Field(default_factory=list)
    sources: list[SourceReference] = Field(default_factory=list)
