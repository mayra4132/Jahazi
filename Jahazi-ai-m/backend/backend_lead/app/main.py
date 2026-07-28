"""FastAPI application entry point."""

import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request, Response

from app.api.router import api_router
from app.config import settings
from app.core.logging import configure_logging


configure_logging()

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Run application startup and shutdown operations."""

    logger.info(
        "Starting %s version %s in %s mode",
        settings.app_name,
        settings.app_version,
        settings.environment,
    )

    yield

    logger.info("Shutting down %s", settings.app_name)


def create_application() -> FastAPI:
    """Create and configure the FastAPI application."""

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Backend API for users, vendors, attractions, events, "
            "favourites and travel itineraries."
        ),
        debug=settings.debug,
        docs_url=settings.docs_url,
        redoc_url=settings.redoc_url,
        openapi_url=settings.openapi_url,
        lifespan=lifespan,
        contact={
            "name": "Development Team",
        },
        license_info={
            "name": "Private prototype",
        },
        openapi_tags=[
            {
                "name": "Health",
                "description": (
                    "Endpoints for checking application and database health."
                ),
            },
            {
                "name": "Authentication",
                "description": "M0 contracts for registration and sign in.",
            },
            {
                "name": "Attractions",
                "description": (
                    "M0 contracts for attraction listing and detail views."
                ),
            },
        ],
    )

    @application.middleware("http")
    async def request_logging_middleware(
        request: Request,
        call_next,
    ) -> Response:
        """Log basic information about every HTTP request."""

        request_id = request.headers.get(
            "X-Request-ID",
            str(uuid4()),
        )

        start_time = time.perf_counter()

        try:
            response = await call_next(request)

        except Exception:
            logger.exception(
                "Unhandled request error | request_id=%s | method=%s | path=%s",
                request_id,
                request.method,
                request.url.path,
            )
            raise

        duration_ms = (time.perf_counter() - start_time) * 1000

        response.headers["X-Request-ID"] = request_id

        logger.info(
            (
                "Request completed | request_id=%s | "
                "method=%s | path=%s | status=%s | duration_ms=%.2f"
            ),
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )

        return response

    application.include_router(api_router)

    return application


app = create_application()
