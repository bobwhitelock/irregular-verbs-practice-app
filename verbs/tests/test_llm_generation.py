import pytest
from pydantic import BaseModel

from verbs.ai.llm_generation import (
    GenerationFailed,
    LLMGenerator,
    LLMProviderError,
    LLMRateLimitedError,
    _wrap_provider_error,
)

from .fakes import FakeModel, auth_error, rate_limit_error


class _Schema(BaseModel):
    value: str


class _Generator(LLMGenerator):
    SCHEMA = _Schema


def test_wrap_provider_error_extracts_retry_after_header():
    wrapped = _wrap_provider_error(rate_limit_error(retry_after=17))
    assert isinstance(wrapped, LLMRateLimitedError)
    assert wrapped.retry_after_seconds == 17
    assert str(wrapped) == "The AI provider is rate limited. Try again in 17 seconds."


def test_wrap_provider_error_without_retry_after_header():
    wrapped = _wrap_provider_error(rate_limit_error())
    assert isinstance(wrapped, LLMRateLimitedError)
    assert wrapped.retry_after_seconds is None
    assert str(wrapped) == "The AI provider is rate limited."


def test_wrap_provider_error_generic_error():
    wrapped = _wrap_provider_error(auth_error())
    assert isinstance(wrapped, LLMProviderError)
    assert not isinstance(wrapped, LLMRateLimitedError)
    assert str(wrapped) == "There was an error contacting the AI service."


def test_succeeds_first_try_with_valid_response():
    model = FakeModel(['{"value": "ok"}'])
    result = _Generator(model=model)._generate_valid_response("prompt")
    assert result.value == "ok"
    assert model.conversation_obj.call_count == 1


def test_retries_after_invalid_json_then_succeeds():
    model = FakeModel(["not json", '{"value": "ok"}'])
    result = _Generator(model=model)._generate_valid_response("prompt")
    assert result.value == "ok"
    assert model.conversation_obj.call_count == 2


def test_retries_after_schema_mismatch_then_succeeds():
    model = FakeModel(['{"wrong_field": "x"}', '{"value": "ok"}'])
    result = _Generator(model=model)._generate_valid_response("prompt")
    assert result.value == "ok"
    assert model.conversation_obj.call_count == 2


def test_raises_generation_failed_after_exhausting_retries():
    model = FakeModel(["not json", "still not json", "nope"])
    generator = _Generator(model=model)
    with pytest.raises(GenerationFailed):
        generator._generate_valid_response("prompt")
    assert model.conversation_obj.call_count == _Generator.MAX_ATTEMPTS


def test_provider_error_raised_immediately_without_retrying():
    model = FakeModel([rate_limit_error(retry_after=5)])
    generator = _Generator(model=model)
    with pytest.raises(LLMRateLimitedError) as exc_info:
        generator._generate_valid_response("prompt")
    assert exc_info.value.retry_after_seconds == 5
    # Not worth retrying a rate limit/auth failure - assert it didn't.
    assert model.conversation_obj.call_count == 1
