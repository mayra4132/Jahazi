from fastapi import APIRouter

from app.core.config import settings
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="jahazi-api",
        version=settings.app_version,
        environment=settings.app_env,
        commit=settings.git_commit,
    )


@router.get("/health/sentry-test", include_in_schema=False)
def trigger_test_error() -> None:
    """Deliberately raises so staging Sentry wiring can be verified (Task P1-W3-15)."""
    raise RuntimeError("Deliberate test error for Sentry/monitoring verification.")

