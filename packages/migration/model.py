"""
Migration Reform Package Runner (`packages/migration/model.py`)
===============================================================
Follows Run 3 Step 5 end-to-end:
  - Composes ONLY `core/templates/compliance_burden.py`, `core/blocks/flows_to_gni.py`,
    `core/blocks/behavioural_ramp.py`, `core/blocks/monte_carlo.py`, and
    `core/blocks/per_clause.py` plus explicitly registered `CLAUSE_SAVING_FUNCS`.
  - Nothing in `core/` names migration.
  - Emits one single results file (`packages/migration/results.json`) with:
      * Budget impact (Ledger A) and Economic impact (Ledger B) strictly separate,
      * Per-clause leave-one-out table with explicit losers and paired MC P10-P90,
      * Joint Monte Carlo ranges with declared correlations, OAT table, and seed stability,
      * Explicit `hand_coded_report` listing every piece that had to be hand-coded here.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.blocks import AUD_PER_BILLION, CORE_MC_STABILITY_SEEDS  # noqa: E402
from core.blocks.behavioural_ramp import compute_behavioural_ramp  # noqa: E402
from core.blocks.flows_to_gni import compute_flows_to_gni  # noqa: E402
from core.blocks.monte_carlo import run_monte_carlo  # noqa: E402
from core.blocks.per_clause import run_per_clause_loo_cached  # noqa: E402
from core.templates.base import CORE_HORIZON_YEARS, CORE_MC_DRAWS, CORE_MC_SEED  # noqa: E402
from core.templates.compliance_burden import run_compliance_burden  # noqa: E402
from packages.migration.config import (  # noqa: E402
    DROPPED_LEGACY_PARAMETERS,
    MECHANISMS,
    load_migration_inputs,
)

# Kept on one line: the frozen recipe-rule test reads this registration line by line.
CLAUSE_SAVING_FUNCS = ("build_clause1_lmt_entities", "build_clause2_annual_flows", "build_clause3_housing_flows")


def build_clause1_lmt_entities(arr_temp_skilled: float, tier1_share: float) -> float:
    """Registered clause-saving helper: count Tier-1 LMT-exempt nominations per year."""
    return arr_temp_skilled * tier1_share


def build_clause2_annual_flows(
    *,
    skilled_delta: float,
    temp_reduction: float,
    fiscal_per_skilled_aud: float,
    fiscal_saved_per_temp_aud: float,
    parent_count: float,
    parent_bond_aud: float,
    complementarity_per_skilled_aud: float,
    newcomer_avg_earnings_aud: float,
    ramp_path: list[float],
) -> dict[str, list[float]]:
    """
    Registered clause-saving helper (zero discounting, zero sampling, zero DWL):
    compute annual steady-state-ramped flows for Schedule 2 (skilled rebalance + parent bond).
    """
    steady_fiscal_b = (
        skilled_delta * fiscal_per_skilled_aud
        + temp_reduction * fiscal_saved_per_temp_aud
        + parent_count * parent_bond_aud
    ) / AUD_PER_BILLION
    steady_labour_comp_b = (skilled_delta * complementarity_per_skilled_aud) / AUD_PER_BILLION
    steady_newcomer_inc_b = (skilled_delta * newcomer_avg_earnings_aud) / AUD_PER_BILLION
    steady_pop_delta = skilled_delta - temp_reduction
    return {
        "fiscal_nom_b": [steady_fiscal_b * w for w in ramp_path],
        "labour_comp_b": [steady_labour_comp_b * w for w in ramp_path],
        "newcomer_inc_b": [steady_newcomer_inc_b * w for w in ramp_path],
        "pop_delta": [steady_pop_delta * w for w in ramp_path],
    }


def build_clause3_housing_flows(
    *,
    nom_total_base: float,
    dwelling_capacity: float,
    skilled_delta: float,
    temp_reduction: float,
    congestion_cost_per_excess_aud: float,
    ramp_path: list[float],
) -> dict[str, list[float]]:
    """
    Registered clause-saving helper (zero discounting, zero sampling, zero DWL):
    compute annual existing-resident housing congestion relief from s 85A capacity trigger.
    """
    base_excess = max(0.0, nom_total_base - dwelling_capacity)
    post_nom = nom_total_base + skilled_delta - temp_reduction
    post_excess = max(0.0, post_nom - dwelling_capacity)
    excess_cut = max(0.0, base_excess - post_excess)
    steady_relief_b = (excess_cut * congestion_cost_per_excess_aud) / AUD_PER_BILLION
    return {
        "congestion_relief_b": [steady_relief_b * w for w in ramp_path],
    }


def evaluate_migration_point(
    inputs: dict,
    draw: dict[str, float],
    *,
    disabled_clauses: set[str] | None = None,
) -> dict:
    """Evaluate Budget (Ledger A) and Economic (Ledger B) outputs at one parameter draw."""
    disabled = disabled_clauses or set()
    horizon = CORE_HORIZON_YEARS
    convs = inputs["conventions"]
    src = inputs["sourced"]
    disc_rates = (
        convs["oia_r_low"].central,
        convs["oia_r_central"].central,
        convs["oia_r_high"].central,
    )

    c1_unit = MECHANISMS[0]["clause_unit"]
    c2_unit = MECHANISMS[1]["clause_unit"]
    c3_unit = MECHANISMS[2]["clause_unit"]

    ramp_sr = min(draw["ramp_sr_share"], draw["ramp_lr_share"])
    ramp_path = compute_behavioural_ramp(ramp_sr, draw["ramp_lr_share"], horizon)

    # Schedule 1: Tier-1 LMT Exemption via compliance_burden recipe
    if c1_unit not in disabled:
        entities = build_clause1_lmt_entities(src["arr_temp_skilled"].central, draw["tier1_lmt_exempt_share"])
        cb_out = run_compliance_burden(
            {
                "clause_id": MECHANISMS[0]["id"],
                "affected_entities": entities,
                "hours_before": draw["lmt_hours_before"],
                "hours_after": draw["lmt_hours_after"],
                "frequency_per_year": inputs["assumptions"]["lmt_rounds_per_nomination"].central,
                "hourly_wage_aud": src["oia_hourly_wage"].central,
                "touchpoints_before": draw["lmt_touchpoints_before"],
                "touchpoints_after": draw["lmt_touchpoints_after"],
                "direct_budget_cost_b": draw["lmt_agency_it_cost_b"],
                "meb_rate": draw["meb_rate"],
            }
        )
        c1_fisc = cb_out["budget_impact"]["central"]["net_fiscal_nom_saving_b"]
        c1_priv = [cb_out["micro_diagnostics"]["private_compliance_saving_b"] for _ in range(horizon)]
        c1_tp_delta = cb_out["micro_diagnostics"]["touchpoints_delta"]
    else:
        c1_fisc = [0.0 for _ in range(horizon)]
        c1_priv = [0.0 for _ in range(horizon)]
        c1_tp_delta = 0.0

    # Schedule 2: Skilled Rebalance & Parent Fiscal Contribution
    if c2_unit not in disabled:
        c2 = build_clause2_annual_flows(
            skilled_delta=draw["skilled_rebalance_delta_persons"],
            temp_reduction=draw["nonskilled_temp_reduction_persons"],
            fiscal_per_skilled_aud=draw["net_fiscal_gain_per_rebalanced_skilled_aud"],
            fiscal_saved_per_temp_aud=draw["net_fiscal_cost_saved_per_reduced_temp_aud"],
            parent_count=draw["parent_visa_count"],
            parent_bond_aud=draw["parent_fiscal_bond_aud"],
            complementarity_per_skilled_aud=draw["existing_resident_complementarity_per_skilled_aud"],
            newcomer_avg_earnings_aud=draw["newcomer_avg_earnings_skilled_aud"],
            ramp_path=ramp_path,
        )
    else:
        c2 = {
            "fiscal_nom_b": [0.0 for _ in range(horizon)],
            "labour_comp_b": [0.0 for _ in range(horizon)],
            "newcomer_inc_b": [0.0 for _ in range(horizon)],
            "pop_delta": [0.0 for _ in range(horizon)],
        }

    # Schedule 3: Formulaic Housing-Capacity Trigger (s 85A)
    if c3_unit not in disabled:
        c3 = build_clause3_housing_flows(
            nom_total_base=src["nom_total_base"].central,
            dwelling_capacity=draw["dwelling_capacity_nom"],
            skilled_delta=draw["skilled_rebalance_delta_persons"],
            temp_reduction=draw["nonskilled_temp_reduction_persons"],
            congestion_cost_per_excess_aud=draw["housing_congestion_cost_per_excess_aud"],
            ramp_path=ramp_path,
        )
    else:
        c3 = {"congestion_relief_b": [0.0 for _ in range(horizon)]}

    fiscal_total = [c1_fisc[t] + c2["fiscal_nom_b"][t] for t in range(horizon)]
    output_total = [c1_priv[t] + c3["congestion_relief_b"][t] for t in range(horizon)]

    ftg = compute_flows_to_gni(
        fiscal_saving_nom_b=fiscal_total,
        existing_resident_output_delta_b=output_total,
        labour_supply_delta_b=c2["labour_comp_b"],
        population_delta=c2["pop_delta"],
        existing_residents=src["existing_residents"].central,
        newcomer_own_income_b=c2["newcomer_inc_b"],
        cpi=src["cpi"].central,
        meb_rate=draw["meb_rate"],
        real_borrowing_rate=inputs["assumptions"]["real_borrowing_rate"].central,
        offshore_debt_share=inputs["assumptions"]["offshore_debt_share"].central,
        debt_deferral_years=inputs["assumptions"]["debt_deferral_years"].central,
        fiscal_closure={
            "tax_cut_share": inputs["policy"]["fiscal_closure_tax_cut_share"].central,
            "debt_repay_share": inputs["policy"]["fiscal_closure_debt_repay_share"].central,
            "spending_share": inputs["policy"]["fiscal_closure_spending_share"].central,
        },
        discount_rates=disc_rates,
    )
    ftg["micro_diagnostics"] = {
        "lmt_touchpoints_delta": c1_tp_delta,
        "clause1_private_saving_yr1_b": c1_priv[0],
        "clause3_housing_relief_steady_b": c3["congestion_relief_b"][-1],
        "newcomer_own_income_steady_b": c2["newcomer_inc_b"][-1],
        "population_delta_steady_persons": c2["pop_delta"][-1],
    }
    return ftg


def run_migration_package(*, root: Path = ROOT, draws: int = CORE_MC_DRAWS) -> dict:
    """Run the full migration package: central two outputs, joint MC with correlations, and per-clause LOO."""
    inputs = load_migration_inputs(root=root)
    assump = inputs["assumptions"]
    src = inputs["sourced"]

    sampled_bands = {
        "meb_rate": src["meb_rate"],
        "tier1_lmt_exempt_share": assump["tier1_lmt_exempt_share"],
        "lmt_hours_before": assump["lmt_hours_before"],
        "lmt_hours_after": assump["lmt_hours_after"],
        "lmt_touchpoints_before": assump["lmt_touchpoints_before"],
        "lmt_touchpoints_after": assump["lmt_touchpoints_after"],
        "lmt_agency_it_cost_b": assump["lmt_agency_it_cost_b"],
        "skilled_rebalance_delta_persons": assump["skilled_rebalance_delta_persons"],
        "nonskilled_temp_reduction_persons": assump["nonskilled_temp_reduction_persons"],
        "net_fiscal_gain_per_rebalanced_skilled_aud": assump["net_fiscal_gain_per_rebalanced_skilled_aud"],
        "net_fiscal_cost_saved_per_reduced_temp_aud": assump["net_fiscal_cost_saved_per_reduced_temp_aud"],
        "parent_visa_count": assump["parent_visa_count"],
        "parent_fiscal_bond_aud": assump["parent_fiscal_bond_aud"],
        "existing_resident_complementarity_per_skilled_aud": assump["existing_resident_complementarity_per_skilled_aud"],
        "newcomer_avg_earnings_skilled_aud": assump["newcomer_avg_earnings_skilled_aud"],
        "dwelling_capacity_nom": assump["dwelling_capacity_nom"],
        "housing_congestion_cost_per_excess_aud": assump["housing_congestion_cost_per_excess_aud"],
        "ramp_sr_share": assump["ramp_sr_share"],
        "ramp_lr_share": assump["ramp_lr_share"],
    }
    central_draw = {k: b.central for k, b in sampled_bands.items()}
    correlations = {
        ("net_fiscal_gain_per_rebalanced_skilled_aud", "existing_resident_complementarity_per_skilled_aud"): assump[
            "corr_skilled_fiscal_complementarity"
        ].central,
        ("nonskilled_temp_reduction_persons", "housing_congestion_cost_per_excess_aud"): assump[
            "corr_housing_temp_reduction"
        ].central,
    }

    central_out = evaluate_migration_point(inputs, central_draw)

    mc_out = run_monte_carlo(
        sampled_bands,
        lambda d: evaluate_migration_point(inputs, d)["economic_impact"]["central"]["npv_real_7pct_b"],
        correlations=correlations,
        draws=draws,
        seed=CORE_MC_SEED,
        stability_seeds=CORE_MC_STABILITY_SEEDS,
    )

    def _eval_subset(disabled: set[str]) -> tuple[float, float, list[float]]:
        pt = evaluate_migration_point(inputs, central_draw, disabled_clauses=disabled)
        bud = pt["budget_impact"]["central"]["ten_year_net_nom_b"]
        gni = pt["economic_impact"]["central"]["npv_real_7pct_b"]
        sub_mc = run_monte_carlo(
            sampled_bands,
            lambda d: evaluate_migration_point(inputs, d, disabled_clauses=disabled)["economic_impact"]["central"]["npv_real_7pct_b"],
            correlations=correlations,
            draws=draws,
            seed=CORE_MC_SEED,
        )
        return bud, gni, sub_mc["correlated_draws"]

    loo = run_per_clause_loo_cached(MECHANISMS, _eval_subset)
    sections_by_unit = {m["clause_unit"]: m["sections"] for m in MECHANISMS}
    for row in loo["clauses"]:
        row["sections"] = sections_by_unit[row["clause_unit"]]

    payload = {
        "package": "migration",
        "statute": "Migration Act 1958 (Cth) (C2026C00522) & Migration Regulations 1994 (Cth) (F2026C01333)",
        "budget_impact": central_out["budget_impact"],
        "economic_impact": {
            "central": central_out["economic_impact"]["central"],
            "gni_npv_7pct_mc": mc_out["correlated"],
            "gni_npv_7pct_mc_uncorrelated": mc_out["uncorrelated"],
            "declared_correlations": {f"{a}__{b}": v for (a, b), v in correlations.items()},
            "uncertainty_by_input": mc_out["uncertainty_by_input"],
            "seed_stability": mc_out["seed_stability"],
        },
        "per_clause": loo["clauses"],
        "per_clause_interaction_residual_gni_b": loo["interaction_residual_gni_b"],
        "diagnostics": central_out["diagnostics"],
        "micro_diagnostics": central_out["micro_diagnostics"],
        "inputs": {
            "conventions": {k: b.to_dict() for k, b in inputs["conventions"].items()},
            "sourced": {k: b.to_dict() for k, b in inputs["sourced"].items()},
            "assumptions": {k: b.to_dict() for k, b in inputs["assumptions"].items()},
            "policy": {k: b.to_dict() for k, b in inputs["policy"].items()},
            "dropped_legacy_parameters": DROPPED_LEGACY_PARAMETERS,
        },
        "hand_coded_report": [
            {
                "item": "build_clause2_annual_flows (cohort fiscal-balance & complementarity aggregator)",
                "reason": "No general cohort-composition / demographic-flow recipe exists yet in core/templates/.",
                "proposed_general_work": "Add a general cohort_composition / demographic_flow block (test-first) for multi-cohort fiscal + labour + population reforms.",
            },
            {
                "item": "build_clause3_housing_flows (capacity-threshold congestion relief)",
                "reason": "No general capacity-threshold externality block exists yet in core/blocks/.",
                "proposed_general_work": "Add a general capacity_congestion block (test-first) for infrastructure/housing/environmental threshold externalities.",
            },
            {
                "item": "build_clause1_lmt_entities (single multiplication of arrivals x eligible share)",
                "reason": "Packages cannot multiply two floats outside registered CLAUSE_SAVING_FUNCS; trivial eligibility scaling could be handled by a general scale/share block.",
                "proposed_general_work": "Support Band/share eligibility scaling inside compliance_burden or a general eligibility_count block.",
            },
        ],
    }
    return payload


def build_results(*, root: Path = ROOT) -> dict:
    """The full results payload: package run plus legacy-claims reconciliation, in one run."""
    from scripts.reconcile_migration import build_reconciliation

    payload = run_migration_package(root=root)
    payload["reconciliation_from_legacy_claims"] = build_reconciliation(payload, load_migration_inputs(root=root))
    return payload


def render_results(payload: dict) -> str:
    return json.dumps(payload, indent=2) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Run packages/migration and write its single results file.")
    ap.add_argument("--check", action="store_true", help="Fail if the committed results.json differs from a fresh run.")
    args = ap.parse_args()
    out_path = ROOT.joinpath("packages", "migration", "results.json")
    payload = build_results()
    fresh = render_results(payload)
    if args.check:
        if out_path.read_text(encoding="utf-8") != fresh:
            print(f"[FAIL] {out_path} is stale: re-run python packages/migration/model.py")
            return 1
        print(f"FRESH: {out_path}")
        return 0
    out_path.write_text(fresh, encoding="utf-8")
    print(f"Wrote {out_path}")
    print(f"  Ledger A (10-yr Budget net nom): ${payload['budget_impact']['central']['ten_year_net_nom_b']:.2f}B")
    print(f"  Ledger B (10-yr GNI NPV 7%):     ${payload['economic_impact']['central']['npv_real_7pct_b']:.2f}B "
          f"(P10=${payload['economic_impact']['gni_npv_7pct_mc']['p10']:.2f}B, "
          f"P90=${payload['economic_impact']['gni_npv_7pct_mc']['p90']:.2f}B)")
    print(f"  Yr-10 GNI / existing resident:   ${payload['economic_impact']['central']['gni_per_existing_resident_aud'][-1]:.2f}/resident")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
