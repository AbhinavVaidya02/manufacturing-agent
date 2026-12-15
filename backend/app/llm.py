"""Every call to Gemini goes through this file, so key fallback is written only once.

Order: main key first, then the fallback keys. A key that hits a limit is rested
for a minute and the next key is tried.
"""
import json
import logging
import time
from functools import lru_cache

from google import genai
from google.genai import errors, types

from app import config

log = logging.getLogger("llm")

RETRY_CODES = {401, 403, 429, 500, 502, 503, 504}   # worth trying another key
REST_SECONDS = 60
resting_until: dict[int, float] = {}                # key position -> time it can be used again


class LLMUnavailable(Exception):
    pass


@lru_cache
def client_for(key: str):
    return genai.Client(api_key=key)


def can_retry(error: errors.APIError) -> bool:
    return error.code in RETRY_CODES or (error.code == 400 and "API key" in str(error))


def with_fallback(call, rounds: int = 2, wait_seconds: int = 20):
    """Run call(client) with the first key that works."""
    if not config.GEMINI_KEYS:
        raise LLMUnavailable("No Gemini API key. Add GEMINI_API_KEY to backend/.env")

    last_error = None
    for attempt in range(rounds):
        positions = range(len(config.GEMINI_KEYS))
        ready = [i for i in positions if resting_until.get(i, 0) <= time.time()]
        for i in ready or positions:
            try:
                return call(client_for(config.GEMINI_KEYS[i]))
            except errors.APIError as error:
                if not can_retry(error):
                    raise
                log.warning("Gemini key %d failed with code %s", i + 1, error.code)
                resting_until[i] = time.time() + REST_SECONDS
                last_error = error
        if attempt < rounds - 1:
            time.sleep(wait_seconds)
    raise LLMUnavailable(f"All Gemini keys failed. Last error code: {last_error.code}")


def ask(prompt: str, system: str, model: str = config.ANSWER_MODEL) -> str:
    """One complete text answer."""
    settings = types.GenerateContentConfig(system_instruction=system)
    response = with_fallback(
        lambda client: client.models.generate_content(model=model, contents=prompt, config=settings)
    )
    return (response.text or "").strip()


def ask_json(prompt: str, system: str, model: str = config.ROUTER_MODEL) -> dict:
    """An answer that must be a JSON object. Returns {} if it cannot be read."""
    settings = types.GenerateContentConfig(system_instruction=system, response_mime_type="application/json")
    response = with_fallback(
        lambda client: client.models.generate_content(model=model, contents=prompt, config=settings)
    )
    try:
        result = json.loads(response.text)
        return result if isinstance(result, dict) else {}
    except (TypeError, ValueError):
        return {}


def stream(prompt: str, system: str, model: str = config.ANSWER_MODEL):
    """Yield the answer piece by piece."""
    settings = types.GenerateContentConfig(system_instruction=system)

    def start(client):
        chunks = client.models.generate_content_stream(model=model, contents=prompt, config=settings)
        # Errors such as "limit reached" appear on the first piece, so read it
        # here, while we can still switch to another key.
        return next(chunks, None), chunks

    first, rest = with_fallback(start)
    if first is not None and first.text:
        yield first.text
    for chunk in rest:
        if chunk.text:
            yield chunk.text


def embed(texts: list[str]) -> list[list[float]]:
    """Turn texts into vectors. Each text must already have its task prefix."""
    settings = types.EmbedContentConfig(output_dimensionality=config.EMBEDDING_SIZE)
    # One Content object per text, so we get one vector per text.
    contents = [types.Content(parts=[types.Part(text=text)]) for text in texts]
    response = with_fallback(
        lambda client: client.models.embed_content(model=config.EMBEDDING_MODEL, contents=contents, config=settings),
        rounds=4, wait_seconds=30,
    )
    if len(response.embeddings) != len(texts):
        raise LLMUnavailable("The embedding model returned the wrong number of vectors")
    return [item.values for item in response.embeddings]


# gemini-embedding-2 is told the task through the text itself.
def query_text(question: str) -> str:
    return f"task: search result | query: {question}"


def document_text(title: str, text: str) -> str:
    return f"title: {title} | text: {text}"
