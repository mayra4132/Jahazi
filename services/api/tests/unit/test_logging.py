"""Logging formatter regression tests."""

import logging

from app.core.logging import configure_logging


def test_uvicorn_access_logger_accepts_normal_message():
    configure_logging()
    logger = logging.getLogger("uvicorn.access")

    # The formatter must not require non-standard record attributes such as
    # client_addr/request_line/status_code.
    record = logger.makeRecord(
        logger.name,
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:12345", "GET", "/docs", "1.1", 200),
        None,
    )

    for handler in logger.handlers:
        rendered = handler.format(record)
        assert "GET /docs" in rendered
        assert "200" in rendered
