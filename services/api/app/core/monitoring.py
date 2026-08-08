import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


def configure_monitoring() -> None:
    """Initialise Sentry when SENTRY_DSN is set; a no-op otherwise.

    Local development runs without a DSN by default. Staging/production set
    SENTRY_DSN through the deployment environment (see
    infrastructure/monitoring/README.md).
    """
    if not settings.sentry_dsn:
        logger.info("Sentry disabled: SENTRY_DSN is not set.")
        return

    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration

    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.app_env,
        release=f"jahazi-api@{settings.app_version}+{settings.git_commit}",
        traces_sample_rate=settings.sentry_traces_sample_rate,
        integrations=[
            FastApiIntegration(),
            LoggingIntegration(level=logging.INFO, event_level=logging.ERROR),
        ],
    )
    logger.info("Sentry monitoring enabled for environment=%s", settings.app_env)
