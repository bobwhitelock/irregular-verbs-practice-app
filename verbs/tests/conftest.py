import pytest

from verbs.ai import llm_generation
from verbs.ai.llm_model import StubModel

from .fakes import FakeConversation


@pytest.fixture
def stub_model(monkeypatch):
    """A fresh StubModel, guaranteeing deterministic generation regardless
    of whether the real environment has an API key set, and isolated from
    other tests since StubModel's cursor (last_id) is stateful."""
    model = StubModel()
    monkeypatch.setattr(llm_generation, "MODEL", model)
    return model


@pytest.fixture
def install_fake_model(monkeypatch):
    """Install a model that behaves like StubModel for verb/form selection
    (so ExerciseGenerator/FeedbackGenerator's normal flow up to the LLM call
    still works), but whose conversation() is scripted to return/raise a
    fixed sequence of responses - for testing API-level error handling."""

    def _install(responses):
        model = StubModel()
        model.conversation = lambda: FakeConversation(responses)
        monkeypatch.setattr(llm_generation, "MODEL", model)
        return model

    return _install
