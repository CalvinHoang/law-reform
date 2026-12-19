"""
Stage 4 (Mandatory Gate): Full-Act Cross-Reference & Future-Law Collision Audit.

Reads verbatim target sections from sources/extracted/ for:
- Legislation Act 2003 (C2019C00084)
- Legislation (Exemptions and Other Matters) Regulation 2015 (F2026C01317)
- Fair Work Act 2009 (C2026C00355, Vols 1-4)
- Uncommenced schedules of Workplace Relations Legislation Amendment
  (Building Cooperative Workplaces No. 1) Act 2026 (C2026A00062)

Outputs: data/collision_audit.json and prints verbatim anchors for Stage 5 drafting.
"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "sources" / "extracted"
DATA = ROOT / "data"


def load_lines(name: str) -> list[str]:
    return (EXT / name).read_text(encoding="utf-8").splitlines()


def find_section_block(lines: list[str], sec_num: str, max_lines: int = 45) -> dict | None:
    # Match section heading in body (skipping TOC lines that end with page numbers)
    pat = re.compile(rf"^L(\d+):\s*{re.escape(sec_num)}\s+[A-Z]")
    matches = []
    for idx, ln in enumerate(lines):
        if pat.match(ln):
            # Skip TOC entries (typically end with digits or have dots)
            if not re.search(r"\d+$", ln.strip()) or re.search(r"\b20\d\d$", ln.strip()):
                matches.append(idx)
    if not matches:
        return None
    # Take the last match (body comes after TOC) or first non-TOC match
    start = matches[-1]
    block = lines[start : min(len(lines), start + max_lines)]
    return {"start_line": start + 1, "heading": lines[start], "lines": block}


def count_xrefs(all_lines: list[str], sec_num: str) -> dict:
    pat = re.compile(rf"\b(?:section|sections|subsection|paragraph|s)\s+{re.escape(sec_num)}(?:\b|\()")
    hits = [ln[:120] for ln in all_lines if pat.search(ln)]
    return {"count": len(hits), "sample": hits[:5]}


la_lines = load_lines("C2019C00084_legislation_act_2003_comp39.txt")
leomr_lines = load_lines("F2026C01317_leomr_2015_comp25.txt")
fw1 = load_lines("C2026C00355_fair_work_act_2009_comp73_vol1.txt")
fw2 = load_lines("C2026C00355_fair_work_act_2009_comp73_vol2.txt")
fw3 = load_lines("C2026C00355_fair_work_act_2009_comp73_vol3.txt")
fw4 = load_lines("C2026C00355_fair_work_act_2009_comp73_vol4.txt")
fw_all = fw1 + fw2 + fw3 + fw4
bcw_lines = load_lines("C2026A00062_building_coop_workplaces_2026.txt")

# 1. Inspect C2026A00062 (uncommenced items 10-18 + commencement table)
print("=== 1. UNCOMMENCED FUTURE LAW: C2026A00062 (Building Cooperative Workplaces No. 1 Act 2026) ===")
bcw_comm = []
bcw_items_10_18 = []
in_10_18 = False
for ln in bcw_lines:
    if any(k in ln for k in ("Commencement", "1 January 2027", "Items 10", "Schedule 1")):
        bcw_comm.append(ln[:160])
    if re.match(r"^L\d+:\s*10\s+", ln) or "items 10" in ln.lower():
        in_10_18 = True
    if re.match(r"^L\d+:\s*19\s+", ln):
        in_10_18 = False
    if in_10_18:
        bcw_items_10_18.append(ln)

for ln in bcw_comm[:12]:
    print(" ", ln)
print(f"\n--- C2026A00062 Items 10-18 ({len(bcw_items_10_18)} lines) ---")
for ln in bcw_items_10_18[:35]:
    print(" ", ln[:150])

# 2. Check exact section inserted by Protecting Penalty and Overtime Rates Act 2025 (C2025A00037)
print("\n=== 2. PENALTY & OVERTIME RATES PROTECTION IN FWA VOL 1 (2025 Act) ===")
for ln in fw1:
    if "penalty" in ln.lower() and ("135A" in ln or "134" in ln or "135" in ln or "overtime" in ln.lower()):
        if re.match(r"^L\d+:\s*\d+[A-Z]*\s+", ln) or "135A" in ln or "134(" in ln:
            print(" ", ln[:150])

# Also check Endnote 4 in Vol 4 for No 37, 2025
print("\n--- Endnote 4 entries for No 37, 2025 and No 62, 2026 ---")
for ln in fw4:
    if "No 37, 2025" in ln or "No 62, 2026" in ln or "No. 37, 2025" in ln or "No. 62, 2026" in ln:
        print(" ", ln[:150])

# 3. Extract verbatim target sections and cross-reference counts
targets = {
    "legislation_act_2003": {
        "lines": la_lines,
        "all_lines": la_lines,
        "sections": ["15J", "17", "49", "50", "51", "54"],
    },
    "leomr_2015": {
        "lines": leomr_lines,
        "all_lines": leomr_lines,
        "sections": ["11", "12"],
    },
    "fair_work_act_2009_v1": {
        "lines": fw1,
        "all_lines": fw_all,
        "sections": ["134", "135A", "144", "156", "157", "160", "186", "190", "193", "193A", "227A"],
    },
    "fair_work_act_2009_v2": {
        "lines": fw2,
        "all_lines": fw_all,
        "sections": ["327A", "327B", "535", "536"],
    },
    "fair_work_act_2009_v3": {
        "lines": fw3,
        "all_lines": fw_all,
        "sections": ["557C", "604", "682"],
    },
}

audit_out = {
    "uncommenced_c2026a00062_lines_10_18_count": len(bcw_items_10_18),
    "uncommenced_c2026a00062_preview": bcw_items_10_18[:30],
    "sections": {},
}

print("\n=== 3. TARGET SECTION VERBATIM HEADINGS & CROSS-REFERENCE COUNTS ===")
for act_key, cfg in targets.items():
    audit_out["sections"][act_key] = {}
    for sec in cfg["sections"]:
        blk = find_section_block(cfg["lines"], sec, max_lines=35)
        xref = count_xrefs(cfg["all_lines"], sec)
        audit_out["sections"][act_key][sec] = {
            "found": blk is not None,
            "start_line": blk["start_line"] if blk else None,
            "heading": blk["heading"] if blk else None,
            "xref_count": xref["count"],
            "verbatim_lines": blk["lines"][:20] if blk else [],
        }
        status = f"L{blk['start_line']:05d}: {blk['heading'][:85]}" if blk else "NOT FOUND"
        print(f"  [{act_key}] s {sec:<5} | xrefs={xref['count']:<4} | {status}")

# Check proposed new section numbers for collisions!
proposed_new = {
    "LA2003": ["15JA", "50A", "54A", "54B"],
    "LEOMR2015": ["12A"],
    "FWA2009": ["134A", "156A", "160A", "193B", "535A", "557D", "682A"],
}
collisions = {}
print("\n=== 4. PROPOSED NEW SECTION NUMBER COLLISION CHECK ===")
for act_label, secs in proposed_new.items():
    corpus = la_lines if act_label == "LA2003" else (leomr_lines if act_label == "LEOMR2015" else fw_all + bcw_lines)
    collisions[act_label] = {}
    for s in secs:
        pat = re.compile(rf"\b{re.escape(s)}\b")
        hits = [ln[:100] for ln in corpus if pat.search(ln)]
        collisions[act_label][s] = {"hits": len(hits), "sample": hits[:3]}
        print(f"  {act_label} proposed s {s:<5}: {len(hits)} hits {'COLLISION!' if hits else 'CLEAR'}")

audit_out["proposed_section_collisions"] = collisions

# 5. Live FRL Freshness Verification for Legislation Act 2003 (C2004A01224 / C2019C00084)
print("\n=== 5. LIVE FRL FRESHNESS CHECK: LEGISLATION ACT 2003 (C2004A01224) ===")
headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
with urllib.request.urlopen(urllib.request.Request("https://api.prod.legislation.gov.au/v1/titles/C2004A01224", headers=headers), timeout=20) as r:
    la_title = json.loads(r.read().decode("utf-8"))
with urllib.request.urlopen(urllib.request.Request("https://api.prod.legislation.gov.au/v1/versions?$filter=titleId%20eq%20'C2004A01224'&$orderby=start%20desc&$top=3", headers=headers), timeout=20) as r:
    la_vers = json.loads(r.read().decode("utf-8")).get("value", [])

top_ver = la_vers[0] if la_vers else {}
freshness = {
    "titleId": la_title.get("id"),
    "name": la_title.get("name"),
    "status": la_title.get("status"),
    "isInForce": la_title.get("isInForce"),
    "hasCommencedUnincorporatedAmendments": la_title.get("hasCommencedUnincorporatedAmendments"),
    "latest_registerId": top_ver.get("registerId"),
    "compilationNumber": top_ver.get("compilationNumber"),
    "start": top_ver.get("start"),
    "end": top_ver.get("end"),
    "isLatest": top_ver.get("isLatest"),
    "isCurrent": top_ver.get("isCurrent"),
    "raw_top_version_keys": list(top_ver.keys()),
}
print(" ", json.dumps(freshness, indent=2))
audit_out["legislation_act_2003_freshness"] = freshness

# Print verbatim s 327A and s 327B for inspection
for sec in ("327A", "327B"):
    blk = audit_out["sections"]["fair_work_act_2009_v2"].get(sec)
    if blk and blk["found"]:
        print(f"\n--- VERBATIM FWA s {sec} (from L{blk['start_line']}) ---")
        for ln in blk["verbatim_lines"]:
            print(" ", ln)

(DATA / "collision_audit.json").write_text(json.dumps(audit_out, indent=2), encoding="utf-8")
print("\nSaved data/collision_audit.json")
