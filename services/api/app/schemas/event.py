"""Event discovery and administration schemas."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EventListQuery(BaseModel):
    """Supported public event discovery parameters."""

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


class AdminEventListQuery(EventListQuery):
    """Administrator event-list parameters, including visibility state."""

    publication: Literal["all", "published", "hidden"] = "all"


class EventSummary(BaseModel):
    """Event fields suitable for public discovery cards."""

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


class AdminEventDetail(EventDetail):
    """Full event information exposed to authorized administrators."""

    is_published: bool


class EventWriteBase(BaseModel):
    """Shared writable event fields."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    vendor_id: str | None = Field(default=None, min_length=1, max_length=36)
    attraction_id: str | None = Field(default=None, min_length=1, max_length=36)
    name: str = Field(min_length=1, max_length=250)
    category: str = Field(default="General", min_length=1, max_length=150)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    description: str | None = None
    price_band: str | None = Field(default=None, max_length=100)
    image_url: str | None = None
    video_url: str | None = None
    source_url: str | None = None
    source_name: str | None = Field(default=None, max_length=100)
    source_identifier: str | None = Field(default=None, max_length=255)
    start_at: datetime
    end_at: datetime | None = None

    @field_validator(
        "vendor_id",
        "attraction_id",
        "description",
        "price_band",
        "image_url",
        "video_url",
        "source_url",
        "source_name",
        "source_identifier",
        mode="before",
    )
    @classmethod
    def blank_optional_text_to_none(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @model_validator(mode="after")
    def validate_dates(self) -> "EventWriteBase":
        if self.end_at is not None and self.end_at < self.start_at:
            raise ValueError("end_at must be on or after start_at")
        return self


class EventCreate(EventWriteBase):
    """Administrator payload for creating a hidden event draft."""


class EventReplace(EventWriteBase):
    """Administrator payload for fully replacing an event."""


class EventUpdate(BaseModel):
    """Administrator payload for partially editing an event."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    vendor_id: str | None = Field(default=None, min_length=1, max_length=36)
    attraction_id: str | None = Field(default=None, min_length=1, max_length=36)
    name: str | None = Field(default=None, min_length=1, max_length=250)
    category: str | None = Field(default=None, min_length=1, max_length=150)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    description: str | None = None
    price_band: str | None = Field(default=None, max_length=100)
    image_url: str | None = None
    video_url: str | None = None
    source_url: str | None = None
    source_name: str | None = Field(default=None, max_length=100)
    source_identifier: str | None = Field(default=None, max_length=255)
    start_at: datetime | None = None
    end_at: datetime | None = None

    @field_validator(
        "vendor_id",
        "attraction_id",
        "description",
        "price_band",
        "image_url",
        "video_url",
        "source_url",
        "source_name",
        "source_identifier",
        mode="before",
    )
    @classmethod
    def blank_optional_text_to_none(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @model_validator(mode="after")
    def reject_null_required_fields_and_invalid_dates(self) -> "EventUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one event field must be supplied")

        for field in ("name", "category", "start_at"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")

        if self.start_at is not None and self.end_at is not None:
            if self.end_at < self.start_at:
                raise ValueError("end_at must be on or after start_at")
        return self
