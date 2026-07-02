import re

from pydantic import BaseModel

from ..models import Exercise, MultipleChoiceExercise, VerbForm
from .llm_generation import LLMGenerator, LlmOutputValidationError, render_prompt


class UnsupportedExerciseTypeError(Exception):
    def __init__(self, exercise_type):
        self.exercise_type = exercise_type
        super().__init__(f"Unsupported exercise type: {exercise_type}")


# Prompts ask for a single lowercase verb form (e.g. "gone"), so anything
# else is almost certainly the model returning a full sentence or other
# garbage instead. Hyphens are allowed for verbs like "re-prove".
SINGLE_LOWERCASE_WORD = re.compile(r"^[a-z]+(-[a-z]+)*$")


# Fixed, verb-agnostic sentence used in stub mode, keyed by form type.
STUB_SENTENCES_BY_FORM_TYPE = {
    VerbForm.Type.PAST_SIMPLE: ("Last week I", "."),
    VerbForm.Type.GERUND: ("I used to really like", "."),
}

# The label (not the value) is what's actually rendered into the prompt -
# see the "the {{ form_type_label }} of the verb" part of
# multiple_choice_exercise_prompt.txt, which renders get_type_display().
# Labels are inherently unique per type, unlike variant text (e.g. "cut" is
# both the past simple and past participle of "cut" itself), so matching on
# this avoids any ambiguity.
FORM_TYPE_BY_LABEL = {choice.label.lower(): choice for choice in VerbForm.Type}


class MultipleChoiceExerciseSchema(BaseModel):
    sentence_pre: str
    sentence_post: str
    incorrect_choice_1: str
    incorrect_choice_2: str
    incorrect_choice_3: str

    @staticmethod
    def build_stub_response(prompt, model):
        label = re.search(r'the ([a-z ]+) of the verb "to ', prompt).group(1)
        form_type = FORM_TYPE_BY_LABEL[label]

        sentence_pre, sentence_post = STUB_SENTENCES_BY_FORM_TYPE.get(
            form_type, ("Last week I", ".")
        )

        # Same tense as the correct answer, from the next 3 verbs after it -
        # still driven by the same deterministic last_id cursor.
        incorrect_choices = [
            model.next_verb_form(form_type).variants.first().value for _ in range(3)
        ]

        return {
            "sentence_pre": sentence_pre,
            "sentence_post": sentence_post,
            "incorrect_choice_1": incorrect_choices[0],
            "incorrect_choice_2": incorrect_choices[1],
            "incorrect_choice_3": incorrect_choices[2],
        }


class ExerciseGenerator(LLMGenerator):
    SCHEMA = MultipleChoiceExerciseSchema

    def generate(self, exercise_type, difficulty):
        if exercise_type != Exercise.ExerciseType.MULTIPLE_CHOICE:
            raise UnsupportedExerciseTypeError(exercise_type)

        verb_form, variant, alternative_variants = self._select_verb_form_and_variant(
            difficulty
        )
        # Stashed on self for _validate_extra to check against - neither is
        # part of the LLM's schema (both are already decided before the LLM
        # call), so the shared retry loop has no way to pass them in.
        self._correct_choice = variant.value
        self._alternative_variants = {v.value for v in alternative_variants}
        prompt = self._build_prompt(verb_form, variant, alternative_variants)
        data = self._generate_valid_response(prompt)
        return self._save_exercise(verb_form, difficulty, variant, data)

    def _select_verb_form_and_variant(self, difficulty):
        rarity, form_type = self.model.select_rarity_and_form_type(difficulty)
        verb_form = self.model.select_verb_form(rarity, form_type)
        variant, alternative_variants = self.model.select_variant(verb_form)
        return verb_form, variant, alternative_variants

    def _build_prompt(self, verb_form, variant, alternative_variants):
        return render_prompt(
            "multiple_choice_exercise_prompt.txt",
            {
                "base": verb_form.verb.base,
                "form_type_label": verb_form.get_type_display().lower(),
                "variant": variant.value,
                "alternative_variants": [v.value for v in alternative_variants],
            },
        )

    def _validate_extra(self, validated):
        incorrect_choices = [
            validated.incorrect_choice_1,
            validated.incorrect_choice_2,
            validated.incorrect_choice_3,
        ]
        choices = [self._correct_choice, *incorrect_choices]

        if len(set(choices)) != len(choices):
            raise LlmOutputValidationError(
                "Choices must all be distinct from each other and the correct "
                f"answer: {choices!r}"
            )

        ambiguous = self._alternative_variants.intersection(incorrect_choices)
        if ambiguous:
            raise LlmOutputValidationError(
                "Incorrect choices must not be other valid forms of the correct "
                f"answer: {ambiguous!r}"
            )

        for choice in incorrect_choices:
            if not SINGLE_LOWERCASE_WORD.match(choice):
                raise LlmOutputValidationError(
                    f"Choice must be a single lowercase word: {choice!r}"
                )

        if not validated.sentence_pre.strip() or not validated.sentence_post.strip():
            raise LlmOutputValidationError(
                "Sentence fragments must not be empty: "
                f"sentence_pre={validated.sentence_pre!r}, "
                f"sentence_post={validated.sentence_post!r}"
            )

        correct_choice = self._correct_choice.lower()
        if (
            correct_choice in validated.sentence_pre.lower()
            or correct_choice in validated.sentence_post.lower()
        ):
            raise LlmOutputValidationError(
                "Correct answer must not appear in the surrounding sentence: "
                f"{self._correct_choice!r}"
            )

        return validated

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
