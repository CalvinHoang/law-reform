"""
Inspect the exact statutory text of the 2025 Reform Act on:
1. Streamlined assessment (Division/sections)
2. National interest proposals (s 75A / Part 11A / etc.)
3. Statutory timeframes & stop-the-clock (s 130, s 132)
4. Restoration contributions & net gain test
5. Bilateral approval agreements (Part 5)
6. Standing (s 487) in EPBC Comp 70
Plus extract exact ABS GDP & Labour Productivity numbers from abs_ana_agg.csv.
"""
import re
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
EXT_DIR = BASE_DIR / "sources" / "extracted"
RAW_DIR = BASE_DIR / "sources" / "raw"

# 1. Exact ABS GDP & Productivity from abs_ana_agg.csv
ana = pd.read_csv(RAW_DIR / "abs_ana_agg.csv", low_memory=False)
print("=== ABS ANA_AGG Key Series ===")
for code in ["GPM", "GPM_PHW", "GVA_MKT_PHW"]:
    sub = ana[(ana["DATA_ITEM"] == code) & (ana["TSEST"] == 10)]
    for meas, g in sub.groupby("Measure"):
        g = g.sort_values("TIME_PERIOD")
        if meas in ["Current prices", "Chain volume measures", "Chain volume measures - Percentage changes", "Index - Percentage changes"]:
            tail = [(r["TIME_PERIOD"], r["OBS_VALUE"]) for _, r in g.tail(4).iterrows()]
            print(f"  {code:12s} | {meas:42s} | {tail}")

# 2. Search ep_reform_act_2025.txt for key newly inserted sections
lines = (EXT_DIR / "ep_reform_act_2025.txt").read_text(encoding="utf-8").splitlines()

def show_around(pattern, max_hits=6, ctx=6):
    hits = []
    for i, l in enumerate(lines):
        if re.search(pattern, l, re.I):
            hits.append(i)
    print(f"\n=== Pattern: {pattern} ({len(hits)} hits) ===")
    shown = 0
    last_end = -1
    for idx in hits:
        if idx <= last_end:
            continue
        if shown >= max_hits:
            break
        start = max(0, idx - 1)
        end = min(len(lines), idx + ctx)
        for j in range(start, end):
            print(" ", lines[j][:140])
        print("  ---")
        last_end = end
        shown += 1

show_around(r"Division \d+[A-Z]?—Streamlined assessment|streamlined assessment", max_hits=4, ctx=12)
show_around(r"130\s+Timing of decision|132\s+Requesting further information|stop the clock|business days", max_hits=5, ctx=8)
show_around(r"unacceptable impact", max_hits=4, ctx=8)
show_around(r"restoration contribution", max_hits=3, ctx=10)
show_around(r"national interest proposal|section 158", max_hits=3, ctx=10)
