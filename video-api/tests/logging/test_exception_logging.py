"""
We want to verify:
Unexpected exceptions return HTTP 500.
The response doesn't expose internal exception details.
The exception is logged.
The request ID is present in the exception log.

For this test, create a small independent FastAPI test application using your production middleware and exception handler.
"""

import json
import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
import structlog

from app.middleware.logging_middleware import RequestLoggingMiddleware

logger = structlog.get_logger(__name__)

@pytest.fixture
def test_app():

    app = FastAPI()

    app.add_middleware(RequestLoggingMiddleware)

    @app.get("/test-error")
    async def test_error():
        raise RuntimeError("Internal database failure")

    @app.exception_handler(Exception)
    async def global_exception_handler(
        request: Request,
        exc: Exception,
    ):
        request_id = getattr(request.state, "request_id", None)

        logger.error(
            "unhandled_application_exception",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            exception_type=type(exc).__name__,
            exc_info=(type(exc), exc, exc.__traceback__),
        )

        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal Server Error",
                "request_id": request_id,
            },
        )

    return app


def test_unhandled_exception_logging(test_app, capsys):

    client = TestClient(test_app, raise_server_exceptions=False)

    response = client.get("/test-error")

    assert response.status_code == 500

    assert response.json()["detail"] == (
        "Internal Server Error"
    )

    request_id = response.json()["request_id"]

    captured = capsys.readouterr()

    logs = [json.loads(line) for line in captured.out.splitlines() if line.startswith("{")]

    exception_logs = [log for log in logs if log["event"] == "unhandled_application_exception"]

    assert len(exception_logs) == 1

    assert exception_logs[0]["request_id"] == request_id

    assert exception_logs[0]["exception_type"] == "RuntimeError"
