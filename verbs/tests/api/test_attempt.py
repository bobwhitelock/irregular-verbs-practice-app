import json

import pytest

from verbs.models import ExerciseAttempt, MultipleChoiceExercise

from ..fakes import auth_error, rate_limit_error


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


@pytest.mark.django_db
def test_attempt_returns_404_for_missing_exercise(client):
    response = client.post(
        "/api/attempt",
        data=json.dumps({"exercise_id": 999999, "answer": "whatever"}),
        content_type="application/json",
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "No exercise found with id 999999"}


@pytest.mark.django_db
def test_attempt_returns_429_when_feedback_generation_is_rate_limited(
    client, stub_model, install_fake_model
):
    exercise = _generate_exercise(client)
    wrong_answer = exercise.incorrect_choice_1

    install_fake_model([rate_limit_error(retry_after=3)])

    response = client.post(
        "/api/attempt",
        data=json.dumps({"exercise_id": exercise.id, "answer": wrong_answer}),
        content_type="application/json",
    )

    assert response.status_code == 429
    assert response.json() == {
        "detail": "The AI provider is rate limited. Try again in 3 seconds."
    }
    # Nothing should be persisted if feedback generation failed.
    assert not ExerciseAttempt.objects.filter(exercise=exercise).exists()


@pytest.mark.django_db
def test_attempt_returns_502_for_generic_provider_error(
    client, stub_model, install_fake_model
):
    exercise = _generate_exercise(client)
    wrong_answer = exercise.incorrect_choice_1

    install_fake_model([auth_error()])

    response = client.post(
        "/api/attempt",
        data=json.dumps({"exercise_id": exercise.id, "answer": wrong_answer}),
        content_type="application/json",
    )

    assert response.status_code == 502
    assert response.json() == {"detail": "There was an error contacting the AI service."}
    assert not ExerciseAttempt.objects.filter(exercise=exercise).exists()
