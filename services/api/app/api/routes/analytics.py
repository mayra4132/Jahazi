"""Authorized administrative analytics routes."""

from fastapi import APIRouter

from app.api.dependencies import CurrentAdmin, DatabaseSession
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import SummaryStatistics
from app.services.analytics_service import AnalyticsService


router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get(
    "/summary",
    response_model=SummaryStatistics,
    summary="Get administrative summary statistics",
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Administrator access required"},
        503: {"description": "Database unavailable"},
    },
)
def get_summary_statistics(
    db: DatabaseSession,
    admin: CurrentAdmin,
) -> SummaryStatistics:
    """Return count-only operational metrics for the admin dashboard."""

    del admin
    return AnalyticsService(AnalyticsRepository(db)).summary()
