"""
llm_client.py

Single Responsibility: send a prompt to the LLM (via OpenRouter) and return the answer.

Why OpenRouter:
OpenRouter exposes many different LLMs (OpenAI, Anthropic, Meta, etc.)
through a single OpenAI-compatible API. That means we can use the official
`openai` Python SDK, just pointed at OpenRouter's base URL, and swap models
by changing ONE environment variable (OPENROUTER_MODEL) - no code changes.
"""

from openai import OpenAI

from app.config import settings
from app.utils.exceptions import LLMGenerationError
from app.utils.logger import get_logger

logger = get_logger(__name__)

# One shared client instance, reused across requests instead of recreating
# it every time (creating a client is cheap, but this keeps things tidy).
_client = OpenAI(
    api_key=settings.OPENROUTER_API_KEY,
    base_url=settings.OPENROUTER_BASE_URL,
)


def generate_answer(prompt: str) -> str:
    """
    Send a prompt to the configured LLM and return its text answer.

    Input:  prompt - the full prompt built by llm/prompt_builder.py
    Output: the model's answer as a plain string

    Raises LLMGenerationError if the API call fails, so the API layer can
    return a clean error to the frontend instead of an unhandled crash.
    """
    try:
        response = _client.chat.completions.create(
            model=settings.OPENROUTER_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,  # low temperature keeps answers grounded and factual
        )
        answer = response.choices[0].message.content
        return answer.strip() if answer else ""

    except Exception as error:
        # We deliberately catch broadly here because the openai SDK can raise
        # several different exception types (connection errors, auth errors,
        # rate limits...). We just need to turn ANY of them into our own
        # domain exception so the API layer has one predictable error to handle.
        logger.error(f"LLM generation failed: {error}")
        raise LLMGenerationError(f"Failed to generate an answer from the LLM: {error}")
