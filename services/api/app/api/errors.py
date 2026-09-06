"""Shared API error responses."""

from typing import Any
from uuid import uuid4

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.services.auth_service import AuthError
from app.services.admin_service import AdminContentError
from app.services.itinerary_service import ItineraryError


def get_request_id(request: Request) -> str:
    """Return the request ID assigned by middleware."""

    request_id = getattr(
        request.state,
        "request_id",
        None,
    )

    if request_id:
        return request_id

    return request.headers.get(
        "X-Request-ID",
        str(uuid4()),
    )


def error_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    message: str,
    details: Any | None = None,
) -> JSONResponse:
    """Build the agreed shared error object."""

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
                "request_id": get_request_id(
                    request
                ),
            }
        },
    )


async def auth_error_handler(
    request: Request,
    exc: AuthError,
) -> JSONResponse:
    """Handle authentication business errors."""

    return error_response(
        request,
        status_code=exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


async def admin_content_error_handler(
    request: Request,
    exc: AdminContentError,
) -> JSONResponse:
    """Handle safe administrative content errors."""

    return error_response(
        request,
        status_code=exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


async def itinerary_error_handler(
    request: Request,
    exc: ItineraryError,
) -> JSONResponse:
    """Handle itinerary ownership and persistence validation errors."""

    return error_response(
        request,
        status_code=exc.status_code,
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )


async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handle request body and query validation errors."""

    details: list[dict[str, str]] = []

    for error in exc.errors():
        location = error.get("loc", [])

        field = ".".join(
            str(part)
            for part in location[1:]
        )

        details.append(
            {
                "field": field,
                "message": error.get(
                    "msg",
                    "Invalid value.",
                ),
            }
        )

    return error_response(
        request,
        status_code=422,
        code="validation_error",
        message="Request validation failed.",
        details=details,
    )


async def http_error_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    """Convert FastAPI HTTP errors to the shared format."""

    code = "http_error"

    if exc.status_code == 404:
        code = "not_found"
    elif exc.status_code == 401:
        code = "unauthorized"
    elif exc.status_code == 403:
        code = "forbidden"
    elif exc.status_code == 409:
        code = "conflict"

    return error_response(
        request,
        status_code=exc.status_code,
        code=code,
        message=str(exc.detail),
    )


async def database_error_handler(
    request: Request,
    exc: SQLAlchemyError,
) -> JSONResponse:
    """Hide database internals from API clients."""

    return error_response(
        request,
        status_code=503,
        code="database_unavailable",
        message="The database operation failed.",
    )