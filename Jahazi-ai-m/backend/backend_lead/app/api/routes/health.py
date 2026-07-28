"""Application health-check endpoints."""

import logging

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import DatabaseSession
from app.config import settings
from app.schemas.health import DatabaseHealthResponse, HealthResponse


logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["Health"],
)


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Check application health",
    description=(
        "Confirms that the FastAPI application is running. "
        "This endpoint does not query the database."
    ),
)
def health_check() -> HealthResponse:
    """Return the current application health state."""

    return HealthResponse(
        status="healthy",
        application=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get(
    "/health/database",
    response_model=DatabaseHealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Check application and database health",
    description=(
        "Confirms that the application can establish a connection "
        "to the configured MySQL database."
    ),
)
def database_health_check(
    db: DatabaseSession,
) -> DatabaseHealthResponse:
    """Test the active SQLAlchemy database connection."""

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