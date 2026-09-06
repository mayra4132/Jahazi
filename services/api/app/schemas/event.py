"""Event discovery request and response schemas."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EventListQuery(BaseModel):
    """Supported event discovery parameters."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    search: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=150)
    date_from: date | None = None
    date_to: date | None = None
    vendor_id: str | None = Field(default=None, min_length=1, max_length=36)
    attraction_id: str | None = Field(default=None, min_length=1, max_length=36)

    @model_validator(mode="after")
    def validate_date_range(self) -> "EventListQuery":
        """Reject inverted date ranges."""

        if self.date_from is not None and self.date_to is not None:
            if self.date_from > self.date_to:
                raise ValueError("date_from must be less than or equal to date_to")

        return self


class EventSummary(BaseModel):
    """Event fields suitable for discovery cards."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    vendor_id: str | None = None
    attraction_id: str | None = None
    name: str
    category: str
    description: str | None = None
    price_band: str | None = None
    image_url: str | None = None
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    start_at: datetime
    end_at: datetime | None = None

    # Week 7 administration fields
    publication_status: str
    moderation_status: str
    assigned_to: str | None = None
    updated_by: str | None = None
    published_at: datetime | None = None
    published_by: str | None = None
    moderated_at: datetime | None = None
    moderated_by: str | None = None
    moderation_note: str | None = None


class EventDetail(EventSummary):
    """Full public event information."""

    model_config = ConfigDict(from_attributes=True)

    video_url: str | None = None
    source_url: str | None = None
    source_name: str | None = None
    source_identifier: str | None = None
    created_at: datetime
    updated_at: datetime