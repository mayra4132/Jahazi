"""Vendor discovery and application API routes."""

import math
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.dependencies import DatabaseSession
from app.repositories.vendor_repository import VendorRepository
from app.schemas.pagination import PaginatedResponse
from app.schemas.vendor import (
    VendorApplicationCreate,
    VendorApplicationResponse,
    VendorDetail,
    VendorListQuery,
    VendorSummary,
)


router = APIRouter(prefix="/vendors", tags=["Vendors"])


@router.get(
    "",
    response_model=PaginatedResponse[VendorSummary],
    summary="List and filter approved vendors",
    responses={
        422: {"description": "Invalid pagination or filter"},
        503: {"description": "Database unavailable"},
    },
)
def list_vendors(
    db: DatabaseSession,
    query: Annotated[VendorListQuery, Query()],
):
    """Return one filtered page of approved public vendor profiles."""

    items, total_items = VendorRepository(db).list_public(**query.model_dump())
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
    "/applications",
    response_model=VendorApplicationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a vendor listing application",
    responses={
        409: {"description": "Vendor email already registered"},
        422: {"description": "Invalid application payload"},
        503: {"description": "Database unavailable"},
    },
)
def submit_vendor_application(
    payload: VendorApplicationCreate,
    db: DatabaseSession,
):
    """Store a pending vendor record without publishing it to discovery."""

    repository = VendorRepository(db)
    email = str(payload.email).strip().casefold()

    if repository.email_exists(email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A vendor with this email is already registered.",
        )

    values = payload.model_dump(mode="json")
    values["email"] = email
    vendor = repository.create_application(**values)
    db.commit()
    db.refresh(vendor)
    return vendor


@router.get(
    "/{vendor_id}",
    response_model=VendorDetail,
    summary="Get approved vendor detail",
    responses={
        404: {"description": "Vendor not found"},
        503: {"description": "Database unavailable"},
    },
)
def get_vendor(vendor_id: str, db: DatabaseSession):
    """Return one approved public vendor."""

    vendor = VendorRepository(db).get_public(vendor_id)
    if vendor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found.",
        )

    return vendor
