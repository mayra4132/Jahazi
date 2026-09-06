"""Authorized administrative content-management routes."""

import math
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.dependencies import CurrentAdmin, DatabaseSession
from app.repositories.attraction_repository import AttractionRepository
from app.repositories.event_repository import EventRepository
from app.repositories.vendor_repository import VendorRepository
from app.schemas.admin import AttractionCorrection, VendorCorrection
from app.schemas.attraction import AttractionDetail
from app.schemas.event import (
    AdminEventDetail,
    AdminEventListQuery,
    EventCreate,
    EventReplace,
    EventUpdate,
)
from app.schemas.pagination import PaginatedResponse
from app.schemas.vendor import VendorDetail
from app.services.admin_service import AdminContentService


router = APIRouter(prefix="/admin", tags=["Administration"])


def _service(db: DatabaseSession) -> AdminContentService:
    return AdminContentService(
        events=EventRepository(db),
        attractions=AttractionRepository(db),
        vendors=VendorRepository(db),
    )


def _event_detail(event) -> AdminEventDetail:
    return AdminEventDetail.model_validate(event)


@router.get(
    "/events",
    response_model=PaginatedResponse[AdminEventDetail],
    summary="List all events for administration",
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Admin required"},
    },
)
def list_admin_events(
    db: DatabaseSession,
    admin: CurrentAdmin,
    query: Annotated[AdminEventListQuery, Query()],
):
    del admin
    values = query.model_dump()
    publication = values.pop("publication")
    items, total_items = EventRepository(db).list_events(
        **values,
        publication=publication,
    )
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


@router.post(
    "/events",
    response_model=AdminEventDetail,
    status_code=status.HTTP_201_CREATED,
    summary="Create a hidden event draft",
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Admin required"},
        409: {"description": "Duplicate source record"},
        422: {"description": "Invalid event data or relationship"},
    },
)
def create_event(
    payload: EventCreate,
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> AdminEventDetail:
    del admin
    event = _service(db).create_event(payload)
    db.commit()
    db.refresh(event)
    return _event_detail(event)


@router.get(
    "/events/{event_id}",
    response_model=AdminEventDetail,
    summary="Get any event for administration",
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Admin required"},
        404: {"description": "Event not found"},
    },
)
def get_admin_event(
    event_id: str,
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> AdminEventDetail:
    del admin
    return _event_detail(_service(db).get_event(event_id))


@router.put(
    "/events/{event_id}",
    response_model=AdminEventDetail,
    summary="Replace an event's editable fields",
)
def replace_event(
    event_id: str,
    payload: EventReplace,
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> AdminEventDetail:
    del admin
    event = _service(db).replace_event(event_id=event_id, data=payload)
    db.commit()
    db.refresh(event)
    return _event_detail(event)


@router.patch(
    "/events/{event_id}",
    response_model=AdminEventDetail,
    summary="Partially update an event",
)
def update_event(
    event_id: str,
    payload: EventUpdate,
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> AdminEventDetail:
    del admin
    event = _service(db).update_event(event_id=event_id, data=payload)
    db.commit()
    db.refresh(event)
    return _event_detail(event)


@router.delete(
    "/events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an event",
)
def delete_event(
    event_id: str,
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> Response:
    del admin
    _service(db).delete_event(event_id=event_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/events/{event_id}/publish",
    response_model=AdminEventDetail,
    summary="Publish an event",
)
def publish_event(
    event_id: str,
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> AdminEventDetail:
    del admin
    event = _service(db).set_event_publication(event_id=event_id, published=True)
    db.commit()
    db.refresh(event)
    return _event_detail(event)


@router.post(
    "/events/{event_id}/hide",
    response_model=AdminEventDetail,
    summary="Hide an event from public discovery",
)
def hide_event(
    event_id: str,
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> AdminEventDetail:
    del admin
    event = _service(db).set_event_publication(event_id=event_id, published=False)
    db.commit()
    db.refresh(event)
    return _event_detail(event)


@router.patch(
    "/events/{event_id}/corrections",
    response_model=AdminEventDetail,
    summary="Apply a manual event correction",
)
def correct_event(
    event_id: str,
    payload: EventUpdate,
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> AdminEventDetail:
    del admin
    event = _service(db).update_event(event_id=event_id, data=payload)
    db.commit()
    db.refresh(event)
    return _event_detail(event)


@router.patch(
    "/attractions/{attraction_id}/corrections",
    response_model=AttractionDetail,
    summary="Apply a manual attraction correction",
)
def correct_attraction(
    attraction_id: str,
    payload: AttractionCorrection,
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> AttractionDetail:
    del admin
    attraction = _service(db).correct_attraction(
        attraction_id=attraction_id,
        data=payload,
    )
    db.commit()
    db.refresh(attraction)
    return AttractionDetail.model_validate(attraction)


@router.patch(
    "/vendors/{vendor_id}/corrections",
    response_model=VendorDetail,
    summary="Apply a manual vendor correction",
)
def correct_vendor(
    vendor_id: str,
    payload: VendorCorrection,
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> VendorDetail:
    del admin
    vendor = _service(db).correct_vendor(vendor_id=vendor_id, data=payload)
    db.commit()
    db.refresh(vendor)
    return VendorDetail.model_validate(vendor)
