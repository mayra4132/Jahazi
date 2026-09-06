"""Administrative analytics contract assembly."""

from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import SummaryStatistics


class AnalyticsService:
    """Expose approved aggregate metrics without leaking row-level user data."""

    def __init__(self, repository: AnalyticsRepository):
        self.repository = repository

    def summary(self) -> SummaryStatistics:
        return SummaryStatistics.model_validate(self.repository.summary())
