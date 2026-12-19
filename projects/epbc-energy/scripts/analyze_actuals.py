"""
Stage 3A: Empirical Bottleneck Testing on Primary Datasets
1. DCCEEW EPBC Referrals Spatial Database (8,150 records, 2000-2026)
2. ABS CPI Electricity vs All-Groups (2019-2026)
3. ABS National Accounts GDP & Productivity (2015-2026)
4. Structural scan of Environment Protection Reform Act 2025 (commencements & key new Parts)
Outputs structured JSON to data/empirical_actuals.json for downstream scenario modeling.
"""
import json
import re
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
EXT_DIR = BASE_DIR / "sources" / "extracted"
RAW_DIR = BASE_DIR / "sources" / "raw"
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

def analyze_epbc_referrals():
    df = pd.read_csv(EXT_DIR / "dcceew_epbc_referrals_all.csv", low_memory=False)
    print(f"=== DCCEEW EPBC Referrals: {len(df)} total records ===")
    df["YEAR_INT"] = pd.to_numeric(df["YEAR"], errors="coerce")

    # Categories
    cat_counts = df["CATEGORY"].value_counts(dropna=False).head(15).to_dict()
    print("\nTop Categories (All Time):")
    for k, v in cat_counts.items():
        print(f"  {str(k):45s}: {v}")

    # Recent window 2020-2026
    recent = df[df["YEAR_INT"] >= 2020].copy()
    print(f"\nRecent Window (2020-2026): {len(recent)} referrals")
    yr_total = recent.groupby("YEAR_INT").size().to_dict()
    print("By Year (All Categories):", {int(k): int(v) for k, v in yr_total.items()})

    # Energy Generation & Supply (Renewable + Non-Renewable)
    energy_mask = recent["CATEGORY"].astype(str).str.contains("Energy", case=False, na=False)
    energy = recent[energy_mask].copy()
    print(f"\nEnergy Referrals (2020-2026): {len(energy)} ({100*len(energy)/len(recent):.1f}% of all referrals)")
    print("Energy Subcategories (2020-2026):")
    for k, v in energy["CATEGORY"].value_counts().items():
        print(f"  {str(k):50s}: {v}")

    print("\nEnergy Referrals by Year (2020-2026):")
    e_yr = energy.groupby("YEAR_INT").size().to_dict()
    for y, c in sorted(e_yr.items()):
        tot = yr_total.get(y, 1)
        print(f"  {int(y)}: {int(c):3d} / {int(tot):3d} ({100*c/tot:.1f}%)")

    # Stage & Status breakdown for Energy vs Non-Energy (2020-2026)
    print("\n=== Energy vs Non-Energy Stage & Decision Outcomes (2020-2026) ===")
    for label, sub in [("Energy (2020-2026)", energy), ("Non-Energy (2020-2026)", recent[~energy_mask])]:
        n = len(sub)
        stages = sub["STAGE_NAME"].value_counts(dropna=False).to_dict()
        decs = sub["REFERRAL_DECISION"].value_counts(dropna=False).to_dict()
        statuses = sub["STATUS_DESCRIPTION"].value_counts(dropna=False).head(8).to_dict()
        print(f"\n-- {label} (N={n}) --")
        print("  Stages:", {str(k): int(v) for k, v in stages.items()})
        print("  Decisions:", {str(k): int(v) for k, v in list(decs.items())[:8]})
        print("  Top Statuses:", {str(k): int(v) for k, v in statuses.items()})

    # Cohort survival / stuck-in-pipeline analysis for Energy referrals by referral year
    print("\n=== Energy Pipeline Backlog by Referral Year (Still in Assessment/Referral/Not Completed) ===")
    cohort_stats = {}
    for y in range(2020, 2027):
        sub = energy[energy["YEAR_INT"] == y]
        if len(sub) == 0:
            continue
        in_assess = int((sub["STAGE_NAME"] == "Assessment").sum())
        in_ref = int((sub["STAGE_NAME"] == "Referral").sum())
        post_app = int((sub["STAGE_NAME"] == "Post-Approval").sum())
        completed = int((sub["STAGE_NAME"] == "Completed").sum())
        withdrawn = int(sub["STATUS_DESCRIPTION"].astype(str).str.contains("Withdrawn", case=False, na=False).sum())
        ca = int(sub["REFERRAL_DECISION"].astype(str).str.contains("Controlled Action", case=False, na=False).sum())
        nca = int(sub["REFERRAL_DECISION"].astype(str).str.contains("Not Controlled Action", case=False, na=False).sum())
        # Note: "Not Controlled Action" contains "Controlled Action" substring! Fix exact match:
        ca_exact = int((sub["REFERRAL_DECISION"].astype(str).str.strip() == "Controlled Action").sum())
        nca_exact = int(sub["REFERRAL_DECISION"].astype(str).str.contains("Not Controlled Action", case=False, na=False).sum())
        cohort_stats[int(y)] = {
            "total": int(len(sub)),
            "in_assessment": in_assess,
            "in_referral": in_ref,
            "post_approval": post_app,
            "completed": completed,
            "withdrawn": withdrawn,
            "controlled_action": ca_exact,
            "not_controlled_action": nca_exact,
        }
        print(f"  {y}: total={len(sub):3d} | in_assess={in_assess:3d} ({100*in_assess/len(sub):4.1f}%) | CA={ca_exact:3d} | NCA={nca_exact:3d} | post_app={post_app:3d} | withdrawn={withdrawn:2d} | completed={completed:3d}")

    # Jurisdiction breakdown for active Energy Assessment backlog
    active_energy_assess = energy[energy["STAGE_NAME"] == "Assessment"]
    print(f"\nActive Energy Projects Stuck in 'Assessment' Stage (2020-2026): {len(active_energy_assess)}")
    jur_counts = active_energy_assess["PRIMARY_JURISDICTION"].value_counts().to_dict()
    print("  By Jurisdiction:", {str(k): int(v) for k, v in jur_counts.items()})

    # Also check ALL active Energy projects in Assessment (all years)
    all_energy = df[df["CATEGORY"].astype(str).str.contains("Energy", case=False, na=False)]
    all_energy_assess = all_energy[all_energy["STAGE_NAME"] == "Assessment"]
    all_assess = df[df["STAGE_NAME"] == "Assessment"]
    print(f"\nALL-TIME Active 'Assessment' Backlog: {len(all_assess)} total projects; {len(all_energy_assess)} Energy projects ({100*len(all_energy_assess)/max(len(all_assess),1):.1f}% of entire federal backlog!)")

    # Keyword breakdown of active Energy projects (Wind vs Solar vs BESS vs Transmission vs Gas/Coal)
    def classify_tech(name):
        s = str(name).lower()
        if any(k in s for k in ["transmission", "interconnector", "powerlink", "vni", "humelink", "marinus", "copperstring", "substation", "powerline", "line"]):
            return "Transmission / Grid"
        if "offshore" in s and "wind" in s:
            return "Offshore Wind"
        if "wind" in s:
            return "Onshore Wind"
        if any(k in s for k in ["battery", "bess", "storage", "pumped hydro"]):
            return "Storage (BESS / Pumped Hydro)"
        if "solar" in s:
            return "Utility Solar"
        if any(k in s for k in ["hydrogen", "ammonia", "green fuel"]):
            return "Hydrogen / Industrial"
        if any(k in s for k in ["gas", "lng", "coal", "pipeline", "petroleum"]):
            return "Gas / Fossil"
        return "Other Energy"

    all_energy_assess = all_energy_assess.copy()
    all_energy_assess["TECH"] = all_energy_assess["NAME"].apply(classify_tech)
    tech_backlog = all_energy_assess["TECH"].value_counts().to_dict()
    print("Active Energy Assessment Backlog by Technology:")
    for k, v in tech_backlog.items():
        print(f"  {k:32s}: {v}")

    # Median age (years since referral year as of 2026.9) of active Energy projects in Assessment
    ages = 2026.9 - pd.to_numeric(all_energy_assess["YEAR"], errors="coerce").dropna()
    print(f"Active Energy Assessment Age (years since referral year, as of Dec 2026): median={ages.median():.1f} yrs, mean={ages.mean():.1f} yrs, p75={ages.quantile(0.75):.1f} yrs, >2yrs={(ages>=2.0).sum()} ({100*(ages>=2.0).mean():.1f}%)")

    return {
        "total_referrals_all_time": int(len(df)),
        "recent_2020_2026_total": int(len(recent)),
        "recent_2020_2026_energy": int(len(energy)),
        "energy_share_2020_2026_pct": round(100.0 * len(energy) / len(recent), 2),
        "all_time_active_assessment_backlog": int(len(all_assess)),
        "all_time_energy_assessment_backlog": int(len(all_energy_assess)),
        "energy_share_of_active_backlog_pct": round(100.0 * len(all_energy_assess) / max(len(all_assess), 1), 2),
        "energy_cohorts_2020_2026": cohort_stats,
        "active_energy_backlog_by_jurisdiction": {str(k): int(v) for k, v in jur_counts.items()},
        "active_energy_backlog_by_tech": {str(k): int(v) for k, v in tech_backlog.items()},
        "active_energy_backlog_age_years": {
            "median": round(float(ages.median()), 2),
            "mean": round(float(ages.mean()), 2),
            "p75": round(float(ages.quantile(0.75)), 2),
            "gt_2_years_count": int((ages >= 2.0).sum()),
            "gt_2_years_pct": round(float(100 * (ages >= 2.0).mean()), 1),
        }
    }

def analyze_abs_data():
    cpi = pd.read_csv(RAW_DIR / "abs_cpi_electricity.csv")
    print("\n=== ABS CPI Electricity vs All Groups (2019-2026) ===")
    # Inspect columns
    idx_col = [c for c in cpi.columns if "INDEX" in c.upper()][0]
    tp_col = [c for c in cpi.columns if "TIME_PERIOD" in c.upper()][0]
    val_col = [c for c in cpi.columns if "OBS_VALUE" in c.upper()][0]
    cpi_summary = {}
    for idx_name, grp in cpi.groupby(idx_col):
        grp = grp.sort_values(tp_col)
        first_p, first_v = grp.iloc[0][tp_col], float(grp.iloc[0][val_col])
        last_p, last_v = grp.iloc[-1][tp_col], float(grp.iloc[-1][val_col])
        pct = 100.0 * (last_v / first_v - 1.0)
        cpi_summary[str(idx_name)] = {
            "start_period": str(first_p), "start_val": first_v,
            "end_period": str(last_p), "end_val": last_v,
            "pct_change": round(pct, 2)
        }
        print(f"  {str(idx_name):45s}: {first_p}={first_v:.1f} -> {last_p}={last_v:.1f} ({pct:+.1f}%)")

    ana = pd.read_csv(RAW_DIR / "abs_ana_agg.csv", low_memory=False)
    print("\n=== ABS National Accounts Key Aggregates ===")
    # Find GDP current prices ($M) and MFP / Labour productivity
    meas_col = [c for c in ana.columns if "MEASURE" in c.upper()][0]
    di_col = [c for c in ana.columns if "DATA_ITEM" in c.upper()][0]
    tp_col2 = [c for c in ana.columns if "TIME_PERIOD" in c.upper()][0]
    val_col2 = [c for c in ana.columns if "OBS_VALUE" in c.upper()][0]
    # Look for GDP current prices and multifactor productivity
    gdp_rows = ana[ana[di_col].astype(str).str.contains("Gross domestic product: Current prices", case=False, na=False)]
    ana_summary = {}
    if len(gdp_rows) > 0:
        # Filter to level/dollars (not percentage change)
        for m, g in gdp_rows.groupby(meas_col):
            g = g.sort_values(tp_col2)
            last = g.iloc[-1]
            if "Current prices" in str(last[di_col]) and ("Level" in str(m) or "Dollars" in str(m) or float(last[val_col2]) > 100000):
                print(f"  GDP ({m}): {last[tp_col2]} = {last[val_col2]}")
                ana_summary["gdp_latest"] = {"period": str(last[tp_col2]), "value_aud_m": float(last[val_col2]), "measure": str(m)}
                break

    # Look for productivity items
    prod_rows = ana[ana[di_col].astype(str).str.contains("productivity", case=False, na=False)]
    if len(prod_rows) > 0:
        for di, g in prod_rows.groupby(di_col):
            g = g.sort_values(tp_col2)
            # Only print index or % change for latest 3 years
            sub = g.tail(4)
            vals = [(str(r[tp_col2]), r[val_col2]) for _, r in sub.iterrows()]
            if len(ana_summary) < 6:
                print(f"  {str(di)[:60]}: {vals}")
                ana_summary[str(di)[:50]] = vals

    return {"cpi": cpi_summary, "national_accounts": ana_summary}

def scan_2025_reform_act():
    txt = (EXT_DIR / "ep_reform_act_2025.txt").read_text(encoding="utf-8")
    lines = txt.splitlines()
    print(f"\n=== Environment Protection Reform Act 2025 ({len(lines)} lines) ===")
    # Extract Commencement table (first ~200 lines)
    print("-- Commencement Table Snippet --")
    for l in lines[:130]:
        if any(k in l for k in ["Schedule", "Proclamation", "1 December", "1 July", "item", "commence", "Sections"]):
            print(" ", l[:130])
    # Find major Part/Division headings introduced
    print("\n-- Key New Divisions/Concepts in 2025 Reform Act --")
    hits = []
    for l in lines:
        if re.search(r"Part \d+[A-Z]?—|Division \d+[A-Z]?—|unacceptable impact|streamlined assessment|National Environmental Standard|bioregional plan|Restoration Contributions|section 487|reconsideration", l, re.I):
            if len(hits) < 30 and ("Part " in l or "Division " in l):
                hits.append(l[:120])
    for h in hits[:25]:
        print(" ", h)
    return {"lines": len(lines)}

def main():
    epbc = analyze_epbc_referrals()
    abs_d = analyze_abs_data()
    act25 = scan_2025_reform_act()
    out = {"epbc_referrals": epbc, "abs": abs_d, "ep_reform_act_2025": act25}
    (DATA_DIR / "empirical_actuals.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\nSaved -> projects/epbc-energy/data/empirical_actuals.json")

if __name__ == "__main__":
    main()
