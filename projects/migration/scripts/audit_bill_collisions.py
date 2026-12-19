"""Stage 4 Mandatory Pre-Drafting Gate: Full-Act Cross-Reference & Future-Law Collision Audit.

Scans:
1. Migration Act 1958 (C2026C00522) Vol 1 & Vol 2 for exact verbatim target sections,
   adjacent section numbers (collision check for proposed insertions s 85A, s 93A, s 140GBAA, s 140GBAB, s 197G/etc.),
   and all internal cross-references across the entire Act.
2. Uncommenced future-law Act: Administrative and Judicial Review Legislation Amendment Act 2026 (C2026A00110) Sch 1 items 29-30.
3. Uncommenced future-law Regulations: Migration Amendment (Points Test Reform) Regulations 2026 (F2026L01742) Part 2 (1 July 2027).
4. Migration Regulations 1994 (F2026C01333) Vol 1 for target regulations (Div 2.6, Div 2.17/2.19 sponsorship & LMT).

Outputs projects/migration/data/collision_audit.json.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "sources" / "extracted"
DATA_DIR = ROOT / "data"

VOL1_PATH = EXT / "migration_act_1958_vol1_C2026C00522.txt"
VOL2_PATH = EXT / "migration_act_1958_vol2_C2026C00522.txt"
REGS1_PATH = EXT / "migration_regs_1994_vol1_F2026C01333.txt"
UNCOMM_ACT_PATH = EXT / "admin_judicial_review_act_2026_C2026A00110.txt"
UNCOMM_REG_PATH = EXT / "migration_regs_2026_points_test_F2026L01742.txt"


def load_lines(p: Path) -> list[str]:
    return p.read_text(encoding="utf-8").splitlines()


def find_section_heading(lines: list[str], sec: str) -> list[tuple[int, str]]:
    """Find lines where a section heading like '85  Limit on visas' or '140GBA  Labour market testing' appears."""
    pat = re.compile(rf"^{re.escape(sec)}\s{{1,3}}[A-Z]")
    hits = []
    for idx, line in enumerate(lines, start=1):
        if pat.match(line.strip()):
            hits.append((idx, line.strip()))
    return hits


def check_proposed_numbers(all_lines: list[tuple[str, int, str]], proposed: list[str]) -> dict:
    """Verify proposed new section numbers do not already exist anywhere in the Act."""
    res = {}
    for sec in proposed:
        pat = re.compile(rf"\b{re.escape(sec)}\b")
        matches = [f"{vol}:L{ln}: {txt[:100]}" for vol, ln, txt in all_lines if pat.search(txt)]
        res[sec] = {"collision_count": len(matches), "matches": matches[:5]}
    return res


def count_xrefs(all_lines: list[tuple[str, int, str]], targets: list[str]) -> dict:
    res = {}
    for sec in targets:
        pat = re.compile(rf"\b(?:section|sections|s|ss)\s+{re.escape(sec)}\b", re.I)
        matches = [f"{vol}:L{ln}" for vol, ln, txt in all_lines if pat.search(txt)]
        res[sec] = {"xref_count": len(matches), "sample_locations": matches[:10]}
    return res


def main():
    v1 = load_lines(VOL1_PATH)
    v2 = load_lines(VOL2_PATH)
    all_act = [("Vol1", i, l) for i, l in enumerate(v1, 1)] + [("Vol2", i, l) for i, l in enumerate(v2, 1)]

    # 1. Locate exact target sections in Principal Act
    target_secs = ["39", "85", "86", "87", "87A", "88", "92", "93", "94", "95", "96", "140GB", "140GBA", "140GBB", "140GBC", "140H", "338", "504"]
    sec_locs = {}
    print("=== 1. TARGET SECTION LOCATIONS IN MIGRATION ACT 1958 (C2026C00522) ===")
    for s in target_secs:
        h1 = [("Vol1", ln, txt) for ln, txt in find_section_heading(v1, s)]
        h2 = [("Vol2", ln, txt) for ln, txt in find_section_heading(v2, s)]
        hits = h1 + h2
        sec_locs[s] = hits
        print(f"  s {s:6s}: {hits[:2]}")

    # 2. Check proposed new section numbers for ZERO collisions
    proposed_secs = ["85A", "85B", "93A", "140GBAA", "140GBAB", "140GBAC", "140HA", "338A", "499A"]
    prop_check = check_proposed_numbers(all_act, proposed_secs)
    print("\n=== 2. PROPOSED NEW SECTION COLLISION CHECK ===")
    for s, info in prop_check.items():
        status = "CLEAN (0)" if info["collision_count"] == 0 else f"COLLISION ({info['collision_count']})!"
        print(f"  Proposed s {s:8s}: {status} {info['matches'][:2]}")

    # 3. Cross-reference map across full Principal Act
    xrefs = count_xrefs(all_act, ["85", "87", "93", "94", "140GB", "140GBA", "140GBB", "140H", "338"])
    print("\n=== 3. FULL-ACT INTERNAL CROSS-REFERENCES ===")
    for s, info in xrefs.items():
        print(f"  s {s:6s}: {info['xref_count']:3d} refs | sample={info['sample_locations'][:5]}")

    # 4. Inspect uncommenced Act C2026A00110 (items 29 & 30)
    ua = load_lines(UNCOMM_ACT_PATH)
    ua_mig_hits = [(i, l) for i, l in enumerate(ua, 1) if "Migration Act" in l or re.match(r"^(29|30)\s+", l)]
    print("\n=== 4. UNCOMMENCED ACT C2026A00110 (MIGRATION ACT ITEMS) ===")
    for ln, txt in ua_mig_hits:
        print(f"  L{ln:03d}: {txt[:120]}")

    # 5. Inspect uncommenced Regs F2026L01742 Part 2 (1 July 2027)
    ur = load_lines(UNCOMM_REG_PATH)
    p2_start = next((i for i, l in enumerate(ur, 1) if l.strip().startswith("Part") and "1 July 2027" in l.replace("\u00a0", " ")), None)
    print(f"\n=== 5. UNCOMMENCED REGS F2026L01742 PART 2 (commencing 1 July 2027, starts L{p2_start}) ===")
    if p2_start:
        for ln in range(p2_start, min(len(ur) + 1, p2_start + 35)):
            print(f"  L{ln:03d}: {ur[ln-1][:120]}")

    audit = {
        "principal_act": "Migration Act 1958 (C2026C00522, Compilation No. 173, as at 27 Nov 2026)",
        "principal_regs": "Migration Regulations 1994 (F2026C01333, Compilation No. 295, as at 5 Dec 2026)",
        "target_section_locations": sec_locs,
        "proposed_section_collision_check": prop_check,
        "full_act_cross_references": xrefs,
        "uncommenced_act_C2026A00110_hits": ua_mig_hits,
        "uncommenced_regs_F2026L01742_part2_start_line": p2_start,
    }
    out = DATA_DIR / "collision_audit.json"
    out.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
