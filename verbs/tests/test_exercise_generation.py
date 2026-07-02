import pytest

from verbs.ai.exercise_generation import ExerciseGenerator, MultipleChoiceExerciseSchema
from verbs.ai.llm_generation import LlmOutputValidationError


def _schema(incorrect_1, incorrect_2, incorrect_3, sentence_pre="I", sentence_post="."):
    return MultipleChoiceExerciseSchema(
        sentence_pre=sentence_pre,
        sentence_post=sentence_post,
        incorrect_choice_1=incorrect_1,
        incorrect_choice_2=incorrect_2,
        incorrect_choice_3=incorrect_3,
    )


@pytest.mark.parametrize(
    "correct_choice,alternative_variants,incorrect_choices,sentence_pre,sentence_post,expected_error",
    [
        ("went", (), ("goed", "gone", "going"), "I", ".", None),
        ("went", (), ("goed", "goed", "going"), "I", ".", "distinct"),  # incorrect choices repeat
        ("went", (), ("went", "gone", "going"), "I", ".", "distinct"),  # incorrect choice == correct
        ("went", (), ("goed", "gone", "went"), "I", ".", "distinct"),  # correct repeated in another slot
        # "shone"/"shined" are both valid past simple forms of "shine" - an
        # incorrect choice can't be another accepted variant of the answer.
        ("shone", ("shined",), ("shined", "goed", "going"), "I", ".", "other valid forms"),
        ("went", (), ("gone", "would have gone", "going"), "I", ".", "single lowercase word"),  # not a single word
        ("went", (), ("gone", "Went", "going"), "I", ".", "single lowercase word"),  # not lowercase
        ("re-prove", (), ("re-proved", "re-proven", "re-proves"), "I", ".", None),  # hyphenated forms allowed
        ("went", (), ("goed", "gone", "going"), "", ".", "must not be empty"),  # empty sentence_pre
        ("went", (), ("goed", "gone", "going"), "I", "   ", "must not be empty"),  # whitespace-only sentence_post
        ("went", (), ("goed", "gone", "going"), "Yesterday I went and", ".", "must not appear"),  # answer leaked in sentence_pre
        ("went", (), ("goed", "gone", "going"), "I", ", so Went home.", "must not appear"),  # answer leaked case-insensitively
    ],
)
def test_validate_extra(
    correct_choice, alternative_variants, incorrect_choices, sentence_pre, sentence_post, expected_error
):
    generator = ExerciseGenerator()
    generator._correct_choice = correct_choice
    generator._alternative_variants = set(alternative_variants)
    validated = _schema(*incorrect_choices, sentence_pre=sentence_pre, sentence_post=sentence_post)

    if expected_error is None:
        assert generator._validate_extra(validated) is validated
    else:
        with pytest.raises(LlmOutputValidationError, match=expected_error):
            generator._validate_extra(validated)
