"""
Reads strategies/ JSON files from the git repo and upserts them into the DB.

Community-contributed files take priority over AI-scraped data (community_verified=True).
Run via: python build_strategies.py --sync-community
Or via the Strategy Studio UI → "Sync Community Strategies" button.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from backend.pipeline.storage import upsert_champion_strategy, upsert_matchup_strategy

logger = logging.getLogger(__name__)

# strategies/ dir is at the project root (two levels up from this file)
_STRATEGIES_DIR = Path(__file__).parent.parent.parent / "strategies"


def sync_community_strategies(db: Session) -> dict:
    """
    Walk the strategies/ directory, load all champion JSON files, and upsert into DB.
    Returns a summary: {"loaded": N, "errors": [...]}
    """
    if not _STRATEGIES_DIR.exists():
        logger.warning("strategies/ directory not found at %s", _STRATEGIES_DIR)
        return {"loaded": 0, "errors": ["strategies/ directory not found"]}

    loaded = 0
    errors = []

    for json_file in sorted(_STRATEGIES_DIR.rglob("*.json")):
        # Skip schema and meta files
        if json_file.name.startswith("_"):
            continue

        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            _process_community_file(db, data, json_file)
            loaded += 1
            logger.info("Loaded community strategy: %s", json_file.relative_to(_STRATEGIES_DIR))
        except Exception as exc:
            err = f"{json_file.relative_to(_STRATEGIES_DIR)}: {exc}"
            logger.error("Community sync error: %s", err)
            errors.append(err)

    logger.info("Community sync complete: %d loaded, %d errors", loaded, len(errors))
    return {"loaded": loaded, "errors": errors}


def _process_community_file(db: Session, data: dict, source_file: Path) -> None:
    champion = data.get("champion")
    role = data.get("role", "MIDDLE").upper()
    patch = data.get("patch", "any")

    if not champion:
        raise ValueError("Missing 'champion' field")

    # Champion-level strategy
    upsert_champion_strategy(
        db=db,
        champion_id=champion,
        role=role,
        patch=patch,
        source="community",
        data=data,
        community_verified=True,
    )

    # Matchup-specific entries
    matchups: dict[str, Any] = data.get("matchups", {})
    for enemy, matchup_data in matchups.items():
        if isinstance(matchup_data, dict):
            upsert_matchup_strategy(
                db=db,
                champion_id=champion,
                enemy_champion_id=enemy,
                role=role,
                patch=patch,
                source="community",
                data=matchup_data,
                community_verified=True,
            )
