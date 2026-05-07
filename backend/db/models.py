"""
SQLAlchemy models for champions, items, builds, and patch tracking.
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, JSON, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.db.database import Base


class Patch(Base):
    __tablename__ = "patches"

    id = Column(Integer, primary_key=True, index=True)
    version = Column(String, unique=True, index=True)  # e.g. "14.8.1"
    is_current = Column(Boolean, default=False)
    scraped_at = Column(DateTime, server_default=func.now())

    builds = relationship("Build", back_populates="patch")


class Champion(Base):
    __tablename__ = "champions"

    id = Column(Integer, primary_key=True, index=True)
    champion_id = Column(String, unique=True, index=True)  # e.g. "Ahri"
    name = Column(String)
    title = Column(String)
    tags = Column(JSON)           # ["Mage", "Assassin"]
    stats = Column(JSON)          # base stats from Data Dragon
    spells = Column(JSON)         # Q/W/E/R info
    image_url = Column(String)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    builds = relationship("Build", back_populates="champion")


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, index=True)
    item_id = Column(Integer, unique=True, index=True)   # Riot's numeric item ID
    name = Column(String, index=True)
    description = Column(Text)
    plaintext = Column(String)
    gold_total = Column(Integer)
    gold_base = Column(Integer)
    gold_sell = Column(Integer)
    purchasable = Column(Boolean, default=True)
    tags = Column(JSON)           # ["Armor", "SpellDamage"]
    stats = Column(JSON)          # {"FlatMagicDamageMod": 80, ...}
    into_items = Column(JSON)     # item IDs this builds into
    from_items = Column(JSON)     # component item IDs
    image_url = Column(String)
    maps = Column(JSON)           # which maps item is available on
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class Build(Base):
    __tablename__ = "builds"

    id = Column(Integer, primary_key=True, index=True)
    champion_id = Column(String, ForeignKey("champions.champion_id"), index=True)
    patch_id = Column(Integer, ForeignKey("patches.id"))
    role = Column(String, index=True)          # "MID", "TOP", "JG", "BOT", "SUP"
    source = Column(String)                    # "lolalytics", "opgg", "ugg", "ddragon"
    win_rate = Column(Float)
    pick_rate = Column(Float)
    games_analyzed = Column(Integer)
    item_build = Column(JSON)                  # ordered list of item IDs
    starter_items = Column(JSON)               # e.g. [1055, 2003]
    core_items = Column(JSON)                  # first 3 full items
    situational_items = Column(JSON)           # optional 4th-6th items
    boots = Column(Integer)                    # item ID of recommended boots
    skill_order = Column(JSON)                 # e.g. ["Q", "E", "W", "Q", "Q", "R", ...]
    runes = Column(JSON)                       # primary + secondary rune IDs
    summoner_spells = Column(JSON)             # e.g. ["Flash", "Ignite"]
    created_at = Column(DateTime, server_default=func.now())

    champion = relationship("Champion", back_populates="builds")
    patch = relationship("Patch", back_populates="builds")


class ChampionBuildOrder(Base):
    """Manual or learned item purchase order for a specific champion/role."""
    __tablename__ = "champion_build_orders"

    id          = Column(Integer, primary_key=True, index=True)
    champion_id = Column(String, index=True)   # e.g. "Ahri"
    role        = Column(String, index=True)   # e.g. "MIDDLE"
    item_order  = Column(JSON)                  # [item_id, ...]
    source      = Column(String, default="manual")  # "manual" | "learned"
    updated_at  = Column(DateTime, server_default=func.now(), onupdate=func.now())


class SkippedItem(Base):
    """Items permanently skipped from in-game recommendations."""
    __tablename__ = "skipped_items"

    id         = Column(Integer, primary_key=True, index=True)
    item_id    = Column(Integer, unique=True, index=True)
    name       = Column(String, nullable=True)   # display name, stored for convenience
    created_at = Column(DateTime, server_default=func.now())


class GameSession(Base):
    """One full game — created when game is detected, closed when it ends."""
    __tablename__ = "game_sessions"

    id = Column(Integer, primary_key=True, index=True)
    summoner_name = Column(String)
    champion_name = Column(String)
    role = Column(String, nullable=True)
    patch = Column(String, nullable=True)
    team = Column(String, nullable=True)               # "ORDER" or "CHAOS"
    allies = Column(JSON, nullable=True)               # list of champion names
    enemies = Column(JSON, nullable=True)              # list of champion names
    game_time_start = Column(Float, default=0.0)
    game_time_end = Column(Float, nullable=True)
    final_items = Column(JSON, nullable=True)          # item IDs at game end
    final_gold = Column(Float, nullable=True)
    final_level = Column(Integer, nullable=True)
    final_kills = Column(Integer, nullable=True)
    final_deaths = Column(Integer, nullable=True)
    final_assists = Column(Integer, nullable=True)
    outcome = Column(String, nullable=True)            # "WIN" / "LOSS" / "UNKNOWN"
    total_snapshots = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    ended_at = Column(DateTime, nullable=True)

    snapshots = relationship("GameSnapshot", back_populates="session",
                             order_by="GameSnapshot.game_time")


class GameSnapshot(Base):
    """
    One data point captured every ~60 seconds during a game.
    Stores the full parsed state so we can replay and analyse the game.
    """
    __tablename__ = "game_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("game_sessions.id"), index=True)
    snapshot_index = Column(Integer)               # 0, 1, 2, ... (minute number)
    game_time = Column(Float)                      # seconds since game start
    game_time_str = Column(String)                 # "14:05"
    game_phase = Column(String)                    # "early" / "mid" / "late"
    captured_at = Column(DateTime, server_default=func.now())

    # Active player state
    level = Column(Integer)
    gold = Column(Float)
    hp_percent = Column(Float)
    attack_damage = Column(Float)
    ability_power = Column(Float)
    armor = Column(Float)
    magic_resist = Column(Float)

    # Items at this point in time
    items_owned = Column(JSON)                     # list of item IDs
    items_display = Column(JSON)                   # list of item names

    # KDA
    kills = Column(Integer, default=0)
    deaths = Column(Integer, default=0)
    assists = Column(Integer, default=0)

    # Ability levels at this snapshot
    ability_levels = Column(JSON)                  # {"Q": 4, "W": 2, "E": 3, "R": 2}

    # Events that happened since the last snapshot
    new_events = Column(JSON)                      # list of {name, time} dicts

    # Full raw API response (for deep analysis later)
    raw_json = Column(JSON)

    session = relationship("GameSession", back_populates="snapshots")


# ── Strategy pipeline models ──────────────────────────────────────────────────

class ChampionStrategy(Base):
    """AI-scraped or community-contributed champion strategy per role/patch."""
    __tablename__ = "champion_strategies"

    id                 = Column(Integer, primary_key=True, autoincrement=True)
    champion_id        = Column(String, nullable=False, index=True)
    role               = Column(String, nullable=False)  # "BOTTOM", "MID", "TOP", "JUNGLE", "UTILITY"
    patch              = Column(String, nullable=False)
    source             = Column(String, nullable=False)  # "ugg"|"mobafire"|"reddit"|"community"
    playstyle_summary  = Column(String)
    early_game_plan    = Column(String)
    mid_game_plan      = Column(String)
    late_game_plan     = Column(String)
    win_condition      = Column(String)
    ability_priority   = Column(String)                  # "R > Q > E > W"
    powerspikes        = Column(JSON)                    # [{"timing": "...", "note": "..."}]
    avoid_tips         = Column(String)
    keystone_note      = Column(String)
    confidence_score   = Column(Float, default=0.0)
    community_verified = Column(Boolean, default=False)
    scraped_at         = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("champion_id", "role", "patch", "source", name="uq_champion_strategy"),
    )


class MatchupStrategy(Base):
    """Per-matchup strategy data for a champion vs a specific enemy."""
    __tablename__ = "matchup_strategies"

    id                = Column(Integer, primary_key=True, autoincrement=True)
    champion_id       = Column(String, nullable=False, index=True)
    enemy_champion_id = Column(String, nullable=False, index=True)
    role              = Column(String, nullable=False)
    patch             = Column(String, nullable=False)
    source            = Column(String, nullable=False)
    matchup_win_rate  = Column(Float)
    difficulty        = Column(String)               # "easy"|"medium"|"hard"
    games_analyzed    = Column(Integer)
    early_game_tip    = Column(String)
    trading_pattern   = Column(String)
    powerspike_timing = Column(String)
    key_counters      = Column(JSON)                 # ["dodge her E", ...]
    item_spike_note   = Column(String)
    community_verified = Column(Boolean, default=False)
    scraped_at        = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("champion_id", "enemy_champion_id", "role", "patch", "source",
                         name="uq_matchup_strategy"),
    )


class ScrapeCache(Base):
    """Raw text cached from scraping — lets us re-run LLM extraction without re-scraping."""
    __tablename__ = "scrape_cache"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    champion_id = Column(String, nullable=False, index=True)
    source      = Column(String, nullable=False)
    url         = Column(String, nullable=False)
    raw_text    = Column(Text, nullable=False)
    patch       = Column(String, nullable=False)
    scraped_at  = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("champion_id", "source", "patch", name="uq_scrape_cache"),
    )


class PipelineRun(Base):
    """Tracks one execution of build_strategies.py for progress/history display."""
    __tablename__ = "pipeline_runs"

    id                  = Column(Integer, primary_key=True, autoincrement=True)
    patch               = Column(String, nullable=False)
    selection_mode      = Column(String)             # "champion"|"role"|"tier"|"all"
    selection_value     = Column(String)             # "Jinx" | "TOP" | "S" | "*"
    started_at          = Column(DateTime, server_default=func.now())
    completed_at        = Column(DateTime)
    champions_processed = Column(Integer, default=0)
    total_champions     = Column(Integer, default=0)
    current_champion    = Column(String)             # live progress indicator
    errors              = Column(JSON)               # [{"champion": ..., "error": ...}]
    status              = Column(String, default="running")  # "running"|"complete"|"failed"


class CustomScrapeSource(Base):
    """User-added scrape sources with a URL template containing {champion}."""
    __tablename__ = "custom_scrape_sources"

    id           = Column(Integer, primary_key=True, autoincrement=True)
    name         = Column(String, nullable=False)
    url_template = Column(String, nullable=False)    # "https://example.com/{champion}/build"
    source_type  = Column(String, default="prose")   # "prose"|"structured_json"
    enabled      = Column(Boolean, default=True)
    added_at     = Column(DateTime, server_default=func.now())
