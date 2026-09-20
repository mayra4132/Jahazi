"""Attraction discovery request and response schemas."""

from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class AttractionListQuery(BaseModel):
    """Supported discovery list parameters."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    search: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=150)
    area: str | None = Field(default=None, max_length=180)
    price_band: str | None = Field(default=None, max_length=100)

    min_latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    max_latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    min_longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    max_longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    has_coordinates: bool | None = None

    @model_validator(mode="after")
    def validate_coordinate_bounds(self) -> "AttractionListQuery":
        """Reject inverted map viewport bounds."""

        if (
            self.min_latitude is not None
            and self.max_latitude is not None
            and self.min_latitude > self.max_latitude
        ):
            raise ValueError("min_latitude must be less than or equal to max_latitude")

        if (
            self.min_longitude is not None
            and self.max_longitude is not None
            and self.min_longitude > self.max_longitude
        ):
            raise ValueError("min_longitude must be less than or equal to max_longitude")

        return self


class AttractionSummary(BaseModel):
    """Attraction card/map fields returned by discovery."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    category: str
    area: str
    short_description: str | None = None
    image_url: str | None = None
    price_band: str | None = None
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    is_active: bool


class AttractionDetail(AttractionSummary):
    """Full public attraction information."""

    model_config = ConfigDict(from_attributes=True)

    vendor_id: str | None = None
    description: str | None = None
    opening_info: str | None = None
    video_url: str | None = None
    source_url: str | None = None
    source_name: str | None = None
    source_identifier: str | None = None
    created_at: datetime
    updated_at: datetime

class AttractionRecommendationRequest(BaseModel):
    """Inputs used to generate attraction recommendations."""

    interests: list[str] = Field(default_factory=list, max_length=20)
    budget_level: str | None = Field(default=None, max_length=50)
    location: str | None = Field(default=None, max_length=180)
    limit: int = Field(default=5, ge=1, le=20)


class AttractionRecommendation(BaseModel):
    """A recommended attraction with its matching explanation."""

    id: int
    name: str
    category: str | None = None
    location: str | None = None
    description: str | None = None
    budget_level: str | None = None
    recommendation_score: int = Field(ge=0)
    recommendation_reasons: list[str] = Field(default_factory=list)