"""
Logging configuration.

We log request_id, conversation_id, intent, and latencies so problems can
be traced end-to-end. We NEVER log secrets (API keys, tokens, passwords) -
that rule is enforced by simply never passing those values into a log
call anywhere in the codebase (see AGENTS/README for the convention).
"""

import logging
import sys
from contextvars import ContextVar

from app.core.config import get_settings

# Holds the current request's ID so every log line in that request can
# include it, without having to pass request_id through every function.
request_id_ctx_var: ContextVar[str] = ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_ctx_var.get()
        return True


def setup_logging() -> None:
    settings = get_settings()

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | req=%(request_id)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)
    handler.addFilter(RequestIdFilter())

    root_logger = logging.getLogger()
    root_logger.setLevel(settings.LOG_LEVEL.upper())
    root_logger.handlers = [handler]

    # Quiet down noisy third-party loggers a little.
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
