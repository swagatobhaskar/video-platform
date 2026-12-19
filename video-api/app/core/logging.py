import logging
import sys
import structlog

# This configuration provides:
# ISO-8601 UTC timestamps.
# Log levels (INFO, WARNING, ERROR).
# JSON output.
# Automatic context-variable merging.
# Exception tracebacks.
# Compatibility with Python's standard logging ecosystem.
# The context-variable processor is particularly important because
# request-specific attributes can automatically appear in logs throughout the request lifecycle.

def configure_logging() -> None:
    timestamper = structlog.processors.TimeStamper(fmt="iso", utc=True)

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        timestamper,
    ]

    structlog.configure(
        processors=[*shared_processors, structlog.processors.JSONRenderer()],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=logging.INFO,
        force=True,
    )
