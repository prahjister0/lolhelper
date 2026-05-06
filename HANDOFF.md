# LoL Advisor — Context Handoff

**Project location:** `C:\Users\Karl\Documents\Projects\lolhelper`  
**Run:** `start.bat` → opens `http://localhost:8000`  
**Python:** plain `python` (miniforge, packages installed globally)  
**Frontend build:** `cd frontend && npm run build` (output served by FastAPI from `frontend/dist`)  
**Git:** repo initialised, one commit (`99492d8 Initial commit`)

---

## What the app does

Real-time LoL companion. Polls `https://127.0.0.1:2999/liveclientdata/allgamedata` (LoL Live Client API, self-signed cert, SSL verify disabled). Parses game state → generates item build advice → streams to browser via WebSocket. Also records every game to SQLite and shows history on a dashboard.

**In-game panel shows:** next item to buy, full build path with ↑↓ reorder and skip (session/permanent), stat bar, alerts (TTS + visual), enemy threat summary.  
**Waiting/dashboard panel shows:** history stats, recent games table (CSS grid, 500px wide), DB management (backup/wipe/nuke), skipped items manager.

---

## Architecture

```
backend/
  main.py          FastAPI app. Poller callbacks, recording, all REST + WS endpoints.
  advisor.py       BuildAdvisor — item advice engine, counter-item detection.
  poller.py        GamePoller — async poll loop, fires on_state_update / on_game_start / on_game_end callbacks.
  recorder.py      create_session / save_snapshot / close_session / _detect_outcome / _detect_outcome_from_structures
  game_state.py    Typed dataclasses parsed from raw API JSON (GameState, GameEvent, ActivePlayer, etc.)
  tts.py           edge-tts wrapper for spoken alerts.
  websocket_manager.py  Manages WS client set, broadcast helper.
  db/
    database.py    SQLAlchemy engine + SessionLocal. DB at data/lol_advisor.db
    models.py      All ORM models (see below).
  scraper/
    ddragon.py     Data Dragon scraper — downloads champion + item data on first run.
  startup.py       ensure_seeded() — calls ddragon scraper if tables are empty.

frontend/src/
  App.jsx          Root component. Routing between in-game view and waiting/dashboard view.
  hooks/
    useAdvisor.js  WebSocket hook. Reconnects every 3s. Handles: initial_state, state_update, game_start, game_end, no_game.
  components/
    Header.jsx     Champion name + game time. Yellow dot when waiting, green when in-game.
    StatsBar.jsx   Level, gold, HP, KDA, items owned count.
    Alerts.jsx     Alert banners (also TTS'd server-side).
    NextItem.jsx   Highlighted next-item-to-buy card with skip button.
    BuildPath.jsx  Full ordered list: owned (✓) and pending (→/○) with ↑↓ reorder + skip.
    Enemies.jsx    Enemy champion threat cards.
    BuildLookup.jsx  Off-game champion/role build browser.
    Dashboard.jsx  History panel, recent games, DB management, skipped items.
  index.css        All styles. App is 500px wide.
```

---

## DB Models

```python
Champion          # champion_id, name, title, tags, image_url, damage_type
Item              # item_id, name, gold_total, tags, image_url, plaintext, is_on_rift
ChampionBuild     # FK champion+patch, starter_items[], core_items[], boots, situational_items[], skill_order, runes
ChampionBuildOrder  # champion_id, role, item_order (JSON list of IDs), source ("manual"|"learned")
SkippedItem       # item_id, name — permanently skipped items
GameSession       # one game: summoner_name, champion_name, role, team, allies[], enemies[], KDA, outcome, ended_at, etc.
GameSnapshot      # one per ~60s: level, gold, hp_percent, KDA, items_owned, new_events, raw_json (full API dump)
Patch             # patch version string
```

---

## Key global state in main.py

```python
poller              = GamePoller(poll_interval=1.5, retry_interval=3.0)
_current_session    : Optional[GameSession]   # set on game start, cleared on game end
_snapshot_index     : int                     # incremented each snapshot save
_prev_events_count  : int                     # for delta event detection
_last_snapshot_time : float                   # monotonic, throttles snapshots to 60s
_skipped_item_ids   : set[int]                # in-memory mirror of SkippedItem table
_alert_last_fired   : Dict[str, float]        # cooldown tracking (90s per alert)
_last_hp_percent    : float                   # for HP-recovery cooldown reset
SNAPSHOT_INTERVAL   = 60                      # seconds between snapshots
```

---

## Poller callback chain

```
GamePoller polls every 1.5s
  → on_state_update(state)   : save snapshot if 60s elapsed; broadcast state+advice via WS
  → on_game_start(state)     : create GameSession + snapshot 0 in DB; broadcast game_start
  → on_game_end()            : close_session (with poller.last_state); broadcast game_end; _auto_learn
```

**Critical ordering in `_handle_no_game`:** `last_state = None` is set AFTER end callbacks fire, so `on_game_end` can still read `poller.last_state` for outcome detection.

---

## Outcome detection (recorder.py)

`_detect_outcome(state)` tries three strategies in order:

1. **GameEnd event** — `Result: "Win"/"Lose"` from the API. Reliable only if poller catches it before connection drops.
2. **NexusKill event** — `KillerName` is looked up in the summoner→team map. Killer's team = winning team. Rarely present in practice.
3. **`_detect_outcome_from_structures(events, player_team)`** — scans `TurretKilled`/`InhibKilled` events newest-first. Structure names embed the owning team (`Turret_TOrder_*` or `Turret_TChaos_*`). Last player-caused kill (skips self-kills where `KillerName == structureName`) reveals the losing team. This is the reliable fallback.

On startup, `lifespan` runs three DB passes:
1. Orphan cleanup — sessions with `ended_at == NULL` → fill KDA from last snapshot, set `ended_at`.
2. Null-KDA fix — sessions closed but `final_kills == NULL` → fill from last snapshot.
3. UNKNOWN outcome fix — runs `_detect_outcome_from_structures` against stored `raw_json` snapshots.

---

## SQLAlchemy detached-object fix (recorder.py)

`_current_session` is created in `on_game_start` with one `db = SessionLocal()` that is then closed. When `on_game_end` opens a new `db` and calls `close_session(db, _current_session, ...)`, `_current_session` is **detached** — changes to it won't be tracked and `db.commit()` is a no-op.

**Fix:** `close_session` calls `session = db.merge(session)` at the top to re-attach the object before modifying it.

---

## Item skip flow

- **Session skip** — stored in `sessionSkips` React state only. Cleared when `gameRunning` transitions to `true`.  
- **Permanent skip** — stored in `permanentSkips` React state + `SkippedItem` DB table + `_skipped_item_ids` in-memory set.  
- Skips are passed into `advisor.get_advice(state, skipped_ids=_skipped_item_ids)` so items are excluded before advice is generated (prevents TTS announcing skipped items).  
- Frontend also filters `advice.items` and `advice.full_build_path` client-side as a secondary safety net.

---

## Build order / learning

- `ChampionBuildOrder` stores a manual or learned `item_order` list per champion+role.
- `advisor._get_build_plan()` checks this table first (step 0) before falling through to scraped builds and hardcoded fallbacks.
- `_auto_learn(champion, role, db)` runs after each game ends. Skips if a manual order exists. Requires ≥3 games with known WIN/LOSS. Scores items by avg snapshot index when first bought in WIN games + win-presence bias, confidence-weighted (full confidence at 10 games).
- REST endpoints: `GET/POST/DELETE /advisor/build-order/{champion}/{role}`, `POST /advisor/build-order/{champion}/{role}/learn`.
- Frontend: ↑↓ buttons in `BuildPath` call `reorderItem` in `App.jsx`, which POSTs the new order immediately.

---

## REST endpoints summary

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Health check |
| GET | `/champions` | All champions (for picker) |
| GET | `/tier/{role}` | Top 20 tier list for role |
| GET | `/build/{champion_id}?role=` | Full build plan (off-game lookup) |
| GET | `/analytics/summary` | Aggregated history stats |
| GET | `/analytics/sessions?limit=&offset=` | Recent games list |
| GET | `/analytics/sessions/{id}/detail` | Full session detail + timeline |
| GET | `/advisor/skipped-items` | List permanent skips |
| POST | `/advisor/skip-item` | Add permanent skip `{item_id, name}` |
| DELETE | `/advisor/skip-item/{id}` | Remove permanent skip |
| GET | `/advisor/build-order/{champ}/{role}` | Get custom build order |
| POST | `/advisor/build-order/{champ}/{role}` | Save custom build order `{item_order, source}` |
| DELETE | `/advisor/build-order/{champ}/{role}` | Reset to default |
| POST | `/advisor/build-order/{champ}/{role}/learn` | Trigger learning algorithm |
| GET | `/admin/db/stats` | DB size + backup list |
| POST | `/admin/db/backup` | Hot-copy DB to data/backups/ |
| GET | `/admin/db/backups` | List backups |
| POST | `/admin/db/restore?filename=` | Restore from backup |
| DELETE | `/admin/db/backups/{filename}` | Delete a backup |
| POST | `/admin/db/wipe-history` | Delete all sessions + snapshots |
| POST | `/admin/db/nuke` | Wipe sessions + snapshots + skipped items |
| WS | `/ws` | Live game state + advice stream |

---

## Frontend WS message types

| Type | Direction | Payload |
|------|-----------|---------|
| `initial_state` | server→client | `{data: state.summary, advice: advice_dict}` |
| `state_update` | server→client | same as above |
| `game_start` | server→client | `{data: {champion, summoner, team, enemies[]}}` |
| `game_end` | server→client | `{}` — triggers Dashboard re-mount + fresh fetch |
| `no_game` | server→client | `{}` |
| `ping` | client→server | heartbeat every 25s |

---

## Recent changes (what was fixed this session)

6. **Volume slider** — compact range input in the header (all states: offline/waiting/in-game). Controls TTS alert volume for both the neural edge-tts path and the Web Speech API fallback. Value persists to `localStorage` under key `tts_volume`. Implementation: module-level `_volume` + exported `setTTSVolume(v)` in `Alerts.jsx`; slider state lives in `Header.jsx`.

7. **`setup-python.bat`** — interactive Python picker. Scans common install locations (standard python.org installs 3.8–3.13, Miniforge3, Mambaforge, Miniconda3, Anaconda3, Scoop, Chocolatey) and presents a numbered menu. Saves the chosen interpreter path to `.python_path` (gitignored). `start.bat` reads this file on launch; falls back to plain `python` if absent.



1. **`db.merge(session)` in `close_session`** — was the root cause of missing KDA/outcome after games. `_current_session` is a detached SQLAlchemy object when `on_game_end` runs; without merge, all `db.commit()` calls were no-ops. Startup orphan cleanup always worked because it queries fresh.

2. **`poller.last_state = None` moved after end callbacks** — `_handle_no_game` was clearing `last_state` before firing `on_game_end`, so `close_session` always received `state=None`, skipping all outcome detection.

3. **Strategy 3 outcome detection** — `_detect_outcome_from_structures` added as third fallback in `recorder.py`. Also runs on startup against UNKNOWN sessions.

4. **Wider, columnated game list** — app 500px wide (was 360px), recent games use CSS grid (`1fr 52px 80px 48px 58px 16px`), column headers added, champion name has `min-width: 0` + fade mask instead of hard ellipsis.

5. **Repo created** — `.gitignore`, `.env.example`, `README.md`, hardcoded Python paths removed from all `.bat` files, `analyse_game.bat` now accepts session ID as arg or prompts.

---

## Known limitations / not yet done

- **`role` field on GameSession is always `null`** — the Live Client API doesn't expose role. The `_auto_learn` function checks `if not role: return` so learning never fires live. Role would need to be inferred from position/tags at game start.
- **`frontend/dist/` not in git** — users must run `npm run build` after cloning. The README covers this.
- **Patch hardcoded in some places** — `16.9.1` appears in DDragon URLs in `main.py` (summoner spell icons). Update when patch changes.
