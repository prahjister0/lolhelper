"""
Parses the raw allgamedata JSON from the LoL Live Client API into
structured, easy-to-use Python objects.

API endpoint: https://127.0.0.1:2999/liveclientdata/allgamedata
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class Ability:
    id: str
    display_name: str
    level: int
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Runes:
    keystone: str
    primary_tree: str
    secondary_tree: str
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ActivePlayer:
    summoner_name: str
    champion_name: str
    level: int
    current_gold: float
    team: str                         # "ORDER" or "CHAOS"

    # Stats
    ability_power: float
    attack_damage: float
    armor: float
    magic_resist: float
    attack_speed: float
    move_speed: float
    current_hp: float
    max_hp: float
    hp_percent: float

    # Abilities
    abilities: Dict[str, Ability] = field(default_factory=dict)
    runes: Optional[Runes] = None

    @classmethod
    def from_raw(cls, data: Dict[str, Any]) -> "ActivePlayer":
        stats = data.get("championStats", {})
        abilities_raw = data.get("abilities", {})

        abilities = {}
        for key in ["Q", "W", "E", "R", "Passive"]:
            if key in abilities_raw:
                a = abilities_raw[key]
                abilities[key] = Ability(
                    id=a.get("id", key),
                    display_name=a.get("displayName", key),
                    level=a.get("abilityLevel", 0),
                    raw=a
                )

        runes = None
        if "fullRunes" in data:
            r = data["fullRunes"]
            keystone = r.get("keystone", {}).get("displayName", "Unknown")
            primary_tree = r.get("primaryRuneTree", {}).get("displayName", "Unknown")
            secondary_tree = r.get("secondaryRuneTree", {}).get("displayName", "Unknown")
            runes = Runes(keystone=keystone, primary_tree=primary_tree,
                          secondary_tree=secondary_tree, raw=r)

        hp = stats.get("currentHealth", 0)
        max_hp = stats.get("maxHealth", 1)

        return cls(
            summoner_name=data.get("summonerName", "Unknown"),
            champion_name=data.get("championName", "Unknown"),
            level=data.get("level", 1),
            current_gold=data.get("currentGold", 0),
            team="ORDER",  # Active player's team parsed from allPlayers
            ability_power=stats.get("abilityPower", 0),
            attack_damage=stats.get("attackDamage", 0),
            armor=stats.get("armor", 0),
            magic_resist=stats.get("magicResist", 0),
            attack_speed=stats.get("attackSpeed", 0),
            move_speed=stats.get("moveSpeed", 0),
            current_hp=hp,
            max_hp=max_hp,
            hp_percent=round((hp / max_hp) * 100, 1) if max_hp > 0 else 100,
            abilities=abilities,
            runes=runes,
        )


@dataclass
class ItemSlot:
    item_id: int
    display_name: str
    count: int
    price: int
    slot: int
    can_use: bool
    consumable: bool
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_raw(cls, data: Dict[str, Any], slot: int) -> "ItemSlot":
        return cls(
            item_id=data.get("itemID", 0),
            display_name=data.get("displayName", "Unknown"),
            count=data.get("count", 1),
            price=data.get("price", 0),
            slot=slot,
            can_use=data.get("canUse", False),
            consumable=data.get("consumable", False),
            raw=data
        )


@dataclass
class Player:
    summoner_name: str
    champion_name: str
    is_bot: bool
    is_dead: bool
    team: str                     # "ORDER" (blue) or "CHAOS" (red)
    level: int
    position: str                 # "TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"
    kills: int
    deaths: int
    assists: int
    items: List[ItemSlot] = field(default_factory=list)
    scores: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_active_player(self) -> bool:
        return False  # Will be set externally

    @property
    def kda_str(self) -> str:
        return f"{self.kills}/{self.deaths}/{self.assists}"

    @classmethod
    def from_raw(cls, data: Dict[str, Any]) -> "Player":
        items = []
        for i, item_data in enumerate(data.get("items", [])):
            if item_data.get("itemID", 0) != 0:
                items.append(ItemSlot.from_raw(item_data, slot=i))

        scores = data.get("scores", {})
        return cls(
            summoner_name=data.get("summonerName", "Unknown"),
            champion_name=data.get("championName", "Unknown"),
            is_bot=data.get("isBot", False),
            is_dead=data.get("isDead", False),
            team=data.get("team", "ORDER"),
            level=data.get("level", 1),
            position=data.get("position", ""),
            kills=scores.get("kills", 0),
            deaths=scores.get("deaths", 0),
            assists=scores.get("assists", 0),
            items=items,
            scores=scores,
        )


@dataclass
class GameEvent:
    event_name: str
    event_id: int
    game_time: float
    data: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_raw(cls, data: Dict[str, Any]) -> "GameEvent":
        return cls(
            event_name=data.get("EventName", "Unknown"),
            event_id=data.get("EventID", 0),
            game_time=data.get("EventTime", 0.0),
            data=data
        )


@dataclass
class GameData:
    game_mode: str
    game_time: float              # seconds since game start
    map_number: int               # 11 = Summoner's Rift
    map_name: str
    map_terrain: str

    @property
    def game_phase(self) -> str:
        """Rough game phase based on time."""
        if self.game_time < 900:      # < 15 min
            return "early"
        elif self.game_time < 1800:   # 15-30 min
            return "mid"
        else:
            return "late"

    @property
    def game_time_str(self) -> str:
        mins = int(self.game_time // 60)
        secs = int(self.game_time % 60)
        return f"{mins:02d}:{secs:02d}"

    @classmethod
    def from_raw(cls, data: Dict[str, Any]) -> "GameData":
        return cls(
            game_mode=data.get("gameMode", "CLASSIC"),
            game_time=data.get("gameTime", 0.0),
            map_number=data.get("mapNumber", 11),
            map_name=data.get("mapName", "Map11"),
            map_terrain=data.get("mapTerrain", "Default"),
        )


@dataclass
class GameState:
    """
    Full parsed state of the current game.
    This is the central data object used by the advisor engine.
    """
    active_player: ActivePlayer
    all_players: List[Player]
    events: List[GameEvent]
    game_data: GameData
    raw: Dict[str, Any] = field(default_factory=dict)

    # ── Derived helpers ──────────────────────────────────────────────────────

    @property
    def ally_players(self) -> List[Player]:
        return [p for p in self.all_players if p.team == self.active_player.team]

    @property
    def enemy_players(self) -> List[Player]:
        return [p for p in self.all_players if p.team != self.active_player.team]

    @property
    def active_player_full(self) -> Optional[Player]:
        """Full player entry (with items) for the active player."""
        for p in self.all_players:
            if p.summoner_name == self.active_player.summoner_name:
                return p
        return None

    @property
    def active_player_items(self) -> List[ItemSlot]:
        player = self.active_player_full
        return player.items if player else []

    @property
    def active_player_item_ids(self) -> List[int]:
        return [item.item_id for item in self.active_player_items]

    @property
    def enemy_total_ad(self) -> float:
        """Estimate of total enemy physical damage output."""
        # Rough heuristic: count marksmen, fighters, assassins on enemy team
        ad_champs = {"Marksman", "Fighter", "Assassin"}
        # Without champ tags in live data we use known champions list
        return sum(1 for p in self.enemy_players) * 50  # placeholder

    @property
    def enemy_total_ap(self) -> float:
        """Estimate of total enemy magic damage output."""
        return sum(1 for p in self.enemy_players) * 50  # placeholder

    @property
    def recent_events(self) -> List[GameEvent]:
        """Events in the last 60 seconds."""
        cutoff = self.game_data.game_time - 60
        return [e for e in self.events if e.game_time >= cutoff]

    @property
    def dragon_count(self) -> int:
        return sum(1 for e in self.events
                   if e.event_name == "DragonKill"
                   and e.data.get("KillerName", "") in
                   [p.summoner_name for p in self.ally_players])

    @property
    def summary(self) -> Dict[str, Any]:
        """Compact summary dict for logging / WebSocket broadcast."""
        player = self.active_player_full
        return {
            "summoner":   self.active_player.summoner_name,
            "champion":   self.active_player.champion_name,
            "level":      self.active_player.level,
            "gold":       self.active_player.current_gold,
            "game_time":  self.game_data.game_time_str,
            "game_phase": self.game_data.game_phase,
            "hp_percent": self.active_player.hp_percent,
            "items_owned": self.active_player_item_ids,
            "kda": f"{player.kills}/{player.deaths}/{player.assists}" if player else "0/0/0",
            "enemies": [
                {
                    "champion": p.champion_name,
                    "level":    p.level,
                    "kda":      p.kda_str,
                    "items":    [i.display_name for i in p.items],
                }
                for p in self.enemy_players
            ],
            "allies": [
                {
                    "champion": p.champion_name,
                    "level":    p.level,
                    "kda":      p.kda_str,
                }
                for p in self.ally_players
            ],
        }

    @classmethod
    def from_raw(cls, data: Dict[str, Any]) -> "GameState":
        active_player = ActivePlayer.from_raw(data.get("activePlayer", {}))

        all_players = []
        for p_data in data.get("allPlayers", []):
            player = Player.from_raw(p_data)
            all_players.append(player)

        # Resolve active player's team + champion name from allPlayers list
        # (the activePlayer object in the real API omits championName)
        for p in all_players:
            if p.summoner_name == active_player.summoner_name:
                active_player.team = p.team
                if active_player.champion_name in ("Unknown", "", None):
                    active_player.champion_name = p.champion_name
                break

        events_raw = data.get("events", {}).get("Events", [])
        events = [GameEvent.from_raw(e) for e in events_raw]

        game_data = GameData.from_raw(data.get("gameData", {}))

        return cls(
            active_player=active_player,
            all_players=all_players,
            events=events,
            game_data=game_data,
            raw=data,
        )
