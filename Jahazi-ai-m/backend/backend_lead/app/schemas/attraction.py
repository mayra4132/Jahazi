"""Attraction API contracts for M0."""

from decimal import Decimal

from pydantic import BaseModel, Field


class AttractionListQuery(BaseModel):
    """Supported list filters documented for M0."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    search: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=150)
    area: str | None = Field(default=None, max_length=180)


class AttractionSummary(BaseModel):
    """Fields returned in attraction list responses."""

    id: str
    name: str
    slug: str
    category: str
    area: str
    short_description: str | None = None
    image_url: str | None = None
    price_band: str | None = None
    is_active: bool


class AttractionDetail(AttractionSummary):
    """Fields returned by attraction detail responses."""

    description: str | None = None
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    opening_info: str | None = None
    video_url: str | None = None
    source_url: str | None = None
    source_name: str | None = None
