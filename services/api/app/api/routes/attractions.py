"""Attraction discovery API routes."""

import math
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.dependencies import DatabaseSession, OptionalCurrentUser
from app.repositories.attraction_repository import AttractionRepository
from app.repositories.interaction_repository import InteractionRepository
from app.schemas.attraction import (
    AttractionDetail,
    AttractionListQuery,
    AttractionRecommendation,
    AttractionRecommendationRequest,
    AttractionSummary,
)
from app.schemas.interactions import InteractionEventCreate
from app.schemas.pagination import PaginatedResponse
from app.services.interaction_service import InteractionService
from app.services.place_service import recommend_places


router = APIRouter(prefix="/attractions", tags=["Attractions"])


@router.get(
    "",
    response_model=PaginatedResponse[AttractionSummary],
    summary="Search and filter active attractions",
    description=(
        "Discovery endpoint with text search, category, area and price-band filtering, "
        "map viewport coordinate bounds, coordinate-presence filtering and stable pagination."
    ),
    responses={
        422: {"description": "Invalid pagination, filter or coordinate bounds"},
        503: {"description": "Database unavailable"},
    },
)
def list_attractions(
    db: DatabaseSession,
    query: Annotated[AttractionListQuery, Query()],
    current_user: OptionalCurrentUser,
):
    """Return one filtered discovery page."""

    repository = AttractionRepository(db)
    items, total_items = repository.list_active(**query.model_dump())

    if query.search:
        InteractionService(
            InteractionRepository(db)
        ).record(
            InteractionEventCreate(
                event_type="search",
                entity_type="attraction",
                metadata={
                    "query": query.search,
                },
            ),
            user_id=current_user.id if current_user else None,
        )
        db.commit()

    total_pages = (
        math.ceil(total_items / query.page_size)
        if total_items
        else 0
    )

    return {
        "data": items,
        "pagination": {
            "page": query.page,
            "page_size": query.page_size,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_next": query.page < total_pages,
            "has_previous": query.page > 1 and total_items > 0,
        },
    }


@router.post(
    "/recommendations",
    response_model=list[AttractionRecommendation],
    summary="Get attraction recommendations",
    description=(
        "Returns attractions ranked by interests, budget level and location."
    ),
)
def get_recommendations(
    request: AttractionRecommendationRequest,
) -> list[AttractionRecommendation]:
    """Return ranked attraction recommendations."""

    recommendations = recommend_places(
        interests=request.interests,
        budget_level=request.budget_level,
        location=request.location,
        limit=request.limit,
    )

    return recommendations


@router.get(
    "/{attraction_id}",
    response_model=AttractionDetail,
    summary="Get full attraction detail",
    description="Returns the complete public attraction record by ID or slug.",
    responses={
        404: {"description": "Attraction not found"},
        503: {"description": "Database unavailable"},
    },
)
def get_attraction(
    attraction_id: str,
    db: DatabaseSession,
    current_user: OptionalCurrentUser,
):
    """Return one active attraction by ID or slug."""

    attraction = AttractionRepository(db).get_active(attraction_id)

    if attraction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attraction not found.",
        )

    InteractionService(
        InteractionRepository(db)
    ).record(
        InteractionEventCreate(
            event_type="view",
            entity_type="attraction",
            entity_id=attraction.id,
        ),
        user_id=current_user.id if current_user else None,
    )
    db.commit()

    return attraction