"""
EPBC & Energy Reform Package Runner (`packages/epbc_energy/model.py`)
=====================================================================
Composes ONLY `core/templates/entry_barrier.py`, `core/templates/compliance_burden.py`,
`core/blocks/flows_to_gni.py`, `core/blocks/monte_carlo.py`, and
`core/blocks/per_clause.py` plus explicitly registered `CLAUSE_SAVING_FUNCS`.
Single writer of `packages/epbc_energy/results.json` (with `--check` freshness mode).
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
from packages.epbc_energy.config import MECHANISMS, load_epbc_inputs  # noqa: E402

CLAUSE_SAVING_FUNCS = ("scale_exposed_gva", "sum_annual_paths", "build_module_cost_paths", "build_nuclear_lead_ramp", "apply_lead_ramp")


def apply_lead_ramp(series: list[float], weights: list[float]) -> list[float]:
    """Registered clause-saving helper: scale annual series by physical construction lead-time weights."""
    return [v * w for v, w in zip(series, weights)]


def build_nuclear_lead_ramp(lead_years: float, horizon: int) -> list[float]:
    """Registered clause-saving helper: zero output during nuclear licensing/construction lead years, then linear ramp."""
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


def scale_exposed_gva(base_gva_b: float, share: float) -> float:
    """Registered clause-saving helper: scale industry GVA by exposed share."""
    return base_gva_b * share


def sum_annual_paths(a: list[float], b: list[float], c: list[float]) -> list[float]:
    """Registered clause-saving helper: element-wise sum of three annual flow paths."""
    return [x + y + z for x, y, z in zip(a, b, c)]


def build_module_cost_paths(annual_cost_b: float, horizon: int) -> list[float]:
    """Registered clause-saving helper: constant annual fiscal outflow for an optional module."""
    return [-annual_cost_b for _ in range(horizon)]


def evaluate_epbc_point(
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

    c1_unit = MECHANISMS[0]["clause_unit"]
    c2_unit = MECHANISMS[1]["clause_unit"]
    c3_unit = MECHANISMS[2]["clause_unit"]

    # Schedule 1: Delete s 140A Nuclear Ban (entry_barrier with realistic construction lead-time ramp_weights)
    if c1_unit not in disabled:
        e1_sr = min(draw["epbc_nuclear_elast_sr"], draw["epbc_nuclear_elast_lr"])
        nuc_ramp = build_nuclear_lead_ramp(draw["epbc_nuclear_construction_lead_years"], horizon)
        eb1 = run_entry_barrier(
            {
                "clause_id": MECHANISMS[0]["id"],
                "affected_market_size_b": src["utilities_gva_b"].central,
                "price_wedge_pct": draw["epbc_s140a_nuclear_price_wedge_pct"],
                "demand_elasticity_sr": e1_sr,
                "demand_elasticity_lr": draw["epbc_nuclear_elast_lr"],
                "rent_share_of_wedge": draw["epbc_rent_share_of_wedge"],
                "rent_dissipation_share": draw["epbc_rent_dissipation_share"],
                "pass_through_rate": draw["epbc_pass_through_rate"],
                "capitalised_licence_value_b": 0.0,
                "binding_price_cap_gap_pct": 0.0,
                "rationing_cost_share": 0.0,
                "direct_budget_cost_b": 0.0,
                "meb_rate": draw["meb_rate"],
                "ramp_weights": nuc_ramp,
            }
        )
        c1_gni = apply_lead_ramp(eb1["economic_impact"]["central"]["gni_level_delta_b"], nuc_ramp)
        c1_fisc = eb1["budget_impact"]["central"]["net_fiscal_nom_saving_b"]
    else:
        c1_gni = [0.0 for _ in range(horizon)]
        c1_fisc = [0.0 for _ in range(horizon)]

    # Schedule 2: Delete Federal Project Veto + 90-day Deemed-Approval Clock (entry_barrier)
    if c2_unit not in disabled:
        e2_sr = min(draw["epbc_project_elast_sr"], draw["epbc_project_elast_lr"])
        exposed_gva_b = scale_exposed_gva(
            src["major_project_base_gva_b"].central,
            draw["epbc_major_project_exposed_gva_share"],
        )
        eb2 = run_entry_barrier(
            {
                "clause_id": MECHANISMS[1]["id"],
                "affected_market_size_b": exposed_gva_b,
                "price_wedge_pct": draw["epbc_approval_delay_wedge_pct"],
                "demand_elasticity_sr": e2_sr,
                "demand_elasticity_lr": draw["epbc_project_elast_lr"],
                "rent_share_of_wedge": draw["epbc_rent_share_of_wedge"],
                "rent_dissipation_share": draw["epbc_rent_dissipation_share"],
                "pass_through_rate": draw["epbc_pass_through_rate"],
                "capitalised_licence_value_b": 0.0,
                "binding_price_cap_gap_pct": 0.0,
                "rationing_cost_share": 0.0,
                "direct_budget_cost_b": 0.0,
                "meb_rate": draw["meb_rate"],
            }
        )
        c2_gni = eb2["economic_impact"]["central"]["gni_level_delta_b"]
        c2_fisc = eb2["budget_impact"]["central"]["net_fiscal_nom_saving_b"]
    else:
        c2_gni = [0.0 for _ in range(horizon)]
        c2_fisc = [0.0 for _ in range(horizon)]

    # Schedule 3: Single-Touch State Accreditation (compliance_burden)
    if c3_unit not in disabled:
        cb3 = run_compliance_burden(
            {
                "clause_id": MECHANISMS[2]["id"],
                "affected_entities": draw["epbc_annual_active_referrals"],
                "hours_before": draw["epbc_compliance_hours_before"],
                "hours_after": draw["epbc_compliance_hours_after"],
                "frequency_per_year": 1.0,
                "hourly_wage_aud": src["oia_hourly_wage"].central,
                "touchpoints_before": draw["epbc_touchpoints_before"],
                "touchpoints_after": draw["epbc_touchpoints_after"],
                "direct_budget_cost_b": -draw["epbc_fed_admin_saving_b"],
                "meb_rate": draw["meb_rate"],
            }
        )
        c3_priv = [cb3["micro_diagnostics"]["private_compliance_saving_b"] for _ in range(horizon)]
        c3_fisc = cb3["budget_impact"]["central"]["net_fiscal_nom_saving_b"]
        c3_tp_delta = cb3["micro_diagnostics"]["touchpoints_delta"]
    else:
        c3_priv = [0.0 for _ in range(horizon)]
        c3_fisc = [0.0 for _ in range(horizon)]
        c3_tp_delta = 0.0

    total_fisc_nom = sum_annual_paths(c1_fisc, c2_fisc, c3_fisc)
    total_priv_gni = sum_annual_paths(c1_gni, c2_gni, c3_priv)

    zeros = [0.0 for _ in range(horizon)]
    flows_out = compute_flows_to_gni(
        fiscal_saving_nom_b=total_fisc_nom,
        existing_resident_output_delta_b=total_priv_gni,
        labour_supply_delta_b=zeros,
        population_delta=zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=draw["meb_rate"],
        real_borrowing_rate=draw["epbc_real_borrowing_rate"],
        offshore_debt_share=draw["epbc_offshore_debt_share"],
        discount_rates=disc_rates,
    )
    flows_out["touchpoints_delta"] = c3_tp_delta
    return flows_out


def run_epbc_package(root: Path = ROOT) -> dict:
    """Build the canonical `packages/epbc_energy/results.json` dict."""
    inputs = load_epbc_inputs(root=root)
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
        if not k.startswith("epbc_corr_") and not k.startswith("epbc_mod_"):
            sampled_bands[k] = b

    central_draw = {k: b.central for k, b in sampled_bands.items()}
    correlations = {
        ("epbc_s140a_nuclear_price_wedge_pct", "epbc_approval_delay_wedge_pct"): ass["epbc_corr_nuclear_delay_wedges"].central,
        ("epbc_rent_share_of_wedge", "epbc_rent_dissipation_share"): ass["epbc_corr_rent_share_dissipation"].central,
    }
    central_eval = evaluate_epbc_point(inputs, central_draw)

    mc_res = run_monte_carlo(
        sampled_bands,
        lambda d: evaluate_epbc_point(inputs, d)["economic_impact"]["central"]["npv_real_7pct_b"],
        correlations=correlations,
        draws=CORE_MC_DRAWS,
        seed=CORE_MC_SEED,
        stability_seeds=(CORE_MC_SEED + 1, CORE_MC_SEED + 100),
    )

    def _eval_subset(disabled: set[str]) -> tuple[float, float, list[float]]:
        pt = evaluate_epbc_point(inputs, central_draw, disabled_clauses=disabled)
        bud = pt["budget_impact"]["central"]["ten_year_net_nom_b"]
        gni = pt["economic_impact"]["central"]["npv_real_7pct_b"]
        sub_mc = run_monte_carlo(
            sampled_bands,
            lambda d: evaluate_epbc_point(inputs, d, disabled_clauses=disabled)["economic_impact"]["central"]["npv_real_7pct_b"],
            correlations=correlations,
            draws=CORE_MC_DRAWS,
            seed=CORE_MC_SEED,
        )
        return bud, gni, sub_mc["correlated_draws"]

    per_clause = run_per_clause_loo_cached(MECHANISMS, _eval_subset)
    sections_by_unit = {m["clause_unit"]: m["sections"] for m in MECHANISMS}
    for row in per_clause["clauses"]:
        row["sections"] = sections_by_unit[row["clause_unit"]]

    # Optional Module Ledger (off by default in Main Maximal Bill)
    mod_zeros = [0.0 for _ in range(CORE_HORIZON_YEARS)]
    mod_a_eval = compute_flows_to_gni(
        fiscal_saving_nom_b=build_module_cost_paths(ass["epbc_mod_a_offset_fund_b"].central, CORE_HORIZON_YEARS),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["epbc_real_borrowing_rate"].central,
        offshore_debt_share=ass["epbc_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )
    mod_b_eval = compute_flows_to_gni(
        fiscal_saving_nom_b=build_module_cost_paths(ass["epbc_mod_b_arpansa_b"].central, CORE_HORIZON_YEARS),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["epbc_real_borrowing_rate"].central,
        offshore_debt_share=ass["epbc_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )

    econ = dict(central_eval["economic_impact"])
    econ["layer_2_label"] = "Conservative 10-year static lower-bound floor (excludes compounding frontier-growth & Baumol talent-allocation upside)"
    econ["gni_npv_7pct_mc"] = mc_res["correlated"]
    econ["gni_npv_7pct_mc_uncorrelated"] = mc_res["uncorrelated"]
    econ["uncertainty_by_input"] = mc_res["uncertainty_by_input"]
    econ["seed_stability"] = mc_res["seed_stability"]

    return {
        "schema_version": "run4_federal_package_v1",
        "package_id": "epbc_energy",
        "statute": "Environment Protection and Biodiversity Conservation Act 1999 (Cth)",
        "layer_1_summary": {
            "primary_step": "delete",
            "frontier_thesis": (
                "Deleting s 140A civil nuclear prohibition and federal project vetoes removes binding "
                "barriers to firm zero-emissions energy and physical building, unlocking capital magnetism "
                "and redirecting engineering talent from EIS compliance to frontier construction."
            ),
            "layer_2_role": "Conservative 10-year static lower-bound floor only; compounding dynamism excluded from NPV.",
        },
        "budget_impact": central_eval["budget_impact"],
        "economic_impact": econ,
        "per_clause": per_clause["clauses"],
        "per_clause_interaction_residual_gni_b": per_clause["interaction_residual_gni_b"],
        "optional_module_ledger": [
            {
                "module_id": "Module A",
                "title": "Voluntary High-Conservation Landholder Biodiversity Offset Fund",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_a_eval["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_a_eval["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Targeted ecological compensation for high-conservation-value landholders.",
            },
            {
                "module_id": "Module B",
                "title": "Expanded ARPANSA Civil Nuclear Safety & Waste Licensing Capacity",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_b_eval["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_b_eval["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Institutional safety-licensing readiness following s 140A repeal.",
            },
        ],
        "micro_diagnostics": {
            "touchpoints_delta_per_referral": central_eval["touchpoints_delta"],
        },
        "hand_coded_report": [
            "scale_exposed_gva: trivial GVA x exposed_share scaling (registered CLAUSE_SAVING_FUNCS).",
            "sum_annual_paths: element-wise sum of 3 clause annual flow lists.",
            "build_module_cost_paths: constant annual fiscal outflow helper for Optional Module Ledger.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run packages/epbc_energy/model.py")
    parser.add_argument("--check", action="store_true", help="Verify results.json matches fresh model output")
    args = parser.parse_args()

    out_path = Path(__file__).resolve().parent / "results.json"
    result = run_epbc_package()
    rendered = json.dumps(result, indent=2) + "\n"

    if args.check:
        if not out_path.exists():
            print(f"[FAIL] Missing {out_path}", file=sys.stderr)
            return 1
        if out_path.read_text(encoding="utf-8") != rendered:
            print(f"[FAIL] {out_path} is stale; re-run python packages/epbc_energy/model.py", file=sys.stderr)
            return 1
        print(f"OK: {out_path} is fresh.")
        return 0

    out_path.write_text(rendered, encoding="utf-8")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
