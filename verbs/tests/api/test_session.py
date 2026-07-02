import json

import pytest

from verbs.models import Exercise, MultipleChoiceExercise, Verb, VerbForm

from ..fakes import auth_error, rate_limit_error


@pytest.mark.django_db
def test_session_generates_deterministic_exercise_via_stub(client, stub_model):
    response = client.post(
        "/api/session",
        data=json.dumps({"difficulty": "easy", "exercise_type": "multiple_choice"}),
        content_type="application/json",
    )

    assert response.status_code == 200
    body = response.json()

    # Stub mode's easy difficulty always tests the first (lowest pk) common
    # past-simple verb form, via a fresh, deterministic cursor.
    expected_verb_form = (
        VerbForm.objects.filter(
            verb__rarity=Verb.Rarity.COMMON, type=VerbForm.Type.PAST_SIMPLE
        )
        .order_by("pk")
        .first()
    )
    expected_correct = expected_verb_form.variants.first().value
    # Incorrect choices: the next 3 past-simple forms (any rarity), continuing
    # that same cursor past the correct one.
    expected_incorrect = [
        verb_form.variants.first().value
        for verb_form in VerbForm.objects.filter(
            type=VerbForm.Type.PAST_SIMPLE, pk__gt=expected_verb_form.pk
        ).order_by("pk")[:3]
    ]

    assert body["difficulty"] == "easy"
    assert body["exercise_type"] == "multiple_choice"
    assert body["base"] == expected_verb_form.verb.base
    assert body["sentence_pre"] == "Last week I"
    assert body["sentence_post"] == "."
    assert set(body["choices"]) == {expected_correct, *expected_incorrect}
    assert len(body["choices"]) == 4

    exercise = MultipleChoiceExercise.objects.get(id=body["id"])
    assert exercise.correct_choice.value == expected_correct
    assert exercise.difficulty == Exercise.Difficulty.EASY


@pytest.mark.django_db
def test_session_with_unsupported_exercise_type_returns_422(client, stub_model):
    response = client.post(
        "/api/session",
        data=json.dumps({"difficulty": "easy", "exercise_type": "fill_blank"}),
        content_type="application/json",
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "Unsupported exercise type: fill_blank"}


@pytest.mark.django_db
def test_session_returns_429_when_rate_limited(client, install_fake_model):
    install_fake_model([rate_limit_error(retry_after=9)])

    response = client.post(
        "/api/session",
        data=json.dumps({"difficulty": "easy", "exercise_type": "multiple_choice"}),
        content_type="application/json",
    )

    assert response.status_code == 429
    assert response.json() == {
        "detail": "The AI provider is rate limited. Try again in 9 seconds."
    }


@pytest.mark.django_db
def test_session_returns_502_for_generic_provider_error(client, install_fake_model):
    install_fake_model([auth_error()])

    response = client.post(
        "/api/session",
        data=json.dumps({"difficulty": "easy", "exercise_type": "multiple_choice"}),
        content_type="application/json",
    )

    assert response.status_code == 502
    assert response.json() == {
        "detail": "There was an error contacting the AI service."
    }
