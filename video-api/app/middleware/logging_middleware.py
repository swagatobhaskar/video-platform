import time
import uuid
import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = structlog.get_logger(__name__)

# Important production consideration: Only trust incoming request IDs from a trusted gateway or validate them against
# a strict format. Otherwise, generate your own ID. Also, avoid logging query parameters, authorization headers, cookies, or sensitive request bodies.

class RequestLoggingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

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
        
        except Exception:
            logger.exception("request_failed")
            raise

        finally:
            structlog.contextvars.clear_contextvars()
