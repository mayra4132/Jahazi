"""Event discovery API routes."""

import math
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.dependencies import DatabaseSession
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventDetail, EventListQuery, EventSummary
from app.schemas.pagination import PaginatedResponse


router = APIRouter(prefix="/events", tags=["Events"])


@router.get(
    "",
    response_model=PaginatedResponse[EventSummary],
    summary="List and filter events",
    description=(
        "Event discovery with text/category filtering, inclusive date-range overlap, "
        "vendor/attraction filters and stable pagination."
    ),
    responses={
        422: {"description": "Invalid pagination, date range or filter"},
        503: {"description": "Database unavailable"},
    },
)
def list_events(
    db: DatabaseSession,
    query: Annotated[EventListQuery, Query()],
):
    """Return one filtered event page."""

    items, total_items = EventRepository(db).list_events(**query.model_dump())
    total_pages = math.ceil(total_items / query.page_size) if total_items else 0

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


@router.get(
    "/{event_id}",
    response_model=EventDetail,
    summary="Get event detail",
    responses={
        404: {"description": "Event not found"},
        503: {"description": "Database unavailable"},
    },
)
def get_event(event_id: str, db: DatabaseSession):
    """Return one event by ID."""

    event = EventRepository(db).get_public(event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )

    return event
