"""
DB upsert helpers for pipeline results.

All functions are idempotent — re-running the pipeline for the same
champion/role/patch/source safely updates existing rows.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from backend.db.models import (
    Build, ChampionStrategy, MatchupStrategy,
    PipelineRun, ScrapeCache, CustomScrapeSource,
)

logger = logging.getLogger(__name__)


# ── Scrape cache ──────────────────────────────────────────────────────────────

def get_cached_scrape(db: Session, champion_id: str, source: str, patch: str) -> Optional[str]:
    row = db.query(ScrapeCache).filter_by(
        champion_id=champion_id, source=source, patch=patch
    ).first()
    return row.raw_text if row else None


def save_scrape_cache(
    db: Session, champion_id: str, source: str, url: str, raw_text: str, patch: str
) -> None:
    existing = db.query(ScrapeCache).filter_by(
        champion_id=champion_id, source=source, patch=patch
    ).first()
    if existing:
        existing.raw_text = raw_text
        existing.url = url
    else:
        db.add(ScrapeCache(
            champion_id=champion_id, source=source, url=url,
            raw_text=raw_text, patch=patch,
        ))
    db.commit()


# ── Champion strategies ───────────────────────────────────────────────────────

def upsert_champion_strategy(
    db: Session,
    champion_id: str,
    role: str,
    patch: str,
    source: str,
    data: dict,
    community_verified: bool = False,
) -> None:
    if not data:
        return

    existing = db.query(ChampionStrategy).filter_by(
        champion_id=champion_id, role=role, patch=patch, source=source
    ).first()

    fields = {
        "playstyle_summary": data.get("playstyle_summary"),
        "early_game_plan": data.get("early_game_plan"),
        "mid_game_plan": data.get("mid_game_plan"),
        "late_game_plan": data.get("late_game_plan"),
        "win_condition": data.get("win_condition"),
        "ability_priority": data.get("ability_priority"),
        "powerspikes": data.get("powerspikes") or [],
        "avoid_tips": data.get("avoid_tips"),
        "keystone_note": data.get("keystone_note"),
        "confidence_score": data.get("confidence_score", 0.0),
        "community_verified": community_verified,
    }

    if existing:
        for key, val in fields.items():
            setattr(existing, key, val)
    else:
        db.add(ChampionStrategy(
            champion_id=champion_id, role=role, patch=patch, source=source, **fields
        ))
    db.commit()


# ── Matchup strategies ────────────────────────────────────────────────────────

def upsert_matchup_strategy(
    db: Session,
    champion_id: str,
    enemy_champion_id: str,
    role: str,
    patch: str,
    source: str,
    data: dict,
    win_rate: Optional[float] = None,
    games_analyzed: Optional[int] = None,
    community_verified: bool = False,
) -> None:
    if not data:
        return

    existing = db.query(MatchupStrategy).filter_by(
        champion_id=champion_id,
        enemy_champion_id=enemy_champion_id,
        role=role,
        patch=patch,
        source=source,
    ).first()

    fields = {
        "matchup_win_rate": win_rate,
        "games_analyzed": games_analyzed,
        "difficulty": data.get("difficulty"),
        "early_game_tip": data.get("early_game_tip"),
        "trading_pattern": data.get("trading_pattern"),
        "powerspike_timing": data.get("powerspike_timing"),
        "key_counters": data.get("key_counters") or [],
        "item_spike_note": data.get("item_spike_note"),
        "community_verified": community_verified,
    }

    if existing:
        for key, val in fields.items():
            setattr(existing, key, val)
    else:
        db.add(MatchupStrategy(
            champion_id=champion_id,
            enemy_champion_id=enemy_champion_id,
            role=role, patch=patch, source=source,
            **fields,
        ))
    db.commit()


# ── Build table (augment existing) ───────────────────────────────────────────

def upsert_build_from_ugg(
    db: Session, champion_id: str, role: str, patch_version: str, data: dict
) -> None:
    """Update the existing builds table with U.GG scraped data."""
    if not data or not data.get("item_build") and not data.get("core_items"):
        return

    from backend.db.models import Patch
    patch_row = db.query(Patch).filter_by(version=patch_version).first()
    if not patch_row:
        return

    existing = db.query(Build).filter_by(
        champion_id=champion_id, patch_id=patch_row.id, role=role, source="ugg"
    ).first()

    core_items = data.get("core_items", [])
    item_ids = []
    for item in core_items:
        if isinstance(item, int):
            item_ids.append(item)
        elif isinstance(item, dict):
            iid = item.get("itemId") or item.get("id")
            if iid:
                item_ids.append(int(iid))

    fields = {
        "win_rate": data.get("win_rate"),
        "pick_rate": data.get("pick_rate"),
        "games_analyzed": data.get("games"),
        "core_items": item_ids,
        "item_build": item_ids,
        "skill_order": data.get("skill_order", []),
        "runes": data.get("runes"),
        "source": "ugg",
    }

    if existing:
        for key, val in fields.items():
            setattr(existing, key, val)
    else:
        db.add(Build(
            champion_id=champion_id,
            patch_id=patch_row.id,
            role=role,
            **fields,
        ))
    db.commit()


# ── Pipeline run tracking ─────────────────────────────────────────────────────

def start_pipeline_run(
    db: Session, patch: str, total: int,
    selection_mode: str = "all", selection_value: str = "*"
) -> int:
    run = PipelineRun(
        patch=patch,
        total_champions=total,
        selection_mode=selection_mode,
        selection_value=selection_value,
        errors=[],
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run.id


def update_pipeline_run(
    db: Session, run_id: int, processed: int, current_champion: str = "", errors: list = None
) -> None:
    run = db.query(PipelineRun).filter_by(id=run_id).first()
    if run:
        run.champions_processed = processed
        run.current_champion = current_champion
        if errors:
            existing = run.errors or []
            run.errors = existing + errors
        db.commit()


def complete_pipeline_run(db: Session, run_id: int, failed: bool = False) -> None:
    run = db.query(PipelineRun).filter_by(id=run_id).first()
    if run:
        run.status = "failed" if failed else "complete"
        run.completed_at = datetime.utcnow()
        run.current_champion = None
        db.commit()


def get_processed_champions(db: Session, patch: str) -> set[str]:
    """Return champion IDs that already have at least one strategy row for this patch."""
    rows = db.query(ChampionStrategy.champion_id).filter_by(patch=patch).distinct().all()
    return {r[0] for r in rows}
