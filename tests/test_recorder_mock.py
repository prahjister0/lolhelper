"""
Simulates a full 5-snapshot game recording using mock API data.
Runs the recorder logic directly (no real LoL client needed).
"""
import sys, os, asyncio, copy
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.db.database import SessionLocal, init_db
from backend.db.models import GameSession, GameSnapshot
from backend.game_state import GameState
from backend.recorder import create_session, save_snapshot, close_session

# ── Mock data factory ─────────────────────────────────────────────────────────

def make_mock_state(game_time: float, gold: float, level: int,
                    kills: int, deaths: int, assists: int,
                    item_ids: list, events: list) -> GameState:
    data = {
        "activePlayer": {
            "summonerName": "KarlTest",
            "championName": "Ahri",
            "level": level,
            "currentGold": gold,
            "championStats": {
                "abilityPower": 80 + level * 10,
                "attackDamage": 55.0,
                "armor": 30.0,
                "magicResist": 32.0,
                "attackSpeed": 0.69,
                "moveSpeed": 330.0,
                "currentHealth": 900.0,
                "maxHealth": 1200.0,
            },
            "abilities": {
                "Q": {"id": "AhriQ", "displayName": "Orb of Deception", "abilityLevel": min(level, 5)},
                "W": {"id": "AhriW", "displayName": "Fox-Fire",          "abilityLevel": min(max(level-2, 0), 5)},
                "E": {"id": "AhriE", "displayName": "Charm",             "abilityLevel": min(max(level-1, 0), 5)},
                "R": {"id": "AhriR", "displayName": "Spirit Rush",       "abilityLevel": min(level // 6, 3)},
            },
        },
        "allPlayers": [
            {
                "summonerName": "KarlTest",
                "championName": "Ahri",
                "isBot": False, "isDead": False, "team": "ORDER",
                "level": level, "position": "MIDDLE",
                "scores": {"kills": kills, "deaths": deaths, "assists": assists},
                "items": [
                    {"itemID": iid, "displayName": f"Item_{iid}",
                     "count": 1, "price": 1000, "canUse": False, "consumable": False}
                    for iid in item_ids
                ],
            },
            {"summonerName": "Ally1",  "championName": "Jinx",   "isBot": False, "isDead": False,
             "team": "ORDER", "level": level-1, "position": "BOTTOM",
             "scores": {"kills": 1, "deaths": 1, "assists": 3}, "items": []},
            {"summonerName": "Enemy1", "championName": "Zed",    "isBot": False, "isDead": False,
             "team": "CHAOS", "level": level+1, "position": "MIDDLE",
             "scores": {"kills": 4, "deaths": 1, "assists": 2}, "items": []},
            {"summonerName": "Enemy2", "championName": "Caitlyn","isBot": False, "isDead": False,
             "team": "CHAOS", "level": level,   "position": "BOTTOM",
             "scores": {"kills": 2, "deaths": 2, "assists": 0}, "items": []},
        ],
        "events": {"Events": events},
        "gameData": {
            "gameMode": "CLASSIC",
            "gameTime": game_time,
            "mapNumber": 11,
            "mapName": "Map11",
            "mapTerrain": "Default",
        }
    }
    return GameState.from_raw(data)


# ── Fake game timeline ─────────────────────────────────────────────────────────

FAKE_GAME = [
    # (game_time, gold, level, K, D, A, [item_ids], [new_events])
    (65.0,   350,  1, 0, 0, 0, [],           [
        {"EventName": "GameStart",       "EventID": 0, "EventTime": 0.0},
        {"EventName": "MinionsSpawning", "EventID": 1, "EventTime": 65.0},
    ]),
    (125.0,  650,  4, 1, 0, 1, [1056],      [
        {"EventName": "ChampionKill", "EventID": 2, "EventTime": 95.0,
         "KillerName": "KarlTest", "VictimName": "Enemy1"},
    ]),
    (185.0, 1800,  7, 2, 1, 2, [1056, 3020], [
        {"EventName": "DragonKill", "EventID": 3, "EventTime": 160.0,
         "KillerName": "Ally1", "DragonType": "Earth"},
        {"EventName": "TurretKilled", "EventID": 4, "EventTime": 175.0,
         "KillerName": "KarlTest"},
    ]),
    (245.0, 3200,  11, 4, 1, 4, [1056, 3020, 3157], [
        {"EventName": "ChampionKill", "EventID": 5, "EventTime": 210.0,
         "KillerName": "KarlTest", "VictimName": "Enemy2"},
        {"EventName": "BaronKill", "EventID": 6, "EventTime": 240.0,
         "KillerName": "Ally1"},
    ]),
    (300.0, 2100,  14, 6, 2, 5, [1056, 3020, 3157, 3165], [
        {"EventName": "ChampionKill", "EventID": 7, "EventTime": 275.0,
         "KillerName": "KarlTest", "VictimName": "Enemy1"},
        {"EventName": "GameEnd", "EventID": 8, "EventTime": 298.0, "Result": "Win"},
    ]),
]


def run_mock_game():
    init_db()
    db = SessionLocal()

    print("\n[TEST] Simulating 5-snapshot game recording...\n")

    # Build all events cumulatively
    cumulative_events = []
    all_states = []
    for (gt, gold, lvl, k, d, a, items, new_evs) in FAKE_GAME:
        cumulative_events.extend(new_evs)
        state = make_mock_state(gt, gold, lvl, k, d, a, items, list(cumulative_events))
        all_states.append(state)

    # Create session from first state
    session = create_session(db, all_states[0])
    print(f"  Session #{session.id} created for {session.champion_name} ({session.summoner_name})")

    # Save each snapshot
    prev_event_count = 0
    for i, state in enumerate(all_states):
        snap = save_snapshot(db, session, state, i, prev_event_count)
        prev_event_count = len(state.events)
        ap = state.active_player
        player = state.active_player_full
        k = player.kills if player else 0
        d = player.deaths if player else 0
        a2 = player.assists if player else 0
        print(f"  Snap {i}: {state.game_data.game_time_str}  Lv{ap.level}  "
              f"Gold:{int(ap.current_gold):,}  KDA:{k}/{d}/{a2}  "
              f"Items:{state.active_player_item_ids}  "
              f"Events:{len(snap.new_events or [])}")

    # Close session
    close_session(db, session, all_states[-1])
    db.refresh(session)
    print(f"\n  Session closed. Total snapshots in DB: {session.total_snapshots}")

    # Verify DB contents
    snaps_in_db = db.query(GameSnapshot).filter(GameSnapshot.session_id == session.id).all()
    assert len(snaps_in_db) == 5, f"Expected 5 snapshots, got {len(snaps_in_db)}"
    assert snaps_in_db[-1].kills == 6
    assert snaps_in_db[-1].level == 14
    assert 3157 in snaps_in_db[3].items_owned

    print("\n  All assertions passed!")
    print(f"\n  Run: python analyse_game.py --session {session.id}")
    db.close()
    return session.id


if __name__ == "__main__":
    sid = run_mock_game()
