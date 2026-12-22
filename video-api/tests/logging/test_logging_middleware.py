import json
from fastapi.testclient import TestClient

from app.main import app

"""
We want to verify:
Every request receives an ID.
Request start and completion events are generated.
Both events share the same ID.
The response includes the ID.
Incoming valid request IDs are preserved.

You can initially use your existing FastAPI application.
"""

def test_request_logging(capsys):

    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200

    request_id = response.headers["X-Request-ID"]

    captured = capsys.readouterr()

    log_lines = [line for line in captured.out.splitlines() if line.startswith("{")]

    logs = [json.loads(line) for line in log_lines]

    request_started = next(log for log in logs if log["event"] == "request_started")

    request_completed = next(log for log in logs if log["event"] == "request_completed")

    assert request_started["request_id"] == request_id

    assert request_completed["request_id"] == request_id

    assert request_completed["status_code"] == 200

    assert "duration_ms" in request_completed


def test_request_id_is_preserved():

    client = TestClient(app)

    custom_id = "test-request-123"

    response = client.get("/health", headers={"X-Request-ID": custom_id,},)

    assert response.headers["X-Request-ID"] == custom_id
