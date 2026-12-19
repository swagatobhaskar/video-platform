import json
import logging
import structlog

from app.core.logging import configure_logging

def test_structlog_produces_json(capsys):
    configure_logging()
    
    logger = structlog.get_logger("test_logger")

    logger.info("test_event", user_id=101, operation="signup")

    captured = capsys.readouterr()

    log_line = captured.out.strip().splitlines()[-1]

    log_data = json.loads(log_line)

    assert log_data["event"] == "test_event"
    assert log_data["level"] == "info"
    assert log_data["user_id"] == 101
    assert log_data["operation"] == "signup"
    assert "timestamp" in log_data


def test_standard_logging_uses_json(capsys):

    configure_logging()

    logger = logging.getLogger("test_standard")

    logger.info("standard_test_event")

    captured = capsys.readouterr()

    log_line = captured.out.strip().splitlines()[-1]

    log_data = json.loads(log_line)

    assert log_data["event"] == "standard_test_event"
    assert log_data["level"] == "info"