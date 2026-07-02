import json
from pathlib import Path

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
            response = conversation.prompt(prompt, schema=self.SCHEMA)
            try:
                return self._validate(response.text())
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
