import pytest

from verbs.ai.feedback_generation import FeedbackGenerator, FeedbackSchema
from verbs.ai.llm_generation import LlmOutputValidationError


@pytest.mark.parametrize(
    "feedback,valid",
    [
        ("One sentence.", True),
        ("One sentence. Two sentences.", True),
        ('"Haved" is wrong; the past tense is "had."', True),
        ("No period at end", False),
        ("lowercase start.", False),
        ("One. Two. Three.", False),
        ("Ends with exclamation!", False),
        ("", False),
    ],
)
def test_validate_extra_enforces_sentence_format(feedback, valid):
    generator = FeedbackGenerator()
    validated = FeedbackSchema(feedback=feedback)

    if valid:
        assert generator._validate_extra(validated) is validated
    else:
        with pytest.raises(LlmOutputValidationError):
            generator._validate_extra(validated)


def test_build_stub_response_extracts_correct_choice_from_prompt():
    prompt = "They were given the options:\n- went (correct)\n- goed\n"
    data = FeedbackSchema.build_stub_response(prompt, model=None)
    assert data == {"feedback": "The correct answer is went."}


def test_build_stub_response_falls_back_when_no_match():
    data = FeedbackSchema.build_stub_response("a prompt with no marker", model=None)
    assert data == {"feedback": "The correct answer is ____."}
