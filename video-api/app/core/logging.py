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


class DynamicStdout:
    """Always write to the current stdout stream."""

    def write(self, message):
        return sys.stdout.write(message)

    def flush(self):
        return sys.stdout.flush()

def configure_logging() -> None:
    timestamper = structlog.processors.TimeStamper(fmt="iso", utc=True)

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        timestamper,
    ]

    formatter = structlog.stdlib.ProcessorFormatter(
        processor=structlog.processors.JSONRenderer(),
        foreign_pre_chain=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            timestamper,
        ],
    )

    handler = logging.StreamHandler(DynamicStdout())  # (sys.stdout)
    handler.setFormatter(formatter)

    logging.basicConfig(
        # format="%(message)s",
        # stream=sys.stdout,
        handlers=[handler],
        level=logging.INFO,
        force=True,
    )

    structlog.configure(
        processors=[*shared_processors, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # This suppresses normal INFO-level access logs while preserving warnings and errors.
    # This suppresses outputs like: INFO: 127.0.0.1:55798 - "GET /health HTTP/1.1" 200 OK
    # Alternatively, if you want to disable Uvicorn access logging completely, you can start Uvicorn with: uvicorn app.main:app --no-access-log
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    # This retains important Uvicorn server events, such as startup and shutdown information.
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)

    # This prevents normal INFO-level SQL statement logging. Disable SQL statement logging in production
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

"""
Structlog: Your application logging interface. Use Structlog in your own application code.
You don't need to create a new logger for every function. Create one at the module level and reuse it throughout that module.
For example: main.py, API routes, Services, Database services, Authentication services, Middleware, Exception handlers

-------------------------------------
Standard Python logging: Third-party libraries and existing integrations
Use standard logging when interacting with libraries that already use Python's logging interface.

For example:

import logging
logger = logging.getLogger(__name__)
logger.info("database_connection_established")

You might use this in:
A custom integration with a third-party library.
Existing code that already uses logging.
A library or component that exposes a standard Python logger.

You do not need to introduce standard logging into your application just to demonstrate that it works.
"""