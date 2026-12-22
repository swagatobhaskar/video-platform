import pytest

from app.core.logging import configure_logging

@pytest.fixture(autouse=True)
def setup_logging(capsys):
    configure_logging()
