import time
import uuid
import re
import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = structlog.get_logger(__name__)

# Important production consideration: Only trust incoming request IDs from a trusted gateway or validate them against
# a strict format. Otherwise, generate your own ID. Also, avoid logging query parameters, authorization headers, cookies, or sensitive request bodies.

class RequestLoggingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        incoming_id = request.headers.get("X-Request-ID")

        if incoming_id and re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", incoming_id,):
            request_id = incoming_id
        else:
            request_id = str(uuid.uuid4())

        request.state.request_id = request_id

        structlog.contextvars.clear_contextvars()
        
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
        )

        start_time = time.perf_counter()

        logger.info("request_started")

        try:
            response = await call_next(request)

            process_time = (time.perf_counter() - start_time) * 1000

            logger.info(
                "request_completed",
                status_code=response.status_code,
                duration_ms=round(process_time, 2),
            )

            response.headers["X-Request-ID"] = request_id

            return response

        # Let the global exception handler own unexpected exception logging. Remove the exception logging from the middleware.
        # Your middleware should be responsible for request lifecycle logging, not exception ownership.
        # 
        # except Exception:
        #     logger.exception("request_failed")
        #     raise

        finally:
            structlog.contextvars.clear_contextvars()

"""
One limitation remains: if an unexpected exception propagates out of the middleware,
you won't get a request_completed event for that request. That's acceptable initially,
because the exception handler provides the failure record. You can later introduce a pure ASGI middleware
if you need more precise lifecycle instrumentation and context propagation.
"""
