"""
Tax & Capital Reform Package Runner (`packages/tax_capital/model.py`)
=====================================================================
Composes ONLY `core/templates/tax_change.py`, `core/blocks/flows_to_gni.py`,
`core/blocks/monte_carlo.py`, and `core/blocks/per_clause.py` plus explicitly
registered `CLAUSE_SAVING_FUNCS`. Single writer of `results.json` (`--check`).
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
from core.templates.tax_change import run_tax_change  # noqa: E402
from packages.tax_capital.config import MECHANISMS, load_tax_capital_inputs  # noqa: E402

CLAUSE_SAVING_FUNCS = ("scale_base", "sum_three_paths", "build_module_cost_paths", "extract_dwl_plus_compliance", "apply_imputation_clawback")


def apply_imputation_clawback(gross_fisc_series: list[float], clawback_share: float) -> list[float]:
    """Registered clause-saving helper: reduce gross company-tax revenue loss by domestic dividend-imputation top-up tax."""
    factor = 1.0 - clawback_share
    return [v * factor for v in gross_fisc_series]


def scale_base(base_b: float, share: float) -> float:
    """Registered clause-saving helper: scale corporate base by expensing-eligible share."""
    return base_b * share


def sum_three_paths(a: list[float], b: list[float], c: list[float]) -> list[float]:
    """Registered clause-saving helper: element-wise sum of three annual series."""
    return [x + y + z for x, y, z in zip(a, b, c)]


def build_module_cost_paths(annual_cost_b: float, horizon: int) -> list[float]:
    """Registered clause-saving helper: constant annual fiscal outflow for an optional module."""
    return [-annual_cost_b for _ in range(horizon)]


def extract_dwl_plus_compliance(tax_out: dict, extra_saving_b: float) -> list[float]:
    """Registered clause-saving helper: private real efficiency delta from tax_change + compliance saving."""
    return [g + extra_saving_b for g in tax_out["economic_impact"]["central"]["gni_level_delta_b"]]


def evaluate_tax_capital_point(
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

    # Schedule 1: Flat 20% Corporate Rate (30% -> 20%)
    if c1_unit not in disabled:
        e1_sr = min(draw["tax_corp_capital_elast_sr"], draw["tax_corp_capital_elast_lr"])
        t1 = run_tax_change(
            {
                "clause_id": MECHANISMS[0]["id"],
                "tax_base_b": src["company_tax_base_b"].central,
                "tax_rate_change_pct": draw["tax_corp_rate_change_pct"],
                "existing_tax_rate_pct": convs["stat_corp_rate"].central,
                "demand_elasticity_sr": e1_sr,
                "demand_elasticity_lr": draw["tax_corp_capital_elast_lr"],
                "supply_elasticity": draw["tax_corp_supply_elast"],
                "admin_compliance_cost_b": 0.0,
                "meb_rate": draw["meb_rate"],
                "is_intermediate_input_tax": True,
            }
        )
        c1_fisc = apply_imputation_clawback(
            t1["budget_impact"]["central"]["net_fiscal_nom_saving_b"],
            draw["tax_domestic_franking_clawback_share"],
        )
        c1_eff = extract_dwl_plus_compliance(t1, 0.0)
    else:
        c1_fisc = zeros
        c1_eff = zeros

    # Schedule 2: Permanent 100% Expensing (Div 40)
    if c2_unit not in disabled:
        e2_sr = min(draw["tax_corp_capital_elast_sr"], draw["tax_corp_capital_elast_lr"])
        exp_base_b = scale_base(src["company_tax_base_b"].central, draw["tax_expensing_eligible_base_share"])
        t2 = run_tax_change(
            {
                "clause_id": MECHANISMS[1]["id"],
                "tax_base_b": exp_base_b,
                "tax_rate_change_pct": draw["tax_expensing_emtr_reduction_pct"],
                "existing_tax_rate_pct": draw["tax_expensing_existing_emtr_pct"],
                "demand_elasticity_sr": e2_sr,
                "demand_elasticity_lr": draw["tax_corp_capital_elast_lr"],
                "supply_elasticity": draw["tax_corp_supply_elast"],
                "admin_compliance_cost_b": 0.0,
                "meb_rate": draw["meb_rate"],
                "is_intermediate_input_tax": True,
            }
        )
        c2_fisc = t2["budget_impact"]["central"]["net_fiscal_nom_saving_b"]
        c2_eff = extract_dwl_plus_compliance(t2, draw["tax_div40_compliance_saving_b"])
    else:
        c2_fisc = zeros
        c2_eff = zeros

    # Schedule 3: Broad Consumption Tax Switch (10% -> 15%)
    if c3_unit not in disabled:
        e3_sr = min(draw["tax_cons_elast_sr"], draw["tax_cons_elast_lr"])
        t3 = run_tax_change(
            {
                "clause_id": MECHANISMS[2]["id"],
                "tax_base_b": src["gst_base_b"].central,
                "tax_rate_change_pct": draw["tax_consumption_rate_hike_pct"],
                "existing_tax_rate_pct": draw["tax_gst_existing_rate_pct"],
                "demand_elasticity_sr": e3_sr,
                "demand_elasticity_lr": draw["tax_cons_elast_lr"],
                "supply_elasticity": draw["tax_cons_supply_elast"],
                "admin_compliance_cost_b": 0.0,
                "meb_rate": draw["meb_rate"],
                "is_intermediate_input_tax": False,
            }
        )
        c3_fisc = t3["budget_impact"]["central"]["net_fiscal_nom_saving_b"]
        c3_eff = extract_dwl_plus_compliance(t3, 0.0)
    else:
        c3_fisc = zeros
        c3_eff = zeros

    total_fisc = sum_three_paths(c1_fisc, c2_fisc, c3_fisc)
    total_eff = sum_three_paths(c1_eff, c2_eff, c3_eff)

    return compute_flows_to_gni(
        fiscal_saving_nom_b=total_fisc,
        existing_resident_output_delta_b=total_eff,
        labour_supply_delta_b=zeros,
        population_delta=zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=draw["meb_rate"],
        real_borrowing_rate=draw["tax_real_borrowing_rate"],
        offshore_debt_share=draw["tax_offshore_debt_share"],
        discount_rates=disc_rates,
    )


def run_tax_capital_package(root: Path = ROOT) -> dict:
    """Build the canonical `packages/tax_capital/results.json` dict."""
    inputs = load_tax_capital_inputs(root=root)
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
        if not k.startswith("tax_corr_") and not k.startswith("tax_mod_"):
            sampled_bands[k] = b

    central_draw = {k: b.central for k, b in sampled_bands.items()}
    correlations = {
        ("tax_corp_capital_elast_lr", "tax_cons_elast_lr"): ass["tax_corr_corp_cons_elast"].central,
    }
    central_eval = evaluate_tax_capital_point(inputs, central_draw)

    mc_res = run_monte_carlo(
        sampled_bands,
        lambda d: evaluate_tax_capital_point(inputs, d)["economic_impact"]["central"]["npv_real_7pct_b"],
        correlations=correlations,
        draws=CORE_MC_DRAWS,
        seed=CORE_MC_SEED,
        stability_seeds=(CORE_MC_SEED + 1, CORE_MC_SEED + 100),
    )

    def _eval_subset(disabled: set[str]) -> tuple[float, float, list[float]]:
        pt = evaluate_tax_capital_point(inputs, central_draw, disabled_clauses=disabled)
        bud = pt["budget_impact"]["central"]["ten_year_net_nom_b"]
        gni = pt["economic_impact"]["central"]["npv_real_7pct_b"]
        sub_mc = run_monte_carlo(
            sampled_bands,
            lambda d: evaluate_tax_capital_point(inputs, d, disabled_clauses=disabled)["economic_impact"]["central"]["npv_real_7pct_b"],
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
        fiscal_saving_nom_b=build_module_cost_paths(ass["tax_mod_a_low_income_comp_b"].central, CORE_HORIZON_YEARS),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["tax_real_borrowing_rate"].central,
        offshore_debt_share=ass["tax_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )
    mod_b_eval = compute_flows_to_gni(
        fiscal_saving_nom_b=build_module_cost_paths(ass["tax_mod_b_phase_delay_cost_b"].central, CORE_HORIZON_YEARS),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["tax_real_borrowing_rate"].central,
        offshore_debt_share=ass["tax_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )

    econ = dict(central_eval["economic_impact"])
    econ["layer_2_label"] = "Conservative 10-year static lower-bound floor (excludes compounding capital-deepening & frontier-investment upside)"
    econ["gni_npv_7pct_mc"] = mc_res["correlated"]
    econ["gni_npv_7pct_mc_uncorrelated"] = mc_res["uncorrelated"]
    econ["uncertainty_by_input"] = mc_res["uncertainty_by_input"]
    econ["seed_stability"] = mc_res["seed_stability"]

    return {
        "schema_version": "run4_federal_package_v1",
        "package_id": "tax_capital",
        "statute": "Income Tax Assessment Act 1997 (Cth) & Income Tax Rates Act 1986 (Cth)",
        "layer_1_summary": {
            "primary_step": "delete",
            "frontier_thesis": (
                "Deleting the anti-scaling two-tier company tax cliff (s 23AA) and Division 40 depreciation "
                "wedges while shifting revenue from mobile corporate capital (30% -> 20%) onto broad final "
                "consumption restores capital magnetism and Diamond-Mirrlees production efficiency."
            ),
            "layer_2_role": "Conservative 10-year static lower-bound floor only; compounding capital-deepening excluded from NPV.",
        },
        "budget_impact": central_eval["budget_impact"],
        "economic_impact": econ,
        "per_clause": per_clause["clauses"],
        "per_clause_interaction_residual_gni_b": per_clause["interaction_residual_gni_b"],
        "optional_module_ledger": [
            {
                "module_id": "Module A",
                "title": "Automatic Low-Income Household Consumption Compensation Top-Up",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_a_eval["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_a_eval["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Distributional protection for low-income households under Schedule 3 consumption switch.",
            },
            {
                "module_id": "Module B",
                "title": "3-Year Phased Corporate Rate Transition Schedule",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_b_eval["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_b_eval["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Smoothed cash-flow adjustment for Commonwealth Budget forward estimates.",
            },
        ],
        "hand_coded_report": [
            "scale_base: scales corporate tax base by expensing-eligible share.",
            "sum_three_paths: element-wise sum of 3 clause annual flow series.",
            "extract_dwl_plus_compliance: maps tax_change DWL delta + compliance saving into private real efficiency flow.",
            "build_module_cost_paths: constant annual fiscal outflow helper for Optional Module Ledger.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run packages/tax_capital/model.py")
    parser.add_argument("--check", action="store_true", help="Verify results.json matches fresh model output")
    args = parser.parse_args()

    out_path = Path(__file__).resolve().parent / "results.json"
    result = run_tax_capital_package()
    rendered = json.dumps(result, indent=2) + "\n"

    if args.check:
        if not out_path.exists():
            print(f"[FAIL] Missing {out_path}", file=sys.stderr)
            return 1
        if out_path.read_text(encoding="utf-8") != rendered:
            print(f"[FAIL] {out_path} is stale; re-run python packages/tax_capital/model.py", file=sys.stderr)
            return 1
        print(f"OK: {out_path} is fresh.")
        return 0

    out_path.write_text(rendered, encoding="utf-8")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
