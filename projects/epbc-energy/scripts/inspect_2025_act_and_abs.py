import re
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
EXT_DIR = BASE_DIR / "sources" / "extracted"
RAW_DIR = BASE_DIR / "sources" / "raw"

# 1. Inspect ABS ANA_AGG columns & key GDP / MFP rows
ana = pd.read_csv(RAW_DIR / "abs_ana_agg.csv", low_memory=False)
print("=== ABS ANA_AGG Columns ===", list(ana.columns)[:12])
for col in ana.columns:
    if any(k in col.upper() for k in ["DATA_ITEM", "MEASURE", "INDEX", "TSEST"]):
        u = ana[col].dropna().unique()
        print(f"  {col} ({len(u)} unique):", u[:6])

# Find GDP and MFP rows
di_col = [c for c in ana.columns if "DATA_ITEM" in c.upper()][0]
tp_col = [c for c in ana.columns if "TIME_PERIOD" in c.upper()][0]
val_col = [c for c in ana.columns if "OBS_VALUE" in c.upper()][0]
for kw in ["Gross domestic product", "Multifactor productivity", "GDP per hour worked", "Capital productivity"]:
    m = ana[ana[di_col].astype(str).str.contains(kw, case=False, na=False)]
    if len(m) > 0:
        print(f"\nMatches for '{kw}': {len(m)} rows")
        for di, g in list(m.groupby(di_col))[:4]:
            g = g.sort_values(tp_col)
            print(" ", di[:80], "->", [(r[tp_col], r[val_col]) for _, r in g.tail(3).iterrows()])

# 2. Inspect Table of Contents / Schedule 1 Parts & Divisions of Environment Protection Reform Act 2025
txt = (EXT_DIR / "ep_reform_act_2025.txt").read_text(encoding="utf-8")
lines = txt.splitlines()
print("\n=== EP Reform Act 2025 Table of Contents (Lines 1-50) ===")
for l in lines[:50]:
    print(" ", l)

# Search for key statutory mechanisms in EP Reform Act 2025
print("\n=== Key Mechanisms in EP Reform Act 2025 ===")
patterns = [
    ("Streamlined assessment", r"streamlined assessment"),
    ("Unacceptable impact", r"unacceptable impact"),
    ("Restoration contribution", r"restoration contribution"),
    ("Bioregional plan", r"bioregional plan"),
    ("National interest", r"national interest"),
    ("Bilateral agreement", r"bilateral agreement"),
    ("Stop the clock / timeframe", r"business days|timeframe|clock"),
    ("Standing / s 487", r"\b487\b"),
    ("Reconsideration / s 78", r"\b78[A-Z]?\b"),
    ("Ruling / class approval", r"ruling|class of actions"),
]
for label, pat in patterns:
    matches = [l for l in lines if re.search(pat, l, re.I)]
    print(f"  {label:28s}: {len(matches):4d} lines | sample: {matches[0][:100] if matches else 'NONE'}")
