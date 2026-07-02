import random

from ninja import NinjaAPI, Schema

from .ai.exercise_generation import ExerciseGenerator, UnsupportedExerciseTypeError
from .ai.feedback_generation import FeedbackGenerator
from .models import Exercise, ExerciseAttempt, MultipleChoiceExercise

api = NinjaAPI()


class SessionRequest(Schema):
    difficulty: Exercise.Difficulty
    exercise_type: Exercise.ExerciseType


class MultipleChoiceExerciseOut(Schema):
    id: int
    difficulty: str
    exercise_type: str
    sentence_pre: str
    sentence_post: str
    # Correct and incorrect choices shuffled together with no distinguishing
    # field name or fixed position, so the response doesn't reveal the answer.
    choices: list[str]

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


@api.post("/session", response={200: MultipleChoiceExerciseOut, 422: ErrorOut})
def start_session(request, payload: SessionRequest):
    try:
        return ExerciseGenerator().generate(payload.exercise_type, payload.difficulty)
    except UnsupportedExerciseTypeError as error:
        return 422, {"detail": str(error)}


class AttemptRequest(Schema):
    exercise_id: int
    answer: str


class AttemptOut(Schema):
    is_correct: bool
    correct_answer: str
    feedback: str | None = None


@api.post("/attempt", response={200: AttemptOut, 404: ErrorOut})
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
        feedback = FeedbackGenerator().generate(exercise, payload.answer)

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
