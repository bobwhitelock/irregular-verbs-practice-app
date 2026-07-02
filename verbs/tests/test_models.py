import pytest

from verbs.models import Exercise


@pytest.mark.django_db
def test_bare_exercise_cannot_be_saved_directly():
    exercise = Exercise(verb_form_id=1, difficulty=Exercise.Difficulty.EASY)
    with pytest.raises(TypeError):
        exercise.save()
