"""
Deterministic Cross-Reference & Future-Law Collision Audit for the S3 Amendment Bill.

Scans:
1. NDIS Act 2013 Compilation No. 30 (C2026C00517, 6,817 lines) for all internal
   cross-references to sections amended by the S3 Bill (ss 24, 25, 29, 32E, 32K,
   32L, 34, 34A, 43, 45C, 99, 209).
2. Securing the NDIS for Future Generations Act 2026 (C2026A00066, 2,336 lines)
   for UNCOMMENCED schedules (1 Feb 2027, 21 Feb 2027, 1 Jul 2027, 1 Jan 2028)
   that amend any of our target sections, flagging exact collision risks.

Writes: data/bill_collision_audit.json
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACT_PATH = ROOT / "sources" / "extracted" / "ndis_act_2013_c30.txt"
AMEND_PATH = ROOT / "sources" / "extracted" / "ndis_amendment_2026.txt"
OUT_PATH = ROOT / "data" / "bill_collision_audit.json"

TARGET_SECTIONS = [
    "24", "25", "29", "30", "30A", "32E", "32H", "32K", "32L",
    "34", "34A", "43", "45C", "99", "182", "209",
]


def scan_act_sections(lines: list[str]) -> dict:
    """Locate exact start lines and cross-reference counts for each target section."""
    sec_starts: dict[str, int] = {}
    sec_refs: dict[str, list[dict]] = {s: [] for s in TARGET_SECTIONS}

    # Find section headings
    for idx, line in enumerate(lines, 1):
        for s in TARGET_SECTIONS:
            if re.match(rf"^{re.escape(s)}  [A-Z]", line):
                if s not in sec_starts:
                    sec_starts[s] = idx

    # Track current section as we scan for cross-references
    current_sec = "FrontMatter"
    heading_rx = re.compile(r"^(\d+[A-Z]{0,3})  [A-Z]")
    for idx, line in enumerate(lines, 1):
        m = heading_rx.match(line)
        if m:
            current_sec = m.group(1)
        for s in TARGET_SECTIONS:
            # Match 'section 24', 'subsection 24(1)', 'paragraph 24(1)(c)', etc.
            if current_sec != s and re.search(rf"\b(?:section|subsection|paragraph|subparagraph|sections)\s+{re.escape(s)}(?:\b|\()", line, re.I):
                if len(sec_refs[s]) < 40:
                    sec_refs[s].append({"in_section": current_sec, "line": idx, "snippet": line[:120]})

    return {
        "section_start_lines": sec_starts,
        "cross_references_summary": {
            s: {
                "referenced_in_sections": sorted(set(r["in_section"] for r in sec_refs[s])),
                "sample_count": len(sec_refs[s]),
            }
            for s in TARGET_SECTIONS
        },
    }


def scan_uncommenced_2026_schedules(lines: list[str]) -> list[dict]:
    """Identify uncommenced parts of C2026A00066 and check for collisions with S3 targets."""
    # Uncommenced parts as of 19 Dec 2026 (from Commencement Table lines 77-92):
    # - Schedule 1, Parts 5 and 6 -> 1 February 2027
    # - Schedule 1, Parts 8 and 9 -> 1 January 2028
    # - Schedule 2, Part 6 -> Proclamation (uncommenced)
    # - Schedule 3, Part 4 -> 1 July 2027
    # - Schedule 3, Part 5 -> 21 February 2027 (6 months after 20 Aug 2026 Royal Assent)
    uncommenced_markers = [
        ("Schedule 1, Part 5", "2027-02-01", r"^Part\s+5—"),
        ("Schedule 1, Part 6", "2027-02-01", r"^Part\s+6—"),
        ("Schedule 1, Part 8", "2028-01-01", r"^Part\s+8—"),
        ("Schedule 1, Part 9", "2028-01-01", r"^Part\s+9—"),
        ("Schedule 3, Part 4", "2027-07-01", r"^Part\s+4—"),
        ("Schedule 3, Part 5", "2027-02-21", r"^Part\s+5—"),
    ]

    # Locate Schedule boundaries
    sched_starts: dict[str, int] = {}
    for idx, line in enumerate(lines, 1):
        m = re.match(r"^Schedule\s+(\d)—", line)
        if m and idx > 100:  # skip TOC
            sched_starts[f"Schedule {m.group(1)}"] = idx

    # Parse every Part in Schedules 1, 2, 3 after line 100
    parts: list[dict] = []
    cur_sched = None
    cur_part = None
    for idx, line in enumerate(lines, 1):
        if idx < 105:
            continue
        norm = line.replace("\u00a0", " ")
        ms = re.match(r"^(Schedule \d)—(.*)", norm)
        if ms:
            cur_sched = ms.group(1)
            continue
        mp = re.match(r"^(Part \d+[A-Z]?)—(.*)", norm)
        if mp and cur_sched:
            if cur_part:
                cur_part["end_line"] = idx - 1
                parts.append(cur_part)
            cur_part = {
                "schedule": cur_sched,
                "part": mp.group(1),
                "title": mp.group(2).strip(),
                "start_line": idx,
                "end_line": len(lines),
            }
    if cur_part:
        parts.append(cur_part)

    uncommenced_dates = {
        ("Schedule 1", "Part 5"): "2027-02-01",
        ("Schedule 1", "Part 6"): "2027-02-01",
        ("Schedule 1", "Part 8"): "2028-01-01",
        ("Schedule 1", "Part 9"): "2028-01-01",
        ("Schedule 2", "Part 6"): "Proclamation (uncommenced)",
        ("Schedule 3", "Part 4"): "2027-07-01",
        ("Schedule 3", "Part 5"): "2027-02-21",
    }

    collisions = []
    for p in parts:
        key = (p["schedule"], p["part"])
        if key not in uncommenced_dates:
            continue
        block = lines[p["start_line"] - 1 : p["end_line"]]
        touched = []
        for s in TARGET_SECTIONS:
            hits = [
                p["start_line"] + i
                for i, l in enumerate(block)
                if re.search(rf"\b(?:section|subsection|paragraph|Section|Subsection)\s+{re.escape(s)}(?:\b|\()", l)
            ]
            if hits:
                touched.append({"section": s, "lines": hits[:5], "hit_count": len(hits)})
        collisions.append(
            {
                "schedule": p["schedule"],
                "part": p["part"],
                "title": p["title"],
                "commencement": uncommenced_dates[key],
                "line_range": [p["start_line"], p["end_line"]],
                "touched_s3_sections": touched,
            }
        )
    return collisions


def main() -> int:
    import argparse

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
    print(f"Wrote {OUT_PATH}\n")

    print("=== TARGET SECTION START LINES IN C2026C00517 ===")
    for s in TARGET_SECTIONS:
        ln = act_audit["section_start_lines"].get(s)
        refs = act_audit["cross_references_summary"][s]["referenced_in_sections"]
        print(f"  s {s:<4} (L{str(ln):<5}) -> referenced in {len(refs)} sections: {refs[:10]}")

    print("\n=== UNCOMMENCED 2026 ACT SCHEDULES TOUCHING S3 TARGETS ===")
    for c in future_collisions:
        touched_str = ", ".join(f"s {t['section']} ({t['hit_count']} hits)" for t in c["touched_s3_sections"]) or "NONE"
        print(f"  {c['schedule']} {c['part']} ({c['commencement']}) [{c['title'][:45]}]: {touched_str}")
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
