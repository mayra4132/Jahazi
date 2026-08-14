"""Application and database health endpoints."""

import logging

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import DatabaseSession
from app.core.config import settings
from app.schemas.health import (
    DatabaseHealthResponse,
    HealthResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["Health"],
)


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Check application health",
)
def health_check() -> HealthResponse:
    """Confirm that the FastAPI application is running."""

    return HealthResponse(
        status="healthy",
        application=settings.app_name,
        service="jahazi-api",
        version=settings.app_version,
        environment=settings.environment,
        commit=settings.git_commit,
    )


@router.get(
    "/health/database",
    response_model=DatabaseHealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Check database health",
    description=(
        "Confirms that the application can connect "
        "to the configured database."
    ),
)
def database_health_check(
    db: DatabaseSession,
) -> DatabaseHealthResponse:
    """Execute a small query on the active database."""

    try:
        db.execute(text("SELECT 1"))

    except SQLAlchemyError as exc:
        logger.exception("Database health check failed")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection is unavailable.",
        ) from exc

    return DatabaseHealthResponse(
        status="healthy",
        application=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        database="connected",
    )


@router.get(
    "/health/sentry-test",
    include_in_schema=False,
)
def trigger_test_error() -> None:
    """Raise a deliberate error to verify Sentry/monitoring wiring."""

    raise RuntimeError(
        "Deliberate test error for Sentry/monitoring verification."
    )