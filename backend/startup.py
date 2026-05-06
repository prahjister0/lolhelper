"""
Self-healing startup checks
============================
Runs once when the FastAPI server starts.  Ensures the database is seeded
with reference data (champions, items) so the app works out of the box —
even after the DB file is deleted or when running for the first time.

What triggers a re-seed:
  - Champions table is empty  (first run or full DB wipe)
  - Items table is empty

What does NOT trigger a re-seed:
  - Wiping game history (game_sessions / game_snapshots)
  - Normal restarts when data is already present

Seed source: Riot's official Data Dragon CDN (free, no API key required).
"""
import asyncio
import logging

from backend.db.database import SessionLocal
from backend.db.models import Champion, Item

logger = logging.getLogger(__name__)


async def ensure_seeded() -> dict:
    """
    Check whether reference tables are populated.
    If not, download and seed from Data Dragon in a background thread
    (so the async event loop is not blocked during the HTTP fetch).

    Returns a status dict: {"seeded": bool, "champions": int, "items": int}
    """
    db = SessionLocal()
    try:
        champion_count = db.query(Champion).count()
        item_count     = db.query(Item).count()
    finally:
        db.close()

    if champion_count > 0 and item_count > 0:
        logger.info(
            f"[Startup] DB ready — {champion_count} champions, {item_count} items."
        )
        return {"seeded": False, "champions": champion_count, "items": item_count}

    logger.info(
        "[Startup] Reference data missing — seeding from Data Dragon "
        f"(champions={champion_count}, items={item_count}) ..."
    )

    try:
        # Run the synchronous seeder in a thread so we don't block the event loop
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, _run_seed)
        logger.info(f"[Startup] Seed complete: {result}")
        return {"seeded": True, **result}

    except Exception as exc:
        # Seeding failure must not crash the app — users can still use build lookup
        # and counter logic, just with empty champion/item names.
        logger.error(
            f"[Startup] Seeding failed ({exc}). "
            "App will continue — restart when network is available to retry."
        )
        return {"seeded": False, "error": str(exc)}


def _run_seed() -> dict:
    """Synchronous wrapper — safe to call from run_in_executor."""
    from backend.scraper.ddragon import seed_all
    return seed_all(force=False)
