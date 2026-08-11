"""Attraction API routes."""

import math
from typing import Annotated

from fastapi import (
    APIRouter,
    HTTPException,
    Query,
    status,
)

from app.api.dependencies import (
    DatabaseSession,
)
from app.repositories.attraction_repository import (
    AttractionRepository,
)
from app.schemas.attraction import (
    AttractionDetail,
    AttractionSummary,
)
from app.schemas.pagination import (
    PaginatedResponse,
)


router = APIRouter(
    prefix="/attractions",
    tags=["Attractions"],
)


@router.get(
    "",
    response_model=PaginatedResponse[AttractionSummary],
    summary="List active attractions",
    description=(
        "Returns active attractions with stable name/id ordering, "
        "pagination metadata, optional text search, category and area filters."
    ),
    responses={
        422: {
            "description": "Invalid pagination or filter input",
            "content": {
                "application/json": {
                    "example": {
                        "error": {
                            "code": "validation_error",
                            "message": "Request validation failed.",
                            "details": [{"field": "page", "message": "Input should be greater than or equal to 1"}],
                            "request_id": "request-id",
                        }
                    }
                }
            },
        },
        503: {
            "description": "Database unavailable",
            "content": {
                "application/json": {
                    "example": {
                        "error": {
                            "code": "database_unavailable",
                            "message": "The database operation failed.",
                            "details": None,
                            "request_id": "request-id",
                        }
                    }
                }
            },
        },
    },
)
def list_attractions(
    db: DatabaseSession,
    page: Annotated[
        int,
        Query(ge=1),
    ] = 1,
    page_size: Annotated[
        int,
        Query(ge=1, le=100),
    ] = 20,
    search: Annotated[
        str | None,
        Query(max_length=100),
    ] = None,
    category: Annotated[
        str | None,
        Query(max_length=150),
    ] = None,
    area: Annotated[
        str | None,
        Query(max_length=180),
    ] = None,
):
    repository = (
        AttractionRepository(db)
    )

    items, total_items = (
        repository.list_active(
            page=page,
            page_size=page_size,
            search=search,
            category=category,
            area=area,
        )
    )

    if total_items == 0:
        total_pages = 0
    else:
        total_pages = math.ceil(
            total_items / page_size
        )

    return {
        "data": items,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_next": (
                page < total_pages
            ),
            "has_previous": (
                page > 1
                and total_items > 0
            ),
        },
    }


@router.get(
    "/{attraction_id}",
    response_model=AttractionDetail,
    summary="Get attraction detail",
    responses={
        404: {
            "description": "Attraction not found",
            "content": {
                "application/json": {
                    "example": {
                        "error": {
                            "code": "not_found",
                            "message": "Attraction not found.",
                            "details": None,
                            "request_id": "request-id",
                        }
                    }
                }
            },
        },
        503: {
            "description": "Database unavailable",
            "content": {
                "application/json": {
                    "example": {
                        "error": {
                            "code": "database_unavailable",
                            "message": "The database operation failed.",
                            "details": None,
                            "request_id": "request-id",
                        }
                    }
                }
            },
        },
    },
)
def get_attraction(
    attraction_id: str,
    db: DatabaseSession,
):
    repository = (
        AttractionRepository(db)
    )

    attraction = (
        repository.get_active(
            attraction_id
        )
    )

    if attraction is None:
        raise HTTPException(
            status_code=(
                status.HTTP_404_NOT_FOUND
            ),
            detail=(
                "Attraction not found."
            ),
        )

    return attraction