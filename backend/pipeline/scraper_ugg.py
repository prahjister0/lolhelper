"""
U.GG scraper — extracts structured build and matchup data.

U.GG embeds build data in a __NEXT_DATA__ JSON blob (server-side rendered).
No LLM needed — data is already structured.

Rate limit: 1 request per 3 seconds to avoid being blocked.
"""
from __future__ import annotations

import json
import logging
import time

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

# U.GG role slugs in their URL
_ROLE_SLUGS = {
    "TOP": "top",
    "JUNGLE": "jungle",
    "MIDDLE": "mid",
    "BOTTOM": "adc",
    "UTILITY": "support",
}

_REQUEST_DELAY = 3.0  # seconds between requests


def scrape_ugg_build(champion_id: str, role: str) -> dict:
    """
    Scrape U.GG build page for a champion/role combo.
    Returns a dict with win_rate, core_items, skill_order, runes, matchups.
    Returns {} on failure (caller should log and continue).
    """
    role_slug = _ROLE_SLUGS.get(role, role.lower())
    url = f"https://u.gg/lol/champions/{champion_id.lower()}/build/{role_slug}"

    try:
        time.sleep(_REQUEST_DELAY)
        r = httpx.get(url, headers=_HEADERS, timeout=30, follow_redirects=True)
        r.raise_for_status()
    except httpx.HTTPError as exc:
        logger.warning("U.GG request failed for %s %s: %s", champion_id, role, exc)
        return {}

    soup = BeautifulSoup(r.text, "lxml")
    script = soup.find("script", {"id": "__NEXT_DATA__"})
    if not script:
        logger.warning("U.GG: no __NEXT_DATA__ found for %s %s", champion_id, role)
        return {}

    try:
        data = json.loads(script.string)
    except json.JSONDecodeError:
        logger.warning("U.GG: failed to parse __NEXT_DATA__ JSON for %s", champion_id)
        return {}

    return _extract_ugg_data(data, champion_id, role)


def scrape_ugg_matchups(champion_id: str, role: str, top_n: int = 5) -> list[dict]:
    """
    Return top_n matchup entries for the champion from U.GG data.
    Each entry: {"enemy": str, "win_rate": float, "games": int}
    """
    raw = scrape_ugg_build(champion_id, role)
    return raw.get("matchups", [])[:top_n]


def _extract_ugg_data(data: dict, champion_id: str, role: str) -> dict:
    """Navigate the __NEXT_DATA__ structure to pull build fields."""
    try:
        # Try common U.GG data paths — structure shifts slightly per patch
        page_props = data.get("props", {}).get("pageProps", {})
        overview = (
            page_props.get("overview")
            or page_props.get("champData", {}).get("overview")
            or {}
        )

        # Core items
        item_builds = overview.get("recommendedItemBuilds") or []
        core_items = []
        if item_builds:
            first_build = item_builds[0] if isinstance(item_builds, list) else item_builds
            core_items = first_build.get("items", [])

        # Matchups
        raw_matchups = overview.get("matchups") or []
        matchups = []
        for m in raw_matchups[:10]:
            enemy = m.get("championId") or m.get("champion_id") or m.get("name")
            if enemy:
                matchups.append({
                    "enemy": str(enemy),
                    "win_rate": m.get("winRate") or m.get("win_rate"),
                    "games": m.get("matchCount") or m.get("games") or 0,
                })

        return {
            "win_rate": overview.get("winRate") or overview.get("win_rate"),
            "pick_rate": overview.get("pickRate") or overview.get("pick_rate"),
            "games": overview.get("matchCount") or overview.get("games"),
            "core_items": core_items,
            "skill_order": _extract_skill_order(overview),
            "runes": _extract_runes(overview),
            "matchups": matchups,
        }
    except Exception as exc:
        logger.warning("U.GG data extraction error for %s %s: %s", champion_id, role, exc)
        return {}


def _extract_skill_order(overview: dict) -> list[str]:
    skill_data = overview.get("skillOrder") or overview.get("skill_order") or {}
    if isinstance(skill_data, dict):
        return skill_data.get("highestCount") or skill_data.get("order") or []
    if isinstance(skill_data, list):
        return skill_data
    return []


def _extract_runes(overview: dict) -> dict:
    runes = overview.get("runes") or overview.get("perks") or {}
    return runes if isinstance(runes, dict) else {}


def scrape_tier_list(role: str) -> list[dict]:
    """
    Scrape U.GG tier list page for a role.
    Returns a list of {"champion": str, "tier": str} sorted by tier.
    """
    role_slug = _ROLE_SLUGS.get(role, role.lower())
    url = f"https://u.gg/lol/tier-list/{role_slug}"

    try:
        time.sleep(_REQUEST_DELAY)
        r = httpx.get(url, headers=_HEADERS, timeout=30, follow_redirects=True)
        r.raise_for_status()
    except httpx.HTTPError as exc:
        logger.warning("U.GG tier list failed for %s: %s", role, exc)
        return []

    soup = BeautifulSoup(r.text, "lxml")
    script = soup.find("script", {"id": "__NEXT_DATA__"})
    if not script:
        return []

    try:
        data = json.loads(script.string)
    except json.JSONDecodeError:
        return []

    return _extract_tier_list(data)


def _extract_tier_list(data: dict) -> list[dict]:
    try:
        page_props = data.get("props", {}).get("pageProps", {})
        # Try various possible keys
        tier_data = (
            page_props.get("tierListItems")
            or page_props.get("champData")
            or page_props.get("champions")
            or []
        )
        results = []
        for entry in tier_data:
            champ = entry.get("championId") or entry.get("champion_id") or entry.get("name")
            tier = entry.get("tier") or entry.get("tierRating") or "C"
            if champ:
                results.append({"champion": str(champ), "tier": str(tier).upper()})
        return results
    except Exception:
        return []
