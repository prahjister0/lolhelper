"""
Game Data Recorder
==================
Polls the LoL Live Client API once per minute and saves every snapshot
to the local SQLite DB for post-game analysis.

Usage:
    python record_game.py

Run this BEFORE you start your game. It will:
  1. Wait until the LoL client is detected
  2. Print game info (your champion, enemies, etc.)
  3. Save one snapshot every 60 seconds
  4. Print a live summary table each minute
  5. Close the session cleanly when the game ends
"""
import asyncio
import json
import logging
import sys
from datetime import datetime
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from backend.db.database import SessionLocal, init_db
from backend.db.models import GameSession, GameSnapshot
from backend.game_state import GameState

logger = logging.getLogger(__name__)

LOL_URL = "https://127.0.0.1:2999/liveclientdata/allgamedata"
POLL_INTERVAL = 60          # seconds between snapshots
DETECT_INTERVAL = 5         # seconds between "waiting for game" checks
CONNECT_TIMEOUT = 3.0       # seconds before giving up on a single request


# ── Console formatting helpers ────────────────────────────────────────────────

def clear_line():
    sys.stdout.write("\r\033[K")
    sys.stdout.flush()

def print_header():
    print("\n" + "=" * 60)
    print("  LoL Game Data Recorder  |  1 snapshot / minute")
    print("  Press Ctrl+C to stop early")
    print("=" * 60)

def print_session_info(state: GameState):
    ap = state.active_player
    print(f"\n  Summoner : {ap.summoner_name}")
    print(f"  Champion : {ap.champion_name}  ({ap.team})")
    print(f"  Allies   : {', '.join(p.champion_name for p in state.ally_players)}")
    print(f"  Enemies  : {', '.join(p.champion_name for p in state.enemy_players)}")
    print(f"  Runes    : {ap.runes.keystone if ap.runes else 'N/A'}")
    print()

def print_snapshot_row(index: int, state: GameState):
    ap = state.active_player
    player = state.active_player_full
    k = player.kills if player else 0
    d = player.deaths if player else 0
    a = player.assists if player else 0
    item_count = len(state.active_player_item_ids)

    print(
        f"  [{index:>3}]  "
        f"{state.game_data.game_time_str:>6}  "
        f"Lv{ap.level:<3} "
        f"Gold:{int(ap.current_gold):<5} "
        f"KDA:{k}/{d}/{a}  "
        f"Items:{item_count}  "
        f"HP:{ap.hp_percent:>5.1f}%  "
        f"Phase:{state.game_data.game_phase}"
    )

def print_column_headers():
    print(
        f"\n  {'#':>5}  "
        f"{'Time':>6}  "
        f"{'Lvl':<4} "
        f"{'Gold':<10} "
        f"{'KDA':<10} "
        f"{'Items':<7} "
        f"{'HP':>7}  "
        f"Phase"
    )
    print("  " + "-" * 56)


# ── DB helpers ────────────────────────────────────────────────────────────────

def create_session(db: Session, state: GameState) -> GameSession:
    ap = state.active_player
    player = state.active_player_full

    session = GameSession(
        summoner_name=ap.summoner_name,
        champion_name=ap.champion_name,
        team=ap.team,
        allies=[p.champion_name for p in state.ally_players],
        enemies=[p.champion_name for p in state.enemy_players],
        game_time_start=state.game_data.game_time,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def save_snapshot(
    db: Session,
    session: GameSession,
    state: GameState,
    index: int,
    prev_events_count: int,
) -> GameSnapshot:
    ap = state.active_player
    player = state.active_player_full

    # New events since last snapshot
    all_events = state.events
    new_events = [
        {"name": e.event_name, "time": round(e.game_time, 1)}
        for e in all_events[prev_events_count:]
    ]

    ability_levels = {
        key: ab.level
        for key, ab in ap.abilities.items()
    }

    items_display = [
        item.display_name
        for item in state.active_player_items
    ]

    snap = GameSnapshot(
        session_id=session.id,
        snapshot_index=index,
        game_time=state.game_data.game_time,
        game_time_str=state.game_data.game_time_str,
        game_phase=state.game_data.game_phase,
        level=ap.level,
        gold=ap.current_gold,
        hp_percent=ap.hp_percent,
        attack_damage=ap.attack_damage,
        ability_power=ap.ability_power,
        armor=ap.armor,
        magic_resist=ap.magic_resist,
        items_owned=state.active_player_item_ids,
        items_display=items_display,
        kills=player.kills if player else 0,
        deaths=player.deaths if player else 0,
        assists=player.assists if player else 0,
        ability_levels=ability_levels,
        new_events=new_events,
        raw_json=state.raw,
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return snap


def close_session(db: Session, session: GameSession, state: Optional[GameState]):
    # Re-attach the detached session object so this db session tracks changes.
    # _current_session is created in on_game_start with a separate DB session
    # that is then closed — without merge(), db.commit() here would be a no-op.
    session = db.merge(session)
    session.ended_at = datetime.utcnow()
    session.total_snapshots = (
        db.query(GameSnapshot)
        .filter(GameSnapshot.session_id == session.id)
        .count()
    )

    if state:
        ap = state.active_player
        player = state.active_player_full
        session.game_time_end = state.game_data.game_time
        session.final_items = state.active_player_item_ids
        session.final_gold = ap.current_gold
        session.final_level = ap.level
        if player:
            session.final_kills   = player.kills
            session.final_deaths  = player.deaths
            session.final_assists = player.assists
        else:
            # active_player_full is gone (game already exited) — fall back to
            # the most recent snapshot so KDA is never left as NULL.
            last_snap = (
                db.query(GameSnapshot)
                .filter(GameSnapshot.session_id == session.id)
                .order_by(GameSnapshot.snapshot_index.desc())
                .first()
            )
            if last_snap:
                session.final_kills   = last_snap.kills
                session.final_deaths  = last_snap.deaths
                session.final_assists = last_snap.assists
                if not session.final_items:
                    session.final_items = last_snap.items_owned
                if not session.final_gold:
                    session.final_gold = last_snap.gold
                if not session.final_level:
                    session.final_level = last_snap.level
                if not session.game_time_end:
                    session.game_time_end = last_snap.game_time
        session.outcome = _detect_outcome(state)
    else:
        # No state at all — recover everything from the last snapshot.
        last_snap = (
            db.query(GameSnapshot)
            .filter(GameSnapshot.session_id == session.id)
            .order_by(GameSnapshot.snapshot_index.desc())
            .first()
        )
        if last_snap:
            if session.final_kills   is None: session.final_kills   = last_snap.kills
            if session.final_deaths  is None: session.final_deaths  = last_snap.deaths
            if session.final_assists is None: session.final_assists = last_snap.assists
            if session.final_level   is None: session.final_level   = last_snap.level
            if session.final_gold    is None: session.final_gold    = last_snap.gold
            if session.final_items   is None: session.final_items   = last_snap.items_owned
            if session.game_time_end is None: session.game_time_end = last_snap.game_time
        session.outcome = "UNKNOWN"

    db.commit()


def _detect_outcome(state: "GameState") -> str:
    """
    Determine WIN / LOSS from the live-client event list.

    Strategy 1 — GameEnd event:
        The API fires GameEnd with Result='Win'/'Lose' for the local player.
        This is reliable when the poller catches it before the connection drops.

    Strategy 2 — NexusKill event (fallback):
        NexusKill fires before GameEnd and is almost always present in the
        last good state.  The KillerName belongs to the WINNING team —
        if they share the active player's team it's a WIN, otherwise a LOSS.

    Strategy 3 — Structure kill heuristic (last resort):
        TurretKilled / InhibKilled events embed the team name in the structure
        identifier (e.g. "Turret_TOrder_L1_P1").  The last player-caused
        structure kill reveals which team was being pushed into — that team
        is the LOSING team.  Self-kills (KillerName == structure name) are
        excluded (auto-cleanup events that fire after game ends).
    """
    player_team = state.active_player.team   # "ORDER" or "CHAOS"

    # Build a quick summoner→team lookup from the allPlayers snapshot
    summoner_team: dict[str, str] = {
        p.summoner_name: p.team for p in state.all_players
    }

    nexus_kill_event = None

    for event in reversed(state.events):   # newest first
        # Strategy 1: explicit result
        if event.event_name == "GameEnd":
            result = event.data.get("Result", "")
            if result == "Win":
                return "WIN"
            if result == "Lose":
                return "LOSS"

        # Strategy 2: remember the last NexusKill for fallback
        if event.event_name == "NexusKill" and nexus_kill_event is None:
            nexus_kill_event = event

    # Strategy 2 fallback
    if nexus_kill_event:
        killer = nexus_kill_event.data.get("KillerName", "")
        killer_team = summoner_team.get(killer)
        if killer_team:
            # Killer is on the WINNING team
            return "WIN" if killer_team == player_team else "LOSS"

    # Strategy 3: structure-kill heuristic
    outcome = _detect_outcome_from_structures(state.events, player_team)
    if outcome:
        return outcome

    return "UNKNOWN"


def _detect_outcome_from_structures(events, player_team: str) -> Optional[str]:
    """
    Scan TurretKilled / InhibKilled events newest-first.

    Structure names contain the owning team: "Turret_TOrder_*" or "Turret_TChaos_*".
    The last player-caused structure kill reveals which team was losing
    (their structures were being destroyed).  Self-kills are skipped.

    Returns "WIN", "LOSS", or None if not determinable.
    """
    struct_types = ("TurretKilled", "InhibKilled")

    # Iterate newest-first
    for event in reversed(events):
        if event.event_name not in struct_types:
            continue

        struct_name = event.data.get(event.event_name, "")  # key matches event name
        killer = event.data.get("KillerName", "")

        # Skip auto-cleanup events (structure kills itself at game end)
        if not killer or killer == struct_name:
            continue

        if "TOrder" in struct_name:
            losing_team = "ORDER"
        elif "TChaos" in struct_name:
            losing_team = "CHAOS"
        else:
            continue  # unrecognised structure name

        return "WIN" if player_team != losing_team else "LOSS"

    return None


# ── Main recorder loop ────────────────────────────────────────────────────────

async def run_recorder():
    print_header()
    init_db()

    db = SessionLocal()
    game_session: Optional[GameSession] = None
    last_state: Optional[GameState] = None
    snapshot_index = 0
    prev_events_count = 0
    headers_printed = False
    waiting_dots = 0

    async with httpx.AsyncClient(verify=False, timeout=CONNECT_TIMEOUT) as client:
        try:
            while True:
                # ── Try to fetch game data ─────────────────────────────────
                try:
                    response = await client.get(LOL_URL)
                    response.raise_for_status()
                    raw = response.json()
                    state = GameState.from_raw(raw)

                except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout):
                    # Game not running
                    if game_session is not None:
                        # Game just ended
                        print(f"\n\n  Game ended at {last_state.game_data.game_time_str if last_state else '??:??'}")
                        close_session(db, game_session, last_state)
                        print(f"  Session #{game_session.id} saved — {game_session.total_snapshots} snapshots")
                        print_analysis_hint(game_session.id)
                        break
                    else:
                        # Still waiting
                        waiting_dots = (waiting_dots % 3) + 1
                        sys.stdout.write(f"\r  Waiting for LoL game to start{'.' * waiting_dots}   ")
                        sys.stdout.flush()
                        await asyncio.sleep(DETECT_INTERVAL)
                        continue

                except Exception as e:
                    logger.warning(f"Fetch error: {e}")
                    await asyncio.sleep(DETECT_INTERVAL)
                    continue

                # ── Game is running ────────────────────────────────────────
                if game_session is None:
                    # First detection — create session
                    clear_line()
                    print(f"\n  Game detected!")
                    game_session = create_session(db, state)
                    print_session_info(state)
                    print(f"  Recording session #{game_session.id}  (1 snapshot/minute)\n")

                # ── Save snapshot ──────────────────────────────────────────
                if not headers_printed:
                    print_column_headers()
                    headers_printed = True

                snap = save_snapshot(db, game_session, state, snapshot_index, prev_events_count)
                print_snapshot_row(snapshot_index, state)

                if snap.new_events:
                    for ev in snap.new_events:
                        mins = int(ev["time"] // 60)
                        secs = int(ev["time"] % 60)
                        print(f"         └─ [{mins:02d}:{secs:02d}] {ev['name']}")

                prev_events_count = len(state.events)
                last_state = state
                snapshot_index += 1

                # ── Wait for next poll ─────────────────────────────────────
                for remaining in range(POLL_INTERVAL, 0, -1):
                    sys.stdout.write(f"\r  Next snapshot in {remaining:>2}s...")
                    sys.stdout.flush()
                    await asyncio.sleep(1)
                clear_line()

        except KeyboardInterrupt:
            clear_line()
            print("\n\n  Stopped by user.")
            if game_session:
                close_session(db, game_session, last_state)
                print(f"  Session #{game_session.id} saved — {game_session.total_snapshots} snapshots")
                print_analysis_hint(game_session.id)

    db.close()


def print_analysis_hint(session_id: int):
    print(f"\n  To analyse this game run:")
    print(f"    python analyse_game.py --session {session_id}")
    print()


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)  # quiet — only show our print() output
    asyncio.run(run_recorder())
