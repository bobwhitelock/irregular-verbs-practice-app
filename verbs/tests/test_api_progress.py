import pytest

from verbs.models import (
    Exercise,
    ExerciseAttempt,
    MultipleChoiceExercise,
    Verb,
    VerbForm,
    VerbFormVariant,
)


def _make_exercise(difficulty, verb_form, variant):
    return MultipleChoiceExercise.objects.create(
        verb_form=verb_form,
        difficulty=difficulty,
        correct_choice=variant,
        sentence_pre="I",
        sentence_post=".",
        incorrect_choice_1="a",
        incorrect_choice_2="b",
        incorrect_choice_3="c",
    )


@pytest.fixture
def seeded_attempts(db):
    verb = Verb.objects.create(base="go", rarity=Verb.Rarity.COMMON)
    past_simple = VerbForm.objects.create(verb=verb, type=VerbForm.Type.PAST_SIMPLE)
    variant = VerbFormVariant.objects.create(verb_form=past_simple, value="went")

    easy_correct = _make_exercise(Exercise.Difficulty.EASY, past_simple, variant)
    easy_incorrect = _make_exercise(Exercise.Difficulty.EASY, past_simple, variant)
    medium_incorrect = _make_exercise(Exercise.Difficulty.MEDIUM, past_simple, variant)

    return [
        ExerciseAttempt.objects.create(exercise=easy_correct, answer="went", is_correct=True),
        ExerciseAttempt.objects.create(exercise=easy_incorrect, answer="goed", is_correct=False),
        ExerciseAttempt.objects.create(
            exercise=medium_incorrect, answer="goed", is_correct=False
        ),
    ]


def _cell(attempts, correct, rate):
    return {"attempts": attempts, "correct": correct, "success_rate": rate}


@pytest.mark.django_db
def test_progress_reflects_seeded_data(client, seeded_attempts):
    response = client.get("/api/progress")

    assert response.status_code == 200
    body = response.json()

    assert len(body["recent_attempts"]) == 3
    assert {a["id"] for a in body["recent_attempts"]} == {a.id for a in seeded_attempts}

    overall = body["stats"]["overall"]
    assert overall["easy"] == _cell(2, 1, 50.0)
    assert overall["medium"] == _cell(1, 0, 0.0)
    assert overall["hard"] == _cell(0, 0, None)
    assert overall["total"] == _cell(3, 1, 33.3)

    by_tense = {row["label"]: row for row in body["stats"]["by_tense"]}
    assert by_tense["Past simple"]["total"] == _cell(3, 1, 33.3)
    assert by_tense["Gerund"]["total"] == _cell(0, 0, None)

    by_exercise_type = body["stats"]["by_exercise_type"]
    assert len(by_exercise_type) == 1
    assert by_exercise_type[0]["label"] == "Multiple choice"
    assert by_exercise_type[0]["total"] == _cell(3, 1, 33.3)
