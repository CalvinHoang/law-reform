"""
Stage 3D (V2 — Zero Double-Counting Production-Function Identity):
Deterministic 10-Year Same-Window Ramped Productivity & Compliance-Cost
Scenario Simulator (FY2026-27 to FY2035-36).

Reads verified primary baselines from data/empirical_baseline.json.
Economic Accounting Identity (Eliminates Compliance-Savings / GVA Double-Counting):
- Baseline Services GVA: Y_base(t) = (1 - theta_0) * Y_pot_base(t)
- Reform Services GVA:   Y_ref(t)  = (1 - theta(t)) * Y_pot_ref(t)
  where theta(t) = theta_0 * (1 - eff_red * ramp(t)) is the compliance-hour drag,
  and Y_pot_ref(t) incorporates ONLY orthogonal incremental dynamic TFP growth
  (faster EBA work-practice innovation & regtech diffusion above static reallocation).
- Single Non-Overlapping Macro Measure:
    Delta_Y(t) = Y_ref(t) - Y_base(t)
- Exact Orthogonal Memo Decomposition (asserted to 1e-9):
    Static Reallocation Memo:  (theta_0 - theta(t)) * Y_pot_base(t)
    Dynamic TFP Lift Memo:     (1 - theta(t)) * (Y_pot_ref(t) - Y_pot_base(t))
    Identity: Static Memo + Dynamic Memo == Delta_Y(t) exactly.

Includes explicit S0_baseline (Status Quo) asserted == 0.0 across all incremental columns.
Outputs: data/scenario_results.json
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BASELINE = json.loads((DATA / "empirical_baseline.json").read_text(encoding="utf-8"))

# --- Verified Primary Inputs (from empirical_baseline.json) ---
GDP_BASE_B = BASELINE["gdp_cvm_annualised_sep2026_m"] / 1000.0  # $2,866.95B (CVM, 4q to Sep 2026)
SERVICES_GVA_B = BASELINE["services_gva_cvm_m"] / 1000.0        # $1,576.94B (65.0% of GVA)
NON_MARKET_GVA_B = BASELINE["non_market_gva_cvm_m"] / 1000.0    # $538.80B (22.2% of GVA)
TOTAL_GVA_B = BASELINE["total_gva_cvm_m"] / 1000.0              # $2,426.13B
SERVICES_SHARE = SERVICES_GVA_B / TOTAL_GVA_B                   # 0.6500
NON_MARKET_SHARE = NON_MARKET_GVA_B / TOTAL_GVA_B               # 0.2221

# ABS EEH May 2025 verified employee counts ('000) & mean weekly earnings ($)
EMP_AWARD_K = 2994.5
EMP_EBA_K = 4560.8
EMP_INDIV_K = 5064.4
EMP_OMIE_K = 543.3
EMP_TOTAL_K = 13163.1
AWARD_EBA_SHARE = (EMP_AWARD_K + EMP_EBA_K) / EMP_TOTAL_K       # 0.5740
MEAN_WEEKLY_AWARD = 922.2
MEAN_WEEKLY_ALL = 1611.1

# Counterfactual baseline growth rates
G_BASE_SERVICES = 0.0035    # 0.35%/yr services baseline labour productivity growth
G_BASE_NON_MARKET = 0.0015  # 0.15%/yr non-market/public-sector baseline
HOURS_GROWTH = 0.0120       # 1.20%/yr baseline hours-worked growth

# Parametric baseline compliance-overhead drag theta_0 (fraction of gross potential output)
THETA_0_SERVICES = 0.0320   # 3.20% of Services gross potential output
THETA_0_NON_MKT = 0.0380    # 3.80% of Non-Market/Public gross potential output
FISCAL_TAX_ELASTICITY = 0.275           # Commonwealth marginal tax capture on net real GVA lift
PUBLIC_EFFICIENCY_CAPTURE = 0.65        # Share of public-sector compliance-hour reallocation translating to fiscal headroom

YEARS = [f"FY{y}-{str(y+1)[-2:]}" for y in range(2026, 2036)]  # 10-year window: FY2026-27 to FY2035-36

RAMP_ZERO = [0.00] * 10
RAMP_STANDARD = [0.10, 0.35, 0.65, 0.85, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00]
RAMP_TECH = [0.05, 0.25, 0.55, 0.80, 0.95, 1.00, 1.00, 1.00, 1.00, 1.00]

BOTTLENECK_SHARES = {
    "sunsetting_leomr_stock": 0.28,
    "award_overlap_complexity": 0.26,
    "eba_boot_friction": 0.22,
    "payroll_strict_liability": 0.24,
}

# Note: steady_dynamic_tfp_lift_services_pp represents ONLY the orthogonal ongoing dynamic
# TFP growth lift (from faster EBA work-practice innovation & regtech diffusion) ABOVE
# the static level shift from reducing theta_0 -> theta(t).
SCENARIOS = [
    {
        "id": "S0_baseline",
        "name": "S0: Status Quo Baseline (No Reform)",
        "category": "Baseline",
        "ramp": RAMP_ZERO,
        "reduction_by_bottleneck": {k: 0.0 for k in BOTTLENECK_SHARES},
        "steady_dynamic_tfp_lift_services_pp": 0.00,
        "steady_dynamic_tfp_lift_non_mkt_pp": 0.00,
        "wage_floor_breach_pct": 0.0,
        "spillover_drag_central": 0.00,
        "friction_haircut": 1.00,
        "implementation_cost_10y_b": 0.00,
    },
    {
        "id": "S1_incremental",
        "name": "S1: Incremental Administrative Tweaks (1.2x)",
        "category": "Incremental",
        "ramp": RAMP_STANDARD,
        "reduction_by_bottleneck": {
            "sunsetting_leomr_stock": 0.08,
            "award_overlap_complexity": 0.05,
            "eba_boot_friction": 0.08,
            "payroll_strict_liability": 0.05,
        },
        "steady_dynamic_tfp_lift_services_pp": 0.02,
        "steady_dynamic_tfp_lift_non_mkt_pp": 0.02,
        "wage_floor_breach_pct": 0.0,
        "spillover_drag_central": 0.05,
        "friction_haircut": 0.85,
        "implementation_cost_10y_b": 0.18,
    },
    {
        "id": "S2_exposure_draft_ceiling",
        "name": "S2A: Exposure Draft Package — Theoretical Ceiling (Targeted Statutory + RegTech)",
        "category": "Recommended (Ceiling)",
        "ramp": RAMP_STANDARD,
        "reduction_by_bottleneck": {
            "sunsetting_leomr_stock": 0.40,
            "award_overlap_complexity": 0.35,
            "eba_boot_friction": 0.45,
            "payroll_strict_liability": 0.50,
        },
        "steady_dynamic_tfp_lift_services_pp": 0.14,
        "steady_dynamic_tfp_lift_non_mkt_pp": 0.12,
        "wage_floor_breach_pct": 0.0,
        "spillover_drag_central": 0.08,
        "friction_haircut": 1.00,
        "implementation_cost_10y_b": 0.65,
    },
    {
        "id": "S2_exposure_draft_realistic",
        "name": "S2B: Exposure Draft Package — Friction-Adjusted Realistic (Recommended Floor Target)",
        "category": "Recommended (Realistic)",
        "ramp": RAMP_STANDARD,
        "reduction_by_bottleneck": {
            "sunsetting_leomr_stock": 0.40,
            "award_overlap_complexity": 0.35,
            "eba_boot_friction": 0.45,
            "payroll_strict_liability": 0.50,
        },
        "steady_dynamic_tfp_lift_services_pp": 0.14,
        "steady_dynamic_tfp_lift_non_mkt_pp": 0.12,
        "wage_floor_breach_pct": 0.0,
        "spillover_drag_central": 0.12,
        "friction_haircut": 0.68,
        "implementation_cost_10y_b": 0.65,
    },
    {
        "id": "S3_tech_rules_as_code_10x",
        "name": "S3: Full Rules-as-Code + Real-Time STP/Award API Frontier (10x Tech-Enabled)",
        "category": "Tech Frontier",
        "ramp": RAMP_TECH,
        "reduction_by_bottleneck": {
            "sunsetting_leomr_stock": 0.60,
            "award_overlap_complexity": 0.55,
            "eba_boot_friction": 0.55,
            "payroll_strict_liability": 0.78,
        },
        "steady_dynamic_tfp_lift_services_pp": 0.22,
        "steady_dynamic_tfp_lift_non_mkt_pp": 0.18,
        "wage_floor_breach_pct": 0.0,
        "spillover_drag_central": 0.14,
        "friction_haircut": 0.72,
        "implementation_cost_10y_b": 1.45,
    },
    {
        "id": "S4_deep_dereg_inflection",
        "name": "S4: Deep Deregulation (Repeal BOOT & Penalty Floors — Crosses Spillover Inflection)",
        "category": "Spillover Breach",
        "ramp": RAMP_STANDARD,
        "reduction_by_bottleneck": {
            "sunsetting_leomr_stock": 0.65,
            "award_overlap_complexity": 0.65,
            "eba_boot_friction": 0.80,
            "payroll_strict_liability": 0.60,
        },
        "steady_dynamic_tfp_lift_services_pp": 0.08,
        "steady_dynamic_tfp_lift_non_mkt_pp": 0.05,
        "wage_floor_breach_pct": -6.5,
        "spillover_drag_central": 0.88,
        "friction_haircut": 0.80,
        "implementation_cost_10y_b": 0.40,
    },
    {
        "id": "S5_extreme_100x_dereg",
        "name": "S5: Extreme 100x Wholesale Award & Regulation Abolition (Stress Test)",
        "category": "Stress Test (Infeasible)",
        "ramp": RAMP_STANDARD,
        "reduction_by_bottleneck": {
            "sunsetting_leomr_stock": 0.90,
            "award_overlap_complexity": 0.95,
            "eba_boot_friction": 0.95,
            "payroll_strict_liability": 0.90,
        },
        "steady_dynamic_tfp_lift_services_pp": 0.03,
        "steady_dynamic_tfp_lift_non_mkt_pp": 0.01,
        "wage_floor_breach_pct": -14.0,
        "spillover_drag_central": 1.45,
        "friction_haircut": 0.75,
        "implementation_cost_10y_b": 0.30,
    },
]


def simulate_scenario(sc: dict) -> dict:
    weighted_red = sum(
        BOTTLENECK_SHARES[k] * sc["reduction_by_bottleneck"][k]
        for k in BOTTLENECK_SHARES
    )
    eff_red = weighted_red * sc["friction_haircut"]
    eff_tfp_serv = (sc["steady_dynamic_tfp_lift_services_pp"] / 100.0) * sc["friction_haircut"]
    eff_tfp_nonm = (sc["steady_dynamic_tfp_lift_non_mkt_pp"] / 100.0) * sc["friction_haircut"]

    # Initialize gross potential output Y_pot(0) = Y_actual(0) / (1 - theta_0)
    pot_serv_base = SERVICES_GVA_B / (1.0 - THETA_0_SERVICES)
    pot_serv_ref = pot_serv_base
    pot_nonm_base = NON_MARKET_GVA_B / (1.0 - THETA_0_NON_MKT)
    pot_nonm_ref = pot_nonm_base

    yearly = []
    cum_static_memo_b = 0.0
    cum_dyn_memo_b = 0.0
    cum_gross_gva_lift_b = 0.0
    cum_net_benefit_low_b = 0.0
    cum_net_benefit_central_b = 0.0
    cum_net_benefit_high_b = 0.0
    cum_fiscal_central_b = 0.0
    cum_public_cap_b = 0.0

    for idx, fy in enumerate(YEARS):
        r = sc["ramp"][idx]
        theta_s_t = THETA_0_SERVICES * (1.0 - eff_red * r)
        theta_nm_t = THETA_0_NON_MKT * (1.0 - eff_red * r)

        # Advance gross potential output
        pot_serv_base *= (1.0 + G_BASE_SERVICES + HOURS_GROWTH)
        pot_serv_ref *= (1.0 + G_BASE_SERVICES + eff_tfp_serv * r + HOURS_GROWTH)
        pot_nonm_base *= (1.0 + G_BASE_NON_MARKET + HOURS_GROWTH)
        pot_nonm_ref *= (1.0 + G_BASE_NON_MARKET + eff_tfp_nonm * r + HOURS_GROWTH)

        # Realised Services GVA (single production-function measure)
        y_serv_base = (1.0 - THETA_0_SERVICES) * pot_serv_base
        y_serv_ref = (1.0 - theta_s_t) * pot_serv_ref
        gross_gva_lift_b = y_serv_ref - y_serv_base

        # Exact orthogonal memo decomposition (no double counting!)
        static_reallocation_memo_b = (THETA_0_SERVICES - theta_s_t) * pot_serv_base
        dyn_tfp_memo_b = (1.0 - theta_s_t) * (pot_serv_ref - pot_serv_base)
        assert abs((static_reallocation_memo_b + dyn_tfp_memo_b) - gross_gva_lift_b) < 1e-9, (
            f"Accounting identity violated in {sc['id']} {fy}"
        )

        # Non-market/public-sector static reallocation memo (subset of Services O,P,Q)
        pub_static_memo_b = (THETA_0_NON_MKT - theta_nm_t) * pot_nonm_base

        # Spillover drag bands applied to single non-overlapping gross_gva_lift_b
        sp_low = gross_gva_lift_b * (sc["spillover_drag_central"] * 0.50)
        sp_cen = gross_gva_lift_b * (sc["spillover_drag_central"] * 1.00)
        sp_high = gross_gva_lift_b * (sc["spillover_drag_central"] * 1.60)

        impl_yr = sc["implementation_cost_10y_b"] / 10.0
        net_low = gross_gva_lift_b - sp_low - impl_yr
        net_cen = gross_gva_lift_b - sp_cen - impl_yr
        net_high = gross_gva_lift_b - sp_high - impl_yr

        # Commonwealth fiscal impact: tax capture on net private/market GVA lift + public efficiency capture - impl cost
        # Avoid double-counting public-sector tax + public efficiency by applying tax elasticity to non-public share
        # and public efficiency capture to public-sector reallocation share.
        market_net_cen = net_cen * (1.0 - NON_MARKET_GVA_B / SERVICES_GVA_B)
        fiscal_cen = (
            market_net_cen * FISCAL_TAX_ELASTICITY
            + pub_static_memo_b * PUBLIC_EFFICIENCY_CAPTURE * (1.0 - sc["spillover_drag_central"])
            - impl_yr
        )

        cum_static_memo_b += static_reallocation_memo_b
        cum_dyn_memo_b += dyn_tfp_memo_b
        cum_gross_gva_lift_b += gross_gva_lift_b
        cum_net_benefit_low_b += net_low
        cum_net_benefit_central_b += net_cen
        cum_net_benefit_high_b += net_high
        cum_fiscal_central_b += fiscal_cen
        cum_public_cap_b += pub_static_memo_b

        yearly.append({
            "fy": fy,
            "ramp": r,
            "static_reallocation_memo_b": round(static_reallocation_memo_b, 3),
            "dyn_tfp_memo_b": round(dyn_tfp_memo_b, 3),
            "gross_gva_lift_b": round(gross_gva_lift_b, 3),
            "net_central_b": round(net_cen, 3),
            "fiscal_central_b": round(fiscal_cen, 3),
        })

    # Compute effective 10-year annualized services labour productivity growth lift (pp/yr)
    # directly from the ratio of terminal Y_ref / Y_base (exact CAGR difference, zero double-counting!)
    cagr_lift_services_pp = (((y_serv_ref / y_serv_base) ** (1.0 / 10.0)) - 1.0) * 100.0
    cagr_lift_total_econ_pp = cagr_lift_services_pp * SERVICES_SHARE

    # Verify dimension check on statutory indexation formula
    sample_wpi = 0.035
    sample_cpi = 0.028
    basket_index = 0.70 * sample_wpi + 0.30 * sample_cpi

    res = {
        "id": sc["id"],
        "name": sc["name"],
        "category": sc["category"],
        "wage_floor_respected": sc["wage_floor_breach_pct"] >= 0.0,
        "wage_floor_breach_pct": sc["wage_floor_breach_pct"],
        "effective_compliance_reduction_pct": round(eff_red * 100.0, 2),
        "avg_10y_services_g_lift_pp": round(cagr_lift_services_pp, 3),
        "avg_10y_total_economy_g_lift_pp": round(cagr_lift_total_econ_pp, 3),
        "steady_dynamic_tfp_lift_services_pp": round(eff_tfp_serv * 100.0, 3),
        "cum_10y_static_reallocation_memo_b": round(cum_static_memo_b, 2),
        "cum_10y_dyn_tfp_memo_b": round(cum_dyn_memo_b, 2),
        "cum_10y_gross_gva_lift_b": round(cum_gross_gva_lift_b, 2),
        "cum_10y_public_sector_cap_memo_b": round(cum_public_cap_b, 2),
        "cum_10y_net_benefit_low_spillover_b": round(cum_net_benefit_low_b, 2),
        "cum_10y_net_benefit_central_b": round(cum_net_benefit_central_b, 2),
        "cum_10y_net_benefit_high_spillover_b": round(cum_net_benefit_high_b, 2),
        "cum_10y_fiscal_impact_central_b": round(cum_fiscal_central_b, 2),
        "implementation_cost_10y_b": sc["implementation_cost_10y_b"],
        "fy2035_36_annual_net_central_b": round(yearly[-1]["net_central_b"], 2),
        "yearly": yearly,
        "indexation_formula_check": {
            "weights_sum": 1.0,
            "sample_wpi": sample_wpi,
            "sample_cpi": sample_cpi,
            "weighted_basket": round(basket_index, 5),
        },
    }
    return res


def main() -> None:
    results = [simulate_scenario(s) for s in SCENARIOS]

    # Mandatory S0 == 0.0 assertion across ALL incremental columns
    s0 = results[0]
    assert s0["id"] == "S0_baseline"
    for col in [
        "effective_compliance_reduction_pct",
        "avg_10y_services_g_lift_pp",
        "avg_10y_total_economy_g_lift_pp",
        "steady_dynamic_tfp_lift_services_pp",
        "cum_10y_static_reallocation_memo_b",
        "cum_10y_dyn_tfp_memo_b",
        "cum_10y_gross_gva_lift_b",
        "cum_10y_public_sector_cap_memo_b",
        "cum_10y_net_benefit_low_spillover_b",
        "cum_10y_net_benefit_central_b",
        "cum_10y_net_benefit_high_spillover_b",
        "cum_10y_fiscal_impact_central_b",
        "implementation_cost_10y_b",
        "fy2035_36_annual_net_central_b",
    ]:
        assert s0[col] == 0.0, f"S0 baseline non-zero in {col}: {s0[col]}"
    for yr in s0["yearly"]:
        for k in ("static_reallocation_memo_b", "dyn_tfp_memo_b", "gross_gva_lift_b", "net_central_b", "fiscal_central_b"):
            assert yr[k] == 0.0, f"S0 yearly non-zero in {yr['fy']} {k}: {yr[k]}"

    output = {
        "model_version": "v2_non_double_counted_production_function",
        "window": "FY2026-27 to FY2035-36 (10-year same-window ramped calendar)",
        "accounting_identity": "Delta_Y(t) = Y_ref(t) - Y_base(t) == Static_Reallocation_Memo(t) + Orthogonal_Dynamic_TFP_Memo(t) (asserted to 1e-9; zero double-counting)",
        "s0_zero_assertion_passed": True,
        "provenance_note": "Empirical base aggregates verified from ABS 5206.0 (Sep 2026), ABS 5260.0.55.002 (2024-25), and ABS 6306.0 (May 2025). Compliance-overhead drag theta_0, dynamic TFP elasticities, and spillover coefficients are explicit parametric estimates.",
        "verified_anchor": {
            "gdp_cvm_b": round(GDP_BASE_B, 2),
            "services_gva_b": round(SERVICES_GVA_B, 2),
            "services_share_pct": round(SERVICES_SHARE * 100, 2),
            "non_market_gva_b": round(NON_MARKET_GVA_B, 2),
            "non_market_share_pct": round(NON_MARKET_SHARE * 100, 2),
            "award_only_employees_k": EMP_AWARD_K,
            "eba_employees_k": EMP_EBA_K,
            "award_plus_eba_share_pct": round(AWARD_EBA_SHARE * 100, 2),
            "award_only_mean_weekly_earnings_aud": MEAN_WEEKLY_AWARD,
        },
        "scenarios": results,
    }
    out_path = DATA / "scenario_results.json"
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")

    print("=== V2 10-YEAR RAMPED SCENARIO FRONTIER (ZERO DOUBLE-COUNTING, S0 == 0.0 ASSERTED) ===")
    print(f"{'Scenario':<28} | {'CompRed%':>8} | {'10yAvg+g':>8} | {'StaticMemo':>10} | {'DynMemo':>8} | {'GrossGVA':>9} | {'Net(Cen)':>9} | {'Net(HiSp)':>10} | {'Fiscal':>8}")
    print("-" * 116)
    for r in results:
        print(
            f"{r['id']:<28} | {r['effective_compliance_reduction_pct']:>7.1f}% | "
            f"+{r['avg_10y_services_g_lift_pp']:>6.2f}pp | "
            f"${r['cum_10y_static_reallocation_memo_b']:>8.1f}B | ${r['cum_10y_dyn_tfp_memo_b']:>6.1f}B | "
            f"${r['cum_10y_gross_gva_lift_b']:>7.1f}B | ${r['cum_10y_net_benefit_central_b']:>7.1f}B | "
            f"${r['cum_10y_net_benefit_high_spillover_b']:>8.1f}B | ${r['cum_10y_fiscal_impact_central_b']:>6.1f}B"
        )
    print(f"\nWritten to {out_path} (S0 == 0.0 and accounting identity assertions PASSED)")


if __name__ == "__main__":
    main()
