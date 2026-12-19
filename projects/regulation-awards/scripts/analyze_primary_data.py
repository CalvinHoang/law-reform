"""
Stage 3A: Deterministic extraction of empirical productivity, pay-setting,
industry GVA, and LEOMR sunsetting-exemption facts from SHA-256-verified primary sources.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "sources" / "extracted"
RAW = ROOT / "sources" / "raw"

print("=== 1. FRL LIVE SNAPSHOT ===")
snap = json.loads((RAW / "frl_live_instrument_counts.json").read_text(encoding="utf-8"))
print(json.dumps(snap, indent=2))

print("\n=== 2. LEOMR 2015 SUNSETTING & DISALLOWANCE EXEMPTIONS ===")
leomr_lines = (EXT / "F2026C01317_leomr_2015_comp25.txt").read_text(encoding="utf-8").splitlines()
print(f"Total extracted lines in LEOMR 2015: {len(leomr_lines)}")
for i, ln in enumerate(leomr_lines):
    if re.search(r"\b(9|10|11|12)\s+[A-Z]", ln) and ("exempt" in ln.lower() or "disallow" in ln.lower() or "sunset" in ln.lower() or "particular" in ln.lower() or "class" in ln.lower()):
        print(" ", ln[:140])

# Count numbered items in s 11 and s 12 tables
s11_items, s12_items = 0, 0
section = None
for ln in leomr_lines:
    if re.search(r"L\d+:\s*11\s+", ln):
        section = "11"
    elif re.search(r"L\d+:\s*12\s+", ln):
        section = "12"
    elif re.search(r"L\d+:\s*Part\s+5|L\d+:\s*13\s+|Endnotes", ln):
        section = None
    if section == "11" and re.match(r"L\d+:\s*\d+[A-Z]?\s*\|", ln):
        s11_items += 1
    if section == "12" and re.match(r"L\d+:\s*\d+[A-Z]?\s*\|", ln):
        s12_items += 1
print(f"LEOMR s 11 (classes exempt from sunsetting) table rows: {s11_items}")
print(f"LEOMR s 12 (particular instruments exempt from sunsetting) table rows: {s12_items}")

print("\n=== 3. ABS EEH MAY 2025 (METHODS OF SETTING PAY) ===")
for fname in sorted(EXT.glob("63060DO009_202505__*.csv")) + sorted(EXT.glob("63060DO010_202505__*.csv")):
    print(f"\n--- {fname.name} ---")
    with fname.open(encoding="utf-8") as f:
        rows = list(csv.reader(f))
    for r_idx, row in enumerate(rows[:35]):
        non_empty = [c.strip() for c in row if c.strip()]
        if non_empty:
            print(f"  R{r_idx+1:02d}: " + " | ".join(non_empty[:8]))

print("\n=== 4. ABS MFP 2024-25 (52600550021_2025) TABLE INDEX ===")
idx_csv = EXT / "52600550021_2025__Contents.csv"
if idx_csv.exists():
    with idx_csv.open(encoding="utf-8") as f:
        for r_idx, row in enumerate(csv.reader(f)):
            ne = [c.strip() for c in row if c.strip()]
            if ne and r_idx < 30:
                print(f"  R{r_idx+1:02d}: " + " | ".join(ne[:5]))

print("\n=== 5. ABS NATIONAL ACCOUNTS SEP 2026 KEY AGGREGATES & GVA ===")
for prefix in ["5206001_Key_Aggregates__Data1.csv", "5206006_Industry_GVA__Data1.csv"]:
    p = EXT / prefix
    if p.exists():
        with p.open(encoding="utf-8") as f:
            rows = list(csv.reader(f))
        print(f"\n--- {prefix} (rows={len(rows)}, cols={len(rows[0]) if rows else 0}) ---")
        headers = rows[0]
        units = rows[2] if len(rows) > 2 else []
        for ci, h in enumerate(headers):
            if any(k in h.lower() for k in ("gdp per hour", "hours worked", "market sector", "gross domestic product:", "health care", "education and training", "public administration", "accommodation", "retail trade", "administrative and support", "professional, scientific")):
                last_vals = [rows[ri][ci] for ri in range(max(10, len(rows)-5), len(rows))]
                print(f"  C{ci:03d}: {h[:95]} [{units[ci] if ci < len(units) else ''}] -> last5={last_vals}")

print("\n=== 6. UNCOMMENCED AMENDMENTS CHECK IN FAIR WORK ACT VOL 4 ENDNOTES ===")
fw4 = (EXT / "C2026C00355_fair_work_act_2009_comp73_vol4.txt").read_text(encoding="utf-8").splitlines()
for ln in fw4:
    if any(k in ln.lower() for k in ("uncommenced", "2027", "not yet commenced", "awaiting commencement")):
        print(" ", ln[:160])
