from ninja import NinjaAPI, Schema

from .exercise_generation import ExerciseGenerator, UnsupportedExerciseTypeError
from .models import Exercise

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
    incorrect_choice_1: str
    incorrect_choice_2: str
    incorrect_choice_3: str


class ErrorOut(Schema):
    detail: str


@api.post("/session", response={200: MultipleChoiceExerciseOut, 422: ErrorOut})
def start_session(request, payload: SessionRequest):
    try:
        return ExerciseGenerator().generate(payload.exercise_type, payload.difficulty)
    except UnsupportedExerciseTypeError as error:
        return 422, {"detail": str(error)}
