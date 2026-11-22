"""PlantDoc AI — Structured Logging

Request-aware structured logging for observability.
"""

import logging
import sys
import uuid
from contextvars import ContextVar

request_id_var: ContextVar[str] = ContextVar("request_id", default="")


class RequestIdFilter(logging.Filter):
    """Injects request_id into log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get("")  # type: ignore[attr-defined]
        return True


def setup_logging(debug: bool = False) -> logging.Logger:
    """Configure structured logging for the application."""
    level = logging.DEBUG if debug else logging.INFO

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(request_id)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    handler.addFilter(RequestIdFilter())

    logger = logging.getLogger("plantdoc")
    logger.setLevel(level)
    logger.addHandler(handler)
    logger.propagate = False

    return logger


def generate_request_id() -> str:
    """Generate a short unique request identifier."""
    return uuid.uuid4().hex[:12]


logger = setup_logging()
