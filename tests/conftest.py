import os

os.environ["PAUSA_AUTOSTART"] = "0"  # don't build the real app (or touch a real DB) on import
os.environ["PAUSA_INTAKE_TOKEN"] = "test-token"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.storage import Store  # noqa: E402


class FakeLLM:
    """Stands in for Claude: returns a fixed answer and records what it was asked."""

    def __init__(self, answer='{"category": "quote", "confidence": 0.95}', fail=False):
        self.answer = answer
        self.fail = fail
        self.calls = []

    def complete(self, system, user):
        self.calls.append(user)
        if self.fail:
            raise TimeoutError("API down")
        return self.answer


@pytest.fixture
def settings():
    return Settings(
        db_path=":memory:",
        classifier_model="fake",
        confidence_threshold=0.7,
        maintenance_email="maint@pausa.test",
        human_queue_email="team@pausa.test",
    )


@pytest.fixture
def store():
    return Store(":memory:")


@pytest.fixture
def make_client(store, settings):
    def _make(llm=None):
        llm = llm or FakeLLM()
        return TestClient(create_app(store=store, client=llm, settings=settings)), llm

    return _make
