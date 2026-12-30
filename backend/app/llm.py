"""Every call to Gemini goes through this file, so fallback is written only once.

Order: the main model with every key (main key first), then the fallback model
with every key. A model and key that fail are rested for a while.
"""
import json
import logging
import time
from functools import lru_cache

import httpx2
from google import genai
from google.genai import errors, types

from app import config

log = logging.getLogger("llm")

RETRY_CODES = {401, 403, 429, 500, 502, 503, 504}   # worth trying another key
REST_SECONDS = 60
OVERLOAD_REST_SECONDS = 300                        # 503: overloads tend to last
TIMEOUT_MS = 30_000                                # give up on a stalled request
resting_until: dict[tuple[str, int], float] = {}    # (model, key position) -> time it can be used again


class LLMUnavailable(Exception):
    pass


@lru_cache
def client_for(key: str):
    return genai.Client(api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_MS))


def can_retry(error: errors.APIError) -> bool:
    return error.code in RETRY_CODES or (error.code == 400 and "API key" in str(error))


def with_fallback(call, models: tuple[str, ...], rounds: int = 2, wait_seconds: int = 3):
    """Run call(client, model) with the first model and key that work."""
    if not config.GEMINI_KEYS:
        raise LLMUnavailable("No Gemini API key. Add GEMINI_API_KEY to backend/.env")

    choices = [(model, i) for model in dict.fromkeys(models) for i in range(len(config.GEMINI_KEYS))]
    last_error = None
    for attempt in range(rounds):
        ready = [choice for choice in choices if resting_until.get(choice, 0) <= time.time()]
        for model, i in ready or choices:
            try:
                return call(client_for(config.GEMINI_KEYS[i]), model)
            except (errors.APIError, httpx2.TimeoutException) as error:
                if isinstance(error, errors.APIError) and not can_retry(error):
                    raise
                code = getattr(error, "code", "timeout")
                log.warning("Gemini key %d with %s failed with code %s", i + 1, model, code)
                rest = OVERLOAD_REST_SECONDS if code in (503, "timeout") else REST_SECONDS
                resting_until[(model, i)] = time.time() + rest
                last_error = code
        if attempt < rounds - 1:
            time.sleep(wait_seconds)
    raise LLMUnavailable(f"All Gemini keys and models failed. Last error code: {last_error}")


def ask(prompt: str, system: str, model: str = config.ANSWER_MODEL,
        fallback: str = config.ANSWER_FALLBACK_MODEL) -> str:
    """One complete text answer."""
    settings = types.GenerateContentConfig(system_instruction=system)
    response = with_fallback(
        lambda client, name: client.models.generate_content(model=name, contents=prompt, config=settings),
        (model, fallback),
    )
    return (response.text or "").strip()


def ask_json(prompt: str, system: str, model: str = config.ROUTER_MODEL,
             fallback: str = config.ROUTER_FALLBACK_MODEL) -> dict:
    """An answer that must be a JSON object. Returns {} if it cannot be read."""
    settings = types.GenerateContentConfig(system_instruction=system, response_mime_type="application/json")
    response = with_fallback(
        lambda client, name: client.models.generate_content(model=name, contents=prompt, config=settings),
        (model, fallback),
    )
    try:
        result = json.loads(response.text)
        return result if isinstance(result, dict) else {}
    except (TypeError, ValueError):
        return {}


def stream(prompt: str, system: str, model: str = config.ANSWER_MODEL,
           fallback: str = config.ANSWER_FALLBACK_MODEL):
    """Yield the answer piece by piece."""
    settings = types.GenerateContentConfig(system_instruction=system)

    def start(client, name):
        chunks = client.models.generate_content_stream(model=name, contents=prompt, config=settings)
        # Errors such as "limit reached" appear on the first piece, so read it
        # here, while we can still switch to another key or model.
        return next(chunks, None), chunks

    first, rest = with_fallback(start, (model, fallback))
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
        lambda client, name: client.models.embed_content(model=name, contents=contents, config=settings),
        (config.EMBEDDING_MODEL,),   # no fallback model: its vectors would not match the stored ones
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
