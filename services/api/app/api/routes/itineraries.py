
"""Itinerary generation and authenticated persistence routes."""

import math
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.ai.itinerary_generator import create_itinerary
from app.api.dependencies import CurrentUser, DatabaseSession
from app.repositories.attraction_repository import AttractionRepository
from app.repositories.interaction_repository import InteractionRepository
from app.repositories.itinerary_repository import ItineraryRepository
from app.schemas.attraction import AttractionSummary
from app.schemas.interactions import InteractionEventCreate
from app.schemas.itinerary import (
    ItineraryCreate,
    ItineraryDetail,
    ItineraryRequest,
    ItineraryResponse,
    ItinerarySummary,
    ItineraryUpdate,
    SelectableEvent,
)
from app.schemas.pagination import PaginatedResponse
from app.services.interaction_service import InteractionService
from app.services.itinerary_service import ItineraryService


router = APIRouter(prefix="/itineraries", tags=["Itineraries"])


@router.post(
    "/generate",
    response_model=ItineraryResponse,
    summary="Generate an itinerary preview",
    description=(
        "Creates a recommendation preview only. Generated content is not persisted until "
        "the client submits a validated authenticated itinerary create/update request."
    ),
)
def generate_itinerary(request: ItineraryRequest) -> ItineraryResponse:
    """Generate a non-persistent itinerary preview."""

    return ItineraryResponse(**create_itinerary(**request.model_dump()))


@router.get(
    "/selection/attractions",
    response_model=PaginatedResponse[AttractionSummary],
    summary="List safe attraction choices for itinerary items",
    responses={401: {"description": "Authentication required"}},
)
def list_selectable_attractions(
    db: DatabaseSession,
    current_user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> dict:
    """Return only active attractions and public fields for record selection."""

    del current_user  # Authentication is intentionally required even though data is public-safe.
    items, total_items = AttractionRepository(db).list_active(
        page=page,
        page_size=page_size,
        search=search,
        has_coordinates=None,
    )
    total_pages = math.ceil(total_items / page_size) if total_items else 0
    return {
        "data": items,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_items > 0,
        },
    }


@router.get(
    "/selection/events",
    response_model=PaginatedResponse[SelectableEvent],
    summary="List safe event choices for itinerary items",
    responses={401: {"description": "Authentication required"}},
)
def list_selectable_events(
    db: DatabaseSession,
    current_user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> dict:
    """Return minimal event records suitable for an itinerary picker."""

    del current_user
    items, total_items = ItineraryRepository(db).list_selectable_events(
        page=page,
        page_size=page_size,
        search=search,
    )
    total_pages = math.ceil(total_items / page_size) if total_items else 0
    return {
        "data": items,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_items > 0,
        },
    }


@router.post(
    "",
    response_model=ItineraryDetail,
    status_code=status.HTTP_201_CREATED,
    summary="Create and save an itinerary",
    responses={
        401: {"description": "Authentication required"},
        422: {"description": "Invalid dates, nested data or selected record IDs"},
        503: {"description": "Database unavailable"},
    },
)
def create_saved_itinerary(
    request: ItineraryCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> ItineraryDetail:
    """Persist a new itinerary owned by the authenticated user."""

    service = ItineraryService(ItineraryRepository(db))
    itinerary = service.create_for_user(user_id=current_user.id, data=request)

    InteractionService(
        InteractionRepository(db)
    ).record(
        InteractionEventCreate(
            event_type="plan",
            entity_type="itinerary",
            entity_id=itinerary.id,
        ),
        user_id=current_user.id,
    )

    db.commit()
    return ItineraryDetail.model_validate(
        service.get_for_user(
            itinerary_id=itinerary.id,
            user_id=current_user.id,
        )
    )


@router.get(
    "",
    response_model=PaginatedResponse[ItinerarySummary],
    summary="List saved itineraries",
    responses={
        401: {"description": "Authentication required"},
        503: {"description": "Database unavailable"},
    },
)
def list_saved_itineraries(
    db: DatabaseSession,
    current_user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict:
    """List only itineraries belonging to the authenticated user."""

    service = ItineraryService(ItineraryRepository(db))
    items, total_items = service.list_for_user(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
    )
    total_pages = math.ceil(total_items / page_size) if total_items else 0
    return {
        "data": items,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1 and total_items > 0,
        },
    }


@router.get(
    "/{itinerary_id}",
    response_model=ItineraryDetail,
    summary="Reopen a saved itinerary",
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Itinerary not found or not owned by this user"},
        503: {"description": "Database unavailable"},
    },
)
def reopen_itinerary(
    itinerary_id: str,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> ItineraryDetail:
    """Load one complete itinerary with days and items."""

    itinerary = ItineraryService(ItineraryRepository(db)).get_for_user(
        itinerary_id=itinerary_id,
        user_id=current_user.id,
    )
    return ItineraryDetail.model_validate(itinerary)


@router.put(
    "/{itinerary_id}",
    response_model=ItineraryDetail,
    summary="Replace a saved itinerary",
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Itinerary not found or not owned by this user"},
        422: {"description": "Invalid dates, nested data or selected record IDs"},
        503: {"description": "Database unavailable"},
    },
)
def replace_itinerary(
    itinerary_id: str,
    request: ItineraryCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> ItineraryDetail:
    """Replace editable itinerary fields and its nested days/items."""

    service = ItineraryService(ItineraryRepository(db))
    service.replace_for_user(
        itinerary_id=itinerary_id,
        user_id=current_user.id,
        data=request,
    )
    db.commit()
    return ItineraryDetail.model_validate(
        service.get_for_user(
            itinerary_id=itinerary_id,
            user_id=current_user.id,
        )
    )


@router.patch(
    "/{itinerary_id}",
    response_model=ItineraryDetail,
    summary="Edit a saved itinerary",
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Itinerary not found or not owned by this user"},
        422: {"description": "Invalid dates, nested data or selected record IDs"},
        503: {"description": "Database unavailable"},
    },
)
def edit_itinerary(
    itinerary_id: str,
    request: ItineraryUpdate,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> ItineraryDetail:
    """Partially edit metadata or replace the nested day collection when supplied."""

    service = ItineraryService(ItineraryRepository(db))
    service.update_for_user(
        itinerary_id=itinerary_id,
        user_id=current_user.id,
        data=request,
    )
    db.commit()
    return ItineraryDetail.model_validate(
        service.get_for_user(
            itinerary_id=itinerary_id,
            user_id=current_user.id,
        )
    )


@router.delete(
    "/{itinerary_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a saved itinerary",
    responses={
        401: {"description": "Authentication required"},
        404: {"description": "Itinerary not found or not owned by this user"},
        503: {"description": "Database unavailable"},
    },
)
def delete_itinerary(
    itinerary_id: str,
    db: DatabaseSession,
    current_user: CurrentUser,
) -> Response:
    """Delete only an itinerary owned by the authenticated user."""

    ItineraryService(ItineraryRepository(db)).delete_for_user(
        itinerary_id=itinerary_id,
        user_id=current_user.id,
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

