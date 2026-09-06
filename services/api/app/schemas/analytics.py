"""Stable administrative analytics response contracts."""

from pydantic import BaseModel, ConfigDict, Field


class AttractionStatistics(BaseModel):
    total: int = Field(ge=0)
    active: int = Field(ge=0)
    hidden: int = Field(ge=0)


class EventStatistics(BaseModel):
    total: int = Field(ge=0)
    published: int = Field(ge=0)
    hidden: int = Field(ge=0)
    upcoming_published: int = Field(ge=0)


class VendorStatistics(BaseModel):
    total: int = Field(ge=0)
    approved: int = Field(ge=0)
    pending: int = Field(ge=0)
    rejected: int = Field(ge=0)


class UserStatistics(BaseModel):
    total: int = Field(ge=0)
    active: int = Field(ge=0)


class ItineraryStatistics(BaseModel):
    total: int = Field(ge=0)


class SummaryStatistics(BaseModel):
    """Administrative dashboard summary with a fixed, documented shape."""

    model_config = ConfigDict(extra="forbid")

    attractions: AttractionStatistics
    events: EventStatistics
    vendors: VendorStatistics
    users: UserStatistics
    itineraries: ItineraryStatistics
