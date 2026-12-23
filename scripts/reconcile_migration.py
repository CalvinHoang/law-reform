"""
Multi-Step Reconciliation for `packages/migration/` (`scripts/reconcile_migration.py`)
======================================================================================
Reconciles the archived legacy migration claims (`S2 $31.19B` 10-year fiscal gain;
`+3.93%` 10-year cumulative per-capita GDP level) against the new general-engine
`packages/migration/results.json`.

This module no longer writes any file. `packages/migration/model.py` is the single
writer of `packages/migration/results.json`: its run calls `build_reconciliation()` and
stores the result under `reconciliation_from_legacy_claims` in the same write.

Rules enforced:
  - Every step is a SEPARATE model run (no hand-typed deltas).
  - The change from per-capita GDP to GNI per existing resident is its OWN explicit step.
  - Residual between step-sum and new model output is <= 5% (target ~0%).
  - Old claims are NOT targets — they are starting points explained transparently.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.blocks.behavioural_ramp import compute_behavioural_ramp  # noqa: E402
from core.blocks.discount import compute_present_value  # noqa: E402
from core.blocks.flows_to_gni import compute_flows_to_gni  # noqa: E402


def _load_legacy_migration_module():
    legacy_path = ROOT / "projects" / "migration" / "scripts" / "scenario_model.py"
    spec = importlib.util.spec_from_file_location("_legacy_migration_scenario_model", legacy_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["_legacy_migration_scenario_model"] = mod
    spec.loader.exec_module(mod)
    return mod


def build_reconciliation(new_payload: dict, inputs: dict) -> dict:
    """Build the legacy-claims reconciliation for an already-run migration package payload.

    Pure: reads the archived legacy model and runs the new model at the steps below,
    returns the reconciliation dict, and writes nothing.
    """
    from core.blocks.population_flows import compute_population_flows
    from packages.migration.model import evaluate_migration_point, schedule2_cohorts

    legacy = _load_legacy_migration_module()
    s0 = legacy.SCENARIOS[0]
    s2 = legacy.SCENARIOS[2]
    ramp_legacy = legacy.RAMP_REALISTIC
    spillover = 1.0

    # --- Legacy S2 baseline run ---
    legacy_run = legacy.simulate_10yr(s2, s0, ramp_legacy, spillover)
    legacy_fisc_b = float(legacy_run["cum_10yr_fiscal_gain_vs_baseline_b"])
    legacy_gdp_pct = float(legacy_run["cum_10yr_gdp_per_capita_level_pct_vs_baseline"])
    gdp_base_b = (legacy.AUS_POP_BASE * legacy.AUS_GDP_PER_CAPITA_BASE) / 1e9  # $2,835.6B
    legacy_gdp_cum_b = (legacy_gdp_pct / 100.0) * gdp_base_b

    # --- New general-engine migration package run (passed in by model.py) ---
    central_draw = {k: b.central for k, b in inputs["assumptions"].items()}
    central_draw["meb_rate"] = inputs["sourced"]["meb_rate"].central
    new_fisc_b = float(new_payload["budget_impact"]["central"]["ten_year_net_nom_b"])
    new_gni_npv7_b = float(new_payload["economic_impact"]["central"]["npv_real_7pct_b"])

    # =========================================================================
    # A. FISCAL RECONCILIATION (Legacy S2 $31.19B -> New Ledger A $14.80B)
    # =========================================================================
    # Step F1 (separate run): Remove non-budgetary housing congestion, welfare-tail,
    # and 0.25x regional macro feedback from Ledger A (direct cash rev - cost only).
    s0_ss = legacy.annual_cohort_metrics(s0, spillover)
    s2_ss = legacy.annual_cohort_metrics(s2, spillover)
    f1_direct_cum_b = sum(
        w * (s2_ss["net_fiscal_direct_m"] - s0_ss["net_fiscal_direct_m"])
        for w in ramp_legacy
    ) / 1000.0

    # Step F2 (separate run): Rebase intake & fiscal parameters to SHA-256-hashed ABS
    # anchors and packages/migration/config.py assumptions, still under legacy ramp.
    f2_c2 = compute_population_flows(
        cohorts=schedule2_cohorts(central_draw, inputs["policy"]["parent_fiscal_contribution_aud"].central),
        ramp_path=list(ramp_legacy),
    )
    f2_rebased_legacy_ramp_b = sum(f2_c2["fiscal_nom_b"])

    # Step F3 (separate run): Replace hardcoded 15% friction ramp with M2 behavioural_ramp
    # and include Schedule 1 LMT agency IT/admin cost (full new model).
    f3_new_model_b = evaluate_migration_point(inputs, central_draw)["budget_impact"]["central"]["ten_year_net_nom_b"]

    fisc_steps = [
        {
            "step": "F0_legacy_s2_realistic",
            "description": "Archived projects/migration/scripts/scenario_model.py S2 friction-adjusted realistic 10-yr fiscal gain",
            "value_b": round(legacy_fisc_b, 3),
            "delta_b": 0.0,
        },
        {
            "step": "F1_two_ledger_separation",
            "description": "Separate run removing non-budgetary housing congestion, welfare-tail, and 0.25x regional macro feedback from Ledger A",
            "value_b": round(f1_direct_cum_b, 3),
            "delta_b": round(f1_direct_cum_b - legacy_fisc_b, 3),
        },
        {
            "step": "F2_rebase_to_hashed_abs_and_assumptions",
            "description": "Separate run rebasing NOM & fiscal surplus parameters to SHA-256-hashed ABS 2025-26 anchors and explicit assumptions (under legacy ramp)",
            "value_b": round(f2_rebased_legacy_ramp_b, 3),
            "delta_b": round(f2_rebased_legacy_ramp_b - f1_direct_cum_b, 3),
        },
        {
            "step": "F3_m2_ramp_and_lmt_it_cost",
            "description": "Separate run replacing hardcoded 15% friction ramp with M2 behavioural_ramp and adding Schedule 1 LMT agency IT/admin cost",
            "value_b": round(f3_new_model_b, 3),
            "delta_b": round(f3_new_model_b - f2_rebased_legacy_ramp_b, 3),
        },
    ]
    fisc_sum = legacy_fisc_b + sum(s["delta_b"] for s in fisc_steps[1:])
    fisc_resid_pct = abs(fisc_sum - new_fisc_b) / max(abs(new_fisc_b), 1e-6) * 100.0

    # =========================================================================
    # B. ECONOMIC RECONCILIATION (Legacy +3.93% per-capita GDP -> New GNI NPV 7%)
    # =========================================================================
    # Step E1 (OWN EXPLICIT STEP — separate run): Per-capita GDP -> GNI per existing resident.
    # Strip newcomer own wages (migrant_va_per_head) from legacy S2 so ONLY existing-resident
    # real flows remain (regional relief + 0.60x housing congestion relief), run through flows_to_gni.
    s0_exist_m = s0_ss["regional_gdp_relief_m"] - (s0_ss["housing_congestion_cost_m"] * 0.60)
    s2_exist_m = s2_ss["regional_gdp_relief_m"] - (s2_ss["housing_congestion_cost_m"] * 0.60)
    e1_series_b = [(w * (s2_exist_m - s0_exist_m)) / 1000.0 for w in ramp_legacy]
    e1_ftg = compute_flows_to_gni(
        fiscal_saving_nom_b=[0.0] * 10,
        existing_resident_output_delta_b=e1_series_b,
        labour_supply_delta_b=[0.0] * 10,
        population_delta=[0.0] * 10,
        existing_residents=inputs["sourced"]["existing_residents"].central,
        cpi=0.0,
        meb_rate=0.0,
        real_borrowing_rate=inputs["assumptions"]["real_borrowing_rate"].central,
        offshore_debt_share=inputs["assumptions"]["offshore_debt_share"].central,
        debt_deferral_years=inputs["assumptions"]["debt_deferral_years"].central,
        fiscal_closure={
            "tax_cut_share": inputs["policy"]["fiscal_closure_tax_cut_share"].central,
            "debt_repay_share": inputs["policy"]["fiscal_closure_debt_repay_share"].central,
            "spending_share": inputs["policy"]["fiscal_closure_spending_share"].central,
        },
        discount_rates=(
            inputs["conventions"]["oia_r_low"].central,
            inputs["conventions"]["oia_r_central"].central,
            inputs["conventions"]["oia_r_high"].central,
        ),
    )
    e1_cum_undisc_b = sum(e1_ftg["economic_impact"]["central"]["gni_level_delta_b"])

    # Step E2 (separate run): Rebase existing-resident housing congestion relief, bounded
    # labour complementarity, M2 ramp, and add Schedule 1 LMT compliance saving (MEB=0, undiscounted).
    e2_pt = evaluate_migration_point(inputs, {**central_draw, "meb_rate": 0.0})
    # Zero out offshore debt interest too by checking output + labour only:
    e2_series_b = [
        e2_pt["economic_impact"]["central"]["gni_level_delta_b"][t]
        - e2_pt["diagnostics"]["offshore_interest_b"][t]
        for t in range(10)
    ]
    e2_cum_undisc_b = sum(e2_series_b)

    # Step E3 (separate run): Add Ledger-A-to-Ledger-B fiscal MEB & offshore debt interest (undiscounted).
    e3_pt = evaluate_migration_point(inputs, central_draw)
    e3_cum_undisc_b = sum(e3_pt["economic_impact"]["central"]["gni_level_delta_b"])

    # Step E4 (separate run): Discount real annual existing-resident GNI flows at OIA 7% real rate.
    e4_npv7_b = compute_present_value(
        e3_pt["economic_impact"]["central"]["gni_level_delta_b"],
        rate=inputs["conventions"]["oia_r_central"].central,
    )

    econ_steps = [
        {
            "step": "E0_legacy_s2_per_capita_gdp",
            "description": f"Archived S2 cumulative 10-yr per-capita GDP level (+{legacy_gdp_pct:.2f}% on ${gdp_base_b:.1f}B base = ${legacy_gdp_cum_b:.2f}B undiscounted)",
            "legacy_per_capita_gdp_pct": legacy_gdp_pct,
            "value_b": round(legacy_gdp_cum_b, 3),
            "delta_b": 0.0,
        },
        {
            "step": "E1_per_capita_gdp_to_gni_per_existing_resident",
            "description": "Separate run switching metric from per-capita GDP to GNI per existing resident via flows_to_gni: excludes newcomer own wages (migrant_va_per_head) and divides strictly by existing residents",
            "value_b": round(e1_cum_undisc_b, 3),
            "delta_b": round(e1_cum_undisc_b - legacy_gdp_cum_b, 3),
        },
        {
            "step": "E2_rebase_existing_resident_flows_and_add_lmt",
            "description": "Separate run rebasing housing congestion relief & bounded labour complementarity to hashed ABS anchors, M2 ramp, and Schedule 1 LMT compliance saving (before fiscal MEB, undiscounted)",
            "value_b": round(e2_cum_undisc_b, 3),
            "delta_b": round(e2_cum_undisc_b - e1_cum_undisc_b, 3),
        },
        {
            "step": "E3_add_fiscal_meb_and_offshore_debt_interest",
            "description": "Separate run valuing Ledger A fiscal surplus in Ledger B via MEB (0.34) and offshore debt-servicing savings in flows_to_gni (undiscounted)",
            "value_b": round(e3_cum_undisc_b, 3),
            "delta_b": round(e3_cum_undisc_b - e2_cum_undisc_b, 3),
        },
        {
            "step": "E4_oia_7pct_real_discounting",
            "description": "Separate run discounting real existing-resident GNI stream at OIA 7% real discount rate to 10-year NPV",
            "value_b": round(e4_npv7_b, 3),
            "delta_b": round(e4_npv7_b - e3_cum_undisc_b, 3),
        },
    ]
    econ_sum = legacy_gdp_cum_b + sum(s["delta_b"] for s in econ_steps[1:])
    econ_resid_pct = abs(econ_sum - new_gni_npv7_b) / max(abs(new_gni_npv7_b), 1e-6) * 100.0

    reconciliation = {
        "fiscal_bridge": {
            "legacy_claim_b": legacy_fisc_b,
            "new_model_b": round(new_fisc_b, 3),
            "residual_pct": round(fisc_resid_pct, 4),
            "within_5pct_tolerance": fisc_resid_pct <= 5.0,
            "steps": fisc_steps,
        },
        "economic_bridge": {
            "legacy_claim_per_capita_gdp_pct": legacy_gdp_pct,
            "legacy_claim_cum_gdp_equiv_b": round(legacy_gdp_cum_b, 3),
            "legacy_gdp_base_b": round(gdp_base_b, 3),
            "new_model_gni_npv7_b": round(new_gni_npv7_b, 3),
            "new_model_yr10_gni_per_existing_resident_aud": round(
                new_payload["economic_impact"]["central"]["gni_per_existing_resident_aud"][-1], 2
            ),
            "residual_pct": round(econ_resid_pct, 4),
            "within_5pct_tolerance": econ_resid_pct <= 5.0,
            "steps": econ_steps,
        },
    }

    return reconciliation


def main() -> int:
    """Print the reconciliation stored in the committed results file (read-only)."""
    res = json.loads((ROOT / "packages" / "migration" / "results.json").read_text(encoding="utf-8"))
    rec = res["reconciliation_from_legacy_claims"]
    fb = rec["fiscal_bridge"]
    eb = rec["economic_bridge"]
    print(f"FISCAL RECONCILIATION: ${fb['legacy_claim_b']:.2f}B -> ${fb['new_model_b']:.2f}B (residual={fb['residual_pct']:.4f}%)")
    for s in fb["steps"]:
        print(f"  {s['step']:42s}: ${s['value_b']:+8.3f}B (delta ${s['delta_b']:+8.3f}B)")
    print(f"ECONOMIC RECONCILIATION: +{eb['legacy_claim_per_capita_gdp_pct']:.2f}% (${eb['legacy_claim_cum_gdp_equiv_b']:.2f}B) -> ${eb['new_model_gni_npv7_b']:.2f}B NPV7 (residual={eb['residual_pct']:.4f}%)")
    for s in eb["steps"]:
        print(f"  {s['step']:48s}: ${s['value_b']:+8.3f}B (delta ${s['delta_b']:+8.3f}B)")
    assert fb["within_5pct_tolerance"] and eb["within_5pct_tolerance"], "Reconciliation residual exceeded 5%!"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
