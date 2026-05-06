"""
Item ID Validator
=================
Checks every hardcoded item ID in advisor.py and counter_items.py against
the local SQLite database.  Run at startup (called from main.py lifespan)
and also as a standalone script:

    py -3 -m backend.validate_items

Any item that is missing from the DB or is not available on Summoner's Rift
(map 11) is reported as an error so it can be fixed before it reaches players.
"""
import logging
from typing import Dict, List, Set, Tuple

logger = logging.getLogger(__name__)


def _collect_advisor_ids() -> Dict[str, int]:
    """
    Walk every ROLE_BUILDS dict in advisor.py and return
    {label: item_id} for every hardcoded item ID found.
    """
    from backend.advisor import ROLE_BUILDS

    ids: Dict[str, int] = {}

    for role, dtypes in ROLE_BUILDS.items():
        for dtype, plan in dtypes.items():
            prefix = f"{role}/{dtype}"
            for section, value in plan.items():
                if isinstance(value, list):
                    for iid in value:
                        ids[f"{prefix}/{section}[{iid}]"] = iid
                elif isinstance(value, int):
                    ids[f"{prefix}/{section}({value})"] = value

    return ids


def _collect_counter_ids() -> Dict[str, int]:
    """
    Walk every rule dict and constant in counter_items.py and return
    {label: item_id} for every hardcoded item ID found.
    """
    from backend.counter_items import (
        _GW_RULES, _SHIELD_RULES, _BURST_RULES, _LOCK_RULES, _TANK_RULES,
        MERC_TREADS_ID, STEELCAPS_ID, _GW_ITEM_IDS,
    )

    ids: Dict[str, int] = {}

    rule_groups = {
        "GW":     _GW_RULES,
        "SHIELD": _SHIELD_RULES,
        "BURST":  _BURST_RULES,
        "LOCK":   _LOCK_RULES,
        "TANK":   _TANK_RULES,
    }
    for group_name, rule_dict in rule_groups.items():
        for dtype, entries in rule_dict.items():
            for item_id, label, _rank in entries:
                ids[f"counter/{group_name}/{dtype}[{item_id}={label}]"] = item_id

    ids[f"counter/MERC_TREADS({MERC_TREADS_ID})"] = MERC_TREADS_ID
    ids[f"counter/STEELCAPS({STEELCAPS_ID})"]     = STEELCAPS_ID
    for gw_id in _GW_ITEM_IDS:
        ids[f"counter/GW_detection({gw_id})"] = gw_id

    return ids


def validate(db_session=None) -> List[str]:
    """
    Validate all hardcoded item IDs.  Returns a list of human-readable
    problem strings (empty = all clear).

    Pass a SQLAlchemy Session, or leave None to open one automatically.
    """
    close_after = db_session is None
    if db_session is None:
        from backend.db.database import SessionLocal
        db_session = SessionLocal()

    try:
        from backend.db.models import Item
        import json

        # Build lookup: item_id -> (name, sr_available)
        db_items: Dict[int, Tuple[str, bool]] = {}
        for row in db_session.query(Item).all():
            maps = row.maps or {}
            if isinstance(maps, str):
                try:
                    maps = json.loads(maps)
                except Exception:
                    maps = {}
            sr = bool(maps.get("11") or maps.get(11))
            db_items[row.item_id] = (row.name, sr)

        problems: List[str] = []

        all_ids = {
            **_collect_advisor_ids(),
            **_collect_counter_ids(),
        }

        for label, item_id in sorted(all_ids.items(), key=lambda x: x[1]):
            if item_id not in db_items:
                problems.append(f"  MISSING  id={item_id:6}  ({label})")
            else:
                name, sr_ok = db_items[item_id]
                if not sr_ok:
                    problems.append(f"  NOT-ON-SR  id={item_id:6}  name='{name}'  ({label})")

        return problems

    finally:
        if close_after:
            db_session.close()


def run_and_log() -> int:
    """
    Run validation and log results.  Returns the number of problems found.
    Call this from main.py lifespan after the DB is ready.
    """
    problems = validate()
    if problems:
        logger.warning(
            f"[ItemValidator] {len(problems)} hardcoded item ID problem(s) found — "
            "update advisor.py / counter_items.py:"
        )
        for p in problems:
            logger.warning(p)
    else:
        logger.info("[ItemValidator] All hardcoded item IDs verified OK ✓")
    return len(problems)


# ── Standalone usage ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    count = run_and_log()
    sys.exit(1 if count else 0)
