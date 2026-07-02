import pytest

from verbs.ai import llm_generation
from verbs.ai.llm_model import StubModel


@pytest.fixture
def stub_model(monkeypatch):
    """A fresh StubModel, guaranteeing deterministic generation regardless
    of whether the real environment has an API key set, and isolated from
    other tests since StubModel's cursor (last_id) is stateful."""
    model = StubModel()
    monkeypatch.setattr(llm_generation, "MODEL", model)
    return model
