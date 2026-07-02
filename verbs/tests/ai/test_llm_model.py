import pytest

from verbs.ai.llm_model import (
    API_BASE,
    DIFFICULTY_ELIGIBLE_FORMS,
    MODEL_NAME,
    RealModel,
    StubModel,
    _build_llm_model,
    get_model,
)
from verbs.models import Exercise, Verb, VerbForm


@pytest.mark.django_db
def test_real_model_select_rarity_and_form_type_returns_an_eligible_pair():
    model = RealModel(llm_model=None)
    for difficulty in (
        Exercise.Difficulty.EASY,
        Exercise.Difficulty.MEDIUM,
        Exercise.Difficulty.HARD,
    ):
        for _ in range(10):
            pair = model.select_rarity_and_form_type(difficulty)
            assert pair in DIFFICULTY_ELIGIBLE_FORMS[difficulty]


@pytest.mark.django_db
def test_real_model_select_verb_form_matches_requested_rarity_and_type():
    model = RealModel(llm_model=None)
    verb_form = model.select_verb_form(Verb.Rarity.COMMON, VerbForm.Type.PAST_SIMPLE)
    assert verb_form.verb.rarity == Verb.Rarity.COMMON
    assert verb_form.type == VerbForm.Type.PAST_SIMPLE


@pytest.mark.django_db
def test_real_model_choose_variant_returns_one_of_the_variants():
    model = RealModel(llm_model=None)
    verb_form = VerbForm.objects.filter(type=VerbForm.Type.PAST_SIMPLE).first()
    variants = list(verb_form.variants.all())

    assert model.choose_variant(variants) in variants


def test_stub_model_choose_variant_returns_the_first_variant():
    model = StubModel()
    variants = ["a", "b", "c"]

    assert model.choose_variant(variants) == "a"


@pytest.mark.django_db
def test_stub_model_next_verb_form_wraps_around_when_exhausted():
    model = StubModel()
    total = VerbForm.objects.filter(
        verb__rarity=Verb.Rarity.COMMON, type=VerbForm.Type.PAST_SIMPLE
    ).count()

    seen = [
        model.next_verb_form(VerbForm.Type.PAST_SIMPLE, rarity=Verb.Rarity.COMMON).pk
        for _ in range(total)
    ]
    assert len(set(seen)) == total  # All distinct, first time through.

    wrapped = model.next_verb_form(
        VerbForm.Type.PAST_SIMPLE, rarity=Verb.Rarity.COMMON
    ).pk
    assert wrapped == seen[0]  # Cycled back to the start.


def test_get_model_returns_stub_when_no_key_set(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert isinstance(get_model(), StubModel)


def test_get_model_returns_real_model_when_key_set(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    assert isinstance(get_model(), RealModel)


def test_build_llm_model_is_configured_correctly():
    chat = _build_llm_model("test-key")
    assert chat.key == "test-key"
    assert chat.model_name == MODEL_NAME
    assert chat.api_base == API_BASE
    assert chat.supports_schema is True
