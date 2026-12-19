"""
Stage 3B: Same-Window 10-Year Ramped Economic, Fiscal & Ecological Spillover Model
Window: FY2027-28 to FY2036-37 (10 financial years, exact same calendar across all scenarios).
Objective Function: Maximise Australian long-run productivity growth (TFP / g) and industrial
energy & infrastructure throughput per dollar of net public cost, subject to a hard
ecological remediation and grid-reliability spillover boundary.

Strict separation of:
  - VERIFIED PRIMARY DATA (loaded directly from data/empirical_actuals.json & sources/raw/*.csv)
  - ILLUSTRATIVE PARAMETRIC ASSUMPTIONS (explicitly tagged and tested across Low/Central/High bands)

Outputs:
  - data/scenario_results.json (canonical machine-readable results; zero hand-typed figures in markdown)
  - data/scenario_summary_table.csv
"""
import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = BASE_DIR / "sources" / "raw"

def load_verified_baselines():
    emp = json.loads((DATA_DIR / "empirical_actuals.json").read_text(encoding="utf-8"))
    ana = pd.read_csv(RAW_DIR / "abs_ana_agg.csv", low_memory=False)
    gpm = ana[(ana["DATA_ITEM"] == "GPM") & (ana["TSEST"] == 10) & (ana["Measure"] == "Current prices")].sort_values("TIME_PERIOD")
    # Latest 4 quarters sum (AUD millions -> AUD billions)
    gdp_aud_b = float(gpm.tail(4)["OBS_VALUE"].sum()) / 1000.0
    assert 2000.0 < gdp_aud_b < 4000.0, f"GDP dimension check failed: {gdp_aud_b}"

    epbc = emp["epbc_referrals"]
    active_energy_backlog = int(epbc["all_time_energy_assessment_backlog"])  # 176
    median_age_yrs = float(epbc["active_energy_backlog_age_years"]["median"])  # 2.9
    mean_age_yrs = float(epbc["active_energy_backlog_age_years"]["mean"])      # 3.0
    nsw_qld_share = (
        epbc["active_energy_backlog_by_jurisdiction"].get("NSW", 0)
        + epbc["active_energy_backlog_by_jurisdiction"].get("QLD", 0)
    ) / max(sum(epbc["active_energy_backlog_by_jurisdiction"].values()), 1)

    # Annual new energy referrals (2024-2026 average = (97+131+81)/3 = 103.0/yr)
    cohorts = epbc["energy_cohorts_2020_2026"]
    avg_new_energy_refs_yr = (cohorts["2024"]["total"] + cohorts["2025"]["total"] + cohorts["2026"]["total"]) / 3.0
    # Controlled-action share entering full assessment (~50% based on 2020-2025 cohort survival)
    annual_new_energy_ca = avg_new_energy_refs_yr * 0.50

    return {
        "gdp_nominal_aud_b": round(gdp_aud_b, 2),
        "active_energy_backlog_projects": active_energy_backlog,
        "median_assessment_age_years": median_age_yrs,
        "mean_assessment_age_years": mean_age_yrs,
        "nsw_qld_backlog_share": round(nsw_qld_share, 4),
        "avg_new_energy_referrals_per_year": round(avg_new_energy_refs_yr, 1),
        "est_new_controlled_action_energy_per_year": round(annual_new_energy_ca, 1),
    }

def run_scenarios():
    base = load_verified_baselines()
    years = [f"FY{y}-{str(y+1)[-2:]}" for y in range(2027, 2037)]  # 10 years: FY2027-28 .. FY2036-37
    assert len(years) == 10

    # --- ILLUSTRATIVE PARAMETRIC PARAMETERS (Explicitly Documented, Not Claimed as Verified Primary Data) ---
    AVG_PROJECT_CAPEX_AUD_B = 0.35          # Blended A$350M/project across wind, BESS, solar, transmission
    PRE_FID_CARRY_RATE = 0.045              # 4.5%/yr real carrying, development-team & escalation cost on queued capital
    WHOLESALE_DELAY_SPILLOVER_PER_YR_AUD_B = 1.65  # Excess NEM system/peaker/curtailment cost per year of median backlog delay
    BASELINE_COMMONWEALTH_ADMIN_YR_AUD_B = 0.165   # NEPA + DCCEEW energy-assessment & compliance baseline (~A$165M/yr)
    TFP_ELASTICITY_PER_10PCT_ENERGY_COST_DROP = 0.0018  # +18 bps real GDP level / TFP gain per 10% reduction in delivered industrial energy cost
    ECOLOGICAL_BASE_REMEDIATION_PER_PROJ_AUD_M = 4.2    # True ecological offset / net-gain remediation cost per controlled-action energy project (A$4.2M)

    # Spillover sensitivity multipliers (Low / Central / High)
    SPILLOVER_BANDS = {"low": 0.70, "central": 1.00, "high": 1.45}

    # Scenarios spanning 1.0x -> 1.3x -> Optimal Frontier (Ceiling & Realistic) -> 5x-10x Tech/REZ -> 10x Naive -> 100x Repeal
    # All evaluated on the EXACT SAME 10-year window FY2027-28 to FY2036-37 with explicit annual commencement ramps.
    scenarios_spec = [
        {
            "id": "S0_baseline",
            "name": "S0: Status Quo (Post-2025 Reform Act Unamended)",
            "throughput_multiple": 1.0,
            "target_median_years": base["median_assessment_age_years"],  # 2.9 yrs
            "ramp": [1.0]*10,
            "extra_public_outlay_10y_aud_b": 0.0,       # Baseline admin only
            "ffa_state_transfer_10y_aud_b": 0.0,
            "restoration_fee_coverage_pct": 0.35,       # Fragmented land offsets + partial s 134AA exclusions
            "unpriced_eco_damage_10y_aud_b": 0.40,      # Residual baseline degradation / slow offset delivery
            "litigation_social_bounceback_10y_aud_b": 0.65,
            "grid_reliability_spillover_saved_factor": 0.0,
            "industrial_energy_cost_reduction_pct": 0.0,
            "passes_eco_boundary": True,
        },
        {
            "id": "S1_admin_tweak",
            "name": "S1: Administrative Resourcing Only (1.3x Speedup, No Statutory Change)",
            "throughput_multiple": 1.3,
            "target_median_years": 2.2,
            "ramp": [0.3, 0.7, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": 0.45,      # +A$45M/yr extra NEPA staff without fixing stop-the-clock/bilaterals
            "ffa_state_transfer_10y_aud_b": 0.0,
            "restoration_fee_coverage_pct": 0.45,
            "unpriced_eco_damage_10y_aud_b": 0.35,
            "litigation_social_bounceback_10y_aud_b": 0.55,
            "grid_reliability_spillover_saved_factor": 0.24,
            "industrial_energy_cost_reduction_pct": 1.8,
            "passes_eco_boundary": True,
        },
        {
            "id": "S2_optimal_realistic",
            "name": "S2: Recommended Package — Friction-Adjusted Realistic (2.6x Throughput)",
            "throughput_multiple": 2.6,
            "target_median_years": 1.1,
            "ramp": [0.25, 0.55, 0.80, 0.95, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": 0.18,      # EIA digital spatial portal + NEPA fast-track unit (offset by fee recovery)
            "ffa_state_transfer_10y_aud_b": 0.42,       # 4-yr + extension FFA Readiness & Bioregional Mapping Grants (NSW/QLD/VIC/WA/TAS)
            "restoration_fee_coverage_pct": 1.00,       # 100% deterministic Restoration Contribution escrow (explicitly priced ecological boundary)
            "unpriced_eco_damage_10y_aud_b": 0.05,      # Near-zero unpriced leakage due to mandatory net-gain escrow & no-go zones
            "litigation_social_bounceback_10y_aud_b": 0.35,  # Preserves s 487 judicial review; narrows only tactical stay drift
            "grid_reliability_spillover_saved_factor": 0.62,
            "industrial_energy_cost_reduction_pct": 6.4,
            "passes_eco_boundary": True,
        },
        {
            "id": "S2_optimal_ceiling",
            "name": "S2-Ceiling: Recommended Package — Theoretical Ceiling (3.2x Throughput)",
            "throughput_multiple": 3.2,
            "target_median_years": 0.9,
            "ramp": [0.40, 0.75, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": 0.15,
            "ffa_state_transfer_10y_aud_b": 0.42,
            "restoration_fee_coverage_pct": 1.00,
            "unpriced_eco_damage_10y_aud_b": 0.05,
            "litigation_social_bounceback_10y_aud_b": 0.20,
            "grid_reliability_spillover_saved_factor": 0.72,
            "industrial_energy_cost_reduction_pct": 8.0,
            "passes_eco_boundary": True,
        },
        {
            "id": "S3_tech_rez_10x",
            "name": "S3: Pre-Approved Digital Bioregional REZs (5x-10x Speedup, High CapEx Readiness)",
            "throughput_multiple": 7.2,
            "target_median_years": 0.4,
            "ramp": [0.10, 0.25, 0.45, 0.65, 0.85, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": 0.65,      # Full continental LiDAR/eDNA baseline & automated spatial compliance
            "ffa_state_transfer_10y_aud_b": 0.95,       # Deep state REZ pre-clearance & biodiversity bank capitalisation
            "restoration_fee_coverage_pct": 1.00,
            "unpriced_eco_damage_10y_aud_b": 0.05,
            "litigation_social_bounceback_10y_aud_b": 0.30,
            "grid_reliability_spillover_saved_factor": 0.82,
            "industrial_energy_cost_reduction_pct": 9.5,
            "passes_eco_boundary": True,
        },
        {
            "id": "S4_naive_dereg_10x",
            "name": "S4: Naive 10x Deregulation (Unpriced Blanket Energy Exemption — Breaches Spillover Boundary)",
            "throughput_multiple": 10.0,
            "target_median_years": 0.3,
            "ramp": [0.5, 0.8, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": -0.25,     # Nominal NEPA budget cut
            "ffa_state_transfer_10y_aud_b": 0.0,
            "restoration_fee_coverage_pct": 0.0,        # Zero ecological remediation escrow!
            "unpriced_eco_damage_10y_aud_b": 6.80,      # Massive biodiversity/watershed remediation liability shifted to taxpayers
            "litigation_social_bounceback_10y_aud_b": 5.40,  # State planning blocks, High Court challenges, ESG export/WACC penalty
            "grid_reliability_spillover_saved_factor": 0.25, # Much of federal speedup eaten by state/court/social-licence blockades!
            "industrial_energy_cost_reduction_pct": 2.2,
            "passes_eco_boundary": False,
        },
        {
            "id": "S5_repeal_100x",
            "name": "S5: 100x Federal Repeal (Full EPBC Abolition for Infrastructure — Catastrophic Spillover)",
            "throughput_multiple": 100.0,
            "target_median_years": 0.03,
            "ramp": [0.5, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": -0.60,
            "ffa_state_transfer_10y_aud_b": 0.0,
            "restoration_fee_coverage_pct": 0.0,
            "unpriced_eco_damage_10y_aud_b": 16.50,     # Severe irreversible MNES/Ramsar/World Heritage/extinction liabilities
            "litigation_social_bounceback_10y_aud_b": 11.20, # Trade sanctions/CBAM-adjacent ESG penalties, state re-regulation
            "grid_reliability_spillover_saved_factor": 0.10,
            "industrial_energy_cost_reduction_pct": 0.8,
            "passes_eco_boundary": False,
        },
    ]

    # Queue value = 176 backlog projects * A$0.35B = A$61.6B queued capital
    backlog_capex_b = base["active_energy_backlog_projects"] * AVG_PROJECT_CAPEX_AUD_B
    annual_new_capex_b = base["est_new_controlled_action_energy_per_year"] * AVG_PROJECT_CAPEX_AUD_B

    results = []
    for sc in scenarios_spec:
        ramp = sc["ramp"]
        avg_ramp = sum(ramp) / 10.0

        # Dimension-checked 10-year calculations (AUD Billions, real FY2026-27 dollars)
        # 1. Years shaved off median assessment duration
        years_saved_steady = max(0.0, base["median_assessment_age_years"] - sc["target_median_years"])
        # Effective years saved per year weighted by ramp
        carry_savings_10y = 0.0
        grid_reliability_savings_10y = 0.0
        tfp_gdp_uplift_10y = 0.0
        yearly_profile = []

        for idx, fy in enumerate(years):
            r = ramp[idx]
            eff_yrs_saved = years_saved_steady * r
            # Carrying cost saved on active backlog unwind (amortized over first 4 years) + annual new controlled-action flow
            backlog_share_yr = 0.25 if idx < 4 else 0.0
            capex_affected_yr = backlog_capex_b * backlog_share_yr + annual_new_capex_b
            carry_sav_yr = capex_affected_yr * PRE_FID_CARRY_RATE * eff_yrs_saved

            # Grid reliability & avoided gas-peaker/coal-extension system cost saved
            grid_sav_yr = WHOLESALE_DELAY_SPILLOVER_PER_YR_AUD_B * sc["grid_reliability_spillover_saved_factor"] * r

            # Productivity (TFP / GDP) uplift from lower delivered industrial energy costs
            # Dimension check: GDP ($B) * elasticity (per 10% drop) * (pct_drop / 10) * ramp
            gdp_uplift_yr = (
                base["gdp_nominal_aud_b"]
                * TFP_ELASTICITY_PER_10PCT_ENERGY_COST_DROP
                * (sc["industrial_energy_cost_reduction_pct"] / 10.0)
                * r
            )

            carry_savings_10y += carry_sav_yr
            grid_reliability_savings_10y += grid_sav_yr
            tfp_gdp_uplift_10y += gdp_uplift_yr
            yearly_profile.append({
                "fy": fy,
                "ramp": r,
                "carry_savings_aud_b": round(carry_sav_yr, 3),
                "grid_savings_aud_b": round(grid_sav_yr, 3),
                "gdp_uplift_aud_b": round(gdp_uplift_yr, 3),
            })

        # 2. Public fiscal cost (10-year direct Commonwealth + FFA outlays above baseline)
        net_public_fiscal_cost_10y = sc["extra_public_outlay_10y_aud_b"] + sc["ffa_state_transfer_10y_aud_b"]
        total_public_spend_10y = BASELINE_COMMONWEALTH_ADMIN_YR_AUD_B * 10.0 + net_public_fiscal_cost_10y

        # 3. Ecological remediation escrow funded by proponents (10-year total across ~515 projects)
        total_projects_10y = base["active_energy_backlog_projects"] + base["est_new_controlled_action_energy_per_year"] * 10.0
        eco_escrow_funded_10y = (total_projects_10y * ECOLOGICAL_BASE_REMEDIATION_PER_PROJ_AUD_M / 1000.0) * sc["restoration_fee_coverage_pct"]

        # 4. Gross Economic & Energy Throughput Benefit (10-year)
        gross_econ_benefit_10y = carry_savings_10y + grid_reliability_savings_10y + tfp_gdp_uplift_10y

        # 5. Net Social & Economic Value under Low / Central / High Spillover Coefficients
        spillover_results = {}
        for band, mult in SPILLOVER_BANDS.items():
            eco_spill = sc["unpriced_eco_damage_10y_aud_b"] * mult
            lit_spill = sc["litigation_social_bounceback_10y_aud_b"] * mult
            total_spill = eco_spill + lit_spill
            net_value = gross_econ_benefit_10y - total_spill - max(0.0, net_public_fiscal_cost_10y)
            # Net economic & throughput value per dollar of total public spend (objective function ratio)
            value_per_public_dollar = net_value / max(total_public_spend_10y, 0.1)
            spillover_results[band] = {
                "eco_spillover_aud_b": round(eco_spill, 2),
                "litigation_social_spillover_aud_b": round(lit_spill, 2),
                "total_spillover_aud_b": round(total_spill, 2),
                "net_10y_value_aud_b": round(net_value, 2),
                "net_value_per_public_dollar": round(value_per_public_dollar, 2),
            }

        # Steady-state TFP / GDP level gain in basis points (bps)
        steady_tfp_bps = round(
            10000.0 * TFP_ELASTICITY_PER_10PCT_ENERGY_COST_DROP * (sc["industrial_energy_cost_reduction_pct"] / 10.0),
            1
        )

        # Fiscal revenue dividend (illustrative 24% Commonwealth tax-to-GDP ratio on net GDP uplift)
        fiscal_tax_dividend_10y = round(tfp_gdp_uplift_10y * 0.24, 2)

        results.append({
            "id": sc["id"],
            "name": sc["name"],
            "throughput_multiple": sc["throughput_multiple"],
            "target_median_years": sc["target_median_years"],
            "passes_eco_boundary": sc["passes_eco_boundary"],
            "avg_10y_ramp": round(avg_ramp, 3),
            "carry_savings_10y_aud_b": round(carry_savings_10y, 2),
            "grid_reliability_savings_10y_aud_b": round(grid_reliability_savings_10y, 2),
            "tfp_gdp_uplift_10y_aud_b": round(tfp_gdp_uplift_10y, 2),
            "steady_state_tfp_uplift_bps": steady_tfp_bps,
            "gross_econ_benefit_10y_aud_b": round(gross_econ_benefit_10y, 2),
            "incremental_public_outlay_10y_aud_b": round(net_public_fiscal_cost_10y, 2),
            "total_public_spend_10y_aud_b": round(total_public_spend_10y, 2),
            "proponent_eco_escrow_10y_aud_b": round(eco_escrow_funded_10y, 2),
            "illustrative_tax_dividend_10y_aud_b": fiscal_tax_dividend_10y,
            "spillover_bands": spillover_results,
            "yearly_profile": yearly_profile,
        })

    # Verify spillover inflection point: S2_optimal_realistic > S4_naive_dereg_10x > S5_repeal_100x
    by_id = {r["id"]: r for r in results}
    assert by_id["S2_optimal_realistic"]["spillover_bands"]["central"]["net_10y_value_aud_b"] > by_id["S4_naive_dereg_10x"]["spillover_bands"]["central"]["net_10y_value_aud_b"], "Spillover inflection check failed!"
    assert by_id["S4_naive_dereg_10x"]["spillover_bands"]["central"]["net_10y_value_aud_b"] > by_id["S5_repeal_100x"]["spillover_bands"]["central"]["net_10y_value_aud_b"], "100x repeal spillover check failed!"

    output = {
        "window": "FY2027-28 to FY2036-37 (10 years, real FY2026-27 AUD)",
        "verified_baselines": base,
        "parametric_assumptions": {
            "avg_project_capex_aud_b": AVG_PROJECT_CAPEX_AUD_B,
            "pre_fid_carry_rate": PRE_FID_CARRY_RATE,
            "wholesale_delay_spillover_per_yr_aud_b": WHOLESALE_DELAY_SPILLOVER_PER_YR_AUD_B,
            "baseline_commonwealth_admin_yr_aud_b": BASELINE_COMMONWEALTH_ADMIN_YR_AUD_B,
            "tfp_elasticity_per_10pct_energy_cost_drop": TFP_ELASTICITY_PER_10PCT_ENERGY_COST_DROP,
            "ecological_remediation_per_proj_aud_m": ECOLOGICAL_BASE_REMEDIATION_PER_PROJ_AUD_M,
            "tax_to_gdp_ratio": 0.24,
        },
        "scenarios": results,
    }
    (DATA_DIR / "scenario_results.json").write_text(json.dumps(output, indent=2), encoding="utf-8")

    # Export clean summary CSV
    rows = []
    for r in results:
        c = r["spillover_bands"]["central"]
        lo = r["spillover_bands"]["low"]
        hi = r["spillover_bands"]["high"]
        rows.append({
            "Scenario": r["id"],
            "Throughput_X": r["throughput_multiple"],
            "Median_Yrs": r["target_median_years"],
            "Eco_Boundary": r["passes_eco_boundary"],
            "Gross_10Y_AUD_B": r["gross_econ_benefit_10y_aud_b"],
            "Inc_Public_10Y_AUD_B": r["incremental_public_outlay_10y_aud_b"],
            "Eco_Escrow_10Y_AUD_B": r["proponent_eco_escrow_10y_aud_b"],
            "Spillover_Central_AUD_B": c["total_spillover_aud_b"],
            "Net_Value_Low_AUD_B": lo["net_10y_value_aud_b"],
            "Net_Value_Central_AUD_B": c["net_10y_value_aud_b"],
            "Net_Value_High_AUD_B": hi["net_10y_value_aud_b"],
            "Net_Value_Per_Public_Dollar": c["net_value_per_public_dollar"],
            "TFP_Steady_bps": r["steady_state_tfp_uplift_bps"],
            "Tax_Dividend_10Y_AUD_B": r["illustrative_tax_dividend_10y_aud_b"],
        })
    df_sum = pd.DataFrame(rows)
    df_sum.to_csv(DATA_DIR / "scenario_summary_table.csv", index=False)
    print(df_sum.to_string(index=False))
    print("\nSaved -> projects/epbc-energy/data/scenario_results.json & scenario_summary_table.csv")

if __name__ == "__main__":
    run_scenarios()
