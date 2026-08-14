"""Application logging configuration."""

import json
import logging
import sys
from datetime import UTC, datetime

from app.core.config import settings


class JsonLogFormatter(logging.Formatter):
    """Format application logs as JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "environment": settings.environment,
            "version": settings.app_version,
            "commit": settings.git_commit,
        }

        if record.exc_info:
            payload["exception"] = self.formatException(
                record.exc_info
            )

        return json.dumps(payload)


def configure_logging() -> None:
    """Configure application and Uvicorn logging."""

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonLogFormatter())

    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(
        settings.log_level.upper()
    )

    for logger_name in (
        "app",
        "uvicorn",
        "uvicorn.error",
        "uvicorn.access",
    ):
        logger = logging.getLogger(logger_name)
        logger.handlers = [handler]
        logger.setLevel(
            settings.log_level.upper()
        )
        logger.propagate = False

    sqlalchemy_logger = logging.getLogger(
        "sqlalchemy.engine"
    )
    sqlalchemy_logger.handlers = [handler]
    sqlalchemy_logger.setLevel(
        logging.INFO
        if settings.debug
        else logging.WARNING
    )
    sqlalchemy_logger.propagate = False