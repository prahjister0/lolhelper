"""
Test the advisor engine against real snapshots from session #2 (Master Yi game).
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.db.database import SessionLocal, init_db
from backend.db.models import GameSnapshot, GameSession
from backend.game_state import GameState
from backend.advisor import BuildAdvisor


def test_advisor_on_real_snapshots():
    init_db()
    db = SessionLocal()

    # Load session 2 (your Master Yi game)
    session = db.query(GameSession).filter(GameSession.id == 2).first()
    if not session:
        print("  Session #2 not found. Run record_game.bat first.")
        return

    snaps = sorted(session.snapshots, key=lambda s: s.snapshot_index)
    advisor = BuildAdvisor(db)

    print(f"\n  Champion : {session.champion_name}")
    print(f"  Enemies  : {', '.join(session.enemies or [])}")
    print(f"  Snapshots: {len(snaps)}")
    print()

    # Test a few key snapshots
    test_indices = [0, 5, 10, 15, 20, len(snaps)-1]

    for snap in snaps:
        if snap.snapshot_index not in test_indices:
            continue
        if not snap.raw_json:
            continue

        state = GameState.from_raw(snap.raw_json)
        advice = advisor.get_advice(state)

        print(f"  --- Snapshot {snap.snapshot_index} | {snap.game_time_str} | "
              f"Lv{snap.level} | {int(snap.gold):,}g ---")
        print(f"  Role: {advice.role}  |  Type: {advice.damage_type}  |  Phase: {advice.game_phase}")

        if advice.items:
            top = advice.items[0]
            bar_filled = int(top.gold_progress_pct / 10)
            bar = "[" + "#" * bar_filled + "-" * (10 - bar_filled) + "]"
            status = "BUY NOW" if top.can_afford else f"need {int(top.gold_needed):,}g more"
            print(f"  Next item : {top.item_name} ({top.item_cost:,}g)  {bar} {top.gold_progress_pct:.0f}%  {status}")

        for a in advice.alerts:
            tag = "[WARN]" if a.severity == "warning" else "[INFO]" if a.severity == "info" else "[ OK ]"
            print(f"  {tag} {a.message}")

        if advice.ability_tip:
            print(f"  [ABIL] {advice.ability_tip.ability}: {advice.ability_tip.reason}")

        if advice.full_build_path:
            owned = [i["name"] for i in advice.full_build_path if i["owned"]]
            pending = [i["name"] for i in advice.full_build_path if not i["owned"]]
            print(f"  Owned   : {', '.join(owned) if owned else 'none'}")
            print(f"  Pending : {', '.join(pending[:3]) if pending else 'complete'}")
        print()

    db.close()
    print("  Advisor test complete.")


if __name__ == "__main__":
    test_advisor_on_real_snapshots()
