"""
Fair Work Reform Package Runner (`packages/fair_work/model.py`)
===============================================================
Composes ONLY `core/templates/entry_barrier.py`, `core/templates/compliance_burden.py`,
`core/blocks/flows_to_gni.py`, `core/blocks/monte_carlo.py`, and
`core/blocks/per_clause.py` plus explicitly registered `CLAUSE_SAVING_FUNCS`.
Single writer of `packages/fair_work/results.json` (`--check`).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.blocks.flows_to_gni import compute_flows_to_gni  # noqa: E402
from core.blocks.monte_carlo import run_monte_carlo  # noqa: E402
from core.blocks.per_clause import run_per_clause_loo_cached  # noqa: E402
from core.templates.base import CORE_HORIZON_YEARS, CORE_MC_DRAWS, CORE_MC_SEED  # noqa: E402
from core.templates.compliance_burden import run_compliance_burden  # noqa: E402
from core.templates.entry_barrier import run_entry_barrier  # noqa: E402
from packages.fair_work.config import MECHANISMS, load_fair_work_inputs  # noqa: E402

CLAUSE_SAVING_FUNCS = ("sum_three_paths", "build_module_cost_paths", "compute_award_base_ex_overlap")


def compute_award_base_ex_overlap(retail_accom_b: float, health_ex_ndis_b: float, state_ea_share: float) -> float:
    """Registered clause-saving helper: federal-award service GVA excluding NDIS and State public-hospital EAs."""
    return retail_accom_b + health_ex_ndis_b * (1.0 - state_ea_share)


def sum_three_paths(a: list[float], b: list[float], c: list[float]) -> list[float]:
    """Registered clause-saving helper: element-wise sum of three annual series."""
    return [x + y + z for x, y, z in zip(a, b, c)]


def build_module_cost_paths(annual_cost_b: float, horizon: int) -> list[float]:
    """Registered clause-saving helper: constant annual fiscal outflow for an optional module."""
    return [-annual_cost_b for _ in range(horizon)]


def evaluate_fair_work_point(
    inputs: dict,
    draw: dict[str, float],
    *,
    disabled_clauses: set[str] | None = None,
) -> dict:
    """Evaluate Ledger A (Fiscal) and Ledger B (Conservative Static Floor) at one draw."""
    disabled = disabled_clauses or set()
    horizon = CORE_HORIZON_YEARS
    convs = inputs["conventions"]
    src = inputs["sourced"]
    disc_rates = (
        convs["oia_r_low"].central,
        convs["oia_r_central"].central,
        convs["oia_r_high"].central,
    )
    zeros = [0.0 for _ in range(horizon)]

    c1_unit = MECHANISMS[0]["clause_unit"]
    c2_unit = MECHANISMS[1]["clause_unit"]
    c3_unit = MECHANISMS[2]["clause_unit"]

    # Schedule 1: Delete 120+ Modern Awards (entry_barrier; strictly excluding NDIS & State public-hospital EAs)
    if c1_unit not in disabled:
        e1_sr = min(draw["fw_service_elast_sr"], draw["fw_service_elast_lr"])
        award_base_b = compute_award_base_ex_overlap(
            src["retail_accom_b"].central,
            src["health_ex_ndis_b"].central,
            draw["fw_public_health_state_ea_share"],
        )
        eb1 = run_entry_barrier(
            {
                "clause_id": MECHANISMS[0]["id"],
                "affected_market_size_b": award_base_b,
                "price_wedge_pct": draw["fw_award_rigidity_wedge_pct"],
                "demand_elasticity_sr": e1_sr,
                "demand_elasticity_lr": draw["fw_service_elast_lr"],
                "rent_share_of_wedge": draw["fw_rent_share_of_wedge"],
                "rent_dissipation_share": draw["fw_rent_dissipation_share"],
                "pass_through_rate": draw["fw_pass_through_rate"],
                "capitalised_licence_value_b": 0.0,
                "binding_price_cap_gap_pct": 0.0,
                "rationing_cost_share": 0.0,
                "direct_budget_cost_b": 0.0,
                "meb_rate": draw["meb_rate"],
            }
        )
        c1_gni = eb1["economic_impact"]["central"]["gni_level_delta_b"]
        c1_fisc = eb1["budget_impact"]["central"]["net_fiscal_nom_saving_b"]
    else:
        c1_gni = zeros
        c1_fisc = zeros

    # Schedule 2: Delete BOOT & Award Compliance (compliance_burden)
    if c2_unit not in disabled:
        cb2 = run_compliance_burden(
            {
                "clause_id": MECHANISMS[1]["id"],
                "affected_entities": draw["fw_award_exposed_employing_firms"],
                "hours_before": draw["fw_compliance_hours_before"],
                "hours_after": draw["fw_compliance_hours_after"],
                "frequency_per_year": 1.0,
                "hourly_wage_aud": src["oia_hourly_wage"].central,
                "touchpoints_before": draw["fw_boot_touchpoints_before"],
                "touchpoints_after": draw["fw_boot_touchpoints_after"],
                "direct_budget_cost_b": -draw["fw_fwc_admin_saving_b"],
                "meb_rate": draw["meb_rate"],
            }
        )
        c2_priv = [cb2["micro_diagnostics"]["private_compliance_saving_b"] for _ in range(horizon)]
        c2_fisc = cb2["budget_impact"]["central"]["net_fiscal_nom_saving_b"]
        c2_tp = cb2["micro_diagnostics"]["touchpoints_delta"]
    else:
        c2_priv = zeros
        c2_fisc = zeros
        c2_tp = 0.0

    # Schedule 3: Formula Severance replacing s 385 (compliance_burden)
    if c3_unit not in disabled:
        cb3 = run_compliance_burden(
            {
                "clause_id": MECHANISMS[2]["id"],
                "affected_entities": draw["fw_s385_annual_disputes"],
                "hours_before": draw["fw_s385_hours_before"],
                "hours_after": draw["fw_s385_hours_after"],
                "frequency_per_year": 1.0,
                "hourly_wage_aud": src["oia_hourly_wage"].central,
                "touchpoints_before": draw["fw_s385_touchpoints_before"],
                "touchpoints_after": draw["fw_s385_touchpoints_after"],
                "direct_budget_cost_b": -draw["fw_s385_tribunal_saving_b"],
                "meb_rate": draw["meb_rate"],
            }
        )
        c3_priv = [cb3["micro_diagnostics"]["private_compliance_saving_b"] for _ in range(horizon)]
        c3_fisc = cb3["budget_impact"]["central"]["net_fiscal_nom_saving_b"]
    else:
        c3_priv = zeros
        c3_fisc = zeros

    total_fisc = sum_three_paths(c1_fisc, c2_fisc, c3_fisc)
    total_priv = sum_three_paths(c1_gni, c2_priv, c3_priv)

    flows_out = compute_flows_to_gni(
        fiscal_saving_nom_b=total_fisc,
        existing_resident_output_delta_b=total_priv,
        labour_supply_delta_b=zeros,
        population_delta=zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=draw["meb_rate"],
        real_borrowing_rate=draw["fw_real_borrowing_rate"],
        offshore_debt_share=draw["fw_offshore_debt_share"],
        discount_rates=disc_rates,
    )
    flows_out["boot_touchpoints_delta"] = c2_tp
    return flows_out


def run_fair_work_package(root: Path = ROOT) -> dict:
    """Build the canonical `packages/fair_work/results.json` dict."""
    inputs = load_fair_work_inputs(root=root)
    src = inputs["sourced"]
    ass = inputs["assumptions"]
    convs = inputs["conventions"]
    disc_rates = (
        convs["oia_r_low"].central,
        convs["oia_r_central"].central,
        convs["oia_r_high"].central,
    )

    sampled_bands = {"meb_rate": src["meb_rate"]}
    for k, b in ass.items():
        if not k.startswith("fw_corr_") and not k.startswith("fw_mod_"):
            sampled_bands[k] = b

    central_draw = {k: b.central for k, b in sampled_bands.items()}
    correlations = {
        ("fw_award_rigidity_wedge_pct", "fw_rent_share_of_wedge"): ass["fw_corr_wedge_rent_share"].central,
    }
    central_eval = evaluate_fair_work_point(inputs, central_draw)

    mc_res = run_monte_carlo(
        sampled_bands,
        lambda d: evaluate_fair_work_point(inputs, d)["economic_impact"]["central"]["npv_real_7pct_b"],
        correlations=correlations,
        draws=CORE_MC_DRAWS,
        seed=CORE_MC_SEED,
        stability_seeds=(CORE_MC_SEED + 1, CORE_MC_SEED + 100),
    )

    def _eval_subset(disabled: set[str]) -> tuple[float, float, list[float]]:
        pt = evaluate_fair_work_point(inputs, central_draw, disabled_clauses=disabled)
        bud = pt["budget_impact"]["central"]["ten_year_net_nom_b"]
        gni = pt["economic_impact"]["central"]["npv_real_7pct_b"]
        sub_mc = run_monte_carlo(
            sampled_bands,
            lambda d: evaluate_fair_work_point(inputs, d, disabled_clauses=disabled)["economic_impact"]["central"]["npv_real_7pct_b"],
            correlations=correlations,
            draws=CORE_MC_DRAWS,
            seed=CORE_MC_SEED,
        )
        return bud, gni, sub_mc["correlated_draws"]

    per_clause = run_per_clause_loo_cached(MECHANISMS, _eval_subset)
    sections_by_unit = {m["clause_unit"]: m["sections"] for m in MECHANISMS}
    for row in per_clause["clauses"]:
        row["sections"] = sections_by_unit[row["clause_unit"]]

    mod_zeros = [0.0 for _ in range(CORE_HORIZON_YEARS)]
    mod_a_eval = compute_flows_to_gni(
        fiscal_saving_nom_b=build_module_cost_paths(ass["fw_mod_a_eitc_supplement_b"].central, CORE_HORIZON_YEARS),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["fw_real_borrowing_rate"].central,
        offshore_debt_share=ass["fw_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )
    mod_b_eval = compute_flows_to_gni(
        fiscal_saving_nom_b=build_module_cost_paths(ass["fw_mod_b_ea_grandfather_cost_b"].central, CORE_HORIZON_YEARS),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["fw_real_borrowing_rate"].central,
        offshore_debt_share=ass["fw_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )

    econ = dict(central_eval["economic_impact"])
    econ["layer_2_label"] = "Conservative 10-year static lower-bound floor (excludes compounding dynamic labour-matching & startup-hiring upside)"
    econ["gni_npv_7pct_mc"] = mc_res["correlated"]
    econ["gni_npv_7pct_mc_uncorrelated"] = mc_res["uncorrelated"]
    econ["uncertainty_by_input"] = mc_res["uncertainty_by_input"]
    econ["seed_stability"] = mc_res["seed_stability"]

    return {
        "schema_version": "run4_federal_package_v1",
        "package_id": "fair_work",
        "statute": "Fair Work Act 2009 (Cth) (Compilation No. 73, C2026C00355)",
        "layer_1_summary": {
            "primary_step": "delete",
            "frontier_thesis": (
                "Deleting 120+ centrally administered Modern Awards and BOOT pre-approval removes binding "
                "labour-scheduling rigidities across $457B of service GVA and redirects IR/HR compliance "
                "talent into dynamic enterprise growth."
            ),
            "layer_2_role": "Conservative 10-year static lower-bound floor only; compounding matching dynamism excluded from NPV.",
        },
        "budget_impact": central_eval["budget_impact"],
        "economic_impact": econ,
        "per_clause": per_clause["clauses"],
        "per_clause_interaction_residual_gni_b": per_clause["interaction_residual_gni_b"],
        "optional_module_ledger": [
            {
                "module_id": "Module A",
                "title": "Targeted Earned Income Tax Credit (EITC) Low-Wage Supplement",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_a_eval["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_a_eval["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Income support for low-wage workers via the tax-transfer system (Kaplow-Shavell).",
            },
            {
                "module_id": "Module B",
                "title": "24-Month Existing Enterprise Agreement Grandfathering",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_b_eval["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_b_eval["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Transitional certainty for incumbent enterprise agreements.",
            },
        ],
        "micro_diagnostics": {
            "boot_touchpoints_delta_per_firm": central_eval["boot_touchpoints_delta"],
        },
        "hand_coded_report": [
            "sum_three_paths: element-wise sum of 3 clause annual flow series.",
            "build_module_cost_paths: constant annual fiscal outflow helper for Optional Module Ledger.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run packages/fair_work/model.py")
    parser.add_argument("--check", action="store_true", help="Verify results.json matches fresh model output")
    args = parser.parse_args()

    out_path = Path(__file__).resolve().parent / "results.json"
    result = run_fair_work_package()
    rendered = json.dumps(result, indent=2) + "\n"

    if args.check:
        if not out_path.exists():
            print(f"[FAIL] Missing {out_path}", file=sys.stderr)
            return 1
        if out_path.read_text(encoding="utf-8") != rendered:
            print(f"[FAIL] {out_path} is stale; re-run python packages/fair_work/model.py", file=sys.stderr)
            return 1
        print(f"OK: {out_path} is fresh.")
        return 0

    out_path.write_text(rendered, encoding="utf-8")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
