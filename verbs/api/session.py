import random

from ninja import Router, Schema, Status

from ..ai.exercise_generator import ExerciseGenerator, UnsupportedExerciseTypeError
from ..ai.llm_generator import LLMProviderError, LLMRateLimitedError
from ..models import Exercise
from .common import ErrorOut

router = Router()


class SessionRequest(Schema):
    difficulty: Exercise.Difficulty
    exercise_type: Exercise.ExerciseType


class MultipleChoiceExerciseOut(Schema):
    id: int
    difficulty: str
    exercise_type: str
    sentence_pre: str
    sentence_post: str
    base: str
    choices: list[str]

    @staticmethod
    def resolve_base(obj):
        return obj.verb_form.verb.base

    @staticmethod
    def resolve_choices(obj):
        # Correct and incorrect choices shuffled together, so the response
        # doesn't reveal the answer.
        choices = [
            obj.correct_choice.value,
            obj.incorrect_choice_1,
            obj.incorrect_choice_2,
            obj.incorrect_choice_3,
        ]
        random.shuffle(choices)
        return choices


@router.post(
    "/session",
    response={
        200: MultipleChoiceExerciseOut,
        422: ErrorOut,
        429: ErrorOut,
        502: ErrorOut,
    },
)
def start_session(request, payload: SessionRequest):
    try:
        return ExerciseGenerator().generate(payload.exercise_type, payload.difficulty)
    except UnsupportedExerciseTypeError as error:
        return Status(422, {"detail": str(error)})
    except LLMRateLimitedError as error:
        return Status(429, {"detail": str(error)})
    except LLMProviderError as error:
        return Status(502, {"detail": str(error)})
