"""
Tests for game_state.py — uses a realistic mock of the allgamedata response.
Run with: python -m pytest tests/ -v
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.game_state import GameState

MOCK_ALLGAMEDATA = {
    "activePlayer": {
        "summonerName": "KarlTest",
        "championName": "Ahri",
        "level": 8,
        "currentGold": 1450.0,
        "championStats": {
            "abilityPower": 102.0,
            "attackDamage": 58.0,
            "armor": 35.0,
            "magicResist": 32.0,
            "attackSpeed": 0.69,
            "moveSpeed": 330.0,
            "currentHealth": 890.0,
            "maxHealth": 1200.0,
        },
        "abilities": {
            "Q": {"id": "AhriOrbofDeception", "displayName": "Orb of Deception", "abilityLevel": 4},
            "W": {"id": "AhriFoxFire", "displayName": "Fox-Fire", "abilityLevel": 2},
            "E": {"id": "AhriSeduce", "displayName": "Charm", "abilityLevel": 3},
            "R": {"id": "AhriTumble", "displayName": "Spirit Rush", "abilityLevel": 2},
            "Passive": {"id": "AhriPassive", "displayName": "Essence Theft", "abilityLevel": 0},
        },
        "fullRunes": {
            "keystone": {"displayName": "Electrocute"},
            "primaryRuneTree": {"displayName": "Domination"},
            "secondaryRuneTree": {"displayName": "Sorcery"},
        }
    },
    "allPlayers": [
        {
            "summonerName": "KarlTest",
            "championName": "Ahri",
            "isBot": False,
            "isDead": False,
            "team": "ORDER",
            "level": 8,
            "position": "MIDDLE",
            "scores": {"kills": 3, "deaths": 1, "assists": 2},
            "items": [
                {"itemID": 3003, "displayName": "Archangel's Staff", "count": 1, "price": 3000, "canUse": False, "consumable": False},
                {"itemID": 1056, "displayName": "Doran's Ring", "count": 1, "price": 400, "canUse": False, "consumable": False},
                {"itemID": 2003, "displayName": "Health Potion", "count": 2, "price": 50, "canUse": True, "consumable": True},
            ]
        },
        {
            "summonerName": "Ally1",
            "championName": "Jinx",
            "isBot": False, "isDead": False, "team": "ORDER",
            "level": 7, "position": "BOTTOM",
            "scores": {"kills": 2, "deaths": 2, "assists": 5},
            "items": []
        },
        {
            "summonerName": "Enemy1",
            "championName": "Zed",
            "isBot": False, "isDead": False, "team": "CHAOS",
            "level": 9, "position": "MIDDLE",
            "scores": {"kills": 5, "deaths": 1, "assists": 1},
            "items": [
                {"itemID": 3147, "displayName": "Youmuu's Ghostblade", "count": 1, "price": 3000, "canUse": True, "consumable": False},
            ]
        },
        {
            "summonerName": "Enemy2",
            "championName": "Caitlyn",
            "isBot": False, "isDead": False, "team": "CHAOS",
            "level": 7, "position": "BOTTOM",
            "scores": {"kills": 3, "deaths": 3, "assists": 0},
            "items": []
        },
    ],
    "events": {
        "Events": [
            {"EventName": "GameStart", "EventID": 0, "EventTime": 0.0},
            {"EventName": "MinionsSpawning", "EventID": 1, "EventTime": 65.0},
            {"EventName": "ChampionKill", "EventID": 2, "EventTime": 320.5,
             "KillerName": "KarlTest", "VictimName": "Enemy1", "Assisters": []},
            {"EventName": "DragonKill", "EventID": 3, "EventTime": 480.0,
             "KillerName": "Ally1", "DragonType": "Earth"},
        ]
    },
    "gameData": {
        "gameMode": "CLASSIC",
        "gameTime": 845.2,
        "mapNumber": 11,
        "mapName": "Map11",
        "mapTerrain": "Default",
    }
}


def test_parse_active_player():
    state = GameState.from_raw(MOCK_ALLGAMEDATA)
    ap = state.active_player

    assert ap.summoner_name == "KarlTest"
    assert ap.champion_name == "Ahri"
    assert ap.level == 8
    assert ap.current_gold == 1450.0
    assert ap.team == "ORDER"
    assert round(ap.hp_percent, 1) == round((890 / 1200) * 100, 1)
    assert ap.ability_power == 102.0
    assert "Q" in ap.abilities
    assert ap.abilities["Q"].display_name == "Orb of Deception"
    assert ap.abilities["Q"].level == 4
    assert ap.runes is not None
    assert ap.runes.keystone == "Electrocute"
    print(f"  Active player: {ap.summoner_name} playing {ap.champion_name}")
    print(f"  HP: {ap.hp_percent}%  |  Gold: {ap.current_gold}  |  Level: {ap.level}")


def test_parse_teams():
    state = GameState.from_raw(MOCK_ALLGAMEDATA)

    allies = state.ally_players
    enemies = state.enemy_players

    assert len(allies) == 2   # KarlTest + Jinx
    assert len(enemies) == 2  # Zed + Caitlyn

    ally_names = [p.champion_name for p in allies]
    enemy_names = [p.champion_name for p in enemies]

    assert "Jinx" in ally_names
    assert "Zed" in enemy_names
    assert "Caitlyn" in enemy_names

    print(f"  Allies: {ally_names}")
    print(f"  Enemies: {enemy_names}")


def test_parse_items():
    state = GameState.from_raw(MOCK_ALLGAMEDATA)
    items = state.active_player_items
    item_ids = state.active_player_item_ids

    assert 3003 in item_ids    # Archangel's Staff
    assert 1056 in item_ids    # Doran's Ring
    assert 2003 in item_ids    # Health Potion
    print(f"  Items owned (IDs): {item_ids}")


def test_parse_events():
    state = GameState.from_raw(MOCK_ALLGAMEDATA)
    assert len(state.events) == 4
    assert state.events[2].event_name == "ChampionKill"
    assert state.dragon_count == 1   # Dragon was killed by "Ally1" who is on ORDER team
    print(f"  Events: {[e.event_name for e in state.events]}")


def test_game_data():
    state = GameState.from_raw(MOCK_ALLGAMEDATA)
    gd = state.game_data

    assert gd.game_mode == "CLASSIC"
    assert gd.map_number == 11
    assert gd.game_phase == "early"    # 845s < 900s
    assert gd.game_time_str == "14:05"
    print(f"  Game time: {gd.game_time_str}  |  Phase: {gd.game_phase}")


def test_summary():
    state = GameState.from_raw(MOCK_ALLGAMEDATA)
    summary = state.summary

    assert summary["champion"] == "Ahri"
    assert summary["level"] == 8
    assert summary["game_phase"] == "early"
    assert isinstance(summary["items_owned"], list)
    print(f"  Summary: {summary}")


if __name__ == "__main__":
    tests = [
        test_parse_active_player,
        test_parse_teams,
        test_parse_items,
        test_parse_events,
        test_game_data,
        test_summary,
    ]
    for test in tests:
        print(f"\n[TEST] {test.__name__}")
        test()
        print("  PASSED")
    print("\nAll tests passed!")
