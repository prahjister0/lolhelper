"""
Thin wrapper around the Ollama REST API for structured JSON extraction.

Ollama must be running locally: `ollama serve`
Model must be pulled first: `ollama pull mistral:7b-instruct-q4_K_M`

The "format": "json" parameter constrains output to valid JSON tokens —
this is the primary reliability mechanism for extraction tasks.
"""
import json
import logging

import httpx

logger = logging.getLogger(__name__)

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "mistral:7b-instruct-q4_K_M"
DEFAULT_TIMEOUT = 180  # seconds — 7B model generating ~1024 tokens


def extract_json(prompt: str, model: str = DEFAULT_MODEL, retries: int = 2) -> dict:
    """
    Send a prompt to Ollama and return the parsed JSON response.
    Retries on JSONDecodeError up to `retries` times.
    Raises httpx.HTTPError on connection failure or RuntimeError on decode failure.
    """
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.1,
            "num_predict": 1024,
        },
    }

    for attempt in range(retries + 1):
        try:
            r = httpx.post(OLLAMA_URL, json=payload, timeout=DEFAULT_TIMEOUT)
            r.raise_for_status()
            raw = r.json()["response"]
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            if attempt == retries:
                logger.error("LLM returned invalid JSON after %d attempts: %s", retries + 1, raw[:200])
                raise RuntimeError(f"LLM JSON decode failed: {exc}") from exc
            logger.warning("JSON decode attempt %d failed, retrying...", attempt + 1)

    return {}


def is_ollama_running(model: str = DEFAULT_MODEL) -> bool:
    """Quick health check — returns False if Ollama is not reachable."""
    try:
        r = httpx.get("http://localhost:11434/api/tags", timeout=5)
        r.raise_for_status()
        tags = r.json().get("models", [])
        model_names = [m.get("name", "") for m in tags]
        return any(model in name for name in model_names)
    except Exception:
        return False
