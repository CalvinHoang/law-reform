"""Check exact State NOM (Total(i) Arrivals - Departures) and scan Migration Act Vol 2 Endnotes for uncommenced Acts."""
import csv
import re
from pathlib import Path

EXT = Path("projects/migration/sources/extracted")

def state_totals():
    states = [
        ("AUS", "abs_34070DO004_202526__table_4_1.csv"),
        ("NSW", "abs_34070DO004_202526__table_4_2.csv"),
        ("VIC", "abs_34070DO004_202526__table_4_3.csv"),
        ("QLD", "abs_34070DO004_202526__table_4_4.csv"),
        ("SA",  "abs_34070DO004_202526__table_4_5.csv"),
        ("WA",  "abs_34070DO004_202526__table_4_6.csv"),
        ("TAS", "abs_34070DO004_202526__table_4_7.csv"),
        ("NT",  "abs_34070DO004_202526__table_4_8.csv"),
        ("ACT", "abs_34070DO004_202526__table_4_9.csv"),
    ]
    print("=== EXACT TOTAL NOM BY STATE (Arrivals - Departures, Total(i)) ===")
    out = {}
    for st, fn in states:
        rows = list(csv.reader((EXT / fn).open("r", encoding="utf-8")))
        hdr_idx = next(i for i, r in enumerate(rows) if r and r[0].strip() == "Direction")
        hdr = rows[hdr_idx]
        cols = {y: next(idx for idx, c in enumerate(hdr) if c.strip().startswith(y)) for y in ["2022-23", "2023-24", "2024-25", "2025-26"] if any(c.strip().startswith(y) for c in hdr)}
        cur_dir = ""
        arr, dep = {}, {}
        for r in rows[hdr_idx + 1 :]:
            if r and r[0].strip():
                cur_dir = r[0].strip()
            if len(r) > 1 and r[1].strip().startswith("Total("):
                vals = {y: float(r[c]) for y, c in cols.items() if r[c].strip()}
                if "arrivals" in cur_dir.lower():
                    arr = vals
                elif "departures" in cur_dir.lower():
                    dep = vals
        net = {y: arr[y] - dep[y] for y in arr if y in dep}
        out[st] = net
        print(f"  {st:3s}: 22-23={net.get('2022-23',0):8,.0f} | 23-24={net.get('2023-24',0):8,.0f} | 24-25={net.get('2024-25',0):8,.0f} | 25-26={net.get('2025-26',0):8,.0f}")
    nsw_vic_25 = out["NSW"]["2025-26"] + out["VIC"]["2025-26"]
    aus_25 = out["AUS"]["2025-26"]
    print(f"  NSW+VIC share of AUS NOM (2025-26): {nsw_vic_25:,.0f} / {aus_25:,.0f} = {100*nsw_vic_25/aus_25:.1f}%")

def scan_endnotes():
    txt = (EXT / "migration_act_1958_vol2_C2026C00522.txt").read_text(encoding="utf-8").splitlines()
    print("\n=== MIGRATION ACT VOL 2 ENDNOTES: UNCOMMENCED AMENDMENTS CHECK ===")
    for i, line in enumerate(txt, 1):
        if "Endnote 3" in line or "Uncommenced" in line or "uncommenced" in line or "awaiting commencement" in line.lower() or "to be proclaimed" in line.lower():
            print(f"  L{i}: {line[:160]}")

state_totals()
scan_endnotes()
