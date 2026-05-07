"""
LoL Advisor — FastAPI Backend
=============================
Endpoints:
  GET  /                        Health check
  GET  /status                  Poller + game status
  GET  /gamestate               Latest parsed game state (JSON)
  WS   /ws                      WebSocket — streams updates to frontend

The poller runs as a background task and broadcasts to all WS clients.
"""
import asyncio
import logging
import os
import shutil
import sqlite3
import time
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, Optional

import mimetypes
# Windows registry sometimes maps .js → text/plain which breaks ES modules in browsers.
# Override here before FastAPI/Starlette StaticFiles reads the type.
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")
mimetypes.add_type("text/css", ".css")

import subprocess
import sys
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, FileResponse

from backend.poller import GamePoller, GameStatus
from backend.game_state import GameState
from backend.websocket_manager import manager
from backend.db.database import init_db, SessionLocal, DB_PATH
from backend.advisor import BuildAdvisor
from backend.recorder import create_session, save_snapshot, close_session, _detect_outcome_from_structures
from backend.db.models import (
    GameSession, GameSnapshot, SkippedItem, ChampionBuildOrder,
    ChampionStrategy, MatchupStrategy, PipelineRun, CustomScrapeSource,
)
from backend.startup import ensure_seeded
from backend.tts import generate_audio, list_english_voices, DEFAULT_VOICE

# ── Logging setup ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── Global poller instance ────────────────────────────────────────────────────
poller = GamePoller(poll_interval=1.5, retry_interval=3.0)

# ── Recording state ───────────────────────────────────────────────────────────
SNAPSHOT_INTERVAL = 60          # seconds between snapshots
BACKUP_DIR = os.path.join(os.path.dirname(os.path.dirname(DB_PATH)), "data", "backups")

_current_session: Optional[GameSession] = None
_snapshot_index: int = 0
_prev_events_count: int = 0
_last_snapshot_time: float = 0.0

# ── Permanently skipped items (in-memory mirror of DB table) ─────────────────
# Loaded at startup, updated live when the user skips/unskips items.
# Filtered out of every advice broadcast so they never appear again.
_skipped_item_ids: set[int] = set()

# ── Alert cooldown tracking ───────────────────────────────────────────────────
# Prevents the same alert from firing repeatedly every poll tick (1.5 s).
# Key = alert message text; value = monotonic timestamp when it last fired.
ALERT_COOLDOWN_SECS = 90.0       # minimum gap between identical alerts
_alert_last_fired: Dict[str, float] = {}
_last_hp_percent: float = 100.0  # track HP so we can reset cooldown on recovery


def _apply_skips(advice_dict: dict) -> dict:
    """Remove permanently skipped items from the advice before broadcasting."""
    if not _skipped_item_ids:
        return advice_dict
    advice_dict["items"] = [
        i for i in advice_dict.get("items", [])
        if i.get("id") not in _skipped_item_ids
    ]
    advice_dict["full_build_path"] = [
        i for i in advice_dict.get("full_build_path", [])
        if i.get("id") not in _skipped_item_ids
    ]
    return advice_dict


def _filter_alerts(alerts: list, current_hp: float) -> list:
    """
    Suppress any alert whose cooldown has not expired.
    Also resets the 'Low HP' cooldown when the player has healed back above 60%.
    """
    global _last_hp_percent
    now = time.monotonic()

    # If HP recovered significantly, clear the low-HP cooldown so it can fire
    # again next time HP drops — rather than staying silenced for 90 s.
    if current_hp >= 60.0 and _last_hp_percent < 60.0:
        _alert_last_fired.pop("Low HP — back off or recall!", None)
    _last_hp_percent = current_hp

    filtered = []
    for alert in alerts:
        msg = alert["message"]
        last = _alert_last_fired.get(msg, 0.0)
        if (now - last) >= ALERT_COOLDOWN_SECS:
            filtered.append(alert)
            _alert_last_fired[msg] = now

    return filtered


# ── Learning helpers ──────────────────────────────────────────────────────────

def _compute_learned_order(champion: str, role: str, default_plan: list[int], db) -> list[int] | None:
    """
    Re-order default_plan using historical win data for this champion.
    Returns new ordering, or None if fewer than 3 games with known outcome.

    Scoring per item (lower score = buy earlier):
      - avg snapshot index when first seen in WIN games (earlier = better)
      - win-presence bias: how much more often the item ends up in WIN final builds
    Both components weighted by confidence (max confidence at 10 games).
    """
    sessions = (
        db.query(GameSession)
        .filter(
            GameSession.champion_name == champion,
            GameSession.outcome.in_(["WIN", "LOSS"]),
        )
        .all()
    )
    if len(sessions) < 3:
        return None

    total_wins   = sum(1 for s in sessions if s.outcome == "WIN")
    total_losses = sum(1 for s in sessions if s.outcome == "LOSS")
    if total_wins == 0 or total_losses == 0:
        return None

    # item_id → {"win_snaps": [...], "loss_snaps": [...]}
    timing: dict[int, dict] = {}

    for s in sessions:
        snaps = (
            db.query(GameSnapshot)
            .filter(GameSnapshot.session_id == s.id)
            .order_by(GameSnapshot.snapshot_index)
            .all()
        )
        first_snap: dict[int, int] = {}
        for snap in snaps:
            for iid in (snap.items_owned or []):
                if iid not in first_snap:
                    first_snap[iid] = snap.snapshot_index

        for iid in default_plan:
            if iid not in timing:
                timing[iid] = {"win_snaps": [], "loss_snaps": []}
            key = "win_snaps" if s.outcome == "WIN" else "loss_snaps"
            if iid in first_snap:
                timing[iid][key].append(first_snap[iid])

    def score(iid: int, default_pos: int) -> float:
        t = timing.get(iid)
        if not t:
            return float(default_pos) * 10
        n = len(t["win_snaps"]) + len(t["loss_snaps"])
        if n < 2:
            return float(default_pos) * 10

        # Presence bias: +1 if always in wins, -1 if always in losses
        win_pres  = len(t["win_snaps"])  / total_wins
        loss_pres = len(t["loss_snaps"]) / total_losses
        bias = win_pres - loss_pres           # positive = good item

        # Average snapshot it was first bought in WIN games (lower = earlier = better)
        avg_win_snap = (
            sum(t["win_snaps"]) / len(t["win_snaps"])
            if t["win_snaps"] else 20.0
        )

        confidence = min(1.0, n / 10)
        # Items bought early in wins AND with high win-presence get lowest score
        adjusted = avg_win_snap - bias * 4
        return default_pos * (1 - confidence * 0.7) + adjusted * (confidence * 0.7)

    scored = sorted(enumerate(default_plan), key=lambda x: score(x[1], x[0]))
    return [iid for _, iid in scored]


def _auto_learn(champion: str, role: str | None, db) -> None:
    """After a game ends, recompute learned order unless user has a manual order."""
    if not role:
        return
    existing = (
        db.query(ChampionBuildOrder)
        .filter(ChampionBuildOrder.champion_id == champion,
                ChampionBuildOrder.role == role)
        .first()
    )
    if existing and existing.source == "manual":
        return   # respect manual override

    from backend.advisor import BuildAdvisor
    advisor = BuildAdvisor(db)
    db_build = advisor._get_db_build(champion, role)
    if db_build:
        default_plan  = (db_build.starter_items or []) + (db_build.core_items or [])
        if db_build.boots:
            default_plan.append(db_build.boots)
        default_plan += db_build.situational_items or []
    else:
        return   # no build data, skip

    learned = _compute_learned_order(champion, role, default_plan, db)
    if not learned:
        return   # not enough data yet

    if existing:
        existing.item_order = learned
        existing.source     = "learned"
    else:
        db.add(ChampionBuildOrder(
            champion_id=champion, role=role,
            item_order=learned, source="learned",
        ))
    db.commit()
    logger.info(f"[BuildOrder] Auto-learned order for {champion}/{role}")


# ── Poller callbacks ──────────────────────────────────────────────────────────

async def on_state_update(state: GameState):
    """Called every poll tick — broadcast state + advice, snapshot every 60 s."""
    global _snapshot_index, _prev_events_count, _last_snapshot_time

    # ── Snapshot (throttled) ──────────────────────────────────────────────────
    now = time.monotonic()
    if _current_session is not None and (now - _last_snapshot_time) >= SNAPSHOT_INTERVAL:
        db = SessionLocal()
        try:
            save_snapshot(db, _current_session, state, _snapshot_index, _prev_events_count)
            _current_session.total_snapshots = _snapshot_index + 1
            db.commit()
        finally:
            db.close()
        _snapshot_index += 1
        _prev_events_count = len(state.events)
        _last_snapshot_time = now
        logger.info(f"[Recorder] Snapshot #{_snapshot_index} saved for session #{_current_session.id}")

    if manager.client_count == 0:
        return

    # ── Advice + broadcast ────────────────────────────────────────────────────
    db = SessionLocal()
    try:
        advisor = BuildAdvisor(db)
        advice = advisor.get_advice(state, skipped_ids=_skipped_item_ids)
    finally:
        db.close()

    advice_dict = advice.to_dict()  # skips already applied inside get_advice

    # Suppress alerts that fired within the cooldown window.
    # Alerts that pass cooldown are recorded so they won't repeat.
    advice_dict["alerts"] = _filter_alerts(
        advice_dict.get("alerts", []),
        state.active_player.hp_percent,
    )

    payload = {
        "type": "state_update",
        "data": state.summary,
        "advice": advice_dict,
    }
    await manager.broadcast(payload)


async def on_game_start(state: GameState):
    """Called once when a game is first detected — create DB session."""
    global _current_session, _snapshot_index, _prev_events_count, _last_snapshot_time
    _alert_last_fired.clear()   # fresh cooldown slate for each game

    logger.info(
        f"[Main] Game started — {state.active_player.champion_name} "
        f"({state.active_player.summoner_name})"
    )

    db = SessionLocal()
    try:
        _current_session = create_session(db, state)
        # Snapshot index 0 taken immediately so there's always at least one
        # data point even if the backend is restarted before the 60-second
        # interval fires — the orphan-cleanup code can then recover KDA from it.
        save_snapshot(db, _current_session, state, 0, 0)
        _current_session.total_snapshots = 1
        db.commit()
        logger.info(f"[Recorder] Session #{_current_session.id} created with initial snapshot")
    finally:
        db.close()

    _snapshot_index = 1             # next periodic snapshot is index 1
    _prev_events_count = len(state.events)
    _last_snapshot_time = time.monotonic()   # next snapshot fires after 60 s

    await manager.broadcast({
        "type": "game_start",
        "data": {
            "champion": state.active_player.champion_name,
            "summoner": state.active_player.summoner_name,
            "team": state.active_player.team,
            "enemies": [p.champion_name for p in state.enemy_players],
        }
    })


async def on_game_end():
    """Called when the game ends — close DB session."""
    global _current_session

    logger.info("[Main] Game ended.")

    if _current_session is not None:
        db = SessionLocal()
        try:
            close_session(db, _current_session, poller.last_state)
            logger.info(f"[Recorder] Session #{_current_session.id} closed — {_current_session.total_snapshots} snapshots")

            # Auto-apply learning for this champion/role (only if no manual order exists)
            champion = _current_session.champion_name
            role     = _current_session.role
            if champion and role:
                _auto_learn(champion, role, db)
        finally:
            db.close()
        _current_session = None

    await manager.broadcast({"type": "game_end", "data": {}})


# ── App lifespan ──────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("[Main] Initializing database...")
    init_db()

    # Self-healing seed — downloads champion/item data if DB is empty
    await ensure_seeded()

    # ── Item ID validation ─────────────────────────────────────────────────────
    # Checks every hardcoded item ID in advisor.py + counter_items.py against
    # the DB.  Logs a warning for anything missing or not on Summoner's Rift so
    # problems are caught at startup rather than discovered mid-game.
    from backend.validate_items import run_and_log as _validate_items
    _validate_items()

    # ── Orphan session cleanup ─────────────────────────────────────────────────
    # Sessions that were opened by a previous backend run but never closed
    # (e.g. Ctrl-C during a game) leave ended_at as NULL and KDA as NULL.
    # On startup we recover stats from the last snapshot and mark them closed.
    db_s = SessionLocal()
    try:
        orphans = (
            db_s.query(GameSession)
            .filter(GameSession.ended_at == None)  # noqa: E711
            .all()
        )
        for s in orphans:
            last_snap = (
                db_s.query(GameSnapshot)
                .filter(GameSnapshot.session_id == s.id)
                .order_by(GameSnapshot.snapshot_index.desc())
                .first()
            )
            if last_snap:
                if s.final_kills   is None: s.final_kills   = last_snap.kills
                if s.final_deaths  is None: s.final_deaths  = last_snap.deaths
                if s.final_assists is None: s.final_assists = last_snap.assists
                if s.final_level   is None: s.final_level   = last_snap.level
                if s.final_gold    is None: s.final_gold    = last_snap.gold
                if s.final_items   is None: s.final_items   = last_snap.items_owned
                if s.game_time_end is None: s.game_time_end = last_snap.game_time
                s.total_snapshots = last_snap.snapshot_index + 1
            s.ended_at = datetime.utcnow()
            if not s.outcome:
                s.outcome = "UNKNOWN"
        if orphans:
            db_s.commit()
            logger.info(f"[Main] Cleaned up {len(orphans)} orphaned session(s)")

        # ── Second pass: sessions closed but with null KDA ─────────────────────
        # Handles the case where on_game_end fired but active_player_full was
        # already gone, leaving final_kills NULL even though ended_at is set.
        null_kda = (
            db_s.query(GameSession)
            .filter(
                GameSession.ended_at != None,   # noqa: E711
                GameSession.final_kills == None, # noqa: E711
            )
            .all()
        )
        recovered = 0
        for s in null_kda:
            last_snap = (
                db_s.query(GameSnapshot)
                .filter(GameSnapshot.session_id == s.id)
                .order_by(GameSnapshot.snapshot_index.desc())
                .first()
            )
            if last_snap:
                s.final_kills   = last_snap.kills
                s.final_deaths  = last_snap.deaths
                s.final_assists = last_snap.assists
                if s.final_level   is None: s.final_level   = last_snap.level
                if s.final_gold    is None: s.final_gold    = last_snap.gold
                if s.final_items   is None: s.final_items   = last_snap.items_owned
                if s.game_time_end is None: s.game_time_end = last_snap.game_time
                recovered += 1
        if recovered:
            db_s.commit()
            logger.info(f"[Main] Recovered KDA for {recovered} session(s) with null stats")

        # ── Third pass: retroactively resolve UNKNOWN outcomes ─────────────────
        # Uses the structure-kill heuristic on stored raw_json snapshots.
        # Scans from the newest snapshot backwards until a result is found.
        unknown_sessions = (
            db_s.query(GameSession)
            .filter(
                GameSession.ended_at != None,   # noqa: E711
                GameSession.outcome == "UNKNOWN",
            )
            .all()
        )
        resolved = 0
        for s in unknown_sessions:
            snaps = (
                db_s.query(GameSnapshot)
                .filter(GameSnapshot.session_id == s.id)
                .order_by(GameSnapshot.snapshot_index.desc())
                .all()
            )
            player_team = None
            outcome_found = None
            for snap in snaps:
                raw = snap.raw_json or {}
                # Extract player team from raw snapshot
                if player_team is None:
                    try:
                        active = raw.get("activePlayer", {})
                        summ_name = active.get("summonerName", "")
                        for p in raw.get("allPlayers", []):
                            if p.get("summonerName") == summ_name:
                                player_team = p.get("team", "").upper()
                                break
                    except Exception:
                        pass

                if not player_team:
                    continue

                # Build event list from raw
                try:
                    from backend.game_state import GameEvent
                    raw_events = raw.get("events", {}).get("Events", [])
                    events = [GameEvent.from_raw(e) for e in raw_events]
                    outcome_found = _detect_outcome_from_structures(events, player_team)
                    if outcome_found:
                        break
                except Exception:
                    continue

            if outcome_found:
                s.outcome = outcome_found
                resolved += 1

        if resolved:
            db_s.commit()
            logger.info(f"[Main] Resolved outcome for {resolved} previously-UNKNOWN session(s)")
    finally:
        db_s.close()

    # ── Load permanently skipped items into memory ─────────────────────────────
    skip_s = SessionLocal()
    try:
        for row in skip_s.query(SkippedItem).all():
            _skipped_item_ids.add(row.item_id)
        logger.info(f"[Main] Loaded {len(_skipped_item_ids)} permanently skipped item(s)")
    finally:
        skip_s.close()

    # Register poller callbacks
    poller.on_state_update(on_state_update)
    poller.on_game_start(on_game_start)
    poller.on_game_end(on_game_end)

    # Start poller as background task
    task = asyncio.create_task(poller.start())
    logger.info("[Main] Poller started.")

    yield  # App is running

    # Shutdown
    poller.stop()
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    logger.info("[Main] Shutdown complete.")


# ── FastAPI app ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="LoL Build Advisor API",
    description="Real-time League of Legends build advisor",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Tighten this for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── REST endpoints ────────────────────────────────────────────────────────────

@app.get("/health")
async def root():
    return {
        "service": "LoL Build Advisor",
        "version": "0.1.0",
        "status": "running",
    }


@app.get("/champions")
async def get_champions():
    """All champions in DB, sorted alphabetically, for the champion picker."""
    db = SessionLocal()
    try:
        from backend.db.models import Champion
        champs = db.query(Champion).order_by(Champion.name).all()
        return [
            {
                "id":    c.champion_id,
                "name":  c.name,
                "title": c.title,
                "tags":  c.tags or [],
                "image": c.image_url,
            }
            for c in champs
        ]
    finally:
        db.close()


# ── Tier lists per role (ordered 1 = best, patch 16.9 meta) ──────────────────
# Champion IDs use Data Dragon format (no spaces, no apostrophes)
ROLE_TIERS: dict[str, list[str]] = {
    "TOP": [
        "Darius", "Camille", "Fiora", "Garen", "Malphite",
        "Sett", "Jax", "Irelia", "Aatrox", "Mordekaiser",
        "Tryndamere", "Gwen", "Nasus", "Illaoi", "Renekton",
        "Volibear", "Cho'Gath", "Teemo", "Kennen", "Quinn",
    ],
    "JUNGLE": [
        "Warwick", "Hecarim", "Vi", "Amumu", "MasterYi",
        "Kayn", "LeeSin", "Graves", "KhaZix", "Evelynn",
        "Shaco", "Nunu", "JarvanIV", "Rammus", "Sejuani",
        "Zac", "Volibear", "Kindred", "Rengar", "Elise",
    ],
    "MIDDLE": [
        "Ahri", "Veigar", "Lux", "Zed", "Annie",
        "Syndra", "Viktor", "Katarina", "Diana", "Fizz",
        "Orianna", "Ekko", "Talon", "LeBlanc", "Akali",
        "Yasuo", "Cassiopeia", "Ryze", "Brand", "VelKoz",
    ],
    "BOTTOM": [
        "Jinx", "Caitlyn", "MissFortune", "Jhin", "Ashe",
        "Sivir", "KaiSa", "Xayah", "Draven", "Vayne",
        "Ezreal", "Tristana", "Twitch", "Samira", "Lucian",
        "Aphelios", "KogMaw", "Varus", "Kalista", "Nilah",
    ],
    "UTILITY": [
        "Lux", "Blitzcrank", "Thresh", "Nami", "Leona",
        "Morgana", "Nautilus", "Soraka", "Janna", "Alistar",
        "Sona", "Zilean", "Zyra", "Brand", "Seraphine",
        "Pyke", "Bard", "Karma", "Milio", "Yuumi",
    ],
}

TIER_LABEL = ["S", "S", "S", "S", "S",   # 1-5
              "A", "A", "A", "A", "A",   # 6-10
              "B", "B", "B", "B", "B",   # 11-15
              "C", "C", "C", "C", "C"]   # 16-20


@app.get("/tier/{role}")
async def get_tier_list(role: str):
    """Top 20 champions for a role, ordered best-to-worst with tier labels."""
    role = role.upper()
    ordered_ids = ROLE_TIERS.get(role)
    if not ordered_ids:
        return {"error": f"Unknown role '{role}'", "valid_roles": list(ROLE_TIERS.keys())}

    db = SessionLocal()
    try:
        from backend.db.models import Champion
        # Fetch all at once then re-order to preserve tier ranking
        champ_map = {}
        for c in db.query(Champion).all():
            champ_map[c.champion_id] = c

        result = []
        for rank, cid in enumerate(ordered_ids, start=1):
            c = champ_map.get(cid)
            result.append({
                "rank":  rank,
                "tier":  TIER_LABEL[rank - 1],
                "id":    cid,
                "name":  c.name   if c else cid,
                "title": c.title  if c else "",
                "tags":  c.tags   if c else [],
                "image": c.image_url if c else None,
            })
        return result
    finally:
        db.close()


@app.get("/build/{champion_id}")
async def get_build(champion_id: str, role: str = "AUTO"):
    """
    Return a full build plan for champion_id + role without a live game.
    role: TOP | JUNGLE | MIDDLE | BOTTOM | UTILITY | AUTO (auto-detects best role)
    Includes: item sections, rune page, skill order.
    """
    db = SessionLocal()
    try:
        from backend.db.models import Champion, Item
        from backend.advisor import BuildAdvisor, ROLE_BUILDS
        from backend.rune_data import get_rune_page, get_skill_order

        champ = db.query(Champion).filter(Champion.champion_id == champion_id).first()
        if not champ:
            return {"error": f"Champion '{champion_id}' not found"}

        advisor = BuildAdvisor(db)
        damage_type = advisor._get_damage_type(champion_id, db)

        # Auto-detect sensible default role from tags
        if role == "AUTO":
            tags = set(champ.tags or [])
            if "Marksman" in tags:
                role = "BOTTOM"
            elif "Support" in tags:
                role = "UTILITY"
            elif "Fighter" in tags or "Tank" in tags:
                role = "TOP"       # Fighters + Tanks default to Top lane
            elif "Assassin" in tags:
                role = "MIDDLE"
            elif "Mage" in tags:
                role = "MIDDLE"
            else:
                role = "MIDDLE"

        # ── Items ──────────────────────────────────────────────────────────────
        role_map = ROLE_BUILDS.get(role, ROLE_BUILDS["MIDDLE"])
        dtype = damage_type if damage_type in role_map else list(role_map.keys())[0]
        plan_data = role_map.get(dtype, {})

        sections = {
            "starter":     plan_data.get("starter", []),
            "core":        plan_data.get("core", []),
            "boots":       [plan_data.get("boots_ap" if damage_type == "AP" else "boots_ad", 3047)],
            "situational": plan_data.get("situational", []),
        }

        def enrich(item_ids):
            result = []
            for iid in item_ids:
                item = db.query(Item).filter(Item.item_id == iid).first()
                if item:
                    result.append({
                        "id":        iid,
                        "name":      item.name,
                        "cost":      item.gold_total,
                        "plaintext": item.plaintext or "",
                        "tags":      item.tags or [],
                        "image":     item.image_url,
                    })
            return result

        # ── Runes ──────────────────────────────────────────────────────────────
        rune_page = get_rune_page(champion_id, role, damage_type)

        # ── Skill order ────────────────────────────────────────────────────────
        skill_order = get_skill_order(champion_id, damage_type)

        # ── Summoner spells ────────────────────────────────────────────────────
        DDR_SPELL = "https://ddragon.leagueoflegends.com/cdn/16.9.1/img/spell/"
        if role == "JUNGLE":
            summoners = [
                {"name": "Smite",   "image": DDR_SPELL + "SummonerSmite.png"},
                {"name": "Flash",   "image": DDR_SPELL + "SummonerFlash.png"},
            ]
        elif role == "UTILITY":
            summoners = [
                {"name": "Flash",   "image": DDR_SPELL + "SummonerFlash.png"},
                {"name": "Ignite",  "image": DDR_SPELL + "SummonerDot.png"},
            ]
        else:
            summoners = [
                {"name": "Flash",   "image": DDR_SPELL + "SummonerFlash.png"},
                {"name": "Ignite",  "image": DDR_SPELL + "SummonerDot.png"},
            ]

        return {
            "champion":     champ.name,
            "champion_id":  champion_id,
            "role":         role,
            "damage_type":  damage_type,
            "sections": {
                "starter":     enrich(sections["starter"]),
                "core":        enrich(sections["core"]),
                "boots":       enrich(sections["boots"]),
                "situational": enrich(sections["situational"]),
            },
            "full_order": enrich(
                sections["starter"] + sections["core"] +
                sections["boots"]   + sections["situational"]
            ),
            "runes":        rune_page,
            "skill_order":  skill_order,
            "summoners":    summoners,
            "available_roles": list(ROLE_BUILDS.keys()),
        }
    finally:
        db.close()


# ── Analytics endpoints ───────────────────────────────────────────────────────

@app.get("/analytics/summary")
async def analytics_summary():
    """Aggregated stats across all recorded game sessions."""
    db = SessionLocal()
    try:
        sessions = db.query(GameSession).all()
        total = len(sessions)
        if total == 0:
            return {
                "total_games": 0,
                "most_played": None,
                "most_played_games": 0,
                "avg_kills": 0, "avg_deaths": 0, "avg_assists": 0,
                "total_minutes": 0,
            }

        from collections import Counter
        champ_counts = Counter(s.champion_name for s in sessions)
        most_played, most_played_games = champ_counts.most_common(1)[0]

        scored = [s for s in sessions if s.final_kills is not None]
        avg_k = round(sum(s.final_kills   for s in scored) / len(scored), 1) if scored else 0
        avg_d = round(sum(s.final_deaths  for s in scored) / len(scored), 1) if scored else 0
        avg_a = round(sum(s.final_assists for s in scored) / len(scored), 1) if scored else 0

        total_secs = sum(
            (s.game_time_end or 0) - (s.game_time_start or 0)
            for s in sessions
        )

        return {
            "total_games": total,
            "most_played": most_played,
            "most_played_games": most_played_games,
            "avg_kills": avg_k,
            "avg_deaths": avg_d,
            "avg_assists": avg_a,
            "total_minutes": round(total_secs / 60),
        }
    finally:
        db.close()


@app.get("/analytics/sessions")
async def analytics_sessions(limit: int = 20, offset: int = 0):
    """Paginated list of recorded game sessions, newest first."""
    db = SessionLocal()
    try:
        rows = (
            db.query(GameSession)
            .order_by(GameSession.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        result = []
        for s in rows:
            duration_min = None
            if s.game_time_end and s.game_time_start is not None:
                duration_min = round((s.game_time_end - s.game_time_start) / 60)
            result.append({
                "id":           s.id,
                "champion":     s.champion_name,
                "role":         s.role,
                "summoner":     s.summoner_name,
                "date":         s.created_at.isoformat() if s.created_at else None,
                "duration_min": duration_min,
                "kills":        s.final_kills,
                "deaths":       s.final_deaths,
                "assists":      s.final_assists,
                "outcome":      s.outcome,
                "snapshots":    s.total_snapshots,
                "enemies":      s.enemies or [],
                "allies":       s.allies or [],
                "final_level":  s.final_level,
                "final_gold":   s.final_gold,
                "final_items":  s.final_items or [],
            })
        return result
    finally:
        db.close()


@app.get("/analytics/sessions/{session_id}/detail")
async def analytics_session_detail(session_id: int):
    """Full detail for a single game session — resolved items, snapshot timeline."""
    from fastapi import HTTPException
    db = SessionLocal()
    try:
        s = db.query(GameSession).filter(GameSession.id == session_id).first()
        if not s:
            raise HTTPException(status_code=404, detail="Session not found")

        duration_min = None
        if s.game_time_end and s.game_time_start is not None:
            duration_min = round((s.game_time_end - s.game_time_start) / 60)

        from backend.db.models import Item as ItemModel

        def resolve_items(item_ids):
            result = []
            for iid in (item_ids or []):
                item = db.query(ItemModel).filter(ItemModel.item_id == iid).first()
                if item:
                    result.append({
                        "id":    iid,
                        "name":  item.name,
                        "image": item.image_url,
                    })
            return result

        # Ordered snapshots for timeline
        ordered_snaps = sorted(s.snapshots, key=lambda sn: sn.snapshot_index)

        snapshots = [
            {
                "index":      snap.snapshot_index,
                "game_time":  snap.game_time_str,
                "level":      snap.level,
                "gold":       snap.gold,
                "kills":      snap.kills,
                "deaths":     snap.deaths,
                "assists":    snap.assists,
                "hp_percent": snap.hp_percent,
                "items":      snap.items_display or [],
                "new_events": snap.new_events or [],
            }
            for snap in ordered_snaps
        ]

        # Fall back to last snapshot's items when final_items was never written
        raw_final_items = s.final_items
        if not raw_final_items and ordered_snaps:
            raw_final_items = ordered_snaps[-1].items_owned

        return {
            "id":              s.id,
            "champion":        s.champion_name,
            "role":            s.role,
            "summoner":        s.summoner_name,
            "date":            s.created_at.isoformat() if s.created_at else None,
            "duration_min":    duration_min,
            "kills":           s.final_kills,
            "deaths":          s.final_deaths,
            "assists":         s.final_assists,
            "outcome":         s.outcome,
            "allies":          s.allies or [],
            "enemies":         s.enemies or [],
            "final_level":     s.final_level,
            "final_gold":      s.final_gold,
            "final_items":     resolve_items(raw_final_items or []),
            "total_snapshots": s.total_snapshots,
            "snapshots":       snapshots,
        }
    finally:
        db.close()


# ── Item skip endpoints ───────────────────────────────────────────────────────

@app.get("/advisor/skipped-items")
async def list_skipped_items():
    """Return all permanently skipped items."""
    db = SessionLocal()
    try:
        rows = db.query(SkippedItem).order_by(SkippedItem.created_at.desc()).all()
        return [{"item_id": r.item_id, "name": r.name} for r in rows]
    finally:
        db.close()


@app.post("/advisor/skip-item")
async def skip_item(payload: dict):
    """Permanently skip an item from in-game recommendations."""
    item_id = int(payload.get("item_id", 0))
    name    = payload.get("name", "")
    if not item_id:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="item_id required")

    db = SessionLocal()
    try:
        existing = db.query(SkippedItem).filter(SkippedItem.item_id == item_id).first()
        if not existing:
            db.add(SkippedItem(item_id=item_id, name=name))
            db.commit()
        _skipped_item_ids.add(item_id)
        logger.info(f"[Skip] Permanently skipped item {item_id} ({name})")
        return {"ok": True, "item_id": item_id, "name": name}
    finally:
        db.close()


@app.delete("/advisor/skip-item/{item_id}")
async def unskip_item(item_id: int):
    """Remove an item from the permanent skip list."""
    db = SessionLocal()
    try:
        db.query(SkippedItem).filter(SkippedItem.item_id == item_id).delete()
        db.commit()
        _skipped_item_ids.discard(item_id)
        logger.info(f"[Skip] Unskipped item {item_id}")
        return {"ok": True, "item_id": item_id}
    finally:
        db.close()


# ── Build order endpoints ─────────────────────────────────────────────────────

@app.get("/advisor/build-order/{champion}/{role}")
async def get_build_order(champion: str, role: str):
    """Get custom build order for champion/role, or null if using default."""
    db = SessionLocal()
    try:
        row = (
            db.query(ChampionBuildOrder)
            .filter(ChampionBuildOrder.champion_id == champion,
                    ChampionBuildOrder.role == role)
            .first()
        )
        if not row:
            return {"champion": champion, "role": role, "item_order": None, "source": None}
        return {
            "champion":   champion,
            "role":       role,
            "item_order": row.item_order,
            "source":     row.source,
        }
    finally:
        db.close()


@app.post("/advisor/build-order/{champion}/{role}")
async def set_build_order(champion: str, role: str, payload: dict):
    """Save a custom item order for champion/role."""
    item_order = payload.get("item_order", [])
    source     = payload.get("source", "manual")
    db = SessionLocal()
    try:
        row = (
            db.query(ChampionBuildOrder)
            .filter(ChampionBuildOrder.champion_id == champion,
                    ChampionBuildOrder.role == role)
            .first()
        )
        if row:
            row.item_order = item_order
            row.source     = source
        else:
            row = ChampionBuildOrder(
                champion_id=champion,
                role=role,
                item_order=item_order,
                source=source,
            )
            db.add(row)
        db.commit()
        logger.info(f"[BuildOrder] Saved {source} order for {champion}/{role}: {len(item_order)} items")
        return {"ok": True}
    finally:
        db.close()


@app.delete("/advisor/build-order/{champion}/{role}")
async def reset_build_order(champion: str, role: str):
    """Remove custom build order — reverts to default/learned."""
    db = SessionLocal()
    try:
        db.query(ChampionBuildOrder).filter(
            ChampionBuildOrder.champion_id == champion,
            ChampionBuildOrder.role == role,
        ).delete()
        db.commit()
        logger.info(f"[BuildOrder] Reset order for {champion}/{role}")
        return {"ok": True}
    finally:
        db.close()


@app.post("/advisor/build-order/{champion}/{role}/learn")
async def learn_build_order(champion: str, role: str):
    """Compute and save a learned build order from match history."""
    db = SessionLocal()
    try:
        # Get the default plan first (need advisor for this)
        from backend.advisor import BuildAdvisor, ROLE_BUILDS, MID_ITEMS, AD_TAGS, AP_TAGS
        advisor = BuildAdvisor(db)
        db_build = advisor._get_db_build(champion, role)
        if db_build:
            default_plan = (db_build.starter_items or []) + (db_build.core_items or [])
            if db_build.boots:
                default_plan.append(db_build.boots)
            default_plan += db_build.situational_items or []
        else:
            # Fallback plan (simplified — no state available)
            role_map  = ROLE_BUILDS.get(role, MID_ITEMS)
            plan_data = list(role_map.values())[0]
            default_plan  = []
            default_plan += plan_data.get("starter", [])
            default_plan += plan_data.get("core", [])
            default_plan.append(plan_data.get("boots_ad", 3047))
            default_plan += plan_data.get("situational", [])

        learned = _compute_learned_order(champion, role, default_plan, db)
        if not learned:
            return {"ok": False, "reason": "Not enough game history (need >= 3 games with WIN/LOSS outcome)"}

        # Save
        row = (
            db.query(ChampionBuildOrder)
            .filter(ChampionBuildOrder.champion_id == champion,
                    ChampionBuildOrder.role == role)
            .first()
        )
        if row and row.source == "manual":
            return {"ok": False, "reason": "Manual override exists — delete it first to use learning"}
        if row:
            row.item_order = learned
            row.source     = "learned"
        else:
            db.add(ChampionBuildOrder(
                champion_id=champion, role=role,
                item_order=learned, source="learned",
            ))
        db.commit()
        logger.info(f"[BuildOrder] Learned order for {champion}/{role}: {learned}")
        return {"ok": True, "item_order": learned}
    finally:
        db.close()


# ── Admin / DB management endpoints ──────────────────────────────────────────

def _list_backups():
    """Return metadata for all backup files sorted newest first."""
    if not os.path.isdir(BACKUP_DIR):
        return []
    files = []
    for name in os.listdir(BACKUP_DIR):
        if not name.endswith(".db"):
            continue
        path = os.path.join(BACKUP_DIR, name)
        stat = os.stat(path)
        files.append({
            "name":         name,
            "path":         path,
            "size_bytes":   stat.st_size,
            "created_at":   datetime.fromtimestamp(stat.st_mtime).isoformat(),
        })
    files.sort(key=lambda f: f["created_at"], reverse=True)
    return files


@app.get("/admin/db/stats")
async def admin_db_stats():
    """DB file size, row counts, backup directory, list of backups."""
    db = SessionLocal()
    try:
        session_count  = db.query(GameSession).count()
        snapshot_count = db.query(GameSnapshot).count()
    finally:
        db.close()

    db_size = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0

    return {
        "db_path":        DB_PATH,
        "db_size_bytes":  db_size,
        "backup_dir":     BACKUP_DIR,
        "sessions":       session_count,
        "snapshots":      snapshot_count,
        "backups":        _list_backups(),
    }


@app.post("/admin/db/backup")
async def admin_db_backup():
    """Hot-copy the SQLite DB to data/backups/ without stopping the server."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest  = os.path.join(BACKUP_DIR, f"lol_advisor_{stamp}.db")

    # sqlite3.backup() is safe under concurrent writes
    src_conn  = sqlite3.connect(DB_PATH)
    dest_conn = sqlite3.connect(dest)
    try:
        src_conn.backup(dest_conn)
    finally:
        src_conn.close()
        dest_conn.close()

    size = os.path.getsize(dest)
    logger.info(f"[Admin] Backup created: {dest} ({size} bytes)")
    return {"ok": True, "file": os.path.basename(dest), "path": dest, "size_bytes": size}


@app.get("/admin/db/backups")
async def admin_list_backups():
    """List all backup files."""
    return _list_backups()


@app.post("/admin/db/restore")
async def admin_db_restore(filename: str):
    """
    Restore the database from a named backup file.
    Uses sqlite3's backup API so it's safe even while connected.
    Disposes the SQLAlchemy pool first so no stale connections remain.
    """
    # Prevent path traversal
    if any(c in filename for c in (os.sep, "/", "\\", "..")):
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Invalid filename")
    if not filename.endswith(".db"):
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Not a .db file")

    backup_path = os.path.join(BACKUP_DIR, filename)
    if not os.path.isfile(backup_path):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Backup '{filename}' not found")

    # Release all SQLAlchemy pool connections before touching the file
    from backend.db.database import engine
    engine.dispose()

    src_conn = sqlite3.connect(backup_path)
    dst_conn = sqlite3.connect(DB_PATH)
    try:
        src_conn.backup(dst_conn)
    finally:
        src_conn.close()
        dst_conn.close()

    logger.info(f"[Admin] Restored from backup: {filename}")
    return {"ok": True, "restored_from": filename}


@app.delete("/admin/db/backups/{filename}")
async def admin_delete_backup(filename: str):
    """Permanently delete a single backup file."""
    if any(c in filename for c in (os.sep, "/", "\\", "..")):
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Invalid filename")

    path = os.path.join(BACKUP_DIR, filename)
    if not os.path.isfile(path):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Backup not found")

    os.remove(path)
    logger.info(f"[Admin] Deleted backup: {filename}")
    return {"ok": True, "deleted": filename}


@app.post("/admin/db/wipe-history")
async def admin_wipe_history():
    """Delete all game sessions and snapshots. Reference data (champions/items) is untouched."""
    db = SessionLocal()
    try:
        snap_count = db.query(GameSnapshot).count()
        sess_count = db.query(GameSession).count()
        db.query(GameSnapshot).delete()
        db.query(GameSession).delete()
        db.commit()
        logger.info(f"[Admin] Wiped {sess_count} sessions, {snap_count} snapshots")
        return {"ok": True, "sessions_deleted": sess_count, "snapshots_deleted": snap_count}
    finally:
        db.close()


@app.post("/admin/db/nuke")
async def admin_db_nuke():
    """
    Nuke all user data: game sessions, snapshots, and permanently skipped items.
    Champion/item reference data is kept so no re-download is needed.
    The skip list is cleared — item recommendations reset to default.
    """
    db = SessionLocal()
    try:
        snap_count = db.query(GameSnapshot).count()
        sess_count = db.query(GameSession).count()
        skip_count = db.query(SkippedItem).count()
        db.query(GameSnapshot).delete()
        db.query(GameSession).delete()
        db.query(SkippedItem).delete()
        db.commit()
        _skipped_item_ids.clear()
        logger.info(f"[Admin] Nuked DB: {sess_count} sessions, {snap_count} snapshots, {skip_count} skipped items")
        return {
            "ok": True,
            "sessions_deleted":  sess_count,
            "snapshots_deleted": snap_count,
            "skips_cleared":     skip_count,
        }
    finally:
        db.close()


@app.get("/status")
async def get_status():
    return {
        "poller_status": poller.status,
        "ws_clients": manager.client_count,
        "game_running": poller.status == GameStatus.IN_GAME,
    }


@app.get("/advice")
async def get_advice() -> Dict[str, Any]:
    """Return current build advice for the active player."""
    if poller.last_state is None:
        return {"error": "No active game", "game_running": False}

    db = SessionLocal()
    try:
        advisor = BuildAdvisor(db)
        advice = advisor.get_advice(poller.last_state)
        return {"game_running": True, "advice": advice.to_dict()}
    finally:
        db.close()


@app.post("/test/mock-game")
async def push_mock_game():
    """Push a realistic mock game state to all WS clients (for UI testing)."""
    from backend.game_state import GameState
    MOCK = {
        "activePlayer": {
            "summonerName": "Prahjister#NA1", "level": 13, "currentGold": 2787.0,
            "championStats": {"abilityPower": 0, "attackDamage": 182, "armor": 107,
                              "magicResist": 54, "attackSpeed": 0.88, "moveSpeed": 345,
                              "currentHealth": 1155, "maxHealth": 2100},
            "abilities": {
                "Q": {"id": "AlphaStrike", "displayName": "Alpha Strike", "abilityLevel": 5},
                "W": {"id": "Meditate",    "displayName": "Meditate",     "abilityLevel": 1},
                "E": {"id": "WujuStyle",   "displayName": "Wuju Style",   "abilityLevel": 5},
                "R": {"id": "Highlander",  "displayName": "Highlander",   "abilityLevel": 2},
            },
            "fullRunes": {"keystone": {"displayName": "Lethal Tempo"},
                          "primaryRuneTree": {"displayName": "Precision"},
                          "secondaryRuneTree": {"displayName": "Domination"}},
        },
        "allPlayers": [
            {"summonerName": "Prahjister#NA1", "championName": "Master Yi", "isBot": False,
             "isDead": False, "team": "CHAOS", "level": 13, "position": "JUNGLE",
             "scores": {"kills": 4, "deaths": 1, "assists": 4},
             "items": [
                 {"itemID": 3153, "displayName": "Blade of The Ruined King", "count": 1, "price": 3200, "canUse": False, "consumable": False},
                 {"itemID": 6672, "displayName": "Kraken Slayer",            "count": 1, "price": 3000, "canUse": False, "consumable": False},
                 {"itemID": 3047, "displayName": "Plated Steelcaps",         "count": 1, "price": 1100, "canUse": False, "consumable": False},
             ]},
            {"summonerName": "Ally1", "championName": "Trundle", "isBot": False, "isDead": False,
             "team": "CHAOS", "level": 11, "position": "TOP",
             "scores": {"kills": 2, "deaths": 3, "assists": 5}, "items": []},
            {"summonerName": "Enemy1", "championName": "Zed",      "isBot": False, "isDead": False,
             "team": "ORDER", "level": 14, "position": "MIDDLE",
             "scores": {"kills": 6, "deaths": 1, "assists": 2}, "items": []},
            {"summonerName": "Enemy2", "championName": "Caitlyn",  "isBot": False, "isDead": False,
             "team": "ORDER", "level": 12, "position": "BOTTOM",
             "scores": {"kills": 4, "deaths": 2, "assists": 1}, "items": []},
            {"summonerName": "Enemy3", "championName": "LeBlanc",  "isBot": False, "isDead": False,
             "team": "ORDER", "level": 13, "position": "MIDDLE",
             "scores": {"kills": 3, "deaths": 2, "assists": 4}, "items": []},
            {"summonerName": "Enemy4", "championName": "Morgana",  "isBot": False, "isDead": False,
             "team": "ORDER", "level": 11, "position": "UTILITY",
             "scores": {"kills": 1, "deaths": 4, "assists": 7}, "items": []},
            {"summonerName": "Enemy5", "championName": "Seraphine","isBot": False, "isDead": False,
             "team": "ORDER", "level": 11, "position": "BOTTOM",
             "scores": {"kills": 0, "deaths": 3, "assists": 6}, "items": []},
        ],
        "events": {"Events": [
            {"EventName": "GameStart",       "EventID": 0, "EventTime": 0.0},
            {"EventName": "MinionsSpawning", "EventID": 1, "EventTime": 65.0},
            {"EventName": "DragonKill",      "EventID": 2, "EventTime": 480.0,  "KillerName": "Prahjister#NA1", "DragonType": "Earth"},
            {"EventName": "DragonKill",      "EventID": 3, "EventTime": 600.0,  "KillerName": "Enemy1",          "DragonType": "Infernal"},
            {"EventName": "DragonKill",      "EventID": 4, "EventTime": 720.0,  "KillerName": "Enemy2",          "DragonType": "Ocean"},
            {"EventName": "DragonKill",      "EventID": 5, "EventTime": 820.0,  "KillerName": "Enemy1",          "DragonType": "Mountain"},
            {"EventName": "BaronKill",       "EventID": 6, "EventTime": 1240.0, "KillerName": "Ally1"},
        ]},
        "gameData": {"gameMode": "CLASSIC", "gameTime": 870.0, "mapNumber": 11,
                     "mapName": "Map11", "mapTerrain": "Default"},
    }
    state = GameState.from_raw(MOCK)
    db = SessionLocal()
    try:
        advisor = BuildAdvisor(db)
        advice = advisor.get_advice(state)
    finally:
        db.close()
    await manager.broadcast({
        "type": "state_update",
        "data": state.summary,
        "advice": advice.to_dict(),
    })
    return {"ok": True, "clients_notified": manager.client_count}


@app.get("/gamestate")
async def get_gamestate() -> Dict[str, Any]:
    if poller.last_state is None:
        return {"error": "No active game", "game_running": False}

    state = poller.last_state
    return {
        "game_running": True,
        "summary": state.summary,
        "active_player": {
            "champion": state.active_player.champion_name,
            "level": state.active_player.level,
            "gold": state.active_player.current_gold,
            "hp_percent": state.active_player.hp_percent,
            "attack_damage": state.active_player.attack_damage,
            "ability_power": state.active_player.ability_power,
            "armor": state.active_player.armor,
            "magic_resist": state.active_player.magic_resist,
            "abilities": {
                key: {
                    "name": ab.display_name,
                    "level": ab.level
                }
                for key, ab in state.active_player.abilities.items()
            },
        },
        "items_owned": state.active_player_item_ids,
        "allies": [
            {"champion": p.champion_name, "level": p.level, "kda": p.kda_str}
            for p in state.ally_players
        ],
        "enemies": [
            {"champion": p.champion_name, "level": p.level, "kda": p.kda_str}
            for p in state.enemy_players
        ],
        "game": {
            "time": state.game_data.game_time_str,
            "phase": state.game_data.game_phase,
            "mode": state.game_data.game_mode,
        },
        "recent_events": [
            {"name": e.event_name, "time": e.game_time}
            for e in state.recent_events[-10:]
        ],
    }


# ── TTS endpoints ────────────────────────────────────────────────────────────

@app.get("/tts")
async def tts(
    text: str = Query(..., max_length=300),
    voice: str = Query(default=DEFAULT_VOICE),
):
    """
    Generate neural speech for *text* and return MP3 audio bytes.
    Falls back gracefully — frontend uses Web Speech API if this fails.
    """
    try:
        audio = await generate_audio(text, voice=voice)
        return Response(content=audio, media_type="audio/mpeg")
    except Exception as e:
        logger.warning(f"[TTS] Generation failed: {e}")
        # Return 503 so the frontend knows to use its fallback
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail="TTS unavailable")


@app.get("/tts/voices")
async def tts_voices():
    """List available en-US neural voices."""
    return await list_english_voices()


# ── Strategy pipeline endpoints ───────────────────────────────────────────────

_pipeline_process: Optional[subprocess.Popen] = None


@app.get("/pipeline/status")
async def pipeline_status():
    """Return the most recent pipeline run row for live progress display."""
    db = SessionLocal()
    try:
        run = db.query(PipelineRun).order_by(PipelineRun.id.desc()).first()
        if not run:
            return {"status": "idle", "run": None}
        return {
            "status": run.status,
            "run": {
                "id": run.id,
                "patch": run.patch,
                "selection_mode": run.selection_mode,
                "selection_value": run.selection_value,
                "champions_processed": run.champions_processed,
                "total_champions": run.total_champions,
                "current_champion": run.current_champion,
                "started_at": run.started_at.isoformat() if run.started_at else None,
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
                "errors": run.errors or [],
                "progress_pct": (
                    round(100 * run.champions_processed / run.total_champions)
                    if run.total_champions else 0
                ),
            },
        }
    finally:
        db.close()


@app.post("/pipeline/start")
async def pipeline_start(
    mode: str = Body(...),           # "champion" | "role" | "tier" | "all" | "resume"
    value: str = Body(default=""),   # "Jinx" | "TOP,MID" | "S,A" | "" | ""
    patch: str = Body(default=""),
    dry_run: bool = Body(default=False),
):
    """
    Launch build_strategies.py as a background subprocess.
    Returns immediately — poll /pipeline/status for progress.
    """
    global _pipeline_process

    if _pipeline_process and _pipeline_process.poll() is None:
        return {"started": False, "reason": "Pipeline is already running"}

    cmd = [sys.executable, "build_strategies.py"]

    if mode == "champion" and value:
        cmd += ["--champion", value]
    elif mode == "role" and value:
        cmd += ["--role"] + value.split(",")
    elif mode == "tier" and value:
        cmd += ["--tier"] + value.split(",")
    elif mode == "all":
        cmd += ["--all"]
    elif mode == "resume":
        cmd += ["--resume"]
    elif mode == "community":
        cmd += ["--sync-community"]

    if patch:
        cmd += ["--patch", patch]
    if dry_run:
        cmd += ["--dry-run"]

    _pipeline_process = subprocess.Popen(
        cmd,
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    )
    return {"started": True, "pid": _pipeline_process.pid, "cmd": " ".join(cmd)}


@app.post("/pipeline/stop")
async def pipeline_stop():
    """Terminate a running pipeline process."""
    global _pipeline_process
    if _pipeline_process and _pipeline_process.poll() is None:
        _pipeline_process.terminate()
        return {"stopped": True}
    return {"stopped": False, "reason": "No pipeline running"}


@app.get("/pipeline/runs")
async def pipeline_runs():
    """Return last 10 pipeline run records."""
    db = SessionLocal()
    try:
        runs = db.query(PipelineRun).order_by(PipelineRun.id.desc()).limit(10).all()
        return [
            {
                "id": r.id,
                "patch": r.patch,
                "selection_mode": r.selection_mode,
                "selection_value": r.selection_value,
                "status": r.status,
                "champions_processed": r.champions_processed,
                "total_champions": r.total_champions,
                "started_at": r.started_at.isoformat() if r.started_at else None,
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
                "error_count": len(r.errors or []),
            }
            for r in runs
        ]
    finally:
        db.close()


@app.get("/pipeline/strategies")
async def list_strategies(
    champion: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    verified_only: bool = Query(False),
):
    """List champion strategy rows with optional filters."""
    db = SessionLocal()
    try:
        q = db.query(ChampionStrategy)
        if champion:
            q = q.filter(ChampionStrategy.champion_id == champion)
        if role:
            q = q.filter(ChampionStrategy.role == role)
        if source:
            q = q.filter(ChampionStrategy.source == source)
        if verified_only:
            q = q.filter(ChampionStrategy.community_verified == True)
        rows = q.order_by(
            ChampionStrategy.community_verified.desc(),
            ChampionStrategy.confidence_score.desc(),
        ).all()
        return [_strategy_to_dict(r) for r in rows]
    finally:
        db.close()


@app.get("/pipeline/strategies/coverage")
async def strategies_coverage():
    """
    Return coverage map: for each champion, which roles have strategy data.
    Used by the Strategy Studio coverage grid.
    """
    db = SessionLocal()
    try:
        from backend.db.models import Champion
        all_champs = db.query(Champion).order_by(Champion.champion_id).all()
        rows = db.query(
            ChampionStrategy.champion_id,
            ChampionStrategy.role,
            ChampionStrategy.community_verified,
            ChampionStrategy.confidence_score,
        ).all()

        # Build lookup: {champion_id: {role: {"verified": bool, "confidence": float}}}
        coverage: dict = {}
        for row in rows:
            if row.champion_id not in coverage:
                coverage[row.champion_id] = {}
            existing = coverage[row.champion_id].get(row.role, {})
            if row.community_verified or row.confidence_score > existing.get("confidence", 0):
                coverage[row.champion_id][row.role] = {
                    "verified": row.community_verified,
                    "confidence": row.confidence_score,
                }

        return {
            "champions": [
                {
                    "id": c.champion_id,
                    "name": c.name,
                    "image_url": c.image_url,
                    "roles": coverage.get(c.champion_id, {}),
                }
                for c in all_champs
            ]
        }
    finally:
        db.close()


@app.get("/pipeline/strategies/{champion}/{role}")
async def get_strategy(champion: str, role: str):
    """Get the best strategy for a champion/role (for the editor panel)."""
    db = SessionLocal()
    try:
        row = (
            db.query(ChampionStrategy)
            .filter_by(champion_id=champion, role=role)
            .order_by(
                ChampionStrategy.community_verified.desc(),
                ChampionStrategy.confidence_score.desc(),
            )
            .first()
        )
        if not row:
            return {"found": False}
        return {"found": True, "strategy": _strategy_to_dict(row)}
    finally:
        db.close()


@app.put("/pipeline/strategies/{strategy_id}")
async def update_strategy(strategy_id: int, data: dict = Body(...)):
    """Update editable fields on a strategy row."""
    db = SessionLocal()
    try:
        row = db.query(ChampionStrategy).filter_by(id=strategy_id).first()
        if not row:
            return {"updated": False, "reason": "Not found"}
        editable = [
            "playstyle_summary", "early_game_plan", "mid_game_plan", "late_game_plan",
            "win_condition", "ability_priority", "avoid_tips", "keystone_note",
            "powerspikes", "community_verified",
        ]
        for field in editable:
            if field in data:
                setattr(row, field, data[field])
        db.commit()
        return {"updated": True, "strategy": _strategy_to_dict(row)}
    finally:
        db.close()


@app.post("/pipeline/sync-community")
async def sync_community():
    """Re-read strategies/ JSON files and upsert into DB."""
    db = SessionLocal()
    try:
        from backend.pipeline.community_sync import sync_community_strategies
        result = sync_community_strategies(db)
        return result
    finally:
        db.close()


@app.get("/pipeline/sources")
async def list_sources():
    """List custom scrape sources."""
    db = SessionLocal()
    try:
        rows = db.query(CustomScrapeSource).order_by(CustomScrapeSource.id).all()
        return [
            {
                "id": r.id,
                "name": r.name,
                "url_template": r.url_template,
                "source_type": r.source_type,
                "enabled": r.enabled,
                "added_at": r.added_at.isoformat() if r.added_at else None,
            }
            for r in rows
        ]
    finally:
        db.close()


@app.post("/pipeline/sources")
async def add_source(data: dict = Body(...)):
    """Add a custom scrape source with a {champion} URL template."""
    db = SessionLocal()
    try:
        source = CustomScrapeSource(
            name=data["name"],
            url_template=data["url_template"],
            source_type=data.get("source_type", "prose"),
            enabled=data.get("enabled", True),
        )
        db.add(source)
        db.commit()
        db.refresh(source)
        return {"id": source.id, "name": source.name}
    finally:
        db.close()


@app.put("/pipeline/sources/{source_id}")
async def update_source(source_id: int, data: dict = Body(...)):
    """Toggle enabled or update a custom source."""
    db = SessionLocal()
    try:
        row = db.query(CustomScrapeSource).filter_by(id=source_id).first()
        if not row:
            return {"updated": False}
        for field in ["name", "url_template", "source_type", "enabled"]:
            if field in data:
                setattr(row, field, data[field])
        db.commit()
        return {"updated": True}
    finally:
        db.close()


@app.delete("/pipeline/sources/{source_id}")
async def delete_source(source_id: int):
    """Remove a custom scrape source."""
    db = SessionLocal()
    try:
        row = db.query(CustomScrapeSource).filter_by(id=source_id).first()
        if row:
            db.delete(row)
            db.commit()
        return {"deleted": bool(row)}
    finally:
        db.close()


def _strategy_to_dict(row: ChampionStrategy) -> dict:
    return {
        "id": row.id,
        "champion_id": row.champion_id,
        "role": row.role,
        "patch": row.patch,
        "source": row.source,
        "playstyle_summary": row.playstyle_summary,
        "early_game_plan": row.early_game_plan,
        "mid_game_plan": row.mid_game_plan,
        "late_game_plan": row.late_game_plan,
        "win_condition": row.win_condition,
        "ability_priority": row.ability_priority,
        "powerspikes": row.powerspikes or [],
        "avoid_tips": row.avoid_tips,
        "keystone_note": row.keystone_note,
        "confidence_score": row.confidence_score,
        "community_verified": row.community_verified,
        "scraped_at": row.scraped_at.isoformat() if row.scraped_at else None,
    }


# ── WebSocket endpoint ────────────────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    logger.info("[WS] New frontend client connected.")

    try:
        # Send current state immediately on connect
        if poller.last_state:
            await manager.send_personal(websocket, {
                "type": "initial_state",
                "data": poller.last_state.summary,
            })
        else:
            await manager.send_personal(websocket, {
                "type": "no_game",
                "data": {"message": "Waiting for LoL game to start..."},
            })

        # Keep connection alive — clients send pings
        while True:
            msg = await websocket.receive_text()
            # Handle any client → server messages here
            if msg == "ping":
                await manager.send_personal(websocket, {"type": "pong"})

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("[WS] Frontend client disconnected.")


# ── Serve frontend ───────────────────────────────────────────────────────────
# Mount the built React app so http://localhost:8000 serves the UI.
# Run `npm run build` in the frontend folder to update the dist.

_DIST = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")

_NO_CACHE = {"Cache-Control": "no-cache, no-store, must-revalidate"}

# MIME-type map — bypasses the Windows registry which often maps .js → text/plain
_MIME: dict[str, str] = {
    ".js":   "application/javascript",
    ".mjs":  "application/javascript",
    ".css":  "text/css",
    ".html": "text/html",
    ".svg":  "image/svg+xml",
    ".ico":  "image/x-icon",
    ".png":  "image/png",
    ".woff2": "font/woff2",
    ".woff":  "font/woff",
}

def _mime(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    return _MIME.get(ext, "application/octet-stream")

if os.path.isdir(_DIST):
    # Serve /assets/* with explicit MIME types and no-cache headers so the
    # browser never reuses a cached copy with the wrong Content-Type.
    @app.get("/assets/{filename:path}", include_in_schema=False)
    async def serve_asset(filename: str):
        from fastapi import HTTPException
        file_path = os.path.join(_DIST, "assets", filename)
        if not os.path.isfile(file_path):
            raise HTTPException(status_code=404)
        return FileResponse(file_path, media_type=_mime(filename), headers=_NO_CACHE)

    @app.get("/favicon.svg", include_in_schema=False)
    async def favicon():
        return FileResponse(os.path.join(_DIST, "favicon.svg"),
                            media_type="image/svg+xml", headers=_NO_CACHE)

    # Catch-all: serve index.html for any unmatched route
    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str):
        return FileResponse(os.path.join(_DIST, "index.html"),
                            media_type="text/html", headers=_NO_CACHE)
else:
    logger.warning("[Main] frontend/dist not found — run `npm run build` in the frontend folder")


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info",
    )
