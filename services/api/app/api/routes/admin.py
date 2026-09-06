"""Admin event management endpoints."""
import math 
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.api.dependencies import DatabaseSession, require_roles
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventDetail
from app.schemas.pagination import PaginatedResponse
from app.models import User
router = APIRouter(prefix="/admin/events", tags=["Admin Events"])

AdminUser = Annotated[User, Depends(require_roles("admin"))]


class PublicationUpdate(BaseModel):
    publication_status: str = Field(pattern="^(published|unpublished)$")


class ModerationUpdate(BaseModel):
    moderation_status: str = Field(pattern="^(pending|approved|rejected)$")
    moderation_note: str | None = None

@router.get(
    "",
    response_model=PaginatedResponse[EventDetail],
    summary="List events for administration",
)
def list_admin_events(
    db: DatabaseSession,
    admin: AdminUser,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """Return a paginated event list for administrators."""

    repository = EventRepository(db)

    items, total_items = repository.list_events(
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
@router.patch("/{event_id}/publication")
def update_publication(
    event_id: str,
    payload: PublicationUpdate,
    db: DatabaseSession,
    admin: AdminUser,
):
    event = EventRepository(db).get(event_id)

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )

    event.publication_status = payload.publication_status
    event.updated_by = admin.id

    if payload.publication_status == "published":
        event.published_at = datetime.now(timezone.utc)
        event.published_by = admin.id
    else:
        event.published_at = None
        event.published_by = None

    db.commit()
    db.refresh(event)

    return event


@router.patch("/{event_id}/moderation")
def update_moderation(
    event_id: str,
    payload: ModerationUpdate,
    db: DatabaseSession,
    admin: AdminUser,
):
    event = EventRepository(db).get(event_id)

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )

    event.moderation_status = payload.moderation_status
    event.moderation_note = payload.moderation_note
    event.moderated_at = datetime.now(timezone.utc)
    event.moderated_by = admin.id
    event.updated_by = admin.id

    db.commit()
    db.refresh(event)

    return event

@router.get(
    "/statistics",
    summary="Get event administration statistics",
)
def get_event_statistics(
    db: DatabaseSession,
    admin: AdminUser,
):
    """Return event publication and moderation statistics."""

    from sqlalchemy import func, select
    from app.models import Event

    total_events = db.scalar(
        select(func.count(Event.id))
    ) or 0

    published_events = db.scalar(
        select(func.count(Event.id)).where(
            Event.publication_status == "published"
        )
    ) or 0

    unpublished_events = db.scalar(
        select(func.count(Event.id)).where(
            Event.publication_status == "unpublished"
        )
    ) or 0

    pending_events = db.scalar(
        select(func.count(Event.id)).where(
            Event.moderation_status == "pending"
        )
    ) or 0

    approved_events = db.scalar(
        select(func.count(Event.id)).where(
            Event.moderation_status == "approved"
        )
    ) or 0

    rejected_events = db.scalar(
        select(func.count(Event.id)).where(
            Event.moderation_status == "rejected"
        )
    ) or 0

    return {
        "total_events": total_events,
        "publication": {
            "published": published_events,
            "unpublished": unpublished_events,
        },
        "moderation": {
            "pending": pending_events,
            "approved": approved_events,
            "rejected": rejected_events,
        },
    }