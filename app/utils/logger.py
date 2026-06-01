import logging
import sys

from app.config import settings
from app.utils.correlation import CorrelationIdFilter


def setup_logging() -> None:
    """
    Configure structured logging for the entire application.
    In production: JSON lines via python-json-logger (machine-readable).
    Otherwise: human-friendly text with correlation ID.
    """
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    correlation_filter = CorrelationIdFilter()

    if settings.is_production:
        from pythonjsonlogger import jsonlogger
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            jsonlogger.JsonFormatter(
                "%(asctime)s %(levelname)s %(name)s %(correlation_id)s %(message)s"
            )
        )
    else:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s | %(levelname)-8s | %(name)s | [%(correlation_id)s] | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )

    handler.addFilter(correlation_filter)

    root = logging.getLogger()
    root.setLevel(log_level)
    root.handlers = []
    root.addHandler(handler)

    if settings.is_production:
        logging.getLogger("weasyprint").setLevel(logging.WARNING)
        logging.getLogger("fontTools").setLevel(logging.WARNING)

    logging.getLogger(__name__).info(
        f"Logging initialised | level={settings.LOG_LEVEL} | env={settings.ENV}"
    )
