import json

import pytest

from verbs.models import ExerciseAttempt, MultipleChoiceExercise


def _generate_exercise(client):
    response = client.post(
        "/api/session",
        data=json.dumps({"difficulty": "easy", "exercise_type": "multiple_choice"}),
        content_type="application/json",
    )
    return MultipleChoiceExercise.objects.get(id=response.json()["id"])


@pytest.mark.django_db
def test_attempt_with_correct_answer_saves_and_returns_correct(client, stub_model):
    exercise = _generate_exercise(client)
    correct_answer = exercise.correct_choice.value

    response = client.post(
        "/api/attempt",
        data=json.dumps({"exercise_id": exercise.id, "answer": correct_answer}),
        content_type="application/json",
    )

    assert response.status_code == 200
    assert response.json() == {
        "is_correct": True,
        "correct_answer": correct_answer,
        "feedback": None,
    }

    attempt = ExerciseAttempt.objects.get(exercise=exercise)
    assert attempt.answer == correct_answer
    assert attempt.is_correct is True
    assert attempt.ai_feedback is None


@pytest.mark.django_db
def test_attempt_with_incorrect_answer_saves_and_returns_feedback(client, stub_model):
    exercise = _generate_exercise(client)
    correct_answer = exercise.correct_choice.value
    wrong_answer = exercise.incorrect_choice_1

    response = client.post(
        "/api/attempt",
        data=json.dumps({"exercise_id": exercise.id, "answer": wrong_answer}),
        content_type="application/json",
    )

    assert response.status_code == 200
    # Stub feedback is deterministic - see FeedbackSchema.build_stub_response.
    expected_feedback = f"The correct answer is {correct_answer}."
    assert response.json() == {
        "is_correct": False,
        "correct_answer": correct_answer,
        "feedback": expected_feedback,
    }

    attempt = ExerciseAttempt.objects.get(exercise=exercise)
    assert attempt.answer == wrong_answer
    assert attempt.is_correct is False
    assert attempt.ai_feedback == expected_feedback
