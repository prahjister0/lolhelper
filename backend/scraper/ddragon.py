"""
Riot Data Dragon Seeder
=======================
Downloads the latest champion and item data from Riot's official
Data Dragon CDN and seeds the local SQLite database.

No scraping needed — this is a free official JSON API.

CDN base: https://ddragon.leagueoflegends.com
Versions : /api/versions.json          → ["14.9.1", "14.8.1", ...]
Champions: /cdn/{ver}/data/en_US/champion.json
Items    : /cdn/{ver}/data/en_US/item.json

Run:
    python -m backend.scraper.ddragon
    python -m backend.scraper.ddragon --force   (re-seed even if current)
"""
import argparse
import json
import logging
import sys
from typing import Any, Dict, Optional

import httpx

from backend.db.database import SessionLocal, init_db
from backend.db.models import Champion, Item, Patch

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

DDRAGON_BASE = "https://ddragon.leagueoflegends.com"
TIMEOUT = 30.0


# ── HTTP helpers ──────────────────────────────────────────────────────────────

def fetch(url: str) -> Any:
    logger.info(f"  Fetching {url}")
    with httpx.Client(timeout=TIMEOUT) as client:
        r = client.get(url)
        r.raise_for_status()
        return r.json()


# ── Version detection ─────────────────────────────────────────────────────────

def get_latest_version() -> str:
    versions = fetch(f"{DDRAGON_BASE}/api/versions.json")
    return versions[0]  # always newest first


def get_current_db_version(db) -> Optional[str]:
    patch = db.query(Patch).filter(Patch.is_current == True).first()
    return patch.version if patch else None


# ── Patch record ──────────────────────────────────────────────────────────────

def upsert_patch(db, version: str) -> Patch:
    # Mark all existing patches as not current
    db.query(Patch).update({"is_current": False})

    patch = db.query(Patch).filter(Patch.version == version).first()
    if not patch:
        patch = Patch(version=version, is_current=True)
        db.add(patch)
    else:
        patch.is_current = True

    db.commit()
    db.refresh(patch)
    logger.info(f"  Patch set to {version}")
    return patch


# ── Champion seeding ──────────────────────────────────────────────────────────

def seed_champions(db, version: str) -> int:
    logger.info(f"Seeding champions for patch {version}...")
    data = fetch(f"{DDRAGON_BASE}/cdn/{version}/data/en_US/champion.json")
    champions_raw = data.get("data", {})

    count = 0
    for champ_id, champ in champions_raw.items():
        existing = db.query(Champion).filter(Champion.champion_id == champ_id).first()

        img = champ.get("image", {}).get("full", "")
        image_url = f"{DDRAGON_BASE}/cdn/{version}/img/champion/{img}"

        record = existing or Champion(champion_id=champ_id)
        record.name = champ.get("name", champ_id)
        record.title = champ.get("title", "")
        record.tags = champ.get("tags", [])
        record.stats = champ.get("stats", {})
        record.image_url = image_url

        # Spell info (summary only — full data available via champion-specific endpoint)
        record.spells = [
            {
                "id": s.get("id"),
                "name": s.get("name"),
                "description": s.get("description", "")[:200],
            }
            for s in champ.get("spells", [])
        ]

        if not existing:
            db.add(record)
        count += 1

    db.commit()
    logger.info(f"  {count} champions seeded.")
    return count


# ── Item seeding ──────────────────────────────────────────────────────────────

def seed_items(db, version: str) -> int:
    logger.info(f"Seeding items for patch {version}...")
    data = fetch(f"{DDRAGON_BASE}/cdn/{version}/data/en_US/item.json")
    items_raw = data.get("data", {})

    count = 0
    for item_id_str, item in items_raw.items():
        item_id = int(item_id_str)

        # Skip non-SR items and junk entries
        maps = item.get("maps", {})
        if not maps.get("11", False):       # map 11 = Summoner's Rift
            continue

        gold = item.get("gold", {})
        img = item.get("image", {}).get("full", "")
        image_url = f"{DDRAGON_BASE}/cdn/{version}/img/item/{img}"

        existing = db.query(Item).filter(Item.item_id == item_id).first()
        record = existing or Item(item_id=item_id)

        record.name = item.get("name", f"Item {item_id}")
        record.description = item.get("description", "")
        record.plaintext = item.get("plaintext", "")
        record.gold_total = gold.get("total", 0)
        record.gold_base = gold.get("base", 0)
        record.gold_sell = gold.get("sell", 0)
        record.purchasable = gold.get("purchasable", True)
        record.tags = item.get("tags", [])
        record.stats = item.get("stats", {})
        record.into_items = [int(i) for i in item.get("into", [])]
        record.from_items = [int(i) for i in item.get("from", [])]
        record.image_url = image_url
        record.maps = maps

        if not existing:
            db.add(record)
        count += 1

    db.commit()
    logger.info(f"  {count} items seeded (Summoner's Rift only).")
    return count


# ── Main entry ────────────────────────────────────────────────────────────────

def seed_all(force: bool = False) -> Dict[str, Any]:
    init_db()
    db = SessionLocal()

    try:
        latest = get_latest_version()
        current = get_current_db_version(db)

        if current == latest and not force:
            logger.info(f"DB already up to date (patch {current}). Use --force to re-seed.")
            return {"status": "up_to_date", "version": current}

        logger.info(f"{'Re-seeding' if force else 'Seeding'} for patch {latest}...")

        patch = upsert_patch(db, latest)
        champ_count = seed_champions(db, latest)
        item_count = seed_items(db, latest)

        result = {
            "status": "seeded",
            "version": latest,
            "champions": champ_count,
            "items": item_count,
        }
        logger.info(f"Seed complete: {result}")
        return result

    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed DB from Riot Data Dragon")
    parser.add_argument("--force", action="store_true", help="Re-seed even if already current")
    args = parser.parse_args()
    seed_all(force=args.force)
