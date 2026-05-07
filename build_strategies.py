"""
Offline AI strategy pipeline for LoL Advisor.

Scrapes champion guides from U.GG, Mobafire, and Reddit, then uses a local
LLM (via Ollama) to extract structured strategy data into SQLite.

During realtime gameplay, advisor.py queries this pre-built data with zero GPU usage.

PREREQUISITES (one-time):
    winget install Ollama.Ollama
    ollama pull mistral:7b-instruct-q4_K_M

USAGE:
    python build_strategies.py --champion Jinx --patch 16.9
    python build_strategies.py --role TOP MID --patch 16.9
    python build_strategies.py --tier S --patch 16.9
    python build_strategies.py --tier S A --patch 16.9
    python build_strategies.py --all --patch 16.9
    python build_strategies.py --resume --patch 16.9
    python build_strategies.py --sync-community
    python build_strategies.py --champion Jinx --patch 16.9 --dry-run
"""
from __future__ import annotations

import argparse
import logging
import sys
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("build_strategies")


def _check_ollama(dry_run: bool) -> None:
    if dry_run:
        return
    from backend.pipeline.llm_client import is_ollama_running, DEFAULT_MODEL
    if not is_ollama_running(DEFAULT_MODEL):
        print(
            "\n[ERROR] Ollama is not running or the model is not pulled.\n"
            "Run:\n"
            "  winget install Ollama.Ollama\n"
            "  ollama pull mistral:7b-instruct-q4_K_M\n"
            "Then start Ollama and retry.\n"
        )
        sys.exit(1)
    logger.info("Ollama is running. Model ready.")


def _get_db():
    from backend.db.database import SessionLocal, init_db
    from backend.db.models import (
        ChampionStrategy, MatchupStrategy, ScrapeCache,
        PipelineRun, CustomScrapeSource,
    )
    init_db()
    db = SessionLocal()
    # Ensure new tables exist (idempotent — won't drop existing data)
    from backend.db.database import engine, Base
    Base.metadata.create_all(engine)
    return db


def _get_current_patch(db) -> str:
    from backend.db.models import Patch
    patch = db.query(Patch).filter_by(is_current=True).first()
    if patch:
        return patch.version
    # Fall back to most recent patch in DB
    patch = db.query(Patch).order_by(Patch.id.desc()).first()
    return patch.version if patch else "unknown"


def _resolve_champions_for_run(args, db) -> tuple[list[str], str, str]:
    """
    Return (champion_list, selection_mode, selection_value) based on CLI args.
    """
    if args.sync_community:
        return [], "community", "*"

    patch = args.patch or _get_current_patch(db)

    if args.champion:
        return [args.champion], "champion", args.champion

    if args.role:
        from backend.pipeline.tier_resolver import get_champions_by_role, normalise_role, ALL_ROLES
        roles = [normalise_role(r) for r in args.role]
        champ_map = get_champions_by_role(roles)
        champs = list(dict.fromkeys(c for champs in champ_map.values() for c in champs))
        return champs, "role", ",".join(roles)

    if args.tier:
        from backend.pipeline.tier_resolver import get_champions_by_tier
        champs = get_champions_by_tier(args.tier)
        return champs, "tier", ",".join(args.tier)

    if args.all:
        from backend.db.models import Champion
        champs = [c.champion_id for c in db.query(Champion).order_by(Champion.champion_id).all()]
        return champs, "all", "*"

    if args.resume:
        # Find the most recent non-complete run and get unprocessed champions
        from backend.pipeline.storage import get_processed_champions
        from backend.db.models import PipelineRun, Champion
        patch_arg = args.patch or _get_current_patch(db)
        all_champs = [c.champion_id for c in db.query(Champion).order_by(Champion.champion_id).all()]
        done = get_processed_champions(db, patch_arg)
        remaining = [c for c in all_champs if c not in done]
        logger.info("Resuming: %d/%d champions remaining", len(remaining), len(all_champs))
        return remaining, "all", "*"

    return [], "all", "*"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build offline LoL strategy database using local AI.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Selection (mutually exclusive)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--champion", metavar="NAME",
                       help="Single champion Data Dragon ID, e.g. Jinx")
    group.add_argument("--role", nargs="+", metavar="ROLE",
                       help="All champions for role(s): TOP JUNGLE MIDDLE BOTTOM UTILITY")
    group.add_argument("--tier", nargs="+", metavar="TIER",
                       help="Champions in tier(s) from U.GG: S A B C D")
    group.add_argument("--all", action="store_true",
                       help="All 160+ champions (run overnight)")
    group.add_argument("--resume", action="store_true",
                       help="Continue an interrupted --all or --tier run")
    group.add_argument("--sync-community", action="store_true",
                       help="Load strategies/ JSON files into DB (no scraping/LLM)")

    parser.add_argument("--patch", metavar="VERSION",
                        help="Patch version e.g. 16.9 (defaults to current DB patch)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Scrape + print only; skip LLM extraction and DB writes")

    args = parser.parse_args()

    # Default to --all if nothing specified
    if not any([args.champion, args.role, args.tier, args.all,
                args.resume, args.sync_community]):
        parser.print_help()
        print("\n[ERROR] Specify a selection: --champion, --role, --tier, --all, --resume, or --sync-community")
        sys.exit(1)

    _check_ollama(args.dry_run or args.sync_community)

    db = _get_db()
    patch = args.patch or _get_current_patch(db)
    logger.info("Target patch: %s", patch)

    # ── Community sync mode ───────────────────────────────────────────────────
    if args.sync_community:
        from backend.pipeline.community_sync import sync_community_strategies
        result = sync_community_strategies(db)
        print(f"\nCommunity sync complete: {result['loaded']} strategies loaded.")
        if result["errors"]:
            print("Errors:")
            for err in result["errors"]:
                print(f"  - {err}")
        db.close()
        return

    # ── Resolve champion list ─────────────────────────────────────────────────
    champions, selection_mode, selection_value = _resolve_champions_for_run(args, db)

    if not champions:
        print("[ERROR] No champions found for the given selection. Check your flags.")
        db.close()
        sys.exit(1)

    logger.info("Champions to process: %d", len(champions))
    _print_runtime_estimate(len(champions))

    # ── Run pipeline ─────────────────────────────────────────────────────────
    from backend.pipeline.orchestrator import StrategyPipeline
    from backend.pipeline.storage import (
        start_pipeline_run, update_pipeline_run, complete_pipeline_run
    )

    pipeline = StrategyPipeline(db=db, patch=patch, dry_run=args.dry_run)
    run_id = start_pipeline_run(
        db, patch, len(champions), selection_mode, selection_value
    ) if not args.dry_run else None

    total_errors = []
    start_time = time.time()

    for i, champion_id in enumerate(champions, start=1):
        elapsed = time.time() - start_time
        avg = elapsed / i if i > 1 else 0
        eta_secs = avg * (len(champions) - i)
        eta_str = f"{int(eta_secs // 60)}m {int(eta_secs % 60)}s" if eta_secs > 0 else "?"

        print(f"[{i}/{len(champions)}] {champion_id}  (ETA: {eta_str})")

        result = pipeline.run_champion(champion_id)

        if result["errors"]:
            total_errors.extend(result["errors"])
            for err in result["errors"]:
                logger.warning("  Error in %s: %s", err.get("role"), err.get("error"))

        if run_id:
            update_pipeline_run(db, run_id, i, champion_id, result["errors"])

    if run_id:
        complete_pipeline_run(db, run_id, failed=bool(total_errors and len(total_errors) == len(champions)))

    elapsed_total = time.time() - start_time
    print(f"\nDone. {len(champions)} champions processed in {elapsed_total/60:.1f} min.")
    if total_errors:
        print(f"Errors: {len(total_errors)} (check logs above)")

    db.close()


def _print_runtime_estimate(n: int) -> None:
    mins_low = round(n * 1.5)
    mins_high = round(n * 2.5)
    print(f"  Estimated time: {mins_low}-{mins_high} minutes for {n} champions")
    if n > 100:
        print("  Tip: Consider running overnight or use --tier S for a faster subset.")


if __name__ == "__main__":
    main()
