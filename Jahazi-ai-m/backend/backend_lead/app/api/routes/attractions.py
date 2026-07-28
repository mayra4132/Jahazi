"""Attraction contract endpoints for the backend lead skeleton."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.schemas.attraction import AttractionDetail, AttractionSummary
from app.schemas.pagination import PaginatedResponse, PaginationMeta


router = APIRouter(
    prefix="/attractions",
    tags=["Attractions"],
)


@router.get(
    "",
    response_model=PaginatedResponse[AttractionSummary],
    summary="List attractions",
)
def list_attractions(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=100)] = None,
    category: Annotated[str | None, Query(max_length=150)] = None,
    area: Annotated[str | None, Query(max_length=180)] = None,
) -> PaginatedResponse[AttractionSummary]:
    """Return an empty page until attraction persistence is connected."""

    return PaginatedResponse[AttractionSummary](
        data=[],
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_items=0,
            total_pages=0,
            has_next=False,
            has_previous=False,
        ),
    )


@router.get(
    "/{attraction_id}",
    response_model=AttractionDetail,
    summary="Get attraction detail",
)
def get_attraction(
    attraction_id: str,
) -> AttractionDetail:
    """Return a contract placeholder for attraction detail."""

    return AttractionDetail(
        id=attraction_id,
        name="Contract placeholder attraction",
        slug="contract-placeholder-attraction",
        category="prototype",
        area="Zanzibar",
        short_description=(
            "Persistence is not connected yet; this response proves the "
            "detail contract shape."
        ),
        image_url=None,
        price_band=None,
        is_active=True,
    )
