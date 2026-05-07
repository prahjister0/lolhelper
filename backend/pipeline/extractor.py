"""
LLM prompt templates and structured extraction logic.

All extraction calls use Ollama JSON mode (temperature=0.1) for deterministic output.
Prose sources (Mobafire, Reddit) go through the LLM.
Structured sources (U.GG __NEXT_DATA__ JSON) are direct-parsed without LLM.
"""
from __future__ import annotations

import logging
from typing import Optional

from backend.pipeline.llm_client import extract_json

logger = logging.getLogger(__name__)

_STRATEGY_PROMPT = """\
You are a League of Legends analyst. Extract structured strategy data from the guide text below.

Champion: {champion}
Role: {role}
Source text:
---
{text}
---

Return exactly this JSON object. Use null for any field you cannot find in the text.
Keep each string under 20 words. Do not invent information not present in the text.

{{
  "playstyle_summary": null,
  "early_game_plan": null,
  "mid_game_plan": null,
  "late_game_plan": null,
  "win_condition": null,
  "ability_priority": null,
  "avoid_tips": null,
  "keystone_note": null,
  "powerspikes": []
}}

For "ability_priority" use format like "R > Q > E > W" or null.
For "powerspikes" use: [{{"timing": "...", "note": "..."}}] or [].
Return only the JSON object."""


_MATCHUP_PROMPT = """\
You are a League of Legends analyst. Extract matchup-specific strategy from the text below.

Champion: {champion}
Enemy: {enemy}
Role: {role}
Source text:
---
{text}
---

Return exactly this JSON object. Use null for fields not mentioned in the text.
Keep each string under 20 words.

{{
  "difficulty": null,
  "early_game_tip": null,
  "trading_pattern": null,
  "powerspike_timing": null,
  "key_counters": [],
  "item_spike_note": null
}}

For "difficulty" use one of: "easy", "medium", "hard", or null.
For "key_counters" use a list of short actionable tips, or [].
Return only the JSON object."""


def extract_champion_strategy(
    champion: str, role: str, text: str
) -> dict:
    """
    Run LLM extraction for a champion-level strategy from prose text.
    Returns a dict with strategy fields (nulls for missing data).
    """
    prompt = _STRATEGY_PROMPT.format(champion=champion, role=role, text=text[:3000])
    try:
        result = extract_json(prompt)
        result["confidence_score"] = _score_confidence(result)
        return result
    except Exception as exc:
        logger.error("Strategy extraction failed for %s %s: %s", champion, role, exc)
        return {}


def extract_matchup_strategy(
    champion: str, enemy: str, role: str, text: str
) -> dict:
    """
    Run LLM extraction for a specific champion vs enemy matchup from prose text.
    Returns a dict with matchup fields (nulls for missing data).
    """
    prompt = _MATCHUP_PROMPT.format(
        champion=champion, enemy=enemy, role=role, text=text[:2000]
    )
    try:
        return extract_json(prompt)
    except Exception as exc:
        logger.error("Matchup extraction failed for %s vs %s: %s", champion, enemy, exc)
        return {}


def parse_ugg_data(raw: dict, champion: str, role: str) -> dict:
    """
    Direct-parse U.GG structured data without LLM.
    Returns a dict suitable for upserting into the builds table.
    """
    try:
        return {
            "win_rate": raw.get("win_rate"),
            "pick_rate": raw.get("pick_rate"),
            "games_analyzed": raw.get("games"),
            "item_build": _flatten_item_ids(raw.get("core_items", [])),
            "skill_order": raw.get("skill_order", []),
            "runes": raw.get("runes"),
            "source": "ugg",
        }
    except Exception as exc:
        logger.warning("U.GG parse failed for %s %s: %s", champion, role, exc)
        return {}


def _flatten_item_ids(items: list) -> list[int]:
    """U.GG item entries may be dicts or plain ints — normalise to int list."""
    result = []
    for item in items:
        if isinstance(item, int):
            result.append(item)
        elif isinstance(item, dict):
            item_id = item.get("itemId") or item.get("id") or item.get("item_id")
            if item_id:
                result.append(int(item_id))
    return result


def _score_confidence(result: dict) -> float:
    """
    Heuristic confidence 0.0-1.0 based on how many key fields were extracted.
    """
    key_fields = [
        "playstyle_summary", "early_game_plan", "mid_game_plan",
        "late_game_plan", "win_condition"
    ]
    filled = sum(1 for f in key_fields if result.get(f))
    return round(filled / len(key_fields), 2)
