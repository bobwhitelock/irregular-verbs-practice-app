from ninja import Router, Schema, Status

from ..ai.feedback_generator import FeedbackGenerator
from ..ai.llm_generator import LLMProviderError, LLMRateLimitedError
from ..models import ExerciseAttempt, MultipleChoiceExercise
from .common import ErrorOut

router = Router()


class AttemptRequest(Schema):
    exercise_id: int
    answer: str


class AttemptOut(Schema):
    is_correct: bool
    correct_answer: str
    feedback: str | None = None


@router.post(
    "/attempt",
    response={200: AttemptOut, 404: ErrorOut, 429: ErrorOut, 502: ErrorOut},
)
def submit_attempt(request, payload: AttemptRequest):
    try:
        exercise = MultipleChoiceExercise.objects.select_related("correct_choice").get(
            id=payload.exercise_id
        )
    except MultipleChoiceExercise.DoesNotExist:
        return Status(404, {"detail": f"No exercise found with id {payload.exercise_id}"})

    correct_answer = exercise.correct_choice.value
    is_correct = payload.answer == correct_answer

    feedback = None
    if not is_correct:
        try:
            feedback = FeedbackGenerator().generate(exercise, payload.answer)
        except LLMRateLimitedError as error:
            return Status(429, {"detail": str(error)})
        except LLMProviderError as error:
            return Status(502, {"detail": str(error)})

    ExerciseAttempt.objects.create(
        exercise=exercise,
        answer=payload.answer,
        is_correct=is_correct,
        ai_feedback=feedback,
    )

    return {
        "is_correct": is_correct,
        "correct_answer": correct_answer,
        "feedback": feedback,
    }
