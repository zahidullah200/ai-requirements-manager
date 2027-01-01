"""Send a prompt to the AI service chosen in the settings and return its text.

This is the only file that knows about Anthropic, OpenAI or Together AI. To add a
service, write a function that yields pieces of text and list it in PROVIDERS.
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass

import anthropic
import openai
from django.conf import settings

logger = logging.getLogger(__name__)

# Includes the hidden reasoning that current models do before they answer.
MAX_TOKENS = 32_000
TOGETHER_URL = "https://api.together.ai/v1"


class GenerationError(Exception):
    """The AI service failed or returned something unusable."""


class GeneratorNotConfigured(GenerationError):
    """The provider or its key is missing, or the service did not accept them."""


def request_completion(prompt):
    """Return the whole answer. Raises GenerationError with a message for the user."""
    provider = PROVIDERS.get(settings.AI_PROVIDER)
    if provider is None:
        raise GeneratorNotConfigured(f"Set AI_PROVIDER to one of: {', '.join(PROVIDERS)}.")
    key = getattr(settings, provider.key_setting)
    if not key:
        raise GeneratorNotConfigured(
            f"AI generation is not set up. Add {provider.key_setting} or turn on AI_DEMO_MODE."
        )

    deadline = time.monotonic() + settings.AI_TIMEOUT_SECONDS
    pieces = []
    try:
        for piece in provider.stream(prompt, key, getattr(settings, provider.model_setting)):
            pieces.append(piece)
            if time.monotonic() > deadline:
                raise GenerationError("The AI took too long to answer. Please try again.")
    except (anthropic.APIStatusError, openai.APIStatusError) as error:
        logger.exception("%s refused the request", settings.AI_PROVIDER)
        raise explain(error.status_code, provider) from error
    except (anthropic.APIError, openai.APIError) as error:
        logger.exception("The request to %s failed", settings.AI_PROVIDER)
        raise GenerationError("The AI service could not be reached. Please try again.") from error

    text = "".join(pieces)
    if not text.strip():
        raise GenerationError("The AI returned an empty answer. Please try again.")
    return text


def explain(status, provider):
    """Turn an HTTP status of the AI service into something the user can act on."""
    if status in (401, 403):
        return GeneratorNotConfigured(
            f"The AI service did not accept the key. Check {provider.key_setting}."
        )
    if status == 404:
        return GeneratorNotConfigured(
            f"The AI service does not offer this model. Check {provider.model_setting}."
        )
    if status in (402, 429):
        return GenerationError(
            "The AI account has no credit left or reached its limit. Check it, or try again later."
        )
    return GenerationError("The AI service could not answer. Please try again.")


# Each function below yields text as it arrives, because one long silent request is often cut
# off on the way. An empty piece only means that the model is still working.


def stream_anthropic(prompt, key, model):
    client = anthropic.Anthropic(api_key=key, **client_options())
    messages = [{"role": "user", "content": prompt}]
    with client.messages.stream(model=model, max_tokens=MAX_TOKENS, messages=messages) as stream:
        for event in stream:
            yield event.text if event.type == "text" else ""
        reason = stream.get_final_message().stop_reason
    if reason == "max_tokens":
        raise too_long()
    if reason == "refusal":
        raise declined()


def stream_openai(prompt, key, model):
    client = openai.OpenAI(api_key=key, **client_options())
    with client.responses.create(
        model=model, input=prompt, max_output_tokens=MAX_TOKENS, store=False, stream=True
    ) as stream:
        for event in stream:
            if event.type == "response.incomplete":
                details = event.response.incomplete_details
                if details and details.reason == "content_filter":
                    raise declined()
                raise too_long()
            if event.type == "response.failed":
                logger.error("OpenAI could not finish: %s", event.response.error)
                raise GenerationError("The AI service could not answer. Please try again.")
            if event.type == "response.refusal.delta":
                raise declined()
            yield event.delta if event.type == "response.output_text.delta" else ""


def stream_together(prompt, key, model):
    # Together AI accepts the same requests as OpenAI's older chat API.
    client = openai.OpenAI(api_key=key, base_url=TOGETHER_URL, **client_options())
    messages = [{"role": "user", "content": prompt}]
    with client.chat.completions.create(
        model=model, messages=messages, max_tokens=MAX_TOKENS, stream=True
    ) as stream:
        for chunk in stream:
            for choice in chunk.choices:
                if choice.finish_reason == "length":
                    raise too_long()
                yield choice.delta.content or ""


def client_options():
    # No automatic retries, so that one click is never more than one paid request.
    return {"timeout": settings.AI_TIMEOUT_SECONDS, "max_retries": 0}


def too_long():
    return GenerationError("The answer was too long and was cut off. Ask for less detail.")


def declined():
    return GenerationError("The AI declined this request. Change the description and try again.")


@dataclass(frozen=True)
class Provider:
    stream: Callable
    key_setting: str
    model_setting: str


PROVIDERS = {
    "anthropic": Provider(stream_anthropic, "ANTHROPIC_API_KEY", "ANTHROPIC_MODEL"),
    "openai": Provider(stream_openai, "OPENAI_API_KEY", "OPENAI_MODEL"),
    "together": Provider(stream_together, "TOGETHER_API_KEY", "TOGETHER_MODEL"),
}
