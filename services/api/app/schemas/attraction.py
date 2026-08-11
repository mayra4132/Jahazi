"""Attraction request and response schemas."""

from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


class AttractionListQuery(BaseModel):
    """Supported list parameters."""

    page: int = Field(
        default=1,
        ge=1,
    )

    page_size: int = Field(
        default=20,
        ge=1,
        le=100,
    )

    search: str | None = Field(
        default=None,
        max_length=100,
    )

    category: str | None = Field(
        default=None,
        max_length=150,
    )

    area: str | None = Field(
        default=None,
        max_length=180,
    )


class AttractionSummary(BaseModel):
    """Attraction card fields."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "6f72ea6e-f571-4f07-87db-9a30c00b22f1",
                "name": "Stone Town",
                "slug": "stone-town",
                "category": "History",
                "area": "Zanzibar City",
                "short_description": "UNESCO-listed historic centre of Zanzibar City.",
                "image_url": "https://example.org/stone-town.jpg",
                "price_band": "free-to-mid",
                "is_active": True,
            }
        },
    )

    id: str
    name: str
    slug: str
    category: str
    area: str
    short_description: str | None = None
    image_url: str | None = None
    price_band: str | None = None
    is_active: bool


class AttractionDetail(
    AttractionSummary
):
    """Full attraction information."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "6f72ea6e-f571-4f07-87db-9a30c00b22f1",
                "name": "Stone Town",
                "slug": "stone-town",
                "category": "History",
                "area": "Zanzibar City",
                "short_description": "UNESCO-listed historic centre of Zanzibar City.",
                "image_url": "https://example.org/stone-town.jpg",
                "price_band": "free-to-mid",
                "is_active": True,
                "description": "Historic streets, architecture, markets and cultural sites.",
                "latitude": -6.1622,
                "longitude": 39.1921,
                "opening_info": "Public areas are generally accessible throughout the day.",
                "video_url": None,
                "source_url": "https://example.org/stone-town",
                "source_name": "tourism-board",
                "source_identifier": "stone-town",
            }
        },
    )

    description: str | None = None
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    opening_info: str | None = None
    video_url: str | None = None
    source_url: str | None = None
    source_name: str | None = None
    source_identifier: str | None = None
