"""
Competition and Consumer Act 2010 Reform Package Runner (`packages/competition_cca/model.py`)
=============================================================================================
Single-writer model composing ONLY `core/templates/` (`compliance_burden`, `entry_barrier`) and
`core/blocks/` (`clause_flows`, `flows_to_gni`, `timeline`, `monte_carlo`, `per_clause`), plus
single-operation registered `CLAUSE_SAVING_FUNCS`.

Reports:
  - Ledger A (`budget_impact`): Charter of Budget Honesty nominal Commonwealth fiscal impact,
    strictly zero before commencement (1 July 2027) and netting forgone merger filing fees.
  - Ledger B (`economic_impact`): Conservative 10-year static real GNI per existing resident
    lower-bound floor (excluding Cowen-Baumol second-order frontier growth), with explicit
    Type II residual competition-harm offsets for Schedules 1 and 2, correlated MC (P10/P50/P90),
    OAT uncertainty attribution, per-clause LOO with losers, and Optional Module Ledger.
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

from core.blocks import CORE_MC_STABILITY_SEEDS  # noqa: E402
from core.blocks.clause_flows import combine_clause_flows  # noqa: E402
from core.blocks.flows_to_gni import compute_flows_to_gni  # noqa: E402
from core.blocks.monte_carlo import run_monte_carlo  # noqa: E402
from core.blocks.per_clause import run_per_clause_loo_cached  # noqa: E402
from core.blocks.timeline import (  # noqa: E402
    compute_commencement_ramp,
    compute_growth_index,
    compute_in_force_path,
    scale_series,
)
from core.templates.base import CORE_HORIZON_YEARS, CORE_MC_DRAWS, CORE_MC_SEED  # noqa: E402
from core.templates.compliance_burden import run_compliance_burden  # noqa: E402
from core.templates.entry_barrier import run_entry_barrier  # noqa: E402
from packages.competition_cca.config import MECHANISMS, load_competition_inputs  # noqa: E402

# Kept on one line: recipe-rule & Gate 4b read this registration line by line.
CLAUSE_SAVING_FUNCS = ("scale_product", "net_difference")

FLOW_KEYS = ["fiscal_nom_b", "output_b", "labour_b", "population_delta"]


def scale_product(base: float, share: float) -> float:
    """Registered single-operation helper: multiply a sourced base by a share or count."""
    return base * share


def net_difference(gross: float, offset: float) -> float:
    """Registered single-operation helper: subtract a fee/harm offset from a gross flow."""
    return gross - offset


def package_timeline(inputs: dict, horizon: int) -> dict:
    """Financial years and share in force from costing_date and commencement_date (Gate 11)."""
    pol = inputs["policy"]
    return compute_in_force_path(
        as_of=date.fromisoformat(pol["costing_date"].provenance["iso_date"]),
        commencement=date.fromisoformat(pol["commencement_date"].provenance["iso_date"]),
        horizon_years=horizon,
    )


def evaluate_competition_point(
    inputs: dict,
    draw: dict[str, float],
    *,
    disabled_clauses: set[str] | None = None,
) -> dict:
    """Evaluate Ledger A (Budget) and Ledger B (GNI) at one parameter draw."""
    disabled = disabled_clauses or set()
    horizon = CORE_HORIZON_YEARS
    convs = inputs["conventions"]
    src = inputs["sourced"]
    st = inputs["structural"]
    pol = inputs["policy"]
    zero = st["zero_exact"].central
    one = st["one_exact"].central

    disc_rates = (
        convs["oia_r_low"].central,
        convs["oia_r_central"].central,
        convs["oia_r_high"].central,
    )

    s1_unit = MECHANISMS[0]["clause_unit"]
    s2_unit = MECHANISMS[1]["clause_unit"]
    s3_unit = MECHANISMS[2]["clause_unit"]

    ramp_sr = min(draw["ramp_sr_share"], draw["ramp_lr_share"])
    in_force = package_timeline(inputs, horizon)["in_force"]
    ramp_path = compute_commencement_ramp(ramp_sr, draw["ramp_lr_share"], in_force)
    wage_index = compute_growth_index(src["wpi_growth"].central, horizon)

    contributions: list[dict[str, list[float]]] = []
    micro: dict[str, float] = {}

    # ------------------------------------------------------------------
    # Schedule 1: Repeal Part IVA Mandatory Suspensory Merger Control
    # ------------------------------------------------------------------
    if s1_unit not in disabled:
        cb_out = run_compliance_burden(
            {
                "clause_id": MECHANISMS[0]["id"],
                "affected_entities": draw["annual_notified_mergers"],
                "hours_before": draw["merger_hours_before"],
                "hours_after": draw["merger_hours_after"],
                "frequency_per_year": one,
                "hourly_wage_aud": src["oia_hourly_wage"].central,
                "touchpoints_before": draw["merger_touchpoints_before"],
                "touchpoints_after": draw["merger_touchpoints_after"],
                "direct_budget_cost_b": zero,
                "meb_rate": draw["meb_rate"],
            }
        )
        accc_merger_saving_b = scale_product(src["accc_total_resourcing_b"].central, draw["accc_merger_admin_share"])
        forgone_p1_fees_b = scale_product(draw["annual_notified_mergers"], src["merger_phase1_fee_b"].central)
        forgone_p2_fees_b = scale_product(draw["phase2_merger_count"], src["merger_phase2_fee_b"].central)
        s1_after_p1_b = net_difference(accc_merger_saving_b, forgone_p1_fees_b)
        s1_net_fiscal_yr_b = net_difference(s1_after_p1_b, forgone_p2_fees_b)

        s1_comp_b = cb_out["micro_diagnostics"]["private_compliance_saving_b"]
        s1_delay_net_type2_b = net_difference(draw["merger_delay_wedge_b"], draw["type2_merger_harm_b"])

        s1_fiscal_series = scale_series(scale_series([s1_net_fiscal_yr_b for _ in range(horizon)], in_force), wage_index)
        s1_comp_series = scale_series([s1_comp_b for _ in range(horizon)], in_force)
        s1_delay_series = scale_series([s1_delay_net_type2_b for _ in range(horizon)], ramp_path)

        contributions.append({"fiscal_nom_b": s1_fiscal_series, "output_b": s1_comp_series})
        contributions.append({"output_b": s1_delay_series})

        micro["s1_touchpoints_delta"] = cb_out["micro_diagnostics"]["touchpoints_delta"]
        micro["s1_compliance_saving_steady_b"] = s1_comp_b
        micro["s1_forgone_p1_fees_yr_b"] = forgone_p1_fees_b
        micro["s1_forgone_p2_fees_yr_b"] = forgone_p2_fees_b
        micro["s1_accc_admin_saving_yr_b"] = accc_merger_saving_b
        micro["s1_type2_merger_harm_yr_b"] = draw["type2_merger_harm_b"]

    # ------------------------------------------------------------------
    # Schedule 2: Repeal Part IIIA National Access Regime
    # ------------------------------------------------------------------
    if s2_unit not in disabled:
        s2_market_b = scale_product(src["gva_transport_b"].central, draw["part_iiia_exposed_gva_share"])
        s2_eb = run_entry_barrier(
            {
                "clause_id": MECHANISMS[1]["id"],
                "affected_market_size_b": s2_market_b,
                "price_wedge_pct": draw["part_iiia_price_wedge_pct"],
                "demand_elasticity_sr": draw["part_iiia_elast_sr"],
                "demand_elasticity_lr": max(draw["part_iiia_elast_sr"], draw["part_iiia_elast_lr"]),
                "rent_share_of_wedge": draw["part_iiia_rent_share"],
                "rent_dissipation_share": draw["part_iiia_rent_dissipation"],
                "pass_through_rate": draw["part_iiia_pass_through"],
                "capitalised_licence_value_b": zero,
                "binding_price_cap_gap_pct": zero,
                "rationing_cost_share": zero,
                "direct_budget_cost_b": zero,
                "meb_rate": draw["meb_rate"],
            }
        )
        ncc_saving_yr_b = scale_product(src["ncc_total_resourcing_b"].central, draw["ncc_part_iiia_share"])
        s2_fiscal_series = scale_series(scale_series([ncc_saving_yr_b for _ in range(horizon)], in_force), wage_index)
        s2_gross_gni_series = scale_series(s2_eb["economic_impact"]["central"]["gni_level_delta_b"], ramp_path)
        s2_type2_series = scale_series([-draw["type2_access_harm_b"] for _ in range(horizon)], ramp_path)

        contributions.append({"fiscal_nom_b": s2_fiscal_series, "output_b": s2_gross_gni_series})
        contributions.append({"output_b": s2_type2_series})

        micro["s2_exposed_transport_gva_b"] = s2_market_b
        micro["s2_harberger_dwl_lr_b"] = s2_eb["micro_diagnostics"]["harberger_dwl_lr_b"]
        micro["s2_dissipated_rent_gain_b"] = s2_eb["micro_diagnostics"]["dissipated_rent_gain_b"]
        micro["s2_undissipated_rent_transfer_b"] = s2_eb["micro_diagnostics"]["undissipated_rent_transfer_b"]
        micro["s2_type2_access_harm_yr_b"] = draw["type2_access_harm_b"]

    # ------------------------------------------------------------------
    # Schedule 3: Repeal Part IVB Mandatory B2B Industry Codes
    # ------------------------------------------------------------------
    if s3_unit not in disabled:
        s3_market_b = scale_product(src["gva_retail_ag_b"].central, draw["part_ivb_exposed_gva_share"])
        s3_eb = run_entry_barrier(
            {
                "clause_id": MECHANISMS[2]["id"],
                "affected_market_size_b": s3_market_b,
                "price_wedge_pct": draw["part_ivb_price_wedge_pct"],
                "demand_elasticity_sr": draw["part_ivb_elast_sr"],
                "demand_elasticity_lr": max(draw["part_ivb_elast_sr"], draw["part_ivb_elast_lr"]),
                "rent_share_of_wedge": draw["part_ivb_rent_share"],
                "rent_dissipation_share": draw["part_ivb_rent_dissipation"],
                "pass_through_rate": draw["part_ivb_pass_through"],
                "capitalised_licence_value_b": zero,
                "binding_price_cap_gap_pct": zero,
                "rationing_cost_share": zero,
                "direct_budget_cost_b": zero,
                "meb_rate": draw["meb_rate"],
            }
        )
        accc_code_gross_b = scale_product(src["accc_total_resourcing_b"].central, draw["accc_code_admin_share"])
        accc_code_net_b = scale_product(accc_code_gross_b, draw["unbooked_accc_code_admin_share"])
        s3_fiscal_series = scale_series(scale_series([accc_code_net_b for _ in range(horizon)], in_force), wage_index)
        s3_output_series = scale_series(s3_eb["economic_impact"]["central"]["gni_level_delta_b"], ramp_path)

        contributions.append({"fiscal_nom_b": s3_fiscal_series, "output_b": s3_output_series})

        micro["s3_exposed_retail_ag_gva_b"] = s3_market_b
        micro["s3_harberger_dwl_lr_b"] = s3_eb["micro_diagnostics"]["harberger_dwl_lr_b"]
        micro["s3_dissipated_rent_gain_b"] = s3_eb["micro_diagnostics"]["dissipated_rent_gain_b"]
        micro["s3_undissipated_rent_transfer_b"] = s3_eb["micro_diagnostics"]["undissipated_rent_transfer_b"]
        micro["s3_accc_code_saving_net_yr_b"] = accc_code_net_b

    tot = combine_clause_flows(contributions, keys=FLOW_KEYS, horizon=horizon)

    ftg = compute_flows_to_gni(
        fiscal_saving_nom_b=tot["fiscal_nom_b"],
        existing_resident_output_delta_b=tot["output_b"],
        labour_supply_delta_b=tot["labour_b"],
        population_delta=tot["population_delta"],
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=draw["meb_rate"],
        real_borrowing_rate=inputs["assumptions"]["real_borrowing_rate"].central,
        offshore_debt_share=inputs["assumptions"]["offshore_debt_share"].central,
        debt_deferral_years=inputs["assumptions"]["debt_deferral_years"].central,
        fiscal_closure={
            "tax_cut_share": pol["fiscal_closure_tax_cut_share"].central,
            "debt_repay_share": pol["fiscal_closure_debt_repay_share"].central,
            "spending_share": pol["fiscal_closure_spending_share"].central,
        },
        discount_rates=disc_rates,
    )
    ftg["micro_diagnostics"] = micro
    return ftg


def run_competition_package(*, root: Path = ROOT, draws: int = CORE_MC_DRAWS) -> dict:
    """Run the full competition_cca package: Ledger A/B, correlated MC, OAT, LOO, and Module Ledger."""
    inputs = load_competition_inputs(root=root)
    assump = inputs["assumptions"]
    src = inputs["sourced"]
    pol = inputs["policy"]

    sampled_bands = {
        "meb_rate": src["meb_rate"],
        "annual_notified_mergers": assump["annual_notified_mergers"],
        "phase2_merger_count": assump["phase2_merger_count"],
        "merger_hours_before": assump["merger_hours_before"],
        "merger_hours_after": assump["merger_hours_after"],
        "merger_touchpoints_before": assump["merger_touchpoints_before"],
        "merger_touchpoints_after": assump["merger_touchpoints_after"],
        "accc_merger_admin_share": assump["accc_merger_admin_share"],
        "merger_delay_wedge_b": assump["merger_delay_wedge_b"],
        "type2_merger_harm_b": assump["type2_merger_harm_b"],
        "part_iiia_exposed_gva_share": assump["part_iiia_exposed_gva_share"],
        "part_iiia_price_wedge_pct": assump["part_iiia_price_wedge_pct"],
        "part_iiia_elast_sr": assump["part_iiia_elast_sr"],
        "part_iiia_elast_lr": assump["part_iiia_elast_lr"],
        "part_iiia_rent_share": assump["part_iiia_rent_share"],
        "part_iiia_rent_dissipation": assump["part_iiia_rent_dissipation"],
        "part_iiia_pass_through": assump["part_iiia_pass_through"],
        "ncc_part_iiia_share": assump["ncc_part_iiia_share"],
        "type2_access_harm_b": assump["type2_access_harm_b"],
        "part_ivb_exposed_gva_share": assump["part_ivb_exposed_gva_share"],
        "part_ivb_price_wedge_pct": assump["part_ivb_price_wedge_pct"],
        "part_ivb_elast_sr": assump["part_ivb_elast_sr"],
        "part_ivb_elast_lr": assump["part_ivb_elast_lr"],
        "part_ivb_rent_share": assump["part_ivb_rent_share"],
        "part_ivb_rent_dissipation": assump["part_ivb_rent_dissipation"],
        "part_ivb_pass_through": assump["part_ivb_pass_through"],
        "accc_code_admin_share": assump["accc_code_admin_share"],
        "unbooked_accc_code_admin_share": assump["unbooked_accc_code_admin_share"],
        "ramp_sr_share": assump["ramp_sr_share"],
        "ramp_lr_share": assump["ramp_lr_share"],
    }
    central_draw = {k: b.central for k, b in sampled_bands.items()}
    correlations = {
        ("part_iiia_price_wedge_pct", "part_ivb_price_wedge_pct"): assump["corr_wedges_iiia_ivb"].central,
        ("type2_merger_harm_b", "type2_access_harm_b"): assump["corr_type2_merger_access"].central,
    }

    central_out = evaluate_competition_point(inputs, central_draw)

    mc_out = run_monte_carlo(
        sampled_bands,
        lambda d: evaluate_competition_point(inputs, d)["economic_impact"]["central"]["npv_real_7pct_b"],
        correlations=correlations,
        draws=draws,
        seed=CORE_MC_SEED,
        stability_seeds=CORE_MC_STABILITY_SEEDS,
    )

    def _eval_subset(disabled: set[str]) -> tuple[float, float, list[float]]:
        pt = evaluate_competition_point(inputs, central_draw, disabled_clauses=disabled)
        bud = pt["budget_impact"]["central"]["ten_year_net_nom_b"]
        gni = pt["economic_impact"]["central"]["npv_real_7pct_b"]
        sub_mc = run_monte_carlo(
            sampled_bands,
            lambda d: evaluate_competition_point(inputs, d, disabled_clauses=disabled)["economic_impact"]["central"]["npv_real_7pct_b"],
            correlations=correlations,
            draws=draws,
            seed=CORE_MC_SEED,
        )
        return bud, gni, sub_mc["correlated_draws"]

    loo = run_per_clause_loo_cached(MECHANISMS, _eval_subset)
    sections_by_unit = {m["clause_unit"]: m["sections"] for m in MECHANISMS}
    for row in loo["clauses"]:
        row["sections"] = sections_by_unit[row["clause_unit"]]

    s1_row = loo["clauses"][0]
    s2_row = loo["clauses"][1]
    s3_row = loo["clauses"][2]

    module_ledger = [
        {
            "module": "mod_1_merger_megadeal_safe_harbour",
            "label": "Optional Module 1 — Mega-Merger Safe Harbour (>$500m threshold & $50k fee cap)",
            "default": "off",
            "budget_10yr_change_b": -scale_product(s1_row["budget_10yr_net_nom_b"], pol["mod1_megadeal_retained_share"].central),
            "gni_npv_7pct_change_b": -scale_product(s1_row["gni_npv_7pct_central_b"], pol["mod1_megadeal_retained_share"].central),
            "risk_addressed": "Type II risk of undetected mega-mergers (>$500m) if Parliament prefers ex ante screening of the largest deals.",
        },
        {
            "module": "mod_2_part_iiia_formulaic_bottleneck_access",
            "label": "Optional Module 2 — Formulaic Bottleneck Access Pricing (monopoly ports/rail)",
            "default": "off",
            "budget_10yr_change_b": -scale_product(s2_row["budget_10yr_net_nom_b"], pol["mod2_bottleneck_retained_share"].central),
            "gni_npv_7pct_change_b": -scale_product(s2_row["gni_npv_7pct_central_b"], pol["mod2_bottleneck_retained_share"].central),
            "risk_addressed": "Residual natural-monopoly refusal-to-deal risk at single-owner export ports or regional rail bottlenecks.",
        },
        {
            "module": "mod_3_micro_enterprise_code_safe_harbour",
            "label": "Optional Module 3 — Micro-Enterprise (<$2m) Voluntary Code Safe Harbour",
            "default": "off",
            "budget_10yr_change_b": -scale_product(s3_row["budget_10yr_net_nom_b"], pol["mod3_micro_code_retained_share"].central),
            "gni_npv_7pct_change_b": -scale_product(s3_row["gni_npv_7pct_central_b"], pol["mod3_micro_code_retained_share"].central),
            "risk_addressed": "Hardship or dispute-resolution transition risk for micro-enterprise (<$2m) franchisees and primary producers.",
        },
    ]

    payload = {
        "package": "competition_cca",
        "statute": "Competition and Consumer Act 2010 (Cth) (Compilation No. 168, C2026C00486)",
        "layer2_floor_label": "Conservative 10-year static real GNI per existing resident lower-bound floor (excludes Cowen-Baumol second-order dynamism, venture-exit liquidity, and capital-magnetism compounding).",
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
        "module_ledger": module_ledger,
        "timeline": package_timeline(inputs, CORE_HORIZON_YEARS),
        "diagnostics": central_out["diagnostics"],
        "micro_diagnostics": central_out["micro_diagnostics"],
        "inputs": {
            "conventions": {k: b.to_dict() for k, b in inputs["conventions"].items()},
            "sourced": {k: b.to_dict() for k, b in inputs["sourced"].items()},
            "structural": {k: b.to_dict() for k, b in inputs["structural"].items()},
            "assumptions": {k: b.to_dict() for k, b in inputs["assumptions"].items()},
            "policy": {k: b.to_dict() for k, b in inputs["policy"].items()},
        },
        "hand_coded_report": [
            {
                "item": "scale_product (single multiplication of a sourced GVA/budget base by an exposed share or deal count)",
                "reason": "Packages cannot multiply two floats outside registered CLAUSE_SAVING_FUNCS; single-operation scaling converts ABS industry GVA and BP4 agency totals to regime-exposed bases.",
                "proposed_general_work": "Support optional exposure_share scaling directly inside entry_barrier and compliance_burden.",
            },
            {
                "item": "net_difference (single subtraction of forgone statutory filing fees or Type II harm offset)",
                "reason": "Nets forgone Part IVA statutory filing fees against ACCC merger-admin savings and subtracts bounded Type II residual competition harm from deal-delay gains.",
                "proposed_general_work": "Add an explicit optional type2_harm_offset_b input to entry_barrier and fee_offset_b to compliance_burden.",
            },
        ],
    }
    return payload


def build_results(*, root: Path = ROOT) -> dict:
    """Single-writer payload builder including Gate 10 delivery_path and financial_impact."""
    from scripts.bill_parts import annotate_results

    payload = run_competition_package(root=root)
    pkg_dir = root.joinpath("packages", "competition_cca")
    if pkg_dir.joinpath("bill.template.md").exists():
        return annotate_results(payload, pkg_dir, root=root)
    return payload


def render_results(payload: dict) -> str:
    return json.dumps(payload, indent=2) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Run packages/competition_cca and write its single results file.")
    ap.add_argument("--check", action="store_true", help="Fail if the committed results.json differs from a fresh run.")
    args = ap.parse_args()
    out_path = ROOT.joinpath("packages", "competition_cca", "results.json")
    payload = build_results()
    fresh = render_results(payload)
    if args.check:
        if out_path.read_text(encoding="utf-8") != fresh:
            print(f"[FAIL] {out_path} is stale: re-run python packages/competition_cca/model.py")
            return 1
        print(f"FRESH: {out_path}")
        return 0
    out_path.write_text(fresh, encoding="utf-8")
    print(f"Wrote {out_path}")
    print(f"  Ledger A (10-yr Budget net nom): ${payload['budget_impact']['central']['ten_year_net_nom_b']:.3f}B")
    print(
        f"  Ledger B (10-yr GNI NPV 7%):     ${payload['economic_impact']['central']['npv_real_7pct_b']:.3f}B "
        f"(P10=${payload['economic_impact']['gni_npv_7pct_mc']['p10']:.3f}B, "
        f"P90=${payload['economic_impact']['gni_npv_7pct_mc']['p90']:.3f}B)"
    )
    print(
        f"  Yr-10 GNI / existing resident:   ${payload['economic_impact']['central']['gni_per_existing_resident_aud'][-1]:.2f}/resident"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
