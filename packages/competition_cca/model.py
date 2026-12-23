"""
Competition & Consumer Act 2010 Reform Package Runner (`packages/competition_cca/model.py`)
===========================================================================================
Composes ONLY `core/templates/entry_barrier.py`, `core/templates/compliance_burden.py`,
`core/blocks/flows_to_gni.py`, `core/blocks/monte_carlo.py`, and
`core/blocks/per_clause.py` plus explicitly registered `CLAUSE_SAVING_FUNCS`.
Single writer of `packages/competition_cca/results.json` (`--check`).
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
from packages.competition_cca.config import MECHANISMS, load_cca_inputs  # noqa: E402

CLAUSE_SAVING_FUNCS = ("scale_exposed_gva", "build_infra_lead_ramp", "apply_lead_ramp", "build_constant_path", "sum_three_paths", "build_transitional_cost_paths")


def scale_exposed_gva(base_gva_b: float, share: float) -> float:
    """Registered clause-saving helper: scale non-overlapping industry GVA by exposed share."""
    return base_gva_b * share


def build_infra_lead_ramp(lead_years: float, horizon: int) -> list[float]:
    """Registered clause-saving helper: zero output during physical infrastructure lead years, then linear ramp."""
    lead = max(0.0, lead_years)
    rem = max(1.0, float(horizon) - lead)
    weights: list[float] = []
    for t in range(horizon):
        yr = float(t) + 1.0
        if yr <= lead:
            weights.append(0.0)
        else:
            weights.append(min(1.0, (yr - lead) / rem))
    return weights


def apply_lead_ramp(series: list[float], weights: list[float]) -> list[float]:
    """Registered clause-saving helper: scale annual series by physical construction lead-time weights."""
    return [v * w for v, w in zip(series, weights)]


def build_constant_path(annual_value_b: float, horizon: int) -> list[float]:
    """Registered clause-saving helper: constant annual nominal fiscal path across horizon."""
    return [annual_value_b for _ in range(horizon)]


def sum_three_paths(a: list[float], b: list[float], c: list[float]) -> list[float]:
    """Registered clause-saving helper: element-wise sum of three annual series."""
    return [x + y + z for x, y, z in zip(a, b, c)]


def build_transitional_cost_paths(annual_cost_b: float, active_years: float, horizon: int) -> list[float]:
    """Registered clause-saving helper: finite-duration transitional fiscal outflow for a sunsetting Optional Module."""
    limit = int(round(active_years))
    return [-annual_cost_b if t < limit else 0.0 for t in range(horizon)]


def evaluate_cca_point(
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

    # Schedule 1: Repeal Part IVA Mandatory Suspensory Mergers & s 50(3) entrenchment (entry_barrier)
    if c1_unit not in disabled:
        e1_sr = min(draw["cca_merger_elast_sr"], draw["cca_merger_elast_lr"])
        merger_base_b = scale_exposed_gva(
            src["corporate_scale_base_gva_b"].central,
            draw["cca_merger_exposed_gva_share"],
        )
        eb1 = run_entry_barrier(
            {
                "clause_id": MECHANISMS[0]["id"],
                "affected_market_size_b": merger_base_b,
                "price_wedge_pct": draw["cca_merger_wedge_pct"],
                "demand_elasticity_sr": e1_sr,
                "demand_elasticity_lr": draw["cca_merger_elast_lr"],
                "rent_share_of_wedge": draw["cca_rent_share_of_wedge"],
                "rent_dissipation_share": draw["cca_rent_dissipation_share"],
                "pass_through_rate": draw["cca_pass_through_rate"],
                "capitalised_licence_value_b": 0.0,
                "binding_price_cap_gap_pct": 0.0,
                "rationing_cost_share": 0.0,
                "direct_budget_cost_b": 0.0,
                "meb_rate": draw["meb_rate"],
            }
        )
        c1_gni = eb1["economic_impact"]["central"]["gni_level_delta_b"]
        c1_fisc = build_constant_path(draw["cca_part_iva_net_fiscal_saving_b"], horizon)
    else:
        c1_gni = zeros
        c1_fisc = zeros

    # Schedule 2: Repeal Part IIIA National Access Regime (entry_barrier with single infrastructure lead-time ramp)
    if c2_unit not in disabled:
        e2_sr = min(draw["cca_part_iiia_elast_sr"], draw["cca_part_iiia_elast_lr"])
        infra_base_b = scale_exposed_gva(
            src["transport_logistics_gva_b"].central,
            draw["cca_part_iiia_exposed_gva_share"],
        )
        infra_ramp = build_infra_lead_ramp(draw["cca_infra_lead_years"], horizon)
        eb2 = run_entry_barrier(
            {
                "clause_id": MECHANISMS[1]["id"],
                "affected_market_size_b": infra_base_b,
                "price_wedge_pct": draw["cca_part_iiia_holdup_wedge_pct"],
                "demand_elasticity_sr": e2_sr,
                "demand_elasticity_lr": draw["cca_part_iiia_elast_lr"],
                "rent_share_of_wedge": draw["cca_rent_share_of_wedge"],
                "rent_dissipation_share": draw["cca_rent_dissipation_share"],
                "pass_through_rate": draw["cca_pass_through_rate"],
                "capitalised_licence_value_b": 0.0,
                "binding_price_cap_gap_pct": 0.0,
                "rationing_cost_share": 0.0,
                "direct_budget_cost_b": 0.0,
                "meb_rate": draw["meb_rate"],
            }
        )
        c2_gni = apply_lead_ramp(eb2["economic_impact"]["central"]["gni_level_delta_b"], infra_ramp)
        c2_fisc = build_constant_path(draw["cca_part_iiia_admin_saving_b"], horizon)
    else:
        c2_gni = zeros
        c2_fisc = zeros

    # Schedule 3: Repeal Part IVB Mandatory Industry Codes & Part IVBA News Media Code (compliance_burden)
    if c3_unit not in disabled:
        cb3 = run_compliance_burden(
            {
                "clause_id": MECHANISMS[2]["id"],
                "affected_entities": draw["cca_code_exposed_firms"],
                "hours_before": draw["cca_code_hours_before"],
                "hours_after": draw["cca_code_hours_after"],
                "frequency_per_year": 1.0,
                "hourly_wage_aud": src["oia_hourly_wage"].central,
                "touchpoints_before": draw["cca_code_touchpoints_before"],
                "touchpoints_after": draw["cca_code_touchpoints_after"],
                "direct_budget_cost_b": -draw["cca_code_admin_saving_b"],
                "meb_rate": draw["meb_rate"],
            }
        )
        c3_priv = [cb3["micro_diagnostics"]["private_compliance_saving_b"] for _ in range(horizon)]
        c3_fisc = cb3["budget_impact"]["central"]["net_fiscal_nom_saving_b"]
        c3_tp = cb3["micro_diagnostics"]["touchpoints_delta"]
    else:
        c3_priv = zeros
        c3_fisc = zeros
        c3_tp = 0.0

    total_fisc = sum_three_paths(c1_fisc, c2_fisc, c3_fisc)
    total_priv = sum_three_paths(c1_gni, c2_gni, c3_priv)

    flows_out = compute_flows_to_gni(
        fiscal_saving_nom_b=total_fisc,
        existing_resident_output_delta_b=total_priv,
        labour_supply_delta_b=zeros,
        population_delta=zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=draw["meb_rate"],
        real_borrowing_rate=draw["cca_real_borrowing_rate"],
        offshore_debt_share=draw["cca_offshore_debt_share"],
        discount_rates=disc_rates,
    )
    flows_out["code_touchpoints_delta"] = c3_tp
    return flows_out


def run_cca_package(root: Path = ROOT) -> dict:
    """Build the canonical `packages/competition_cca/results.json` dict."""
    inputs = load_cca_inputs(root=root)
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
        if not k.startswith("cca_corr_") and not k.startswith("cca_mod_"):
            sampled_bands[k] = b

    central_draw = {k: b.central for k, b in sampled_bands.items()}
    correlations = {
        ("cca_merger_wedge_pct", "cca_rent_share_of_wedge"): ass["cca_corr_wedge_rent_share"].central,
        ("cca_part_iiia_holdup_wedge_pct", "cca_merger_wedge_pct"): ass["cca_corr_sch1_sch2_wedges"].central,
    }
    central_eval = evaluate_cca_point(inputs, central_draw)

    mc_res = run_monte_carlo(
        sampled_bands,
        lambda d: evaluate_cca_point(inputs, d)["economic_impact"]["central"]["npv_real_7pct_b"],
        correlations=correlations,
        draws=CORE_MC_DRAWS,
        seed=CORE_MC_SEED,
        stability_seeds=(CORE_MC_SEED + 1, CORE_MC_SEED + 100),
    )

    def _eval_subset(disabled: set[str]) -> tuple[float, float, list[float]]:
        pt = evaluate_cca_point(inputs, central_draw, disabled_clauses=disabled)
        bud = pt["budget_impact"]["central"]["ten_year_net_nom_b"]
        gni = pt["economic_impact"]["central"]["npv_real_7pct_b"]
        sub_mc = run_monte_carlo(
            sampled_bands,
            lambda d: evaluate_cca_point(inputs, d, disabled_clauses=disabled)["economic_impact"]["central"]["npv_real_7pct_b"],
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
        fiscal_saving_nom_b=build_transitional_cost_paths(
            ass["cca_mod_a_informal_desk_annual_b"].central,
            ass["cca_mod_a_active_years"].central,
            CORE_HORIZON_YEARS,
        ),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["cca_real_borrowing_rate"].central,
        offshore_debt_share=ass["cca_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )
    mod_b_eval = compute_flows_to_gni(
        fiscal_saving_nom_b=build_transitional_cost_paths(
            ass["cca_mod_b_mediation_voucher_annual_b"].central,
            ass["cca_mod_b_active_years"].central,
            CORE_HORIZON_YEARS,
        ),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["cca_real_borrowing_rate"].central,
        offshore_debt_share=ass["cca_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )

    econ = dict(central_eval["economic_impact"])
    econ["layer_2_label"] = (
        "Conservative 10-year static lower-bound floor (excludes compounding dynamic capital-reallocation, "
        "startup-exit liquidity, and Baumol talent-allocation upside)"
    )
    econ["gni_npv_7pct_mc"] = mc_res["correlated"]
    econ["gni_npv_7pct_mc_uncorrelated"] = mc_res["uncorrelated"]
    econ["uncertainty_by_input"] = mc_res["uncertainty_by_input"]
    econ["seed_stability"] = mc_res["seed_stability"]

    return {
        "schema_version": "run4_federal_package_v1",
        "package_id": "competition_cca",
        "statute": "Competition and Consumer Act 2010 (Cth) (Compilation No. 168, C2026C00486)",
        "layer_1_summary": {
            "primary_step": "delete",
            "frontier_thesis": (
                "Deleting Part IVA mandatory suspensory merger control, Part IIIA forced-access declaration, "
                "and Part IVB/IVBA mandatory B2B codes removes anti-scale gatekeeping across $757.7B of "
                "non-overlapping corporate GVA and $134.6B of Transport & Logistics GVA, restoring ex post "
                "judicial enforcement and redirecting competition-law talent into productive building."
            ),
            "layer_2_role": "Conservative 10-year static lower-bound floor only; compounding capital-reallocation dynamism excluded from NPV.",
        },
        "budget_impact": central_eval["budget_impact"],
        "economic_impact": econ,
        "per_clause": per_clause["clauses"],
        "per_clause_interaction_residual_gni_b": per_clause["interaction_residual_gni_b"],
        "optional_module_ledger": [
            {
                "module_id": "Module A",
                "title": "24-Month Voluntary Informal Merger Clearance Desk (Non-Suspensory)",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_a_eval["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_a_eval["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Transitional upfront comfort for complex cross-border M&A deals while restoring ex post s 50 norms.",
            },
            {
                "module_id": "Module B",
                "title": "18-Month Small-Business Franchise & Agribusiness Mediation Voucher",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_b_eval["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_b_eval["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Adjustment support for small franchisees and growers transitioning from mandatory codes to standard contract law (Kaplow-Shavell).",
            },
        ],
        "micro_diagnostics": {
            "code_touchpoints_delta_per_firm": central_eval["code_touchpoints_delta"],
            "non_overlapping_corporate_gva_b": src["corporate_scale_base_gva_b"].central,
            "non_overlapping_transport_gva_b": src["transport_logistics_gva_b"].central,
            "pc_ncp_benchmark_low_b_per_yr": src["pc_ncp_gdp_low_b"].central,
        },
        "hand_coded_report": [
            "scale_exposed_gva: scales non-overlapping ABS 5204 GVA by exposed sector share.",
            "build_infra_lead_ramp & apply_lead_ramp: enforces zero output during physical port/rail construction lead years before single linear ramp.",
            "build_constant_path: constant annual nominal fiscal path passed once to compute_flows_to_gni (eliminating MEB double-counting).",
            "sum_three_paths: element-wise sum of 3 clause annual flow series.",
            "build_transitional_cost_paths: finite-duration fiscal outflow helper for sunsetting Optional Modules.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run packages/competition_cca/model.py")
    parser.add_argument("--check", action="store_true", help="Verify results.json matches fresh model output")
    args = parser.parse_args()

    out_path = Path(__file__).resolve().parent / "results.json"
    result = run_cca_package()
    rendered = json.dumps(result, indent=2) + "\n"

    if args.check:
        if not out_path.exists():
            print(f"[FAIL] Missing {out_path}", file=sys.stderr)
            return 1
        if out_path.read_text(encoding="utf-8") != rendered:
            print(f"[FAIL] {out_path} is stale; re-run python packages/competition_cca/model.py", file=sys.stderr)
            return 1
        print(f"OK: {out_path} is fresh.")
        return 0

    out_path.write_text(rendered, encoding="utf-8")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
