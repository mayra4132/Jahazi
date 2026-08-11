"""Schemas for simple itinerary generation."""
from typing import Any
from pydantic import BaseModel, Field


class ItineraryRequest(BaseModel):
    days: int = Field(default=1, ge=1, le=7)
    total_budget_tzs: int = Field(ge=0)
    interests: list[str] = Field(default_factory=list)
    budget_level: str | None = None
    location: str | None = None


class ItineraryResponse(BaseModel):
    status: str
    days: list[dict[str, Any]]
    budget_summary: dict[str, Any]
    message: str | None = None
