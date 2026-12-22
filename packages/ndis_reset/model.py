"""
NDIS Delete/Reset Package Runner (`packages/ndis_reset/model.py`)
=================================================================
Composes ONLY `core/templates/entry_barrier.py`, `core/templates/compliance_burden.py`,
`core/blocks/behavioural_ramp.py`, `core/blocks/flows_to_gni.py`,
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

from core.blocks.behavioural_ramp import compute_behavioural_ramp  # noqa: E402
from core.blocks.flows_to_gni import compute_flows_to_gni  # noqa: E402
from core.blocks.monte_carlo import run_monte_carlo  # noqa: E402
from core.blocks.per_clause import run_per_clause_loo_cached  # noqa: E402
from core.templates.base import CORE_HORIZON_YEARS, CORE_MC_DRAWS, CORE_MC_SEED  # noqa: E402
from core.templates.compliance_burden import run_compliance_burden  # noqa: E402
from core.templates.entry_barrier import run_entry_barrier  # noqa: E402
from packages.ndis_reset.config import MECHANISMS, load_ndis_reset_inputs  # noqa: E402

CLAUSE_SAVING_FUNCS = ("build_sch1_paths", "build_sch2_intermediary_and_market", "build_sch3_sil_paths", "sum_three_paths", "build_module_cost_paths")


def build_sch1_paths(
    non_sil_b: float,
    reset_share: float,
    spillover_share: float,
    carer_loss_share: float,
    ramp_path: list[float],
) -> tuple[list[float], list[float]]:
    """Registered clause-saving helper: net fiscal saving & informal-carer GNI offset for Schedule 1."""
    gross = non_sil_b * reset_share
    net_fisc = gross * (1.0 - spillover_share)
    carer_loss = -gross * carer_loss_share
    return [net_fisc * w for w in ramp_path], [carer_loss * w for w in ramp_path]


def build_sch2_intermediary_and_market(
    non_sil_ex_interm_b: float,
    reset_share: float,
    intermediary_b: float,
    intermediary_del_share: float,
    ramp_path: list[float],
) -> tuple[float, list[float]]:
    """Registered clause-saving helper: remaining non-SIL voucher market size (ex-intermediaries) + zero-spillover intermediary saving."""
    rem_non_sil_b = max(0.0, non_sil_ex_interm_b * (1.0 - reset_share))
    interm_fisc = intermediary_b * intermediary_del_share
    return rem_non_sil_b, [interm_fisc * w for w in ramp_path]


def build_sch3_sil_paths(
    sil_b: float,
    tender_saving_share: float,
    sil_spillover_share: float,
    art_fisc: list[float],
    ramp_path: list[float],
) -> list[float]:
    """Registered clause-saving helper: net fiscal saving from competitive SIL block tenders + ART admin."""
    net_sil = sil_b * tender_saving_share * (1.0 - sil_spillover_share)
    return [net_sil * w + a for w, a in zip(ramp_path, art_fisc)]


def sum_three_paths(a: list[float], b: list[float], c: list[float]) -> list[float]:
    """Registered clause-saving helper: element-wise sum of three annual series."""
    return [x + y + z for x, y, z in zip(a, b, c)]


def build_module_cost_paths(annual_cost_b: float, horizon: int) -> list[float]:
    """Registered clause-saving helper: constant annual fiscal outflow for an optional module."""
    return [-annual_cost_b for _ in range(horizon)]


def evaluate_ndis_reset_point(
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

    ramp_sr = min(draw["ndis_r_ramp_sr"], draw["ndis_r_ramp_lr"])
    ramp_path = compute_behavioural_ramp(ramp_sr, draw["ndis_r_ramp_lr"], horizon)

    c1_unit = MECHANISMS[0]["clause_unit"]
    c2_unit = MECHANISMS[1]["clause_unit"]
    c3_unit = MECHANISMS[2]["clause_unit"]

    # Schedule 1: Hard catastrophic-only cap (strictly ex-intermediaries to prevent Sch 2 double-counting)
    if c1_unit not in disabled:
        c1_fisc, c1_carer = build_sch1_paths(
            src["non_sil_ex_intermediary_b"].central,
            draw["ndis_r_sch1_non_sil_reset_share"],
            draw["ndis_r_sch1_state_spillover_share"],
            draw["ndis_r_sch1_carer_exit_loss_share"],
            ramp_path,
        )
        eff_reset_share = draw["ndis_r_sch1_non_sil_reset_share"]
    else:
        c1_fisc = zeros
        c1_carer = zeros
        eff_reset_share = 0.0

    # Schedule 2: Delete s 45C price guide + s 43 intermediaries + deregulated cash vouchers
    if c2_unit not in disabled:
        rem_non_sil_b, c2_fisc = build_sch2_intermediary_and_market(
            src["non_sil_ex_intermediary_b"].central,
            eff_reset_share,
            src["intermediary_spend_b"].central,
            draw["ndis_r_sch2_intermediary_delete_share"],
            ramp_path,
        )
        e2_sr = min(draw["ndis_r_sch2_elast_sr"], draw["ndis_r_sch2_elast_lr"])
        eb2 = run_entry_barrier(
            {
                "clause_id": MECHANISMS[1]["id"],
                "affected_market_size_b": rem_non_sil_b,
                "price_wedge_pct": draw["ndis_r_sch2_voucher_price_wedge_pct"],
                "demand_elasticity_sr": e2_sr,
                "demand_elasticity_lr": draw["ndis_r_sch2_elast_lr"],
                "rent_share_of_wedge": draw["ndis_r_sch2_rent_share"],
                "rent_dissipation_share": draw["ndis_r_sch2_rent_dissip"],
                "pass_through_rate": draw["ndis_r_sch2_pass_through"],
                "capitalised_licence_value_b": 0.0,
                "binding_price_cap_gap_pct": 0.0,
                "rationing_cost_share": 0.0,
                "direct_budget_cost_b": 0.0,
                "meb_rate": draw["meb_rate"],
            }
        )
        c2_priv = eb2["economic_impact"]["central"]["gni_level_delta_b"]
    else:
        c2_fisc = zeros
        c2_priv = zeros

    # Schedule 3: Competitive regional SIL block tenders + formula ART cap
    if c3_unit not in disabled:
        cb3 = run_compliance_burden(
            {
                "clause_id": MECHANISMS[2]["id"],
                "affected_entities": src["art_ndis_lodgements"].central,
                "hours_before": draw["ndis_r_art_hours_before"],
                "hours_after": draw["ndis_r_art_hours_after"],
                "frequency_per_year": 1.0,
                "hourly_wage_aud": src["oia_hourly_wage"].central,
                "touchpoints_before": draw["ndis_r_art_tp_before"],
                "touchpoints_after": draw["ndis_r_art_tp_after"],
                "direct_budget_cost_b": -draw["ndis_r_art_admin_saving_b"],
                "meb_rate": draw["meb_rate"],
            }
        )
        c3_fisc = build_sch3_sil_paths(
            src["sil_payments_b"].central,
            draw["ndis_r_sch3_sil_tender_saving_share"],
            draw["ndis_r_sch3_sil_spillover_share"],
            cb3["budget_impact"]["central"]["net_fiscal_nom_saving_b"],
            ramp_path,
        )
        c3_priv = [cb3["micro_diagnostics"]["private_compliance_saving_b"] for _ in range(horizon)]
        c3_tp = cb3["micro_diagnostics"]["touchpoints_delta"]
    else:
        c3_fisc = zeros
        c3_priv = zeros
        c3_tp = 0.0

    total_fisc = sum_three_paths(c1_fisc, c2_fisc, c3_fisc)
    total_priv = sum_three_paths(zeros, c2_priv, c3_priv)

    flows_out = compute_flows_to_gni(
        fiscal_saving_nom_b=total_fisc,
        existing_resident_output_delta_b=total_priv,
        labour_supply_delta_b=c1_carer,
        population_delta=zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=draw["meb_rate"],
        real_borrowing_rate=draw["ndis_r_real_borrowing_rate"],
        offshore_debt_share=draw["ndis_r_offshore_debt_share"],
        discount_rates=disc_rates,
    )
    flows_out["art_touchpoints_delta"] = c3_tp
    return flows_out


def run_ndis_reset_package(root: Path = ROOT) -> dict:
    """Build the canonical `packages/ndis_reset/results.json` dict."""
    inputs = load_ndis_reset_inputs(root=root)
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
        if not k.startswith("ndis_r_corr_") and not k.startswith("ndis_r_mod_"):
            sampled_bands[k] = b

    central_draw = {k: b.central for k, b in sampled_bands.items()}
    correlations = {
        ("ndis_r_sch1_state_spillover_share", "ndis_r_sch1_carer_exit_loss_share"): ass["ndis_r_corr_spillover_carer"].central,
    }
    central_eval = evaluate_ndis_reset_point(inputs, central_draw)

    mc_res = run_monte_carlo(
        sampled_bands,
        lambda d: evaluate_ndis_reset_point(inputs, d)["economic_impact"]["central"]["npv_real_7pct_b"],
        correlations=correlations,
        draws=CORE_MC_DRAWS,
        seed=CORE_MC_SEED,
        stability_seeds=(CORE_MC_SEED + 1, CORE_MC_SEED + 100),
    )

    def _eval_subset(disabled: set[str]) -> tuple[float, float, list[float]]:
        pt = evaluate_ndis_reset_point(inputs, central_draw, disabled_clauses=disabled)
        bud = pt["budget_impact"]["central"]["ten_year_net_nom_b"]
        gni = pt["economic_impact"]["central"]["npv_real_7pct_b"]
        sub_mc = run_monte_carlo(
            sampled_bands,
            lambda d: evaluate_ndis_reset_point(inputs, d, disabled_clauses=disabled)["economic_impact"]["central"]["npv_real_7pct_b"],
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
    mod_a = compute_flows_to_gni(
        fiscal_saving_nom_b=build_module_cost_paths(ass["ndis_r_mod_a_low_inc_exempt_b"].central, CORE_HORIZON_YEARS),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["ndis_r_real_borrowing_rate"].central,
        offshore_debt_share=ass["ndis_r_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )
    mod_b = compute_flows_to_gni(
        fiscal_saving_nom_b=build_module_cost_paths(ass["ndis_r_mod_b_state_transition_b"].central, CORE_HORIZON_YEARS),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["ndis_r_real_borrowing_rate"].central,
        offshore_debt_share=ass["ndis_r_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )
    mod_c = compute_flows_to_gni(
        fiscal_saving_nom_b=build_module_cost_paths(ass["ndis_r_mod_c_sil_safety_art_b"].central, CORE_HORIZON_YEARS),
        existing_resident_output_delta_b=mod_zeros,
        labour_supply_delta_b=mod_zeros,
        population_delta=mod_zeros,
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=src["meb_rate"].central,
        real_borrowing_rate=ass["ndis_r_real_borrowing_rate"].central,
        offshore_debt_share=ass["ndis_r_offshore_debt_share"].central,
        discount_rates=disc_rates,
    )

    econ = dict(central_eval["economic_impact"])
    econ["layer_2_label"] = "Conservative 10-year static lower-bound floor (excludes Baumol talent-reallocation & cultural-norm upside)"
    econ["gni_npv_7pct_mc"] = mc_res["correlated"]
    econ["gni_npv_7pct_mc_uncorrelated"] = mc_res["uncorrelated"]
    econ["uncertainty_by_input"] = mc_res["uncertainty_by_input"]
    econ["seed_stability"] = mc_res["seed_stability"]

    return {
        "schema_version": "run4_federal_package_v1",
        "package_id": "ndis_reset",
        "statute": "National Disability Insurance Scheme Act 2013 (Cth) (Compilation No. 30, C2026C00517)",
        "historical_counterfactual": {
            "pre_ndis_2011_combined_spend_b": src["pc_2011_pre_ndis_total_b"].central,
            "current_fy26_payments_b": src["total_payments_b"].central,
            "source_id": "pc_disability_care_support_2011_overview",
        },
        "layer_1_summary": {
            "primary_step": "delete",
            "frontier_thesis": (
                "Deleting the uncapped federal entitlement, administrative price guide (s 45C), and "
                "$1.90B/yr intermediary layer halts Baumol talent drain into billing arbitrage and "
                "replaces a $56B->$80B/yr bureaucracy with a hard-capped catastrophic floor + dynamic voucher market."
            ),
            "layer_2_role": "Conservative 10-year static lower-bound floor only; Baumol talent reallocation excluded from NPV.",
        },
        "budget_impact": central_eval["budget_impact"],
        "economic_impact": econ,
        "per_clause": per_clause["clauses"],
        "per_clause_interaction_residual_gni_b": per_clause["interaction_residual_gni_b"],
        "optional_module_ledger": [
            {
                "module_id": "Module A",
                "title": "Low-Income (<$165k) & DSP Hard-Cap Voucher Top-Up Shield",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_a["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_a["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Distributional voucher top-up shield for lower-income and DSP households under the Schedule 1 hard cap.",
            },
            {
                "module_id": "Module B",
                "title": "18-Month Transition & Hard-Capped State Foundational Block Grant",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_b["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_b["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Phased handover to state universal school/early-childhood supports.",
            },
            {
                "module_id": "Module C",
                "title": "Legacy ART Merits Review & Prescriptive SIL Safety-Floor Preservation",
                "default_state": "off",
                "ten_year_fiscal_nom_b": mod_c["budget_impact"]["central"]["ten_year_net_nom_b"],
                "gni_npv_7pct_b": mod_c["economic_impact"]["central"]["npv_real_7pct_b"],
                "risk_addressed": "Safeguard protection for complex 24/7 SIL participants.",
            },
        ],
        "micro_diagnostics": {
            "art_touchpoints_delta_per_case": central_eval["art_touchpoints_delta"],
        },
        "hand_coded_report": [
            "build_sch1_paths: non-SIL hard-cap fiscal saving + informal-carer GNI offset.",
            "build_sch2_intermediary_and_market: remaining voucher market sizing + zero-spillover intermediary saving.",
            "build_sch3_sil_paths: competitive SIL block-tender net saving + ART admin saving.",
            "sum_three_paths & build_module_cost_paths: annual flow aggregation helpers.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run packages/ndis_reset/model.py")
    parser.add_argument("--check", action="store_true", help="Verify results.json matches fresh model output")
    args = parser.parse_args()

    out_path = Path(__file__).resolve().parent / "results.json"
    result = run_ndis_reset_package()
    rendered = json.dumps(result, indent=2) + "\n"

    if args.check:
        if not out_path.exists():
            print(f"[FAIL] Missing {out_path}", file=sys.stderr)
            return 1
        if out_path.read_text(encoding="utf-8") != rendered:
            print(f"[FAIL] {out_path} is stale; re-run python packages/ndis_reset/model.py", file=sys.stderr)
            return 1
        print(f"OK: {out_path} is fresh.")
        return 0

    out_path.write_text(rendered, encoding="utf-8")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
