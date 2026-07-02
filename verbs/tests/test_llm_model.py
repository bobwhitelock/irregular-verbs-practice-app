import pytest

from verbs.ai.llm_model import (
    DIFFICULTY_ELIGIBLE_FORMS,
    GROQ_API_BASE,
    GROQ_MODEL_NAME,
    RealModel,
    StubModel,
    _build_groq_model,
    get_model,
)
from verbs.models import Exercise, Verb, VerbForm


@pytest.mark.django_db
def test_real_model_select_rarity_and_form_type_returns_an_eligible_pair():
    model = RealModel(llm_model=None)
    for difficulty in (Exercise.Difficulty.EASY, Exercise.Difficulty.MEDIUM, Exercise.Difficulty.HARD):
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
def test_real_model_select_variant_excludes_chosen_from_alternatives():
    model = RealModel(llm_model=None)
    verb_form = VerbForm.objects.filter(type=VerbForm.Type.PAST_SIMPLE).first()

    variant, alternatives = model.select_variant(verb_form)

    assert variant not in alternatives
    assert set(alternatives) == set(verb_form.variants.exclude(pk=variant.pk))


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
    assert len(set(seen)) == total  # all distinct, first time through

    wrapped = model.next_verb_form(VerbForm.Type.PAST_SIMPLE, rarity=Verb.Rarity.COMMON).pk
    assert wrapped == seen[0]  # cycled back to the start


def test_get_model_returns_stub_when_no_key_set(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert isinstance(get_model(), StubModel)


def test_get_model_returns_real_model_when_key_set(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    assert isinstance(get_model(), RealModel)


def test_build_groq_model_is_configured_correctly():
    chat = _build_groq_model("test-key")
    assert chat.key == "test-key"
    assert chat.model_name == GROQ_MODEL_NAME
    assert chat.api_base == GROQ_API_BASE
    assert chat.supports_schema is True
