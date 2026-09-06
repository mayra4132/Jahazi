"""FastAPI application entry point."""

import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import (
    FastAPI,
    HTTPException,
    Request,
    Response,
)
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.api.errors import (
    admin_content_error_handler,
    auth_error_handler,
    database_error_handler,
    http_error_handler,
    itinerary_error_handler,
    validation_error_handler,
)
from app.api.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.core.monitoring import configure_monitoring
from app.services.auth_service import AuthError
from app.services.admin_service import AdminContentError
from app.services.itinerary_service import ItineraryError


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(
    application: FastAPI,
) -> AsyncIterator[None]:
    """Log application startup and shutdown."""

    logger.info(
        "Starting %s version %s",
        settings.app_name,
        settings.app_version,
    )

    yield

    logger.info(
        "Shutting down %s",
        settings.app_name,
    )


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""

    configure_logging()
    configure_monitoring()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        docs_url=settings.docs_url,
        redoc_url=settings.redoc_url,
        openapi_url=settings.openapi_url,
        lifespan=lifespan,
    )

    # In local development Flutter Web may run on 3001, 3002, 8080, or another
    # free port. Permit localhost/127.0.0.1 on any port in development while
    # retaining an explicit origin list for deployed environments.
    local_origin_regex = (
        r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
        if settings.environment.lower() in {"development", "local", "test"}
        else None
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=local_origin_regex,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def request_middleware(
        request: Request,
        call_next,
    ) -> Response:
        """Attach request IDs and log request duration."""

        request_id = request.headers.get(
            "X-Request-ID",
            str(uuid4()),
        )

        request.state.request_id = request_id

        started_at = time.perf_counter()

        response = await call_next(request)

        duration_ms = (
            time.perf_counter() - started_at
        ) * 1000

        response.headers["X-Request-ID"] = request_id

        logger.info(
            (
                "Request completed | "
                "request_id=%s | method=%s | "
                "path=%s | status=%s | "
                "duration_ms=%.2f"
            ),
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )

        return response

    application.add_exception_handler(
        AuthError,
        auth_error_handler,
    )

    application.add_exception_handler(
        AdminContentError,
        admin_content_error_handler,
    )

    application.add_exception_handler(
        ItineraryError,
        itinerary_error_handler,
    )

    application.add_exception_handler(
        RequestValidationError,
        validation_error_handler,
    )

    application.add_exception_handler(
        HTTPException,
        http_error_handler,
    )

    application.add_exception_handler(
        SQLAlchemyError,
        database_error_handler,
    )

    application.include_router(api_router)

    return application


app = create_app()