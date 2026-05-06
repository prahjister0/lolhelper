"""
Neural Text-to-Speech
======================
Uses Microsoft's Edge neural TTS voices (the same engine behind Edge browser's
"Read Aloud" feature).  Free, no API key, no account required.

Voice options — see all with:  python -m edge_tts --list-voices | grep en-US
Recommended gaming voices:
  en-US-GuyNeural       — male, clear and authoritative (default)
  en-US-AriaNeural      — female, natural and warm
  en-US-DavisNeural     — male, casual

Caching: last 128 unique texts are cached in memory.  Repeated alerts
(e.g. "Recall now") don't hit the network twice.

If edge-tts fails (offline, service down), the caller catches the exception
and the frontend falls back to the Web Speech API.
"""
import asyncio
import functools
import logging
import re
from collections import OrderedDict
from typing import Optional

logger = logging.getLogger(__name__)

# ── Configuration ─────────────────────────────────────────────────────────────
DEFAULT_VOICE = "en-US-GuyNeural"
DEFAULT_RATE  = "+5%"     # slightly brisk but still clear
DEFAULT_VOLUME = "+0%"

_CACHE_SIZE = 128


# ── Simple async LRU cache ────────────────────────────────────────────────────

class _AudioCache:
    def __init__(self, maxsize: int):
        self._store: OrderedDict[str, bytes] = OrderedDict()
        self._max = maxsize

    def get(self, key: str) -> Optional[bytes]:
        if key in self._store:
            self._store.move_to_end(key)
            return self._store[key]
        return None

    def put(self, key: str, value: bytes):
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = value
        if len(self._store) > self._max:
            self._store.popitem(last=False)


_cache = _AudioCache(_CACHE_SIZE)


# ── Text preprocessing ────────────────────────────────────────────────────────

def preprocess(text: str) -> str:
    """
    Clean up alert text so the neural voice reads it naturally.
    The voice handles most things fine; we just fix gaming-specific patterns.
    """
    # Punctuation / flow
    text = text.replace("—", ", ")          # em dash → brief pause
    text = text.replace(" — ", ", ")
    text = text.replace("!", ".")           # exclamation → firm period (less screechy)

    # Gaming shorthands
    text = re.sub(r"(\d+)/(\d+)/(\d+)", r"\1 \2 \3", text)   # KDA: 4/1/4 → 4 1 4
    text = re.sub(r"(\d+)/(\d+)\b",    r"\1 to \2",   text)   # 6/1 → 6 to 1
    text = re.sub(r"(\d+)×",           r"\1 times",   text)   # 3× → 3 times
    text = re.sub(r"\b(\d+)[,](\d{3})g\b", r"\1\2 gold", text)  # 3,000g → 3000 gold
    text = re.sub(r"\b(\d+)g\b",       r"\1 gold",    text)   # 800g → 800 gold
    text = text.replace("%", " percent")

    # Acronyms — space them so the voice says letters not a word
    text = re.sub(r"\bHP\b",  "H P",  text)
    text = re.sub(r"\bKDA\b", "K D A", text)
    text = re.sub(r"\bAP\b",  "A P",  text)
    text = re.sub(r"\bAD\b",  "A D",  text)
    text = re.sub(r"\bMR\b",  "M R",  text)
    text = re.sub(r"\bGW\b",  "grievous wounds", text)
    text = re.sub(r"\bQSS\b", "Q S S", text)

    # Strip leftover symbols
    text = re.sub(r"[▲●⚠⚔✓✕#]", "", text)

    # Collapse whitespace
    text = re.sub(r"\s{2,}", " ", text).strip()

    return text


# ── Audio generation ──────────────────────────────────────────────────────────

async def generate_audio(
    text: str,
    voice: str  = DEFAULT_VOICE,
    rate: str   = DEFAULT_RATE,
    volume: str = DEFAULT_VOLUME,
) -> bytes:
    """
    Generate MP3 audio for *text* using edge-tts.
    Returns raw MP3 bytes.  Raises on network failure.
    """
    clean = preprocess(text)
    cache_key = f"{voice}|{rate}|{clean}"

    cached = _cache.get(cache_key)
    if cached is not None:
        logger.debug(f"[TTS] Cache hit: {clean[:40]!r}")
        return cached

    logger.debug(f"[TTS] Generating: {clean[:60]!r}")

    try:
        import edge_tts
    except ImportError:
        raise RuntimeError("edge-tts not installed — run: pip install edge-tts")

    communicate = edge_tts.Communicate(clean, voice, rate=rate, volume=volume)

    chunks: list[bytes] = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            chunks.append(chunk["data"])

    audio = b"".join(chunks)
    if not audio:
        raise RuntimeError("edge-tts returned empty audio")

    _cache.put(cache_key, audio)
    return audio


# ── Available voices (for settings endpoint) ──────────────────────────────────

async def list_english_voices() -> list[dict]:
    """Return all en-US neural voices for a settings UI."""
    try:
        import edge_tts
        voices = await edge_tts.list_voices()
        return [
            {"name": v["Name"], "short": v["ShortName"], "gender": v["Gender"]}
            for v in voices
            if v.get("Locale", "").startswith("en-US")
               and "Neural" in v.get("Name", "")
        ]
    except Exception as e:
        logger.warning(f"[TTS] Could not list voices: {e}")
        return []
