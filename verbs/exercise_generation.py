import json
import random

import llm
from django.template.loader import render_to_string
from pydantic import BaseModel, ValidationError

from .models import Exercise, MultipleChoiceExercise, Verb, VerbForm

MODEL = llm.get_model("gemini-2.5-flash")


class UnsupportedExerciseTypeError(Exception):
    def __init__(self, exercise_type):
        self.exercise_type = exercise_type
        super().__init__(f"Unsupported exercise type: {exercise_type}")


class ExerciseValidationError(Exception):
    """Base class for a failed step in the response validation sequence."""


class InvalidJSONError(ExerciseValidationError):
    pass


class SchemaValidationError(ExerciseValidationError):
    pass


class ExerciseGenerationFailed(Exception):
    """The LLM still hadn't produced a valid response after all retries."""


class MultipleChoiceExerciseSchema(BaseModel):
    sentence_pre: str
    sentence_post: str
    incorrect_choice_1: str
    incorrect_choice_2: str
    incorrect_choice_3: str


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


class ExerciseGenerator:
    MAX_ATTEMPTS = 3

    def __init__(self, model=MODEL):
        self.model = model

    def generate(self, exercise_type, difficulty):
        if exercise_type != Exercise.ExerciseType.MULTIPLE_CHOICE:
            raise UnsupportedExerciseTypeError(exercise_type)

        verb_form, variant, alternative_variants = self._select_verb_form_and_variant(
            difficulty
        )
        data = self._generate_valid_response(verb_form, variant, alternative_variants)
        return self._save_exercise(verb_form, difficulty, variant, data)

    def _select_verb_form_and_variant(self, difficulty):
        rarity, form_type = random.choice(DIFFICULTY_ELIGIBLE_FORMS[difficulty])
        verb_form = (
            VerbForm.objects.filter(verb__rarity=rarity, type=form_type)
            .order_by("?")
            .first()
        )
        variants = list(verb_form.variants.all())
        variant = random.choice(variants)
        alternative_variants = [v for v in variants if v.pk != variant.pk]
        return verb_form, variant, alternative_variants

    def _generate_valid_response(self, verb_form, variant, alternative_variants):
        conversation = self.model.conversation()
        prompt = self._build_prompt(verb_form, variant, alternative_variants)

        for attempt in range(1, self.MAX_ATTEMPTS + 1):
            response = conversation.prompt(prompt, schema=MultipleChoiceExerciseSchema)
            try:
                return self._validate(response.text())
            except ExerciseValidationError as error:
                if attempt == self.MAX_ATTEMPTS:
                    raise ExerciseGenerationFailed(str(error)) from error
                prompt = (
                    f"That response was invalid: {error}\n\n"
                    "Please try again, returning valid JSON matching the schema."
                )

    def _build_prompt(self, verb_form, variant, alternative_variants):
        return render_to_string(
            "verbs/prompts/multiple_choice_exercise_prompt.txt",
            {
                "base": verb_form.verb.base,
                "form_type_label": verb_form.get_type_display().lower(),
                "variant": variant.value,
                "alternative_variants": [v.value for v in alternative_variants],
            },
        )

    def _validate(self, text):
        data = self._validate_is_json(text)
        return self._validate_matches_schema(data)

    def _validate_is_json(self, text):
        try:
            return json.loads(text)
        except json.JSONDecodeError as error:
            raise InvalidJSONError(str(error)) from error

    def _validate_matches_schema(self, data):
        try:
            return MultipleChoiceExerciseSchema.model_validate(data)
        except ValidationError as error:
            raise SchemaValidationError(str(error)) from error

    def _save_exercise(self, verb_form, difficulty, variant, data):
        return MultipleChoiceExercise.objects.create(
            verb_form=verb_form,
            difficulty=difficulty,
            correct_choice=variant,
            sentence_pre=data.sentence_pre,
            sentence_post=data.sentence_post,
            incorrect_choice_1=data.incorrect_choice_1,
            incorrect_choice_2=data.incorrect_choice_2,
            incorrect_choice_3=data.incorrect_choice_3,
        )
