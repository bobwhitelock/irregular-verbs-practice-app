import json
import math
import re
from pathlib import Path

import openai
from django.template import Context, Template
from pydantic import ValidationError as PydanticValidationError

from .llm_model import MODEL

PROMPTS_DIR = Path(__file__).parent / "prompts"


def render_prompt(filename, context):
    template = Template((PROMPTS_DIR / filename).read_text())
    return template.render(Context(context))


class ValidationError(Exception):
    """Base class for a failed step in the response validation sequence."""


class InvalidJSONError(ValidationError):
    pass


class SchemaValidationError(ValidationError):
    pass


class GenerationFailed(Exception):
    """The LLM still hadn't produced a valid response after all retries."""


class LLMProviderError(Exception):
    """The LLM provider itself failed (network, auth, rate limit, etc.)."""


class LLMRateLimitedError(LLMProviderError):
    def __init__(self, retry_after_seconds=None):
        self.retry_after_seconds = retry_after_seconds
        message = "The AI provider is rate limited."
        if retry_after_seconds is not None:
            message += f" Try again in {retry_after_seconds} seconds."
        super().__init__(message)


RETRY_AFTER_PATTERN = re.compile(r"retry in ([\d.]+)\s*s", re.IGNORECASE)


def _wrap_provider_error(error):
    # OpenAI-compatible providers (e.g. Groq) expose a structured HTTP
    # Retry-After header - more reliable than parsing message text.
    if isinstance(error, openai.RateLimitError):
        retry_after = error.response.headers.get("retry-after")
        return LLMRateLimitedError(
            retry_after_seconds=math.ceil(float(retry_after)) if retry_after else None
        )

    text = str(error)
    match = RETRY_AFTER_PATTERN.search(text)
    if match:
        return LLMRateLimitedError(retry_after_seconds=math.ceil(float(match.group(1))))
    if "quota" in text.lower() or "rate limit" in text.lower():
        return LLMRateLimitedError()
    return LLMProviderError("There was an error contacting the AI service.")


class LLMGenerator:
    MAX_ATTEMPTS = 3
    SCHEMA = None

    def __init__(self, model=None):
        self.model = model or MODEL

    def _generate_valid_response(self, prompt):
        # We do any retries within a conversation, so the model can see
        # previous attempts and build upon them.
        conversation = self.model.conversation()

        for attempt in range(1, self.MAX_ATTEMPTS + 1):
            try:
                # response.text() - not just .prompt() - is what actually
                # forces the (lazy) request to execute, so ModelError only
                # ever surfaces here, not from .prompt() itself.
                text = conversation.prompt(prompt, schema=self.SCHEMA).text()
            except openai.OpenAIError as error:
                # Not worth retrying - a rate limit or auth failure will just
                # fail the same way again, unlike an invalid-response retry.
                raise _wrap_provider_error(error) from error
            try:
                return self._validate(text)
            except ValidationError as error:
                if attempt == self.MAX_ATTEMPTS:
                    raise GenerationFailed(str(error)) from error
                prompt = (
                    f"That response was invalid: {error}\n\n"
                    "Please try again, returning valid JSON matching the schema."
                )

    def _validate(self, text):
        data = self._validate_is_json(text)
        validated = self._validate_matches_schema(data)
        return self._validate_extra(validated)

    def _validate_is_json(self, text):
        try:
            return json.loads(text)
        except json.JSONDecodeError as error:
            raise InvalidJSONError(str(error)) from error

    def _validate_matches_schema(self, data):
        try:
            return self.SCHEMA.model_validate(data)
        except PydanticValidationError as error:
            raise SchemaValidationError(str(error)) from error

    def _validate_extra(self, validated):
        """Hook for subclasses to add further validation steps."""
        return validated
