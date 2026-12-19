"""
Stage 3C: Complete verified empirical extraction (MFP, Labour Productivity,
GDP per hour worked, EEH Pay-Setting Shares, LEOMR exemptions, and FWA uncommenced schedules).
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "sources" / "extracted"
DATA = ROOT / "data"


def to_float(x):
    try:
        return float(str(x).replace(",", "").strip())
    except Exception:
        return None


# 1. Exact GDP per hour worked CAGR from ABS 5206.0 Table 1 (Seasonally Adjusted)
with (EXT / "5206001_Key_Aggregates__Data1.csv").open(encoding="utf-8") as f:
    rows = list(csv.reader(f))
headers, units, stypes, data = rows[0], rows[1], rows[2], rows[10:]

def get_sa_series(substr: str):
    for ci, h in enumerate(headers):
        if stypes[ci] == "Seasonally Adjusted" and substr in h:
            pts = {r[0][:10]: to_float(r[ci]) for r in data if len(r) > ci and to_float(r[ci]) is not None}
            return h.strip(), pts
    return None, {}

_, gdph = get_sa_series("GDP per hour worked: Index ;")
_, gdp_cvm = get_sa_series("Gross domestic product: Chain volume measures ;")
_, gdp_cp = get_sa_series("Gross domestic product: Current prices ;")
_, hrs = get_sa_series("Hours worked: Index ;")

dates = sorted(gdph.keys())
latest_d = dates[-1]
d_5y = "2021-09-01"
d_10y = "2016-09-01"
d_pre_covid = "2019-12-01"

cagr_5y = ((gdph[latest_d] / gdph[d_5y]) ** (1 / 5) - 1) * 100
cagr_10y = ((gdph[latest_d] / gdph[d_10y]) ** (1 / 10) - 1) * 100
# Years from 2019-12 to 2026-09 = 6.75 years
cagr_precovid = ((gdph[latest_d] / gdph[d_pre_covid]) ** (1 / 6.75) - 1) * 100

print("=== 1. ABS 5206.0 GDP PER HOUR WORKED (SA) ===")
print(f"  Latest ({latest_d}): {gdph[latest_d]} | 5y ago ({d_5y}): {gdph[d_5y]} -> 5y CAGR = {cagr_5y:+.3f}%/yr")
print(f"  10y ago ({d_10y}): {gdph[d_10y]} -> 10y CAGR = {cagr_10y:+.3f}%/yr")
print(f"  Pre-COVID ({d_pre_covid}): {gdph[d_pre_covid]} -> 6.75y CAGR = {cagr_precovid:+.3f}%/yr")

# 2. ABS MFP 2024-25 Table 1 (MFP) & Table 6 (Labour Productivity) — Hours worked basis (non-QA or QA)
def parse_mfp_sheet(csv_name: str):
    with (EXT / csv_name).open(encoding="utf-8") as f:
        srows = list(csv.reader(f))
    # Find year header row (contains 2024-25)
    yr_row_idx = None
    for idx, r in enumerate(srows):
        if any("2024-25" in c for c in r):
            yr_row_idx = idx
            break
    yrs = [c.strip() for c in srows[yr_row_idx]]
    i_24 = yrs.index("2024-25")
    i_19 = yrs.index("2019-20")
    i_14 = yrs.index("2014-15")
    results = {}
    # Read first block (Quality adjusted hours worked basis) until second block
    for r in srows[yr_row_idx + 1:]:
        label = r[0].replace("\xa0", " ").strip() if r else ""
        if not label:
            continue
        if "Hours worked basis" in label:
            break
        v24 = to_float(r[i_24]) if len(r) > i_24 else None
        v19 = to_float(r[i_19]) if len(r) > i_19 else None
        v14 = to_float(r[i_14]) if len(r) > i_14 else None
        if v24 and v19 and v14:
            results[label] = {
                "2014-15": v14,
                "2019-20": v19,
                "2024-25": v24,
                "cagr_5y_pct": round(((v24 / v19) ** (1 / 5) - 1) * 100, 3),
                "cagr_10y_pct": round(((v24 / v14) ** (1 / 10) - 1) * 100, 3),
            }
    return results

mfp_t1 = parse_mfp_sheet("52600550021_2025__Table_1.csv")
lp_t6 = parse_mfp_sheet("52600550021_2025__Table_6.csv")

print("\n=== 2. ABS MFP 2024-25 TABLE 6 (LABOUR PRODUCTIVITY, QA HOURS BASIS) ===")
for k, v in lp_t6.items():
    print(f"  {k:<48} | 5y={v['cagr_5y_pct']:+.2f}%/yr | 10y={v['cagr_10y_pct']:+.2f}%/yr")

# 3. ABS EEH May 2025 (DO009 & DO010)
print("\n=== 3. ABS EEH MAY 2025 (63060DO009 & DO010) ===")
eeh_summary = {}
for fname in ["63060DO009_202505__Table_1.csv", "63060DO010_202505__Table_1.csv"]:
    with (EXT / fname).open(encoding="utf-8") as f:
        erows = list(csv.reader(f))
    print(f"\n--- {fname}: {erows[2][0] if len(erows)>2 else ''} ---")
    for ri, r in enumerate(erows):
        ne = [c.strip() for c in r if c.strip()]
        if ne and any(k in ne[0] for k in ("All ages", "Total", "All industries", "Health care", "Accommodation", "Retail", "Public administration", "Education", "Administrative", "NUMBER OF EMPLOYEES", "PROPORTION", "AVERAGE WEEKLY")):
            print(f"  R{ri+1:02d}: " + " | ".join(ne[:7]))
        if fname == "63060DO009_202505__Table_1.csv" and ne and ne[0] == "All ages":
            eeh_summary.setdefault("all_employees_blocks", []).append({"row": ri + 1, "vals": ne[:7]})

# 4. Fair Work Act Vol 4 Endnote 3 (Uncommenced amendments)
print("\n=== 4. FAIR WORK ACT VOL 4 ENDNOTE 3 & UNCOMMENCED PROVISIONS ===")
fw4 = (EXT / "C2026C00355_fair_work_act_2009_comp73_vol4.txt").read_text(encoding="utf-8").splitlines()
for idx, ln in enumerate(fw4):
    if "C2026A00062" in ln or "Endnote 3" in ln or "Uncommenced" in ln:
        print(f"  {ln[:160]}")
        if "C2026A00062" in ln:
            for k in range(idx + 1, min(idx + 8, len(fw4))):
                print(f"    + {fw4[k][:160]}")

# Update empirical_baseline.json
bpath = DATA / "empirical_baseline.json"
baseline = json.loads(bpath.read_text(encoding="utf-8"))
baseline["gdp_per_hour_latest_date"] = latest_d
baseline["gdp_per_hour_latest_index"] = gdph[latest_d]
baseline["gdp_per_hour_5y_cagr_pct"] = round(cagr_5y, 3)
baseline["gdp_per_hour_10y_cagr_pct"] = round(cagr_10y, 3)
baseline["gdp_per_hour_precovid_cagr_pct"] = round(cagr_precovid, 3)
baseline["abs_mfp_t1_2024_25"] = mfp_t1
baseline["abs_lp_t6_2024_25"] = lp_t6
baseline["abs_eeh_may2025_summary"] = eeh_summary
bpath.write_text(json.dumps(baseline, indent=2), encoding="utf-8")
print("\nUpdated empirical_baseline.json")
