import re

from pydantic import BaseModel

from .llm_generation import LLMGenerator, ValidationError, render_prompt

# One or two sentences, each starting with a capital letter and ending with
# a period. An optional opening/closing quote mark is allowed around the
# capital letter/period, since feedback naturally quotes verb forms, e.g.
# `"Haved" is incorrect ... its past tense is "had."`
SENTENCE_PATTERN = re.compile(
    r"^[\"'“]?[A-Z][^.]*\.[\"'”]*(?:\s+[\"'“]?[A-Z][^.]*\.[\"'”]*)?$"
)


class TooManySentencesError(ValidationError):
    pass


class FeedbackSchema(BaseModel):
    feedback: str

    @staticmethod
    def build_stub_response(prompt, model):
        match = re.search(r"- (.+) \(correct\)", prompt)
        correct_choice = match.group(1) if match else "____"
        return {"feedback": f"The correct answer is {correct_choice}."}


class FeedbackGenerator(LLMGenerator):
    SCHEMA = FeedbackSchema

    def generate(self, exercise, selected_choice):
        prompt = self._build_prompt(exercise, selected_choice)
        data = self._generate_valid_response(prompt)
        return data.feedback

    def _build_prompt(self, exercise, selected_choice):
        other_choices = [
            choice
            for choice in (
                exercise.incorrect_choice_1,
                exercise.incorrect_choice_2,
                exercise.incorrect_choice_3,
            )
            if choice != selected_choice
        ]
        return render_prompt(
            "feedback_prompt.txt",
            {
                "sentence_pre": exercise.sentence_pre,
                "sentence_post": exercise.sentence_post,
                "correct_choice": exercise.correct_choice.value,
                "selected_choice": selected_choice,
                "other_choices": other_choices,
            },
        )

    def _validate_extra(self, validated):
        if not SENTENCE_PATTERN.fullmatch(validated.feedback.strip()):
            raise TooManySentencesError(
                "Feedback must be 1-2 sentences, each starting with a capital "
                f"letter and ending with '.': {validated.feedback!r}"
            )
        return validated
