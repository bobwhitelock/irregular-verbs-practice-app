import pytest
from pydantic import BaseModel

from verbs.ai.llm_generator import (
    LLMGenerationFailed,
    LLMGenerator,
    LLMProviderError,
    LLMRateLimitedError,
)

from ..fakes import FakeModel, auth_error, rate_limit_error


class FakeSchema(BaseModel):
    value: str


class FakeGenerator(LLMGenerator):
    SCHEMA = FakeSchema

    def generate(self, prompt):
        return self._generate_valid_response(prompt)


@pytest.mark.parametrize(
    "error,expected_type,expected_message,expected_retry_after",
    [
        (
            rate_limit_error(retry_after=17),
            LLMRateLimitedError,
            "The AI provider is rate limited. Try again in 17 seconds.",
            17,
        ),
        (
            rate_limit_error(),
            LLMRateLimitedError,
            "The AI provider is rate limited.",
            None,
        ),
        (
            auth_error(),
            LLMProviderError,
            "There was an error contacting the AI service.",
            None,
        ),
    ],
)
def test_provider_errors_are_wrapped_and_not_retried(
    error, expected_type, expected_message, expected_retry_after
):
    model = FakeModel([error])
    generator = FakeGenerator(model=model)

    with pytest.raises(expected_type) as exc_info:
        generator.generate("prompt")

    assert str(exc_info.value) == expected_message
    if expected_type is LLMRateLimitedError:
        assert exc_info.value.retry_after_seconds == expected_retry_after
    # Not worth retrying a rate limit/auth failure - assert it didn't.
    assert model.conversation_obj.call_count == 1


def test_succeeds_first_try_with_valid_response():
    model = FakeModel(['{"value": "ok"}'])
    result = FakeGenerator(model=model).generate("prompt")
    assert result.value == "ok"
    assert model.conversation_obj.call_count == 1


def test_retries_after_invalid_json_then_succeeds():
    model = FakeModel(["not json", '{"value": "ok"}'])
    result = FakeGenerator(model=model).generate("prompt")
    assert result.value == "ok"
    assert model.conversation_obj.call_count == 2


def test_retries_after_schema_mismatch_then_succeeds():
    model = FakeModel(['{"wrong_field": "x"}', '{"value": "ok"}'])
    result = FakeGenerator(model=model).generate("prompt")
    assert result.value == "ok"
    assert model.conversation_obj.call_count == 2


def test_raises_generation_failed_after_exhausting_retries():
    model = FakeModel(["not json", "still not json", "nope"])
    generator = FakeGenerator(model=model)
    with pytest.raises(LLMGenerationFailed):
        generator.generate("prompt")
    assert model.conversation_obj.call_count == FakeGenerator.MAX_ATTEMPTS
