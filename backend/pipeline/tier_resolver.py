"""
Resolves champion lists by tier or role by scraping the U.GG tier list.

Used by build_strategies.py --tier and --role flags.
Results are fetched fresh each run to reflect the current patch meta.
"""
from __future__ import annotations

import logging
from typing import Dict, List

from backend.pipeline.scraper_ugg import scrape_tier_list

logger = logging.getLogger(__name__)

ALL_ROLES = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]

# Normalise role aliases users might type
_ROLE_ALIASES = {
    "MID": "MIDDLE",
    "JG": "JUNGLE",
    "JGL": "JUNGLE",
    "JUNGLE": "JUNGLE",
    "BOT": "BOTTOM",
    "ADC": "BOTTOM",
    "SUP": "UTILITY",
    "SUPPORT": "UTILITY",
    "TOP": "TOP",
    "MIDDLE": "MIDDLE",
    "BOTTOM": "BOTTOM",
    "UTILITY": "UTILITY",
}


def normalise_role(role: str) -> str:
    return _ROLE_ALIASES.get(role.upper(), role.upper())


def get_champions_by_tier(tiers: list[str]) -> list[str]:
    """
    Return unique champion IDs that are in any of the given tier letters
    across all roles. Fetches live tier list from U.GG.

    tiers: e.g. ["S", "A"]
    """
    target_tiers = {t.upper() for t in tiers}
    seen: set[str] = set()
    champions: list[str] = []

    for role in ALL_ROLES:
        entries = scrape_tier_list(role)
        for entry in entries:
            champ = entry.get("champion", "")
            tier = entry.get("tier", "").upper()
            if tier in target_tiers and champ and champ not in seen:
                seen.add(champ)
                champions.append(champ)

    logger.info("Tier resolver: %d unique champions found for tiers %s", len(champions), tiers)
    return champions


def get_champions_by_role(roles: list[str]) -> Dict[str, List[str]]:
    """
    Return all champions for the given roles (any tier) grouped by role.
    Fetches live tier list from U.GG.

    Returns: {"TOP": ["Darius", "Garen", ...], "MID": [...], ...}
    """
    result: Dict[str, List[str]] = {}

    for role in roles:
        norm_role = normalise_role(role)
        entries = scrape_tier_list(norm_role)
        result[norm_role] = [e["champion"] for e in entries if e.get("champion")]

    return result


def get_primary_roles(champion_id: str, db=None) -> list[str]:
    """
    Return the primary roles for a champion.
    Checks DB champion tags first; falls back to ["MIDDLE"] as a generic default.
    """
    if db:
        try:
            from backend.db.models import Champion
            champ = db.query(Champion).filter_by(champion_id=champion_id).first()
            if champ and champ.tags:
                return _tags_to_roles(champ.tags)
        except Exception:
            pass
    return ["MIDDLE"]


def _tags_to_roles(tags: list[str]) -> list[str]:
    tag_set = set(tags)
    if "Marksman" in tag_set:
        return ["BOTTOM"]
    if "Tank" in tag_set and "Fighter" not in tag_set:
        return ["TOP", "UTILITY"]
    if "Support" in tag_set:
        return ["UTILITY"]
    if "Mage" in tag_set and "Assassin" not in tag_set:
        return ["MIDDLE"]
    if "Assassin" in tag_set:
        return ["MIDDLE", "JUNGLE"]
    if "Fighter" in tag_set:
        return ["TOP", "JUNGLE"]
    return ["MIDDLE"]
