"""
Migration Reform Package Runner (`packages/migration/model.py`)
===============================================================
Follows Run 3 Step 5 end-to-end:
  - Composes ONLY `core/templates/compliance_burden.py` and the general blocks
    `population_flows` (Schedules 2 and 3), `capacity_cap` (Schedule 3's s 85A throttle),
    `capacity_congestion` (congestion from the package's total population change),
    `clause_flows`, `flows_to_gni`, `behavioural_ramp`, `monte_carlo` and `per_clause`, plus the one
    registered clause-saving function (Tier-1 nomination count).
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
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.blocks import AUD_PER_BILLION, CORE_MC_STABILITY_SEEDS  # noqa: E402
from core.blocks.capacity_cap import compute_capacity_cap  # noqa: E402
from core.blocks.capacity_congestion import compute_capacity_congestion  # noqa: E402
from core.blocks.clause_flows import combine_clause_flows  # noqa: E402
from core.blocks.flows_to_gni import compute_flows_to_gni  # noqa: E402
from core.blocks.monte_carlo import run_monte_carlo  # noqa: E402
from core.blocks.per_clause import run_per_clause_loo_cached  # noqa: E402
from core.blocks.population_flows import compute_population_flows  # noqa: E402
from core.blocks.timeline import (  # noqa: E402
    compute_commencement_ramp,
    compute_growth_index,
    compute_in_force_path,
    scale_series,
)
from core.templates.base import CORE_HORIZON_YEARS, CORE_MC_DRAWS, CORE_MC_SEED  # noqa: E402
from core.templates.compliance_burden import run_compliance_burden  # noqa: E402
from packages.migration.config import (  # noqa: E402
    DROPPED_LEGACY_PARAMETERS,
    MECHANISMS,
    load_migration_inputs,
)

# Kept on one line: the frozen recipe-rule test reads this registration line by line.
CLAUSE_SAVING_FUNCS = ("build_clause1_lmt_entities", "unbooked_rebalance_persons")

FLOW_KEYS = ["fiscal_nom_b", "output_b", "labour_b", "own_income_b", "population_delta"]


def build_clause1_lmt_entities(arr_temp_skilled: float, tier1_share: float) -> float:
    """Registered clause-saving helper: count Tier-1 LMT-exempt nominations per year."""
    return arr_temp_skilled * tier1_share


def unbooked_rebalance_persons(persons: float, unbooked_share: float) -> float:
    """Registered clause-saving helper: the part of Schedule 2's rebalance the Budget has not already booked."""
    return persons * unbooked_share


def package_timeline(inputs: dict, horizon: int) -> dict:
    """Financial years and share in force, from the costing and commencement dates (core.blocks.timeline)."""
    pol = inputs["policy"]
    return compute_in_force_path(
        as_of=date.fromisoformat(pol["costing_date"].provenance["iso_date"]),
        commencement=date.fromisoformat(pol["commencement_date"].provenance["iso_date"]),
        horizon_years=horizon,
    )


def schedule2_cohorts(draw: dict[str, float], parent_contribution_aud: float) -> list[dict]:
    """Schedule 2 as signed cohort changes for the general `population_flows` block (no arithmetic here)."""
    return [
        {
            "name": "rebalanced_skilled_arrivals",
            "persons": unbooked_rebalance_persons(draw["skilled_rebalance_delta_persons"], draw["unbooked_skill_shift_share"]),
            "net_fiscal_per_person_aud": draw["net_fiscal_gain_per_rebalanced_skilled_aud"],
            "resident_spillover_per_person_aud": draw["existing_resident_complementarity_per_skilled_aud"],
            "own_income_per_person_aud": draw["newcomer_avg_earnings_skilled_aud"],
            "adds_to_population": True,
        },
        {
            "name": "parent_visa_contribution_payers",
            "persons": draw["parent_visa_count"],
            "net_fiscal_per_person_aud": parent_contribution_aud,
            "adds_to_population": False,
        },
    ]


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
    in_force = package_timeline(inputs, horizon)["in_force"]
    # Behaviour starts at commencement; nothing is booked before it (Gate 11).
    ramp_path = compute_commencement_ramp(ramp_sr, draw["ramp_lr_share"], in_force)
    # Per-person fiscal amounts grow with nominal wages (Budget WPI forecast), not flat.
    wage_index = compute_growth_index(src["wpi_growth"].central, horizon)

    contributions: list[dict[str, list[float]]] = []
    micro: dict[str, float] = {}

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
        c1_priv = scale_series([cb_out["micro_diagnostics"]["private_compliance_saving_b"] for _ in range(horizon)], in_force)
        c1_fiscal = scale_series(scale_series(cb_out["budget_impact"]["central"]["net_fiscal_nom_saving_b"], in_force), wage_index)
        contributions.append({"fiscal_nom_b": c1_fiscal, "output_b": c1_priv})
        micro["lmt_touchpoints_delta"] = cb_out["micro_diagnostics"]["touchpoints_delta"]
        micro["clause1_private_saving_yr1_b"] = c1_priv[0]

    # Schedule 2: Skilled Rebalance & Parent Fiscal Contribution (general population_flows block)
    if c2_unit not in disabled:
        pf = compute_population_flows(
            cohorts=schedule2_cohorts(draw, inputs["policy"]["parent_fiscal_contribution_aud"].central),
            ramp_path=ramp_path,
        )
        contributions.append(
            {
                "fiscal_nom_b": scale_series(pf["fiscal_nom_b"], wage_index),
                "labour_b": pf["resident_spillover_b"],
                "own_income_b": pf["own_income_b"],
                "population_delta": pf["population_delta"],
            }
        )

    # Schedule 3: Formulaic Housing-Capacity Trigger (s 85A). The only provision that cuts
    # non-skilled temporary arrivals: it removes the excess of migration (after the other
    # enabled schedules) over dwelling capacity; the removed arrivals are a cohort with
    # their own fiscal flows. Schedule 2 adds skilled arrivals; it cuts no one by itself.
    if c3_unit not in disabled:
        before_cap = combine_clause_flows(contributions, keys=FLOW_KEYS, horizon=horizon)
        capped = compute_capacity_cap(
            baseline_demand=src["nom_budget_forecast"].central,
            demand_change_path=before_cap["population_delta"],
            capacity=draw["dwelling_capacity_nom"],
            excess_removed_share=inputs["policy"]["capacity_trigger_excess_removed_share"].central,
        )
        throttled = compute_population_flows(
            cohorts=[
                {
                    "name": "throttled_nonskilled_temporary_arrivals",
                    "persons_path": capped["cap_change_path"],
                    "net_fiscal_per_person_aud": -draw["net_fiscal_cost_saved_per_reduced_temp_aud"],
                    "adds_to_population": True,
                }
            ],
            ramp_path=ramp_path,
        )
        contributions.append(
            {"fiscal_nom_b": scale_series(throttled["fiscal_nom_b"], wage_index), "population_delta": throttled["population_delta"]}
        )
        micro["clause3_throttled_persons_steady"] = capped["steady_removed"]

    flows = combine_clause_flows(contributions, keys=FLOW_KEYS, horizon=horizon)

    # Housing congestion is an effect of the package's total population change, whichever
    # schedule causes it; leave-one-out attributes it between schedules.
    cc = compute_capacity_congestion(
        baseline_demand=src["nom_budget_forecast"].central,
        demand_change_path=flows["population_delta"],
        capacity=draw["dwelling_capacity_nom"],
        cost_per_excess_unit_aud=draw["housing_congestion_cost_per_excess_aud"],
    )
    tot = combine_clause_flows([flows, {"output_b": cc["relief_b"]}], keys=FLOW_KEYS, horizon=horizon)
    micro["housing_congestion_relief_steady_b"] = cc["relief_b"][-1]

    ftg = compute_flows_to_gni(
        fiscal_saving_nom_b=tot["fiscal_nom_b"],
        existing_resident_output_delta_b=tot["output_b"],
        labour_supply_delta_b=tot["labour_b"],
        population_delta=tot["population_delta"],
        existing_residents=src["existing_residents"].central,
        newcomer_own_income_b=tot["own_income_b"],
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
    micro["newcomer_own_income_steady_b"] = tot["own_income_b"][-1]
    micro["population_delta_steady_persons"] = tot["population_delta"][-1]
    ftg["micro_diagnostics"] = micro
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
        "net_fiscal_gain_per_rebalanced_skilled_aud": assump["net_fiscal_gain_per_rebalanced_skilled_aud"],
        "net_fiscal_cost_saved_per_reduced_temp_aud": assump["net_fiscal_cost_saved_per_reduced_temp_aud"],
        "parent_visa_count": assump["parent_visa_count"],
        "existing_resident_complementarity_per_skilled_aud": assump["existing_resident_complementarity_per_skilled_aud"],
        "newcomer_avg_earnings_skilled_aud": assump["newcomer_avg_earnings_skilled_aud"],
        "dwelling_capacity_nom": assump["dwelling_capacity_nom"],
        "housing_congestion_cost_per_excess_aud": assump["housing_congestion_cost_per_excess_aud"],
        "ramp_sr_share": assump["ramp_sr_share"],
        "ramp_lr_share": assump["ramp_lr_share"],
        "unbooked_skill_shift_share": assump["unbooked_skill_shift_share"],
    }
    central_draw = {k: b.central for k, b in sampled_bands.items()}
    correlations = {
        ("net_fiscal_gain_per_rebalanced_skilled_aud", "existing_resident_complementarity_per_skilled_aud"): assump[
            "corr_skilled_fiscal_complementarity"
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
        "timeline": package_timeline(inputs, CORE_HORIZON_YEARS),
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
                "item": "unbooked_rebalance_persons (single multiplication of the rebalance by the unbooked share)",
                "reason": "Additionality netting of Schedule 2 against the Budget's Skill-stream measure; one operation, registered.",
                "proposed_general_work": "An additionality option on population_flows cohorts (persons x unbooked share).",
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

    from scripts.bill_parts import annotate_results

    payload = run_migration_package(root=root)
    payload["reconciliation_from_legacy_claims"] = build_reconciliation(payload, load_migration_inputs(root=root))
    return annotate_results(payload, root.joinpath("packages", "migration"), root=root)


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
