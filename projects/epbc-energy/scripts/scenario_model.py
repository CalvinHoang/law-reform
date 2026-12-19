"""
Stage 3B (V2): Same-Window 10-Year Ramped Economic, Fiscal & Ecological Spillover Model
Window: FY2027-28 to FY2036-37 (10 financial years, exact same calendar across all scenarios).
Objective Function: Maximise Australian long-run productivity growth (TFP / g) and industrial
energy & infrastructure throughput per dollar of net public cost, subject to a hard
ecological remediation and grid-reliability spillover boundary.

V2 Accounting Discipline:
  - Strictly separates ABSOLUTE 10-year levels from INCREMENTAL differences vs S0_baseline.
  - Hard assertion: S0_baseline == 0.0 in EVERY incremental column.
  - Clean neutral scenario IDs (S0_baseline, S1_admin_only, S2_realistic, S2_ceiling, S3_tech_rez, S4_naive_dereg_10x, S5_repeal_100x).
  - Explicit 3-component Gross Value Decomposition + Low/Central/High Cost-of-Delay (WACC) sensitivity grid.

Outputs:
  - data/scenario_results.json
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

    cohorts = epbc["energy_cohorts_2020_2026"]
    avg_new_energy_refs_yr = (cohorts["2024"]["total"] + cohorts["2025"]["total"] + cohorts["2026"]["total"]) / 3.0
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

def compute_gross_components(base, years, sc, carry_rate, grid_delay_cost_yr, tfp_mult=1.0):
    AVG_PROJECT_CAPEX_AUD_B = 0.35
    TFP_ELASTICITY_PER_10PCT = 0.0018
    backlog_capex_b = base["active_energy_backlog_projects"] * AVG_PROJECT_CAPEX_AUD_B
    annual_new_capex_b = base["est_new_controlled_action_energy_per_year"] * AVG_PROJECT_CAPEX_AUD_B
    years_saved_steady = max(0.0, base["median_assessment_age_years"] - sc["target_median_years"])

    carry_10y = 0.0
    grid_10y = 0.0
    tfp_10y = 0.0
    yearly_profile = []

    for idx, fy in enumerate(years):
        r = sc["ramp"][idx]
        eff_yrs_saved = years_saved_steady * r
        backlog_share_yr = 0.25 if idx < 4 else 0.0
        capex_affected_yr = backlog_capex_b * backlog_share_yr + annual_new_capex_b
        carry_yr = capex_affected_yr * carry_rate * eff_yrs_saved
        grid_yr = grid_delay_cost_yr * sc["grid_reliability_spillover_saved_factor"] * r
        tfp_yr = (
            base["gdp_nominal_aud_b"]
            * TFP_ELASTICITY_PER_10PCT
            * (sc["industrial_energy_cost_reduction_pct"] / 10.0)
            * r
            * tfp_mult
        )
        carry_10y += carry_yr
        grid_10y += grid_yr
        tfp_10y += tfp_yr
        yearly_profile.append({
            "fy": fy,
            "ramp": r,
            "carry_savings_aud_b": round(carry_yr, 3),
            "grid_savings_aud_b": round(grid_yr, 3),
            "gdp_uplift_aud_b": round(tfp_yr, 3),
        })

    return carry_10y, grid_10y, tfp_10y, yearly_profile

def run_scenarios():
    base = load_verified_baselines()
    years = [f"FY{y}-{str(y+1)[-2:]}" for y in range(2027, 2037)]
    assert len(years) == 10

    # --- ILLUSTRATIVE PARAMETRIC PARAMETERS ---
    AVG_PROJECT_CAPEX_AUD_B = 0.35
    PRE_FID_CARRY_RATE = 0.045
    WHOLESALE_DELAY_SPILLOVER_PER_YR_AUD_B = 1.65
    BASELINE_COMMONWEALTH_ADMIN_YR_AUD_B = 0.165
    TFP_ELASTICITY_PER_10PCT_ENERGY_COST_DROP = 0.0018
    ECOLOGICAL_BASE_REMEDIATION_PER_PROJ_AUD_M = 4.2
    SPILLOVER_BANDS = {"low": 0.70, "central": 1.00, "high": 1.45}

    scenarios_spec = [
        {
            "id": "S0_baseline",
            "name": "S0: Status Quo (Post-2025 Reform Act Unamended)",
            "throughput_multiple": 1.0,
            "target_median_years": base["median_assessment_age_years"],
            "ramp": [1.0]*10,
            "extra_public_outlay_10y_aud_b": 0.0,
            "ffa_state_transfer_10y_aud_b": 0.0,
            "restoration_fee_coverage_pct": 0.35,
            "level_eco_damage_10y_aud_b": 0.40,
            "level_litigation_social_10y_aud_b": 0.65,
            "grid_reliability_spillover_saved_factor": 0.0,
            "industrial_energy_cost_reduction_pct": 0.0,
            "passes_eco_boundary": True,
        },
        {
            "id": "S1_admin_only",
            "name": "S1: Administrative Resourcing Only (1.3x Speedup, No Statutory Change)",
            "throughput_multiple": 1.3,
            "target_median_years": 2.2,
            "ramp": [0.3, 0.7, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": 0.45,
            "ffa_state_transfer_10y_aud_b": 0.0,
            "restoration_fee_coverage_pct": 0.45,
            "level_eco_damage_10y_aud_b": 0.35,
            "level_litigation_social_10y_aud_b": 0.55,
            "grid_reliability_spillover_saved_factor": 0.24,
            "industrial_energy_cost_reduction_pct": 1.8,
            "passes_eco_boundary": True,
        },
        {
            "id": "S2_realistic",
            "name": "S2: Recommended Package — Friction-Adjusted Realistic (2.6x Throughput)",
            "throughput_multiple": 2.6,
            "target_median_years": 1.1,
            "ramp": [0.25, 0.55, 0.80, 0.95, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": 0.18,
            "ffa_state_transfer_10y_aud_b": 0.42,
            "restoration_fee_coverage_pct": 1.00,
            "level_eco_damage_10y_aud_b": 0.05,
            "level_litigation_social_10y_aud_b": 0.35,
            "grid_reliability_spillover_saved_factor": 0.62,
            "industrial_energy_cost_reduction_pct": 6.4,
            "passes_eco_boundary": True,
        },
        {
            "id": "S2_ceiling",
            "name": "S2-Ceiling: Recommended Package — Theoretical Ceiling (3.2x Throughput)",
            "throughput_multiple": 3.2,
            "target_median_years": 0.9,
            "ramp": [0.40, 0.75, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": 0.15,
            "ffa_state_transfer_10y_aud_b": 0.42,
            "restoration_fee_coverage_pct": 1.00,
            "level_eco_damage_10y_aud_b": 0.05,
            "level_litigation_social_10y_aud_b": 0.20,
            "grid_reliability_spillover_saved_factor": 0.72,
            "industrial_energy_cost_reduction_pct": 8.0,
            "passes_eco_boundary": True,
        },
        {
            "id": "S3_tech_rez",
            "name": "S3: Pre-Approved Digital Bioregional REZs (7.2x Throughput, High CapEx Readiness)",
            "throughput_multiple": 7.2,
            "target_median_years": 0.4,
            "ramp": [0.10, 0.25, 0.45, 0.65, 0.85, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": 0.65,
            "ffa_state_transfer_10y_aud_b": 0.95,
            "restoration_fee_coverage_pct": 1.00,
            "level_eco_damage_10y_aud_b": 0.05,
            "level_litigation_social_10y_aud_b": 0.30,
            "grid_reliability_spillover_saved_factor": 0.82,
            "industrial_energy_cost_reduction_pct": 9.5,
            "passes_eco_boundary": True,
        },
        {
            "id": "S4_naive_dereg_10x",
            "name": "S4: Naive 10x Deregulation (Unpriced Blanket Energy Exemption — Breaches Boundary)",
            "throughput_multiple": 10.0,
            "target_median_years": 0.3,
            "ramp": [0.5, 0.8, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": -0.25,
            "ffa_state_transfer_10y_aud_b": 0.0,
            "restoration_fee_coverage_pct": 0.0,
            "level_eco_damage_10y_aud_b": 6.80,
            "level_litigation_social_10y_aud_b": 5.40,
            "grid_reliability_spillover_saved_factor": 0.25,
            "industrial_energy_cost_reduction_pct": 2.2,
            "passes_eco_boundary": False,
        },
        {
            "id": "S5_repeal_100x",
            "name": "S5: 100x Federal Repeal (Full EPBC Abolition for Infrastructure — Breaches Boundary)",
            "throughput_multiple": 100.0,
            "target_median_years": 0.03,
            "ramp": [0.5, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "extra_public_outlay_10y_aud_b": -0.60,
            "ffa_state_transfer_10y_aud_b": 0.0,
            "restoration_fee_coverage_pct": 0.0,
            "level_eco_damage_10y_aud_b": 16.50,
            "level_litigation_social_10y_aud_b": 11.20,
            "grid_reliability_spillover_saved_factor": 0.10,
            "industrial_energy_cost_reduction_pct": 0.8,
            "passes_eco_boundary": False,
        },
    ]

    total_projects_10y = base["active_energy_backlog_projects"] + base["est_new_controlled_action_energy_per_year"] * 10.0
    s0_spec = scenarios_spec[0]
    s0_level_escrow_10y = (total_projects_10y * ECOLOGICAL_BASE_REMEDIATION_PER_PROJ_AUD_M / 1000.0) * s0_spec["restoration_fee_coverage_pct"]
    s0_level_spillover_raw = s0_spec["level_eco_damage_10y_aud_b"] + s0_spec["level_litigation_social_10y_aud_b"]

    results = []
    for sc in scenarios_spec:
        avg_ramp = sum(sc["ramp"]) / 10.0
        carry_10y, grid_10y, tfp_10y, yearly_profile = compute_gross_components(
            base, years, sc, PRE_FID_CARRY_RATE, WHOLESALE_DELAY_SPILLOVER_PER_YR_AUD_B, 1.0
        )
        inc_gross_10y = carry_10y + grid_10y + tfp_10y

        inc_public_outlay_10y = sc["extra_public_outlay_10y_aud_b"] + sc["ffa_state_transfer_10y_aud_b"]
        level_public_spend_10y = BASELINE_COMMONWEALTH_ADMIN_YR_AUD_B * 10.0 + inc_public_outlay_10y

        level_eco_escrow_10y = (total_projects_10y * ECOLOGICAL_BASE_REMEDIATION_PER_PROJ_AUD_M / 1000.0) * sc["restoration_fee_coverage_pct"]
        inc_eco_escrow_10y = level_eco_escrow_10y - s0_level_escrow_10y

        level_spill_raw = sc["level_eco_damage_10y_aud_b"] + sc["level_litigation_social_10y_aud_b"]

        inc_spillover_bands = {}
        for band, mult in SPILLOVER_BANDS.items():
            level_spill = level_spill_raw * mult
            s0_spill = s0_level_spillover_raw * mult
            inc_spill = level_spill - s0_spill  # Strictly 0.0 for S0; negative = avoided baseline spillover; positive = added spillover
            # Incremental net social & economic value vs S0:
            # inc_gross_benefit - inc_spillover - inc_public_outlay (note: if inc_public_outlay < 0, direct budget cut counts as fiscal saving, offset by massive inc_spill!)
            inc_net_val = inc_gross_10y - inc_spill - inc_public_outlay_10y
            inc_val_per_pub_dollar = inc_net_val / max(level_public_spend_10y, 0.1)
            inc_spillover_bands[band] = {
                "level_spillover_aud_b": round(level_spill, 2),
                "inc_spillover_aud_b": round(inc_spill, 2),
                "inc_net_10y_value_aud_b": round(inc_net_val, 2),
                "inc_net_value_per_public_dollar": round(inc_val_per_pub_dollar, 2),
            }

        steady_tfp_bps = round(
            10000.0 * TFP_ELASTICITY_PER_10PCT_ENERGY_COST_DROP * (sc["industrial_energy_cost_reduction_pct"] / 10.0),
            1
        )
        inc_tax_dividend_10y = round(tfp_10y * 0.24, 2)

        results.append({
            "id": sc["id"],
            "name": sc["name"],
            "throughput_multiple": sc["throughput_multiple"],
            "target_median_years": sc["target_median_years"],
            "passes_eco_boundary": sc["passes_eco_boundary"],
            "avg_10y_ramp": round(avg_ramp, 3),
            # Incremental 10-year value components (strictly 0.0 for S0)
            "inc_carry_savings_10y_aud_b": round(carry_10y, 2),
            "inc_grid_reliability_savings_10y_aud_b": round(grid_10y, 2),
            "inc_tfp_gdp_uplift_10y_aud_b": round(tfp_10y, 2),
            "inc_gross_econ_benefit_10y_aud_b": round(inc_gross_10y, 2),
            "inc_public_outlay_10y_aud_b": round(inc_public_outlay_10y, 2),
            "inc_eco_escrow_10y_aud_b": round(inc_eco_escrow_10y, 2),
            "inc_tfp_steady_bps": steady_tfp_bps,
            "inc_tax_dividend_10y_aud_b": inc_tax_dividend_10y,
            # Separate absolute levels
            "level_public_spend_10y_aud_b": round(level_public_spend_10y, 2),
            "level_eco_escrow_10y_aud_b": round(level_eco_escrow_10y, 2),
            # Incremental spillover & net value bands
            "inc_spillover_bands": inc_spillover_bands,
            "yearly_profile": yearly_profile,
        })

    # --- HARD ASSERTION: S0_baseline == 0.0 in EVERY incremental column ---
    by_id = {r["id"]: r for r in results}
    s0 = by_id["S0_baseline"]
    for col in [
        "inc_carry_savings_10y_aud_b",
        "inc_grid_reliability_savings_10y_aud_b",
        "inc_tfp_gdp_uplift_10y_aud_b",
        "inc_gross_econ_benefit_10y_aud_b",
        "inc_public_outlay_10y_aud_b",
        "inc_eco_escrow_10y_aud_b",
        "inc_tfp_steady_bps",
        "inc_tax_dividend_10y_aud_b",
    ]:
        assert s0[col] == 0.0, f"BASELINE-EQUALS-ZERO VIOLATION: S0[{col}] = {s0[col]} != 0.0"
    for band in ["low", "central", "high"]:
        for bcol in ["inc_spillover_aud_b", "inc_net_10y_value_aud_b", "inc_net_value_per_public_dollar"]:
            assert s0["inc_spillover_bands"][band][bcol] == 0.0, f"BASELINE-EQUALS-ZERO VIOLATION: S0[{band}][{bcol}] != 0.0"

    # Spillover inflection assertion
    assert by_id["S2_realistic"]["inc_spillover_bands"]["central"]["inc_net_10y_value_aud_b"] > by_id["S4_naive_dereg_10x"]["inc_spillover_bands"]["central"]["inc_net_10y_value_aud_b"]
    assert by_id["S4_naive_dereg_10x"]["inc_spillover_bands"]["central"]["inc_net_10y_value_aud_b"] > by_id["S5_repeal_100x"]["inc_spillover_bands"]["central"]["inc_net_10y_value_aud_b"]

    # --- COST-OF-DELAY (WACC & GRID/TFP) SENSITIVITY DECOMPOSITION FOR S2_realistic ---
    s2_spec = [x for x in scenarios_spec if x["id"] == "S2_realistic"][0]
    s2_inc_spill_central = by_id["S2_realistic"]["inc_spillover_bands"]["central"]["inc_spillover_aud_b"]
    s2_inc_pub = by_id["S2_realistic"]["inc_public_outlay_10y_aud_b"]
    s2_lvl_pub = by_id["S2_realistic"]["level_public_spend_10y_aud_b"]

    delay_sensitivity = []
    for label, carry_r, grid_yr, tfp_m in [
        ("Conservative / Low Delay Cost", 0.025, 1.00, 0.60),
        ("Central Case (Headline)", 0.045, 1.65, 1.00),
        ("High WACC / High Delay Cost", 0.070, 2.25, 1.35),
    ]:
        c10, g10, t10, _ = compute_gross_components(base, years, s2_spec, carry_r, grid_yr, tfp_m)
        gross = c10 + g10 + t10
        net_val = gross - s2_inc_spill_central - s2_inc_pub
        val_per_pub = net_val / max(s2_lvl_pub, 0.1)
        delay_sensitivity.append({
            "case": label,
            "pre_fid_carry_rate_pct": round(carry_r * 100, 1),
            "grid_delay_cost_yr_aud_b": grid_yr,
            "tfp_multiplier": tfp_m,
            "carry_savings_10y_aud_b": round(c10, 2),
            "carry_share_pct": round(100.0 * c10 / max(gross, 1e-9), 1),
            "grid_savings_10y_aud_b": round(g10, 2),
            "grid_share_pct": round(100.0 * g10 / max(gross, 1e-9), 1),
            "tfp_gdp_uplift_10y_aud_b": round(t10, 2),
            "tfp_share_pct": round(100.0 * t10 / max(gross, 1e-9), 1),
            "gross_10y_aud_b": round(gross, 2),
            "inc_net_10y_aud_b": round(net_val, 2),
            "inc_net_value_per_public_dollar": round(val_per_pub, 2),
        })

    output = {
        "window": "FY2027-28 to FY2036-37 (10 years, real FY2026-27 AUD)",
        "accounting_convention": "All inc_* columns are strictly incremental vs S0_baseline (asserted S0 == 0.0). Absolute levels reported separately in level_* columns.",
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
        "s2_realistic_delay_sensitivity": delay_sensitivity,
    }
    (DATA_DIR / "scenario_results.json").write_text(json.dumps(output, indent=2), encoding="utf-8")

    rows = []
    for r in results:
        c = r["inc_spillover_bands"]["central"]
        lo = r["inc_spillover_bands"]["low"]
        hi = r["inc_spillover_bands"]["high"]
        rows.append({
            "Scenario": r["id"],
            "Throughput_X": r["throughput_multiple"],
            "Median_Yrs": r["target_median_years"],
            "Eco_Boundary": r["passes_eco_boundary"],
            "Inc_Gross_10Y_B": r["inc_gross_econ_benefit_10y_aud_b"],
            "Inc_Public_10Y_B": r["inc_public_outlay_10y_aud_b"],
            "Inc_Eco_Escrow_10Y_B": r["inc_eco_escrow_10y_aud_b"],
            "Inc_Spillover_Central_B": c["inc_spillover_aud_b"],
            "Inc_Net_LowSpill_B": lo["inc_net_10y_value_aud_b"],
            "Inc_Net_Central_B": c["inc_net_10y_value_aud_b"],
            "Inc_Net_HighSpill_B": hi["inc_net_10y_value_aud_b"],
            "Inc_Net_Per_Pub_Dollar": c["inc_net_value_per_public_dollar"],
            "Inc_TFP_bps": r["inc_tfp_steady_bps"],
            "Inc_Tax_Div_10Y_B": r["inc_tax_dividend_10y_aud_b"],
            "Level_Eco_Escrow_10Y_B": r["level_eco_escrow_10y_aud_b"],
        })
    df_sum = pd.DataFrame(rows)
    df_sum.to_csv(DATA_DIR / "scenario_summary_table.csv", index=False)
    print("=== V2 INCREMENTAL SCENARIO TABLE (S0 == 0.0 ASSERTED) ===")
    print(df_sum.to_string(index=False))
    print("\n=== S2_realistic COST-OF-DELAY SENSITIVITY DECOMPOSITION ===")
    print(pd.DataFrame(delay_sensitivity).to_string(index=False))

if __name__ == "__main__":
    run_scenarios()
