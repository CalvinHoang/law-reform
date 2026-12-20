"""
NDIS Wrapper over General Cross-Reference & Future-Law Collision Audit (`scripts/law_tools.py`)
===============================================================================================
Delegates section scanning and uncommenced-schedule collision detection to the
general mechanical tool `scripts/law_tools.py`, preserving exact NDIS schema and
`--check` compatibility for `data/bill_collision_audit.json`.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.law_tools import build_xref_map, scan_uncommenced_collisions  # noqa: E402

ACT_PATH = ROOT / "sources" / "extracted" / "ndis_act_2013_c30.txt"
AMEND_PATH = ROOT / "sources" / "extracted" / "ndis_amendment_2026.txt"
OUT_PATH = ROOT / "data" / "bill_collision_audit.json"

TARGET_SECTIONS = [
    "24", "25", "29", "30", "30A", "32E", "32H", "32K", "32L",
    "34", "34A", "43", "45C", "99", "182", "209",
]

UNCOMMENCED_2026_DATES = {
    ("Schedule 1", "Part 5"): "2027-02-01",
    ("Schedule 1", "Part 6"): "2027-02-01",
    ("Schedule 1", "Part 8"): "2028-01-01",
    ("Schedule 1", "Part 9"): "2028-01-01",
    ("Schedule 2", "Part 6"): "Proclamation (uncommenced)",
    ("Schedule 3", "Part 4"): "2027-07-01",
    ("Schedule 3", "Part 5"): "2027-02-21",
}


def scan_act_sections(lines: list[str]) -> dict:
    """Delegate NDIS Act section/xref scan to general `scripts/law_tools.py`."""
    res = build_xref_map("\n".join(lines), TARGET_SECTIONS)
    return {
        "section_start_lines": res["section_start_lines"],
        "cross_references_summary": res["cross_references_summary"],
    }


def scan_uncommenced_2026_schedules(lines: list[str]) -> list[dict]:
    """Delegate NDIS 2026 uncommenced schedule collision scan to general `scripts/law_tools.py`."""
    raw = scan_uncommenced_collisions(
        "\n".join(lines),
        TARGET_SECTIONS,
        uncommenced_dates=UNCOMMENCED_2026_DATES,
        skip_lines=104,
    )
    return [
        {
            "schedule": c["schedule"],
            "part": c["part"],
            "title": c["title"],
            "commencement": c["commencement"],
            "line_range": c["line_range"],
            "touched_s3_sections": c["touched_sections"],
        }
        for c in raw
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic Cross-Reference & Future-Law Collision Audit")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify data/bill_collision_audit.json matches current sources without mutating it",
    )
    args = parser.parse_args()

    act_lines = ACT_PATH.read_text(encoding="utf-8").splitlines()
    amend_lines = AMEND_PATH.read_text(encoding="utf-8").splitlines()

    act_audit = scan_act_sections(act_lines)
    future_collisions = scan_uncommenced_2026_schedules(amend_lines)

    if args.check:
        if not OUT_PATH.exists():
            print(f"[FAIL] Missing {OUT_PATH}")
            return 1
        existing = json.loads(OUT_PATH.read_text(encoding="utf-8"))
        if (
            existing.get("act_audit") != act_audit
            or existing.get("uncommenced_2026_collisions") != future_collisions
        ):
            print("[FAIL] data/bill_collision_audit.json is out of date; re-run scripts/audit_bill_collisions.py")
            return 1
        print(f"COLLISION AUDIT CHECK PASSED ({len(TARGET_SECTIONS)} target sections, {len(future_collisions)} uncommenced parts).")
        return 0

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "act_audit": act_audit,
        "uncommenced_2026_collisions": future_collisions,
    }
    OUT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
