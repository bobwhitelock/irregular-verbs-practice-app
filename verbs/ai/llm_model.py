import json
import os
import random

from llm.default_plugins.openai_models import Chat

from ..models import Exercise, Verb, VerbForm

API_KEY_ENV_VAR = "GROQ_API_KEY"
GROQ_API_BASE = "https://api.groq.com/openai/v1"
# Only gpt-oss-20b/120b get *guaranteed* schema-constrained output on Groq's
# free tier (https://console.groq.com/docs/structured-outputs) - other free
# models are best-effort only, so a wrong-shaped response would fall through
# entirely to our own JSON/schema retry loop instead of being prevented.
GROQ_MODEL_NAME = "openai/gpt-oss-120b"

# (rarity, form type) pairs eligible for each difficulty.
DIFFICULTY_ELIGIBLE_FORMS = {
    Exercise.Difficulty.EASY: [
        (Verb.Rarity.COMMON, VerbForm.Type.PAST_SIMPLE),
    ],
    Exercise.Difficulty.MEDIUM: [
        (Verb.Rarity.COMMON, VerbForm.Type.PAST_PARTICIPLE),
        (Verb.Rarity.COMMON, VerbForm.Type.THIRD_PERSON_SINGULAR),
        (Verb.Rarity.COMMON, VerbForm.Type.GERUND),
        (Verb.Rarity.UNCOMMON, VerbForm.Type.PAST_SIMPLE),
    ],
    Exercise.Difficulty.HARD: [
        (Verb.Rarity.UNCOMMON, VerbForm.Type.PAST_PARTICIPLE),
        (Verb.Rarity.UNCOMMON, VerbForm.Type.THIRD_PERSON_SINGULAR),
        (Verb.Rarity.UNCOMMON, VerbForm.Type.GERUND),
    ],
}

# In stub mode there's no LLM to ask for a plausible/varied exercise, so we
# always test one fixed (rarity, form type) pair per difficulty instead of
# randomly choosing among DIFFICULTY_ELIGIBLE_FORMS, to keep it deterministic.
STUB_DIFFICULTY_FORMS = {
    Exercise.Difficulty.EASY: DIFFICULTY_ELIGIBLE_FORMS[Exercise.Difficulty.EASY][0],
    Exercise.Difficulty.MEDIUM: (Verb.Rarity.UNCOMMON, VerbForm.Type.PAST_SIMPLE),
    Exercise.Difficulty.HARD: (Verb.Rarity.UNCOMMON, VerbForm.Type.GERUND),
}


class RealModel:
    is_stub = False

    def __init__(self, llm_model):
        self._llm_model = llm_model

    def conversation(self):
        return self._llm_model.conversation()

    def select_rarity_and_form_type(self, difficulty):
        return random.choice(DIFFICULTY_ELIGIBLE_FORMS[difficulty])

    def select_verb_form(self, rarity, form_type):
        return (
            VerbForm.objects.filter(verb__rarity=rarity, type=form_type)
            .order_by("?")
            .first()
        )

    def select_variant(self, verb_form):
        variants = list(verb_form.variants.all())
        variant = random.choice(variants)
        alternative_variants = [v for v in variants if v.pk != variant.pk]
        return variant, alternative_variants


class StubResponse:
    def __init__(self, text):
        self._text = text

    def text(self):
        return self._text


class StubConversation:
    def __init__(self, model):
        self.model = model

    def prompt(self, prompt, schema=None, **kwargs):
        # Schemas know how to build their own canned response. They're given
        # the stub model itself (not just the prompt text) since some, like
        # the exercise schema, need it to pick further deterministic verb
        # forms via next_verb_form().
        data = schema.build_stub_response(prompt, self.model)
        return StubResponse(json.dumps(data))


class StubModel:
    is_stub = True

    def __init__(self):
        self.last_id = 0

    def conversation(self):
        return StubConversation(self)

    def select_rarity_and_form_type(self, difficulty):
        return STUB_DIFFICULTY_FORMS[difficulty]

    def select_verb_form(self, rarity, form_type):
        return self.next_verb_form(form_type, rarity=rarity)

    def select_variant(self, verb_form):
        variants = list(verb_form.variants.all())
        variant = variants[0]
        alternative_variants = [v for v in variants if v.pk != variant.pk]
        return variant, alternative_variants

    def next_verb_form(self, form_type, rarity=None):
        matching_forms = VerbForm.objects.filter(type=form_type)
        if rarity is not None:
            matching_forms = matching_forms.filter(verb__rarity=rarity)
        verb_form = matching_forms.filter(pk__gt=self.last_id).order_by("pk").first()
        if verb_form is None:
            # Exhausted the matches - wrap back around to the start.
            verb_form = matching_forms.order_by("pk").first()
        self.last_id = verb_form.pk
        return verb_form


def get_model():
    key = os.environ.get(API_KEY_ENV_VAR)
    if key:
        return RealModel(_build_groq_model(key))
    return StubModel()


def _build_groq_model(key):
    # Constructed directly rather than via the llm-groq plugin (no
    # schema= support at all) or llm's extra-openai-models.yaml mechanism
    # (only supports keys via its own stored-keys file, not env vars) - this
    # keeps key handling consistent with our own env-var-only convention.
    model = Chat(
        model_id="groq-chat",
        model_name=GROQ_MODEL_NAME,
        api_base=GROQ_API_BASE,
        supports_schema=True,
    )
    model.key = key
    return model


MODEL = get_model()
