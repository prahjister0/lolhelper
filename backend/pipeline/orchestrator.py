"""
Per-champion pipeline: scrape all sources → extract with LLM → store in DB.

Called by build_strategies.py for each champion to process.
Handles caching (skip re-scraping), rate limiting, and partial failures gracefully.
"""
from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy.orm import Session

from backend.pipeline import extractor, storage
from backend.pipeline.scraper_mobafire import scrape_mobafire
from backend.pipeline.scraper_reddit import scrape_reddit_tips
from backend.pipeline.scraper_ugg import scrape_ugg_build, scrape_ugg_matchups
from backend.pipeline.tier_resolver import get_primary_roles

logger = logging.getLogger(__name__)

# Sources that require LLM extraction (prose text)
_PROSE_SOURCES = {"mobafire", "reddit"}


class StrategyPipeline:
    def __init__(self, db: Session, patch: str, dry_run: bool = False):
        self.db = db
        self.patch = patch
        self.dry_run = dry_run

    def run_champion(self, champion_id: str, roles: Optional[list[str]] = None) -> dict:
        """
        Run the full pipeline for one champion across the given roles.
        Returns {"champion": str, "errors": [...]}.
        """
        if roles is None:
            roles = get_primary_roles(champion_id, self.db)

        errors = []
        for role in roles:
            try:
                self._process_role(champion_id, role)
            except Exception as exc:
                logger.error("Pipeline error for %s %s: %s", champion_id, role, exc)
                errors.append({"role": role, "error": str(exc)})

        return {"champion": champion_id, "errors": errors}

    def _process_role(self, champion_id: str, role: str) -> None:
        logger.info("Processing %s %s...", champion_id, role)

        # ── U.GG (structured — no LLM) ───────────────────────────────────────
        ugg_cached = storage.get_cached_scrape(self.db, champion_id, "ugg", self.patch)
        if ugg_cached:
            import json
            try:
                ugg_data = json.loads(ugg_cached)
            except Exception:
                ugg_data = {}
        else:
            ugg_data = scrape_ugg_build(champion_id, role)
            if ugg_data:
                storage.save_scrape_cache(
                    self.db, champion_id, "ugg",
                    f"https://u.gg/lol/champions/{champion_id.lower()}/build",
                    __import__("json").dumps(ugg_data),
                    self.patch,
                )

        if ugg_data and not self.dry_run:
            storage.upsert_build_from_ugg(self.db, champion_id, role, self.patch, ugg_data)

            # Top matchups from U.GG — store win rate stats even without prose tips
            for matchup in ugg_data.get("matchups", [])[:5]:
                enemy = matchup.get("enemy")
                if enemy:
                    storage.upsert_matchup_strategy(
                        self.db, champion_id, enemy, role, self.patch, "ugg",
                        data={},  # no prose yet
                        win_rate=matchup.get("win_rate"),
                        games_analyzed=matchup.get("games"),
                    )

        # ── Mobafire (prose → LLM) ────────────────────────────────────────────
        self._process_prose_source(
            champion_id, role,
            source="mobafire",
            fetch_fn=lambda: scrape_mobafire(champion_id),
            url=f"https://www.mobafire.com/league-of-legends/{champion_id.lower()}-guide",
        )

        # ── Reddit (prose → LLM) ──────────────────────────────────────────────
        self._process_prose_source(
            champion_id, role,
            source="reddit",
            fetch_fn=lambda: scrape_reddit_tips(champion_id),
            url=f"https://www.reddit.com/r/summonerschool/search?q={champion_id}+guide",
        )

        # ── Matchup tips for top enemies (prose sources, if we have text) ─────
        if ugg_data and not self.dry_run:
            top_enemies = [m["enemy"] for m in ugg_data.get("matchups", [])[:3] if m.get("enemy")]
            self._process_matchup_tips(champion_id, role, top_enemies)

    def _process_prose_source(
        self, champion_id: str, role: str, source: str, fetch_fn, url: str
    ) -> None:
        # Check cache first
        text = storage.get_cached_scrape(self.db, champion_id, source, self.patch)

        if not text:
            text = fetch_fn()
            if text:
                storage.save_scrape_cache(self.db, champion_id, source, url, text, self.patch)

        if not text:
            logger.debug("No %s text found for %s", source, champion_id)
            return

        if self.dry_run:
            logger.info("[dry-run] Would extract strategy from %s text (%d chars)", source, len(text))
            return

        extracted = extractor.extract_champion_strategy(champion_id, role, text)
        if extracted:
            storage.upsert_champion_strategy(
                self.db, champion_id, role, self.patch, source, extracted
            )
            logger.info("Saved %s strategy for %s %s (confidence=%.2f)",
                        source, champion_id, role, extracted.get("confidence_score", 0))
        else:
            logger.warning("LLM returned empty result for %s %s from %s", champion_id, role, source)

    def _process_matchup_tips(
        self, champion_id: str, role: str, enemies: list[str]
    ) -> None:
        """Extract matchup-specific tips from cached prose text for the top enemies."""
        for source in _PROSE_SOURCES:
            text = storage.get_cached_scrape(self.db, champion_id, source, self.patch)
            if not text:
                continue

            for enemy in enemies:
                # Only extract if the enemy name appears in the text
                if enemy.lower() not in text.lower():
                    continue

                # Find the paragraph(s) mentioning this enemy
                snippet = _extract_enemy_snippet(text, enemy)
                if len(snippet) < 50:
                    continue

                extracted = extractor.extract_matchup_strategy(
                    champion_id, enemy, role, snippet
                )
                if extracted and any(v for v in extracted.values() if v):
                    storage.upsert_matchup_strategy(
                        self.db, champion_id, enemy, role, self.patch, source, extracted
                    )


def _extract_enemy_snippet(text: str, enemy: str, context_chars: int = 500) -> str:
    """Extract text surrounding the first mention of an enemy champion."""
    idx = text.lower().find(enemy.lower())
    if idx == -1:
        return ""
    start = max(0, idx - 100)
    end = min(len(text), idx + context_chars)
    return text[start:end]
