import random

from django.template.loader import render_to_string
from pydantic import BaseModel

from .llm_generation import LLMGenerator
from .models import Exercise, MultipleChoiceExercise, Verb, VerbForm


class UnsupportedExerciseTypeError(Exception):
    def __init__(self, exercise_type):
        self.exercise_type = exercise_type
        super().__init__(f"Unsupported exercise type: {exercise_type}")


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


class ExerciseGenerator(LLMGenerator):
    SCHEMA = MultipleChoiceExerciseSchema

    def generate(self, exercise_type, difficulty):
        if exercise_type != Exercise.ExerciseType.MULTIPLE_CHOICE:
            raise UnsupportedExerciseTypeError(exercise_type)

        verb_form, variant, alternative_variants = self._select_verb_form_and_variant(
            difficulty
        )
        prompt = self._build_prompt(verb_form, variant, alternative_variants)
        data = self._generate_valid_response(prompt)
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
