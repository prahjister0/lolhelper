"""
Build Advisor Engine
====================
Takes a live GameState + DB data and returns prioritised advice:
  - What to buy next (with gold progress bar)
  - Adaptive item swaps based on enemy team
  - Ability level-up suggestions
  - Objective / event alerts

All decisions are rule-based and fast (<1ms). No external calls.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

from sqlalchemy.orm import Session

from backend.game_state import GameState
from backend.db.models import Champion, Item, Build, ChampionBuildOrder, ChampionStrategy, MatchupStrategy, Patch
from backend.counter_items import (
    get_counter_hints, count_deaths_by_enemy, get_champion_props,
)


# ── Champion role/damage-type lookup ─────────────────────────────────────────
# Used when no scraped build exists yet  - seeded from Data Dragon tags.
# Tags: Fighter, Tank, Mage, Assassin, Marksman, Support

AD_TAGS = {"Fighter", "Assassin", "Marksman"}
AP_TAGS = {"Mage", "Support"}
TANK_TAGS = {"Tank"}


# ── Hardcoded starter builds per role (fallback when no DB build exists) ─────
# Item IDs from Data Dragon patch 16.9.1

JUNGLE_ITEMS = {
    "AD": {
        "starter":    [1103],           # Mosstomper Seedling
        "core":       [3153, 6672, 3124],  # BotRK, Kraken Slayer, Guinsoo's Rageblade
        "boots_ad":   3047,             # Plated Steelcaps
        "boots_ap":   3111,             # Mercury's Treads
        "situational": [3026, 3091, 6333, 3156],  # GA, Wit's End, Death's Dance, Maw
    },
    "AP": {
        "starter":    [1101],           # Scorchclaw Pup
        "core":       [3152, 6655, 4645],  # Hextech Rocketbelt, Luden's Echo, Shadowflame
        "boots_ad":   3047,
        "boots_ap":   3020,             # Sorcerer's Shoes
        "situational": [3157, 3165, 3089],  # Zhonya's, Morello, Rabadon's
    },
}

MID_ITEMS = {
    "AD": {
        "starter":    [1055],           # Doran's Blade
        "core":       [3142, 3814, 6692],  # Youmuu's, Edge of Night, Eclipse
        "boots_ad":   3047,
        "boots_ap":   3111,
        "situational": [3026, 3156, 6333],  # GA, Maw, Death's Dance
    },
    "AP": {
        "starter":    [1056],           # Doran's Ring
        "core":       [6655, 3165, 4645],  # Luden's Echo, Morello, Shadowflame
        "boots_ad":   3020,
        "boots_ap":   3020,             # Sorcerer's Shoes
        "situational": [3157, 3102, 3089],  # Zhonya's, Banshee's Veil, Rabadon's
    },
}

TOP_ITEMS = {
    "AD": {
        "starter":    [1055],           # Doran's Blade
        "core":       [3071, 3161, 3078],  # Black Cleaver, Spear of Shojin, Trinity Force
        "boots_ad":   3047,
        "boots_ap":   3111,
        "situational": [3026, 3053, 3143],  # GA, Sterak's, Randuin's
    },
    "AP": {
        "starter":    [1056],           # Doran's Ring
        "core":       [3068, 3083, 3742],  # Sunfire, Warmog's, Dead Man's
        "boots_ad":   3047,
        "boots_ap":   3111,
        "situational": [6665, 3107, 3065],  # Jak'Sho, Redemption, Spirit Visage
    },
    "TANK": {
        "starter":    [1120],           # Doran's Helm (replaces removed Doran's Shield)
        "core":       [3068, 3742, 3083],  # Sunfire, Dead Man's, Warmog's
        "boots_ad":   3047,
        "boots_ap":   3111,
        "situational": [6665, 3107, 3065],  # Jak'Sho, Redemption, Spirit Visage
    },
}

BOT_ITEMS = {
    "AD": {
        "starter":    [1055],           # Doran's Blade
        "core":       [3031, 6672, 3094],  # Infinity Edge, Kraken Slayer, Rapid Firecannon
        "boots_ad":   3047,
        "boots_ap":   3111,
        "situational": [3026, 3036, 3139],  # GA, Lord Dom's, Mercurial
    },
}

SUP_ITEMS = {
    "AP": {
        "starter":    [3866],           # Runic Compass (AP support starter)
        "core":       [3107, 3190, 3222],  # Redemption, Locket, Mikael's
        "boots_ad":   3047,
        "boots_ap":   3111,
        "situational": [3065, 6617, 2065],  # Spirit Visage, Moonstone, Shurelya's
    },
    "TANK": {
        "starter":    [3869],           # Celestial Opposition (tank support starter)
        "core":       [3107, 3190, 4005],  # Redemption, Locket, Imperial Mandate
        "boots_ad":   3047,
        "boots_ap":   3111,
        "situational": [3065, 6665, 2065],  # Spirit Visage, Jak'Sho, Shurelya's
    },
}

ROLE_BUILDS = {
    "JUNGLE": JUNGLE_ITEMS,
    "MIDDLE": MID_ITEMS,
    "TOP":    TOP_ITEMS,
    "BOTTOM": BOT_ITEMS,
    "UTILITY": SUP_ITEMS,
}

# ── Known champion damage types ───────────────────────────────────────────────
# For champions that Data Dragon tags alone don't clearly classify

KNOWN_AD_CHAMPS  = {"MasterYi", "Zed", "Talon", "Jayce", "Fiora", "Jax",
                    "Tryndamere", "Yasuo", "Yone", "Jinx", "Caitlyn",
                    "Vayne", "Ezreal", "Kaisa", "Tristana", "Draven",
                    "KogMaw", "Lucian", "MissFortune", "Samira", "Sivir",
                    "Xayah", "Ashe", "Twitch", "Varus", "Kalista", "Aphelios"}
KNOWN_AP_CHAMPS  = {"Ahri", "Lux", "Syndra", "Orianna", "Viktor", "Ryze",
                    "Cassiopeia", "Veigar", "Ziggs", "Annie", "Brand",
                    "Leblanc", "Fizz", "Diana", "Ekko", "Katarina",
                    "Akali", "Seraphine", "Mel", "Morgana", "Nami"}
KNOWN_TANK_CHAMPS = {"Malphite", "Sion", "Ornn", "Maokai", "Nasus",
                     "Garen", "Darius", "Trundle", "Leona", "Nautilus",
                     "Alistar", "Blitzcrank", "Thresh"}


# ── Data classes for advice output ────────────────────────────────────────────

@dataclass
class ItemAdvice:
    item_id: int
    item_name: str
    item_cost: int
    gold_owned: float
    can_afford: bool
    gold_needed: float
    reason: str
    priority: str           # "urgent" | "next" | "saving"

    @property
    def gold_progress_pct(self) -> float:
        if self.item_cost == 0:
            return 100.0
        return min(100.0, (self.gold_owned / self.item_cost) * 100)


@dataclass
class AbilityAdvice:
    ability: str            # "Q" / "W" / "E" / "R"
    reason: str


@dataclass
class Alert:
    severity: str           # "warning" | "info" | "good"
    message: str


@dataclass
class Advice:
    champion: str
    role: str
    damage_type: str
    game_phase: str
    items: List[ItemAdvice] = field(default_factory=list)
    ability_tip: Optional[AbilityAdvice] = None
    alerts: List[Alert] = field(default_factory=list)
    full_build_path: List[Dict] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "champion": self.champion,
            "role": self.role,
            "damage_type": self.damage_type,
            "game_phase": self.game_phase,
            "items": [
                {
                    "id":           i.item_id,
                    "name":         i.item_name,
                    "cost":         i.item_cost,
                    "gold_owned":   i.gold_owned,
                    "can_afford":   i.can_afford,
                    "gold_needed":  i.gold_needed,
                    "progress_pct": round(i.gold_progress_pct, 1),
                    "reason":       i.reason,
                    "priority":     i.priority,
                }
                for i in self.items
            ],
            "ability_tip":  {
                "ability": self.ability_tip.ability,
                "reason":  self.ability_tip.reason,
            } if self.ability_tip else None,
            "alerts":       [
                {"severity": a.severity, "message": a.message}
                for a in self.alerts
            ],
            "full_build_path": self.full_build_path,
        }


# ── Advisor ───────────────────────────────────────────────────────────────────

class BuildAdvisor:

    def __init__(self, db: Session):
        self.db = db
        self._item_cache: Dict[int, Item] = {}

    def get_advice(self, state: GameState, skipped_ids: set = None) -> Advice:
        ap = state.active_player
        champion_name = ap.champion_name
        gold = ap.current_gold

        skipped_ids = skipped_ids or set()

        # Determine role from allPlayers
        role = self._get_role(state)
        damage_type = self._get_damage_type(champion_name, self.db)

        # Get the build path for this champion/role
        build_plan = self._get_build_plan(champion_name, role, damage_type, state)

        # Owned item IDs (non-consumable, non-ward)
        TRINKETS = {3340, 3363, 3364}
        CONSUMABLES = {2003, 2031, 2055, 2138, 2139, 2140}
        owned_ids = [
            iid for iid in state.active_player_item_ids
            if iid not in TRINKETS and iid not in CONSUMABLES
        ]

        # Jungle starter items get consumed/sold once first core item is built.
        # If the player owns a core item (cost > 2000g) already, treat
        # any missing starter items as already completed.
        JUNGLE_STARTERS = {1101, 1102, 1103, 1104}
        core_threshold = 2000
        has_core = any(
            (self._get_item(iid) and (self._get_item(iid).gold_total or 0) >= core_threshold)
            for iid in owned_ids
        )
        completed_starters = JUNGLE_STARTERS if has_core else set()

        # Items still to buy — exclude permanently skipped items so they
        # don't appear in advice or drive TTS alerts (e.g. "Recall — you can afford X")
        remaining = [
            iid for iid in build_plan
            if iid not in owned_ids
            and iid not in completed_starters
            and iid not in skipped_ids
        ]

        # Build advice list
        item_advices = self._build_item_advices(remaining, gold, state)

        # Adaptive adjustments
        item_advices, alerts = self._adapt_to_enemies(
            item_advices, owned_ids, state, damage_type, skipped_ids
        )

        # Strip any counter-item that was injected but is permanently skipped
        if skipped_ids:
            item_advices = [a for a in item_advices if a.item_id not in skipped_ids]

        # Ability tip
        ability_tip = self._ability_tip(state)

        # Strategy context from pre-built pipeline data (zero GPU at runtime)
        enemy_names = [p.champion_name for p in state.enemy_players]
        strategy_alerts = self._get_strategy_alerts(
            champion_name, role, state.game_data.game_phase, enemy_names
        )
        alerts = alerts + strategy_alerts

        # Full build path with names — show completed starters as owned, skip permanently skipped items
        full_build_path = []
        for iid in build_plan:
            if iid in skipped_ids:
                continue          # permanently skipped — omit entirely
            item = self._get_item(iid)
            is_owned = iid in owned_ids or iid in completed_starters
            full_build_path.append({
                "id":       iid,
                "name":     item.name if item else f"#{iid}",
                "cost":     item.gold_total if item else 0,
                "owned":    is_owned,
            })

        return Advice(
            champion=champion_name,
            role=role,
            damage_type=damage_type,
            game_phase=state.game_data.game_phase,
            items=item_advices[:3],        # top 3 most relevant
            ability_tip=ability_tip,
            alerts=alerts,
            full_build_path=full_build_path,
        )

    # ── Build plan ────────────────────────────────────────────────────────────

    def _get_build_plan(
        self, champion: str, role: str, damage_type: str, state: GameState
    ) -> List[int]:
        """Get ordered item IDs for this champion. DB build > hardcoded fallback."""

        # 0. Custom/learned order stored in DB (overrides everything)
        custom = (
            self.db.query(ChampionBuildOrder)
            .filter(ChampionBuildOrder.champion_id == champion,
                    ChampionBuildOrder.role == role)
            .first()
        )
        if custom and custom.item_order:
            return list(custom.item_order)

        # 1. Try scraped build from DB
        db_build = self._get_db_build(champion, role)
        if db_build:
            plan = (db_build.starter_items or []) + (db_build.core_items or [])
            if db_build.boots:
                plan.append(db_build.boots)
            plan += db_build.situational_items or []
            return plan

        # 2. Hardcoded fallback
        role_map = ROLE_BUILDS.get(role, MID_ITEMS)
        dtype = damage_type if damage_type in role_map else list(role_map.keys())[0]
        plan_data = role_map.get(dtype, {})

        plan = []
        plan += plan_data.get("starter", [])
        plan += plan_data.get("core", [])

        # Pick boots based on enemy comp
        enemy_ap = sum(
            1 for p in state.enemy_players
            if self._get_damage_type(p.champion_name, self.db) == "AP"
        )
        enemy_ad = len(state.enemy_players) - enemy_ap
        if enemy_ap >= enemy_ad:
            plan.append(plan_data.get("boots_ap", 3111))
        else:
            plan.append(plan_data.get("boots_ad", 3047))

        plan += plan_data.get("situational", [])
        return plan

    def _get_db_build(self, champion: str, role: str) -> Optional[Build]:
        return (
            self.db.query(Build)
            .filter(Build.champion_id == champion, Build.role == role)
            .order_by(Build.win_rate.desc())
            .first()
        )

    # ── Item advice ───────────────────────────────────────────────────────────

    def _build_item_advices(
        self, remaining_ids: List[int], gold: float, state: GameState
    ) -> List[ItemAdvice]:
        advices = []
        for iid in remaining_ids[:4]:  # look at next 4 items in path
            item = self._get_item(iid)
            if not item:
                continue
            cost = item.gold_total or 0
            can_afford = gold >= cost
            needed = max(0.0, cost - gold)

            if can_afford:
                priority = "urgent" if len(advices) == 0 else "next"
                reason = f"You can afford this now! ({int(gold):,}g / {cost:,}g)"
            else:
                priority = "saving"
                reason = f"Need {int(needed):,}g more  ({int(gold):,} / {cost:,})"

            advices.append(ItemAdvice(
                item_id=iid,
                item_name=item.name,
                item_cost=cost,
                gold_owned=gold,
                can_afford=can_afford,
                gold_needed=needed,
                reason=reason,
                priority=priority,
            ))

            # Only show 1 affordable item at a time (buy that first)
            if can_afford:
                break

        return advices

    # ── Adaptive adjustments based on enemy comp ──────────────────────────────

    def _adapt_to_enemies(
        self,
        item_advices: List[ItemAdvice],
        owned_ids: List[int],
        state: GameState,
        damage_type: str,
        skipped_ids: set = None,
    ) -> tuple[List[ItemAdvice], List[Alert]]:
        skipped_ids = skipped_ids or set()
        alerts: List[Alert] = []
        ap      = state.active_player
        enemies = state.enemy_players
        role    = self._get_role(state)

        # Count enemy damage types (for broad team-comp alerts)
        enemy_ap_count = sum(
            1 for p in enemies
            if self._get_damage_type(p.champion_name, self.db) == "AP"
        )
        enemy_ad_count = len(enemies) - enemy_ap_count

        # ── HP alert ──────────────────────────────────────────────────────────
        # Stable message (no % value) so TTS queue doesn't back up with
        # slightly-different messages on every poll tick.
        if ap.hp_percent < 30:
            alerts.append(Alert("warning", "Low HP — back off or recall!"))

        # ── Broad MR alert ────────────────────────────────────────────────────
        mr_items = {3111, 3091, 3065, 3156, 3194, 3157}
        has_mr   = any(iid in mr_items for iid in owned_ids)
        if enemy_ap_count >= 3 and not has_mr and ap.magic_resist < 60:
            alerts.append(Alert(
                "warning",
                f"{enemy_ap_count} AP enemies — consider Wit's End or Merc Treads early"
            ))
            inject_id   = 3091 if damage_type == "AD" else 3111
            inject_item = self._get_item(inject_id)
            if inject_item and inject_id not in owned_ids and inject_id not in skipped_ids:
                gold = ap.current_gold
                cost = inject_item.gold_total or 0
                item_advices.insert(0, ItemAdvice(
                    item_id=inject_id, item_name=inject_item.name,
                    item_cost=cost, gold_owned=gold,
                    can_afford=gold >= cost, gold_needed=max(0, cost - gold),
                    reason="Adaptive: heavy AP enemy team", priority="urgent",
                ))

        # ── Broad armour alert ────────────────────────────────────────────────
        armor_items = {3047, 3143, 3026, 3110, 3083, 3742}
        has_armor   = any(iid in armor_items for iid in owned_ids)
        if enemy_ad_count >= 3 and not has_armor and ap.armor < 80:
            alerts.append(Alert(
                "warning",
                f"{enemy_ad_count} AD enemies — consider Plated Steelcaps or Randuin's"
            ))

        # ── Player snowball ───────────────────────────────────────────────────
        player = state.active_player_full
        if player and player.kills >= 5 and player.deaths == 0:
            alerts.append(Alert("good", "You're fed! Push your lead — prioritise offense"))

        # ── Objective alerts ──────────────────────────────────────────────────
        for ev in state.recent_events:
            if ev.event_name == "BaronKill":
                alerts.append(Alert("info", "Baron active — group and push!"))
                break

        # ── Enemy kill-streak warning ─────────────────────────────────────────
        for enemy in sorted(enemies, key=lambda e: e.kills, reverse=True):
            if enemy.kills >= 5:
                kd_ratio = enemy.kills / max(enemy.deaths, 1)
                if kd_ratio >= 3.0 or enemy.deaths == 0:
                    alerts.append(Alert(
                        "warning",
                        f"{enemy.champion_name} is {enemy.kills}/{enemy.deaths}"
                        f" — avoid solo fighting them"
                    ))
                    break

        # ── Dragon soul tracking ──────────────────────────────────────────────
        ally_names   = {p.summoner_name for p in state.ally_players}
        ally_names.add(ap.summoner_name)
        ally_drakes  = sum(1 for ev in state.events
                          if ev.event_name == "DragonKill"
                          and ev.data.get("KillerName", "") in ally_names)
        enemy_drakes = sum(1 for ev in state.events
                          if ev.event_name == "DragonKill"
                          and ev.data.get("KillerName", "") not in ally_names)

        if enemy_drakes == 3:
            alerts.append(Alert("warning",
                "Enemy has 3 drakes — Dragon Soul on their next kill! Prioritise dragon!"))
        elif enemy_drakes >= 4:
            alerts.append(Alert("warning", "Enemy has Dragon Soul — expect stronger teamfights"))
        elif ally_drakes == 3:
            alerts.append(Alert("good", "Your team has 3 drakes — get the next Dragon for Soul!"))
        elif ally_drakes >= 4:
            alerts.append(Alert("good", "Dragon Soul active — use your buff advantage in teamfights!"))

        # ── Recall timing ─────────────────────────────────────────────────────
        if item_advices and 40 <= ap.hp_percent < 100:
            if item_advices[0].can_afford:
                alerts.append(Alert("good", f"Recall — you can afford {item_advices[0].item_name}!"))

        # ── Counter-item suggestions ──────────────────────────────────────────
        enemy_name_map = {p.summoner_name: p.champion_name for p in enemies}
        victim_kills   = count_deaths_by_enemy(state.events, ap.summoner_name, enemy_name_map)

        enemy_dicts = [
            {
                "champion_name": p.champion_name,
                "kills":         p.kills,
                "deaths":        p.deaths,
                "position":      p.position,
            }
            for p in enemies
        ]

        hints = get_counter_hints(
            enemies=enemy_dicts,
            victim_kill_counts=victim_kills,
            owned_item_ids=owned_ids,
            player_damage_type=damage_type,
            player_position=role,
        )

        # Inject the top counter hint into item advice (if not already in path or skipped)
        build_ids = {a.item_id for a in item_advices}
        for hint in hints[:1]:   # only inject the single highest-priority one
            if hint.item_id in owned_ids or hint.item_id in build_ids or hint.item_id in skipped_ids:
                continue
            counter_item = self._get_item(hint.item_id)
            if not counter_item:
                continue
            gold = ap.current_gold
            cost = counter_item.gold_total or 0
            item_advices.insert(0, ItemAdvice(
                item_id=hint.item_id,
                item_name=counter_item.name,
                item_cost=cost,
                gold_owned=gold,
                can_afford=gold >= cost,
                gold_needed=max(0, cost - gold),
                reason=hint.reason,
                priority="urgent",
            ))

        # Surface top counter hints as alerts (max 2, skip skipped items)
        counter_alert_count = 0
        for hint in hints:
            if counter_alert_count >= 2:
                break
            if hint.item_id in skipped_ids:
                continue
            alerts.append(Alert("warning" if hint.source == "kill_threat" else "info",
                                f"Counter: {hint.reason}"))
            counter_alert_count += 1

        return item_advices, alerts

    # ── Pre-built strategy context (zero GPU at runtime) ─────────────────────

    def _get_strategy_alerts(
        self,
        champion: str,
        role: Optional[str],
        game_phase: str,
        enemies: List[str],
    ) -> List[Dict[str, Any]]:
        """
        Query pre-built strategy data from the DB and return alert dicts.
        Returns [] gracefully if no data exists — existing logic is unchanged.
        All SQL lookups, no LLM, no GPU.
        """
        alerts: List[Dict[str, Any]] = []
        try:
            patch = self._get_current_patch()
            strategy = self._best_champion_strategy(champion, role, patch)

            if strategy:
                # Phase-based plan tip (changes as the game progresses)
                plan = None
                if game_phase == "early":
                    plan = strategy.early_game_plan
                elif game_phase == "mid":
                    plan = strategy.mid_game_plan
                else:
                    plan = strategy.late_game_plan or strategy.win_condition

                if plan:
                    alerts.append({"severity": "info", "message": f"Plan: {plan}"})

            # Matchup tips for up to 2 enemies (prefer hardest matchups)
            matchup_alerts = self._matchup_alerts(champion, role, patch, enemies)
            alerts.extend(matchup_alerts)

        except Exception:
            pass  # never crash gameplay over strategy enrichment

        return alerts

    def _get_current_patch(self) -> str:
        try:
            patch = self.db.query(Patch).filter_by(is_current=True).first()
            if not patch:
                patch = self.db.query(Patch).order_by(Patch.id.desc()).first()
            return patch.version if patch else "any"
        except Exception:
            return "any"

    def _best_champion_strategy(
        self, champion: str, role: Optional[str], patch: str
    ) -> Optional[ChampionStrategy]:
        q = self.db.query(ChampionStrategy).filter(
            ChampionStrategy.champion_id == champion
        )
        if role:
            q = q.filter(ChampionStrategy.role == role)
        # community_verified rows take priority; then highest confidence
        return q.order_by(
            ChampionStrategy.community_verified.desc(),
            ChampionStrategy.confidence_score.desc(),
        ).first()

    def _matchup_alerts(
        self, champion: str, role: Optional[str], patch: str, enemies: List[str]
    ) -> List[Dict[str, Any]]:
        alerts = []
        for enemy in enemies[:2]:
            q = self.db.query(MatchupStrategy).filter(
                MatchupStrategy.champion_id == champion,
                MatchupStrategy.enemy_champion_id == enemy,
            )
            if role:
                q = q.filter(MatchupStrategy.role == role)
            matchup = q.order_by(
                MatchupStrategy.community_verified.desc(),
            ).first()

            if not matchup:
                continue

            tip = matchup.early_game_tip or matchup.trading_pattern
            if tip:
                severity = "warning" if matchup.difficulty == "hard" else "info"
                alerts.append({"severity": severity, "message": f"vs {enemy}: {tip}"})
                break  # max 1 matchup tip per advice tick (cooldown handles dedup)

            if matchup.item_spike_note:
                alerts.append({"severity": "info", "message": matchup.item_spike_note})

        return alerts[:1]  # surface at most 1 matchup alert per cycle

    # ── Ability tips ──────────────────────────────────────────────────────────

    def _ability_tip(self, state: GameState) -> Optional[AbilityAdvice]:
        """Simple max-first ability suggestion based on level."""
        ap = state.active_player
        level = ap.level
        abilities = ap.abilities

        if level < 2 or not abilities:
            return None

        levels = {k: v.level for k, v in abilities.items() if k in ("Q", "W", "E", "R")}
        if not levels:
            return None

        # Suggest R whenever available (6, 11, 16)
        r_level = levels.get("R", 0)
        if level in (6, 11, 16) and r_level < (level // 5):
            return AbilityAdvice("R", f"Level {level}  - upgrade your Ultimate!")

        # If any ability is lagging more than 2 levels behind the max non-R
        non_r = {k: v for k, v in levels.items() if k != "R"}
        if non_r:
            max_non_r = max(non_r.values())
            for ability, lvl in non_r.items():
                if max_non_r - lvl >= 2:
                    return AbilityAdvice(
                        ability,
                        f"{ability} is 2 levels behind - consider levelling it next"
                    )

        return None

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _get_item(self, item_id: int) -> Optional[Item]:
        if item_id not in self._item_cache:
            self._item_cache[item_id] = (
                self.db.query(Item).filter(Item.item_id == item_id).first()
            )
        return self._item_cache[item_id]

    def _get_role(self, state: GameState) -> str:
        player = state.active_player_full
        if player and player.position:
            return player.position
        return "MIDDLE"

    @staticmethod
    def _get_damage_type(champion_name: str, db: Session) -> str:
        # Normalize: "Master Yi" -> "MasterYi" to match Data Dragon IDs
        normalized = champion_name.replace(" ", "").replace("'", "")

        if normalized in KNOWN_AD_CHAMPS:
            return "AD"
        if normalized in KNOWN_AP_CHAMPS:
            return "AP"
        if normalized in KNOWN_TANK_CHAMPS:
            return "TANK"

        # Fallback: check DB tags (Data Dragon uses the normalized ID)
        champ = db.query(Champion).filter(Champion.champion_id == normalized).first()
        if champ and champ.tags:
            tags = set(champ.tags)
            if tags & AP_TAGS:
                return "AP"
            if tags & TANK_TAGS and not tags & AD_TAGS:
                return "TANK"
        return "AD"
