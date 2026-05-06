"""
Counter-Item Suggestion Engine
================================
Loads champion combat properties from data/champion_properties.json and maps
them to situational item recommendations.

Design principles:
  - Data lives in JSON (editable without restart, easy to share/patch)
  - Rules live here in Python (logic, not data)
  - Suggestions are ranked: who-killed-you > lane opponent > team comp
  - Each suggestion carries a human-readable reason for display

Item IDs are Data Dragon 16.x Summoner's Rift IDs.
"""
import json
import logging
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ── JSON path (relative to project root) ─────────────────────────────────────
_PROPS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "config", "champion_properties.json",
)

# ── Module-level cache — loaded once per process ──────────────────────────────
_properties_cache: Optional[Dict] = None


def load_champion_properties() -> Dict:
    """Return champion properties dict, loading from disk on first call."""
    global _properties_cache
    if _properties_cache is None:
        try:
            with open(_PROPS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Strip the _meta key — it's documentation only
            _properties_cache = {k: v for k, v in data.items() if not k.startswith("_")}
            logger.info(f"[CounterItems] Loaded properties for {len(_properties_cache)} champions")
        except FileNotFoundError:
            logger.warning(f"[CounterItems] {_PROPS_PATH} not found — counter suggestions disabled")
            _properties_cache = {}
        except Exception as e:
            logger.error(f"[CounterItems] Failed to load properties: {e}")
            _properties_cache = {}
    return _properties_cache


def get_champion_props(champion_name: str) -> Dict:
    """Return properties dict for a champion (display name or DDragon ID)."""
    props = load_champion_properties()
    key = _normalize(champion_name)
    return props.get(key, {})


def _normalize(name: str) -> str:
    """Convert Live API display name to Data Dragon champion ID format."""
    return name.replace(" ", "").replace("'", "").replace(".", "")


# ── Counter rules ─────────────────────────────────────────────────────────────
# Each rule: property → {items_by_dtype, message_template}
#
# items_by_dtype keys: "AD", "AP", "TANK", "ANY"
# message_template: str with one {} placeholder for the champion name

@dataclass
class CounterSuggestion:
    item_id: int
    item_name: str      # filled in by advisor once DB is queried
    reason: str
    priority: int       # lower = higher priority


# Grievous Wounds — counters has_healing
# Ordered by cost so cheapest fires first if multiple healers present
_GW_RULES = {
    "AD":   [(3123, "Executioner's Calling (cheap GW)", 1),
             (3033, "Mortal Reminder (GW + crit)", 2),
             (6609, "Chempunk Chainsword (GW + HP)", 3)],
    "AP":   [(3916, "Oblivion Orb (cheap GW)", 1),
             (3011, "Chemtech Putrifier (GW)", 2),
             (3165, "Morellonomicon (GW)", 3)],
    "TANK": [(3076, "Bramble Vest (GW when hit)", 1),
             (3075, "Thornmail (GW when hit)", 2)],
    "ANY":  [(3123, "Executioner's Calling (cheap GW)", 1)],
}

# Serpent's Fang — counters has_shields (AD only, AP has no equivalent)
_SHIELD_RULES = {
    "AD":   [(6695, "Serpent's Fang (shield-break)", 1)],
    "AP":   [],   # no AP equivalent in current meta
    "TANK": [],
    "ANY":  [],
}

# Burst defense — counters burst assassins
_BURST_RULES = {
    "AD":   [(3026, "Guardian Angel (revive)", 1),
             (3053, "Sterak's Gage (shield on low HP)", 2)],
    "AP":   [(3157, "Zhonya's Hourglass (stasis)", 1)],
    "TANK": [(3026, "Guardian Angel (revive)", 1)],
    "ANY":  [(3026, "Guardian Angel (revive)", 1)],
}

# QSS / Mercurial — counters has_ult_lock
_LOCK_RULES = {
    "AD":   [(3140, "Quicksilver Sash (QSS — breaks suppression)", 1),
             (3139, "Mercurial Scimitar (QSS + MS)", 2)],
    "AP":   [(3140, "Quicksilver Sash (QSS — breaks suppression)", 1)],
    "TANK": [(3140, "Quicksilver Sash (QSS — breaks suppression)", 1)],
    "ANY":  [(3140, "Quicksilver Sash (QSS — breaks suppression)", 1)],
}

# % HP damage — counters is_tank
_TANK_RULES = {
    "AD":   [(3153, "Blade of the Ruined King (% HP shred)", 1)],
    "AP":   [(6653, "Liandry's Torment (% HP burn)", 1)],
    "TANK": [(3153, "Blade of the Ruined King (% HP shred)", 1)],
    "ANY":  [(3153, "Blade of the Ruined King (% HP shred)", 1)],
}

# Tenacity boots — counters heavy hard CC enemy team (checked at team level)
MERC_TREADS_ID = 3111
STEELCAPS_ID   = 3047


def _pick_items(rules_dict: Dict, dtype: str) -> List[Tuple[int, str, int]]:
    """Pick the item list for a player's damage type, falling back to ANY."""
    return rules_dict.get(dtype) or rules_dict.get("ANY", [])


# ── Public API ────────────────────────────────────────────────────────────────

@dataclass
class CounterHint:
    """A single counter-item recommendation with context."""
    item_id:   int
    reason:    str          # full display string, e.g. "Warwick heals heavily — build GW"
    source:    str          # "kill_threat" | "lane_opponent" | "team_comp"
    priority:  int          # lower = show first


def get_counter_hints(
    enemies: List[Dict],            # list of {champion_name, kills, deaths, position}
    victim_kill_counts: Dict[str, int],  # {enemy_champion_name: times_killed_you}
    owned_item_ids: List[int],
    player_damage_type: str,        # "AD" | "AP" | "TANK"
    player_position: str,           # "TOP" | "JUNGLE" | "MIDDLE" | "BOTTOM" | "UTILITY"
) -> List[CounterHint]:
    """
    Return a ranked list of counter-item hints given the current game state.

    Priority order:
      1. Enemy who has killed you 2+ times  (kill_threat)
      2. Your lane opponent if they're fed  (lane_opponent)
      3. Team-wide properties               (team_comp)
    """
    hints: List[CounterHint] = []
    already_suggested: set = set()   # avoid duplicate item suggestions

    dtype = player_damage_type

    def add_hints_for(champ: str, props: Dict, source: str, priority_base: int):
        """Generate hints for one champion's properties."""

        if props.get("has_healing") and not _gw_owned(owned_item_ids):
            for item_id, label, rank in _pick_items(_GW_RULES, dtype):
                if item_id not in already_suggested:
                    hints.append(CounterHint(
                        item_id=item_id,
                        reason=f"{champ} heals heavily — {label}",
                        source=source,
                        priority=priority_base + rank,
                    ))
                    already_suggested.add(item_id)
                    break  # one GW item per champion is enough

        if props.get("has_shields"):
            for item_id, label, rank in _pick_items(_SHIELD_RULES, dtype):
                if item_id not in already_suggested and item_id not in owned_item_ids:
                    hints.append(CounterHint(
                        item_id=item_id,
                        reason=f"{champ} uses shields — {label}",
                        source=source,
                        priority=priority_base + rank,
                    ))
                    already_suggested.add(item_id)
                    break

        if props.get("burst"):
            for item_id, label, rank in _pick_items(_BURST_RULES, dtype):
                if item_id not in already_suggested and item_id not in owned_item_ids:
                    hints.append(CounterHint(
                        item_id=item_id,
                        reason=f"{champ} can one-shot you — {label}",
                        source=source,
                        priority=priority_base + rank,
                    ))
                    already_suggested.add(item_id)
                    break

        if props.get("has_ult_lock"):
            for item_id, label, rank in _pick_items(_LOCK_RULES, dtype):
                if item_id not in already_suggested and item_id not in owned_item_ids:
                    hints.append(CounterHint(
                        item_id=item_id,
                        reason=f"{champ} can suppress you — {label}",
                        source=source,
                        priority=priority_base + rank,
                    ))
                    already_suggested.add(item_id)
                    break

        if props.get("is_tank"):
            for item_id, label, rank in _pick_items(_TANK_RULES, dtype):
                if item_id not in already_suggested and item_id not in owned_item_ids:
                    hints.append(CounterHint(
                        item_id=item_id,
                        reason=f"{champ} is a tank — {label}",
                        source=source,
                        priority=priority_base + rank,
                    ))
                    already_suggested.add(item_id)
                    break

    # ── 1. Enemies who have killed you multiple times ─────────────────────────
    for enemy in enemies:
        champ = enemy["champion_name"]
        kill_count = victim_kill_counts.get(champ, 0)
        if kill_count >= 2:
            props = get_champion_props(champ)
            add_hints_for(f"{champ} (killed you {kill_count}×)", props, "kill_threat", 0)

    # ── 2. Your lane opponent if they're fed (≥3 kills, positive KD) ─────────
    LANE_OPPONENT_MAP = {
        "TOP":     "TOP",
        "MIDDLE":  "MIDDLE",
        "BOTTOM":  "BOTTOM",
        "UTILITY": "UTILITY",
        "JUNGLE":  None,    # jungle has no fixed lane opponent
    }
    opp_position = LANE_OPPONENT_MAP.get(player_position)
    if opp_position:
        for enemy in enemies:
            if enemy.get("position") == opp_position:
                kills  = enemy.get("kills", 0)
                deaths = enemy.get("deaths", 0)
                champ  = enemy["champion_name"]
                if kills >= 3 and kills > deaths:
                    props = get_champion_props(champ)
                    add_hints_for(f"{champ} (lane opponent, {kills}/{deaths})", props, "lane_opponent", 10)

    # ── 3. Team-wide comp signals ─────────────────────────────────────────────
    heal_count   = sum(1 for e in enemies if get_champion_props(e["champion_name"]).get("has_healing"))
    shield_count = sum(1 for e in enemies if get_champion_props(e["champion_name"]).get("has_shields"))
    tank_count   = sum(1 for e in enemies if get_champion_props(e["champion_name"]).get("is_tank"))
    hard_cc_count = sum(1 for e in enemies if get_champion_props(e["champion_name"]).get("cc_type") == "hard")

    if heal_count >= 2 and not _gw_owned(owned_item_ids):
        for item_id, label, rank in _pick_items(_GW_RULES, dtype):
            if item_id not in already_suggested:
                hints.append(CounterHint(
                    item_id=item_id,
                    reason=f"{heal_count} enemies heal — {label}",
                    source="team_comp",
                    priority=20 + rank,
                ))
                already_suggested.add(item_id)
                break

    if shield_count >= 2:
        for item_id, label, rank in _pick_items(_SHIELD_RULES, dtype):
            if item_id not in already_suggested and item_id not in owned_item_ids:
                hints.append(CounterHint(
                    item_id=item_id,
                    reason=f"{shield_count} enemies use shields — {label}",
                    source="team_comp",
                    priority=20 + rank,
                ))
                already_suggested.add(item_id)
                break

    if tank_count >= 2:
        for item_id, label, rank in _pick_items(_TANK_RULES, dtype):
            if item_id not in already_suggested and item_id not in owned_item_ids:
                hints.append(CounterHint(
                    item_id=item_id,
                    reason=f"{tank_count} tanks on enemy team — {label}",
                    source="team_comp",
                    priority=20 + rank,
                ))
                already_suggested.add(item_id)
                break

    # Suggest Merc Treads when heavy hard-CC enemy team and no tenacity boots yet
    if hard_cc_count >= 3:
        boots_owned = {3111, 3047, 3020, 3009, 3117, 3158}
        if not any(b in owned_item_ids for b in boots_owned):
            if MERC_TREADS_ID not in already_suggested:
                hints.append(CounterHint(
                    item_id=MERC_TREADS_ID,
                    reason=f"{hard_cc_count} enemies have hard CC — Mercury's Treads (tenacity)",
                    source="team_comp",
                    priority=25,
                ))
                already_suggested.add(MERC_TREADS_ID)

    hints.sort(key=lambda h: h.priority)
    return hints


# ── Kill tracking ─────────────────────────────────────────────────────────────

def count_deaths_by_enemy(events, victim_summoner: str, enemy_name_map: Dict[str, str]) -> Dict[str, int]:
    """
    Parse ChampionKill events to count how many times each enemy champion
    has killed the active player.

    Args:
        events: list of GameEvent objects
        victim_summoner: the active player's summoner name
        enemy_name_map: {summoner_name: champion_name} for enemy players

    Returns:
        {champion_name: kill_count}
    """
    counts: Dict[str, int] = {}
    for ev in events:
        if ev.event_name != "ChampionKill":
            continue
        if ev.data.get("VictimName") != victim_summoner:
            continue
        killer_summoner = ev.data.get("KillerName", "")
        champ = enemy_name_map.get(killer_summoner)
        if champ:
            counts[champ] = counts.get(champ, 0) + 1
    return counts


# ── Helpers ───────────────────────────────────────────────────────────────────

# Items that count as Grievous Wounds (any of these → don't suggest more GW)
_GW_ITEM_IDS = {3033, 3123, 3076, 3075, 3165, 3916, 3011, 6609}

def _gw_owned(owned_ids: List[int]) -> bool:
    return bool(_GW_ITEM_IDS & set(owned_ids))
