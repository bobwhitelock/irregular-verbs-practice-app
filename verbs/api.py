import random
from datetime import datetime

from ninja import NinjaAPI, Schema

from .ai.exercise_generation import ExerciseGenerator, UnsupportedExerciseTypeError
from .ai.feedback_generation import FeedbackGenerator
from .ai.llm_generation import LLMProviderError, LLMRateLimitedError
from .ai.llm_model import MODEL
from .models import Exercise, ExerciseAttempt, MultipleChoiceExercise
from .progress import compute_stats, get_recent_attempts

api = NinjaAPI()


class StatusOut(Schema):
    stub_mode: bool


@api.get("/status", response=StatusOut)
def get_status(request):
    return {"stub_mode": MODEL.is_stub}


class SessionRequest(Schema):
    difficulty: Exercise.Difficulty
    exercise_type: Exercise.ExerciseType


class MultipleChoiceExerciseOut(Schema):
    id: int
    difficulty: str
    exercise_type: str
    sentence_pre: str
    sentence_post: str
    # Shown next to the gap as a clue, e.g. "(go)" - matches the README's own
    # example format, and is essential in stub mode where the sentence itself
    # is generic and gives no hint which verb is being tested.
    base: str
    # Correct and incorrect choices shuffled together with no distinguishing
    # field name or fixed position, so the response doesn't reveal the answer.
    choices: list[str]

    @staticmethod
    def resolve_base(obj):
        return obj.verb_form.verb.base

    @staticmethod
    def resolve_choices(obj):
        choices = [
            obj.correct_choice.value,
            obj.incorrect_choice_1,
            obj.incorrect_choice_2,
            obj.incorrect_choice_3,
        ]
        random.shuffle(choices)
        return choices


class ErrorOut(Schema):
    detail: str


@api.post(
    "/session",
    response={200: MultipleChoiceExerciseOut, 422: ErrorOut, 429: ErrorOut, 502: ErrorOut},
)
def start_session(request, payload: SessionRequest):
    try:
        return ExerciseGenerator().generate(payload.exercise_type, payload.difficulty)
    except UnsupportedExerciseTypeError as error:
        return 422, {"detail": str(error)}
    except LLMRateLimitedError as error:
        return 429, {"detail": str(error)}
    except LLMProviderError as error:
        return 502, {"detail": str(error)}


class AttemptRequest(Schema):
    exercise_id: int
    answer: str


class AttemptOut(Schema):
    is_correct: bool
    correct_answer: str
    feedback: str | None = None


@api.post(
    "/attempt",
    response={200: AttemptOut, 404: ErrorOut, 429: ErrorOut, 502: ErrorOut},
)
def submit_attempt(request, payload: AttemptRequest):
    try:
        exercise = MultipleChoiceExercise.objects.select_related("correct_choice").get(
            id=payload.exercise_id
        )
    except MultipleChoiceExercise.DoesNotExist:
        return 404, {"detail": f"No exercise found with id {payload.exercise_id}"}

    correct_answer = exercise.correct_choice.value
    is_correct = payload.answer == correct_answer

    feedback = None
    if not is_correct:
        try:
            feedback = FeedbackGenerator().generate(exercise, payload.answer)
        except LLMRateLimitedError as error:
            return 429, {"detail": str(error)}
        except LLMProviderError as error:
            return 502, {"detail": str(error)}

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


class RecentAttemptOut(Schema):
    id: int
    timestamp: datetime
    base: str
    tense: str
    difficulty: str
    exercise_type: str
    answer: str
    is_correct: bool

    @staticmethod
    def resolve_base(obj):
        return obj.exercise.verb_form.verb.base

    @staticmethod
    def resolve_tense(obj):
        return obj.exercise.verb_form.get_type_display()

    @staticmethod
    def resolve_difficulty(obj):
        return obj.exercise.get_difficulty_display()

    @staticmethod
    def resolve_exercise_type(obj):
        return obj.exercise.get_exercise_type_display()


class StatCellOut(Schema):
    attempts: int
    correct: int
    success_rate: float | None


class StatRowOut(Schema):
    label: str
    easy: StatCellOut
    medium: StatCellOut
    hard: StatCellOut
    total: StatCellOut


class StatsOut(Schema):
    overall: StatRowOut
    by_tense: list[StatRowOut]
    by_exercise_type: list[StatRowOut]


class ProgressOut(Schema):
    recent_attempts: list[RecentAttemptOut]
    stats: StatsOut


@api.get("/progress", response=ProgressOut)
def get_progress(request):
    return {
        "recent_attempts": get_recent_attempts(),
        "stats": compute_stats(),
    }
