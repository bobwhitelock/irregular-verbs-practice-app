import httpx
import openai


def rate_limit_error(retry_after=None):
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    headers = {"retry-after": str(retry_after)} if retry_after is not None else {}
    response = httpx.Response(429, headers=headers, request=request)
    return openai.RateLimitError("Rate limit reached", response=response, body=None)


def auth_error():
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    response = httpx.Response(401, request=request)
    return openai.AuthenticationError("Invalid API key", response=response, body=None)


class FakeResponse:
    def __init__(self, text):
        self._text = text

    def text(self):
        return self._text


class FakeConversation:
    """Returns/raises a fixed, scripted sequence of responses - one per
    call to prompt() - for testing LLMGenerator's retry and error-handling
    behavior without a real model."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.call_count = 0

    def prompt(self, prompt, schema=None, **kwargs):
        self.call_count += 1
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return FakeResponse(response)


class FakeModel:
    """Minimal model exposing just conversation() with scripted responses,
    for testing LLMGenerator's retry/validation/error-handling in isolation
    from verb/form selection (which real generators also depend on)."""

    def __init__(self, responses):
        self.conversation_obj = FakeConversation(responses)

    def conversation(self):
        return self.conversation_obj
