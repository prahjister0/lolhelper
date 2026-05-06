"""
Post-Game Analysis
==================
# -*- coding: utf-8 -*-
Reads a recorded session from the DB and prints a full timeline report.

Usage:
    python analyse_game.py                  # analyse most recent game
    python analyse_game.py --session 3      # analyse session ID 3
    python analyse_game.py --list           # list all recorded sessions
    python analyse_game.py --export 3       # export session 3 to JSON
"""
import argparse
import json
import sys
from datetime import datetime

from sqlalchemy.orm import joinedload

from backend.db.database import SessionLocal, init_db
from backend.db.models import GameSession, GameSnapshot


# ── Formatting helpers ────────────────────────────────────────────────────────

SEP = "=" * 70
SEP2 = "-" * 70

def fmt_time(secs: float) -> str:
    m = int(secs // 60)
    s = int(secs % 60)
    return f"{m:02d}:{s:02d}"

def fmt_gold_delta(prev: float, curr: float) -> str:
    delta = curr - prev
    sign = "+" if delta >= 0 else ""
    return f"{sign}{int(delta):,}"

def item_diff(prev_ids: list, curr_ids: list) -> tuple[list, list]:
    """Returns (bought, sold) item IDs between two snapshots."""
    bought = [i for i in curr_ids if i not in prev_ids]
    sold   = [i for i in prev_ids if i not in curr_ids]
    return bought, sold

def get_item_name(snap: GameSnapshot, item_id: int) -> str:
    """Look up item name from the snapshot's items_display / items_owned."""
    if snap.items_owned and snap.items_display:
        for i, iid in enumerate(snap.items_owned):
            if iid == item_id and i < len(snap.items_display):
                return snap.items_display[i]
    return f"Item#{item_id}"


# ── List sessions ─────────────────────────────────────────────────────────────

def list_sessions(db):
    sessions = db.query(GameSession).order_by(GameSession.id.desc()).all()
    if not sessions:
        print("  No recorded sessions found.")
        return

    print(f"\n  {'ID':>4}  {'Champion':<14} {'Summoner':<20} {'Snapshots':>9}  {'Recorded'}")
    print("  " + "-" * 62)
    for s in sessions:
        recorded = s.created_at.strftime("%Y-%m-%d %H:%M") if s.created_at else "?"
        snaps = s.total_snapshots or 0
        print(f"  {s.id:>4}  {(s.champion_name or '?'):<14} {(s.summoner_name or '?'):<20} {snaps:>9}  {recorded}")
    print()


# ── Full analysis ─────────────────────────────────────────────────────────────

def analyse_session(db, session_id: int):
    session = (
        db.query(GameSession)
        .options(joinedload(GameSession.snapshots))
        .filter(GameSession.id == session_id)
        .first()
    )
    if not session:
        print(f"  Session {session_id} not found.")
        return

    snaps = sorted(session.snapshots, key=lambda s: s.snapshot_index)

    # ── Header ───────────────────────────────────────────────────────────────
    print(f"\n{SEP}")
    print(f"  GAME ANALYSIS  --  Session #{session.id}")
    print(SEP)
    print(f"  Summoner  : {session.summoner_name}")
    print(f"  Champion  : {session.champion_name}  [{session.team or '?'}]")
    print(f"  Allies    : {', '.join(session.allies or [])}")
    print(f"  Enemies   : {', '.join(session.enemies or [])}")
    if session.game_time_end:
        print(f"  Duration  : {fmt_time(session.game_time_end)}")
    print(f"  Snapshots : {len(snaps)}")
    if session.final_kills is not None:
        print(f"  Final KDA : {session.final_kills}/{session.final_deaths}/{session.final_assists}")
    if session.final_level:
        print(f"  Final Lvl : {session.final_level}")
    if session.final_gold:
        print(f"  Final Gold: {int(session.final_gold):,}")
    print(f"  Outcome   : {session.outcome or 'UNKNOWN'}")

    if not snaps:
        print("\n  No snapshots recorded.")
        return

    # ── Timeline ─────────────────────────────────────────────────────────────
    print(f"\n{SEP2}")
    print("  TIMELINE")
    print(SEP2)
    print(
        f"  {'#':>3}  {'Time':>6}  {'Phase':<6}  "
        f"{'Lv':>2}  {'Gold':>6}  {'GoldD':>7}  "
        f"{'KDA':<9}  {'AP':>5}  {'AD':>5}  {'AR':>4}  {'MR':>4}  {'HP%':>5}"
    )
    print("  " + "-" * 66)

    prev_gold = snaps[0].gold if snaps else 0
    prev_items: list = []

    for snap in snaps:
        gold_delta = fmt_gold_delta(prev_gold, snap.gold)
        kda = f"{snap.kills}/{snap.deaths}/{snap.assists}"
        print(
            f"  {snap.snapshot_index:>3}  {snap.game_time_str:>6}  "
            f"{snap.game_phase:<6}  "
            f"{snap.level:>2}  {int(snap.gold):>6,}  {gold_delta:>7}  "
            f"{kda:<9}  {int(snap.ability_power or 0):>5}  "
            f"{int(snap.attack_damage or 0):>5}  "
            f"{int(snap.armor or 0):>4}  {int(snap.magic_resist or 0):>4}  "
            f"{snap.hp_percent:>5.1f}"
        )

        # Item changes
        curr_items = snap.items_owned or []
        bought, sold = item_diff(prev_items, curr_items)
        for iid in bought:
            name = get_item_name(snap, iid)
            print(f"       +-- BOUGHT: {name} (#{iid})")
        for iid in sold:
            print(f"       +-- SOLD:   #{iid}")

        # Notable events
        for ev in (snap.new_events or []):
            name = ev.get("name", "?")
            t = ev.get("time", 0)
            if name not in ("MinionsSpawning", "GameStart", "FirstBrick"):
                print(f"       +-- [{fmt_time(t)}] {name}")

        prev_gold = snap.gold
        prev_items = curr_items

    # ── Item Progression ─────────────────────────────────────────────────────
    print(f"\n{SEP2}")
    print("  ITEM BUILD PATH")
    print(SEP2)
    all_bought_ids: list[int] = []
    all_bought_names: list[str] = []
    prev_items = []
    for snap in snaps:
        curr = snap.items_owned or []
        bought, _ = item_diff(prev_items, curr)
        for iid in bought:
            if iid not in all_bought_ids:
                all_bought_ids.append(iid)
                all_bought_names.append(get_item_name(snap, iid))
        prev_items = curr

    for i, (iid, name) in enumerate(zip(all_bought_ids, all_bought_names), 1):
        print(f"  {i:>2}. {name:<35} (#{iid})")

    # ── Ability Progression ───────────────────────────────────────────────────
    print(f"\n{SEP2}")
    print("  ABILITY LEVEL PROGRESSION")
    print(SEP2)
    print(f"  {'Time':>6}  Q   W   E   R")
    print("  " + "-" * 26)
    prev_levels = {}
    for snap in snaps:
        levels = snap.ability_levels or {}
        if levels != prev_levels:
            q = levels.get("Q", 0)
            w = levels.get("W", 0)
            e = levels.get("E", 0)
            r = levels.get("R", 0)
            print(f"  {snap.game_time_str:>6}  {q:<3} {w:<3} {e:<3} {r}")
            prev_levels = levels.copy()

    # ── Gold Efficiency ───────────────────────────────────────────────────────
    if len(snaps) >= 2:
        print(f"\n{SEP2}")
        print("  GOLD EARNED PER MINUTE (approx)")
        print(SEP2)
        for i in range(1, len(snaps)):
            prev = snaps[i - 1]
            curr = snaps[i]
            time_diff = (curr.game_time - prev.game_time) / 60
            gold_diff = curr.gold - prev.gold
            if time_diff > 0:
                gpm = gold_diff / time_diff
                bar = "#" * max(0, int(gpm / 100))
                print(f"  {prev.game_time_str} -> {curr.game_time_str}  {int(gpm):>5} g/min  {bar}")

    print(f"\n{SEP}\n")


# ── Export to JSON ────────────────────────────────────────────────────────────

def export_session(db, session_id: int):
    session = (
        db.query(GameSession)
        .options(joinedload(GameSession.snapshots))
        .filter(GameSession.id == session_id)
        .first()
    )
    if not session:
        print(f"  Session {session_id} not found.")
        return

    snaps = sorted(session.snapshots, key=lambda s: s.snapshot_index)

    data = {
        "session": {
            "id": session.id,
            "summoner": session.summoner_name,
            "champion": session.champion_name,
            "team": session.team,
            "allies": session.allies,
            "enemies": session.enemies,
            "outcome": session.outcome,
            "final_kda": f"{session.final_kills}/{session.final_deaths}/{session.final_assists}",
            "final_level": session.final_level,
            "final_gold": session.final_gold,
            "duration": fmt_time(session.game_time_end) if session.game_time_end else None,
        },
        "snapshots": [
            {
                "index": s.snapshot_index,
                "game_time": s.game_time_str,
                "phase": s.game_phase,
                "level": s.level,
                "gold": s.gold,
                "hp_percent": s.hp_percent,
                "kda": f"{s.kills}/{s.deaths}/{s.assists}",
                "items": s.items_display,
                "item_ids": s.items_owned,
                "ability_levels": s.ability_levels,
                "ap": s.ability_power,
                "ad": s.attack_damage,
                "armor": s.armor,
                "mr": s.magic_resist,
                "events": s.new_events,
            }
            for s in snaps
        ],
    }

    filename = f"session_{session_id}_{session.champion_name or 'unknown'}.json"
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)
    print(f"  Exported to {filename}")


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="LoL Game Data Analyser")
    parser.add_argument("--session", type=int, help="Session ID to analyse")
    parser.add_argument("--list",    action="store_true", help="List all sessions")
    parser.add_argument("--export",  type=int, help="Export session to JSON")
    args = parser.parse_args()

    init_db()
    db = SessionLocal()

    try:
        if args.list:
            list_sessions(db)
        elif args.export:
            export_session(db, args.export)
        elif args.session:
            analyse_session(db, args.session)
        else:
            # Default: analyse most recent session
            latest = db.query(GameSession).order_by(GameSession.id.desc()).first()
            if latest:
                analyse_session(db, latest.id)
            else:
                print("  No sessions recorded yet. Run record_game.py first.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
