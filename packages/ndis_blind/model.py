"""
NDIS Reform Package Runner (`packages/ndis_blind/model.py`)
===========================================================
Composes only general recipes and blocks:
  - `core/templates/compliance_burden.py` (Schedule 1 provider compliance and touchpoints),
  - `service_reallocation` (Schedules 2-4: measured service output removed, workers
    re-employed net of turnover, displacement and non-participation, informal carers),
  - `population_flows` (Schedule 4 electors and their fiscal flows),
  - `behavioural_ramp`, `clause_flows`, `flows_to_gni`, `monte_carlo`, `per_clause`.
The only package arithmetic is in the registered clause-saving functions below
(products of sourced quantities); none discounts, samples, ramps or computes DWL.

Writes the single results file `packages/ndis_blind/results.json` (Budget impact and
Economic impact separate; per-clause leave-one-out with losers; joint Monte Carlo with
declared correlations; module ledger; hand-coded and missing-block report).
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
from core.blocks.clause_flows import combine_clause_flows  # noqa: E402
from core.blocks.flows_to_gni import compute_flows_to_gni  # noqa: E402
from core.blocks.monte_carlo import run_monte_carlo  # noqa: E402
from core.blocks.per_clause import run_per_clause_loo_cached  # noqa: E402
from core.blocks.population_flows import compute_population_flows  # noqa: E402
from core.blocks.service_reallocation import compute_service_reallocation  # noqa: E402
from core.data_entry import derive  # noqa: E402
from core.templates.base import CORE_HORIZON_YEARS, CORE_MC_DRAWS, CORE_MC_SEED  # noqa: E402
from core.templates.compliance_burden import run_compliance_burden  # noqa: E402
from packages.ndis_blind.config import DROPPED_IDEAS, MECHANISMS, MODULE_C_SPEC, load_ndis_inputs  # noqa: E402

# Kept on one line: the recipe-rule check reads this registration.
CLAUSE_SAVING_FUNCS = ("product", "scale_series", "spend_b", "workforce_from_spend", "cash_fiscal_saving_per_elector", "cash_purchase_cut_per_elector", "sil_glide_shares")

FLOW_KEYS = ["fiscal_nom_b", "output_b", "labour_b", "population_delta", "cth_fiscal_nom_b", "state_cost_nom_b"]
MODULE_A = "module_a_keep_shared_living_registration"
MODULE_B = "module_b_sil_glide_path"
MODULE_C = "module_c_cash_budget_option"


def product(a: float, b: float) -> float:
    """Registered: product of two annual quantities (a count or amount times a share)."""
    return a * b


def scale_series(series: list[float], factor: float) -> list[float]:
    """Registered: multiply each year of a phase-in path by an annual amount."""
    return [x * factor for x in series]


def spend_b(persons: float, per_person_aud: float) -> float:
    """Registered: annual spending in AUD billions for a count of people at a per-person amount."""
    return persons * per_person_aud / AUD_PER_BILLION


def workforce_from_spend(spending_b: float, labour_share: float, annual_wage_aud: float) -> float:
    """Registered: workers employed by a stream of spending (wage bill / wage)."""
    return spending_b * AUD_PER_BILLION * labour_share / annual_wage_aud


def cash_fiscal_saving_per_elector(avg_payment_aud: float, share_paid: float, fee_month_aud: float, fee_months: float) -> float:
    """Registered: fiscal saving per elector = flexible funding not paid out + plan management fees avoided."""
    return avg_payment_aud - avg_payment_aud * share_paid + fee_month_aud * fee_months


def cash_purchase_cut_per_elector(
    avg_payment_aud: float, share_paid: float, nonmeasured_share: float, fee_month_aud: float, fee_months: float
) -> float:
    """Registered: fall in measured service purchases per elector (unpaid share + cash spent outside measured services + plan management)."""
    return avg_payment_aud - avg_payment_aud * share_paid + avg_payment_aud * share_paid * nonmeasured_share + fee_month_aud * fee_months


def sil_glide_shares(path: list[float], annual_step: float) -> list[float]:
    """Registered (Module B): the reduction-share path, capped so that by year k no more than k x `annual_step` has been cut."""
    return [min(x, annual_step * k) for k, x in enumerate(path, start=1)]


def evaluate_ndis_point(
    inputs: dict,
    draw: dict[str, float],
    *,
    disabled_clauses: set[str] | None = None,
    modules: set[str] | None = None,
) -> dict:
    """Evaluate Budget (Ledger A) and Economic (Ledger B) outputs at one parameter draw."""
    disabled = disabled_clauses or set()
    mods = modules or set()
    horizon = CORE_HORIZON_YEARS
    src = inputs["sourced"]
    asm = inputs["assumptions"]
    pol = inputs["policy"]
    convs = inputs["conventions"]
    disc_rates = (convs["oia_r_low"].central, convs["oia_r_central"].central, convs["oia_r_high"].central)
    units = [m["clause_unit"] for m in MECHANISMS]

    ramp = compute_behavioural_ramp(min(draw["ramp_sr_share"], draw["ramp_lr_share"]), draw["ramp_lr_share"], horizon)
    care_workforce = workforce_from_spend(src["ndis_expenses_2026_27_b"].central, draw["care_labour_share"], src["care_annual_wage"].central)
    care_common = {
        "labour_share": draw["care_labour_share"],
        "annual_wage_aud": src["care_annual_wage"].central,
        "baseline_workforce": care_workforce,
        "normal_turnover_rate": draw["care_turnover_rate"],
        "destination_output_ratio": draw["care_destination_ratio"],
        "non_participation_share": draw["non_participation_share"],
        "transition_years_lost": draw["transition_years_lost"],
    }
    contributions: list[dict[str, list[float]]] = []
    micro: dict[str, float] = {}

    # Schedule 1: notify, don't register (compliance_burden recipe)
    if units[0] not in disabled:
        entities = src["registered_providers"].central
        reversal_b = src["registration_net_cost_b"].central
        if MODULE_A in mods:
            entities = inputs["derived"]["registered_non_shared_living_providers"].central
            reversal_b = inputs["derived"]["zero_b"].central
        cb = run_compliance_burden(
            {
                "clause_id": MECHANISMS[0]["id"],
                "affected_entities": entities,
                "hours_before": draw["reg_hours_before"],
                "hours_after": draw["reg_hours_after"],
                "frequency_per_year": inputs["derived"]["one_event"].central,
                "hourly_wage_aud": src["oia_hourly_wage"].central,
                "touchpoints_before": asm["reg_touchpoints_before"].central,
                "touchpoints_after": asm["reg_touchpoints_after"].central,
                "direct_budget_cost_b": draw["notification_system_cost_b"],
                "meb_rate": draw["meb_rate"],
            }
        )
        private_path = scale_series(ramp, cb["micro_diagnostics"]["private_compliance_saving_b"])
        reversal_path = scale_series(ramp, reversal_b)
        fiscal_path = [r - draw["notification_system_cost_b"] for r in reversal_path]
        contributions.append({"fiscal_nom_b": fiscal_path, "cth_fiscal_nom_b": fiscal_path, "output_b": private_path})
        micro["s1_registered_providers_affected"] = entities
        micro["s1_private_compliance_saving_steady_b"] = private_path[-1]
        micro["s1_provider_touchpoints_delta"] = cb["micro_diagnostics"]["touchpoints_delta"]

    # Schedule 2: automated formula decisions (agency administration falls; staff reallocate)
    if units[1] not in disabled:
        opex_saving_path = scale_series(ramp, product(src["ndia_opex_b"].central, draw["automation_opex_saving_share"]))
        admin = compute_service_reallocation(
            purchase_cut_b=opex_saving_path,
            labour_share=draw["admin_labour_share"],
            annual_wage_aud=src["admin_annual_wage"].central,
            baseline_workforce=workforce_from_spend(src["ndia_opex_b"].central, draw["admin_labour_share"], src["admin_annual_wage"].central),
            normal_turnover_rate=draw["admin_turnover_rate"],
            destination_output_ratio=draw["admin_destination_ratio"],
            non_participation_share=draw["non_participation_share"],
            transition_years_lost=draw["transition_years_lost"],
            informal_substitution_per_dollar=draw["admin_informal_substitution"],
        )
        contributions.append(
            {
                "fiscal_nom_b": opex_saving_path,
                "cth_fiscal_nom_b": opex_saving_path,
                "output_b": admin["output_delta_b"],
                "labour_b": admin["informal_carer_output_b"],
            }
        )
        micro["s2_agency_saving_steady_b"] = opex_saving_path[-1]
        micro["s2_agency_output_delta_steady_b"] = admin["output_delta_b"][-1]
        micro["s2_participant_touchpoints_delta"] = asm["participant_touchpoints_after"].central - asm["participant_touchpoints_before"].central

    # Schedule 3: SIL funded by statutory formula at shared-support levels
    if units[2] not in disabled:
        sil_cost_b = spend_b(src["sil_participants"].central, src["avg_payment_sil_aud"].central)
        shares = scale_series(ramp, draw["sil_saving_share"])
        if MODULE_B in mods:
            shares = sil_glide_shares(shares, pol["sil_glide_path_annual_share"].central)
        cth_saving = scale_series(shares, sil_cost_b)
        state_cost = scale_series(cth_saving, draw["sil_spillover_share"])
        net_cut = [c - s for c, s in zip(cth_saving, state_cost)]
        sil = compute_service_reallocation(
            purchase_cut_b=net_cut,
            informal_substitution_per_dollar=draw["sil_informal_substitution"],
            **care_common,
        )
        contributions.append(
            {
                "fiscal_nom_b": net_cut,
                "cth_fiscal_nom_b": cth_saving,
                "state_cost_nom_b": state_cost,
                "output_b": sil["output_delta_b"],
                "labour_b": sil["informal_carer_output_b"],
            }
        )
        micro["s3_sil_payments_base_b"] = sil_cost_b
        micro["s3_sil_cth_saving_steady_b"] = cth_saving[-1]
        micro["s3_workers_released_steady"] = sil["workers_released"][-1]
        micro["s3_displaced_workers_total"] = sum(sil["displaced_workers"])

    # Module C (severable, default off): cash budget option (population_flows for electors)
    if MODULE_C in mods:
        electors = product(src["non_sil_participants"].central, draw["cash_takeup_share"])
        fiscal_pp = cash_fiscal_saving_per_elector(
            src["avg_payment_non_sil_aud"].central,
            pol["cash_option_share_paid"].central,
            src["plan_management_fee_month_aud"].central,
            draw["pm_fee_months_avoided"],
        )
        cut_pp = cash_purchase_cut_per_elector(
            src["avg_payment_non_sil_aud"].central,
            pol["cash_option_share_paid"].central,
            draw["cash_nonmeasured_share"],
            src["plan_management_fee_month_aud"].central,
            draw["pm_fee_months_avoided"],
        )
        pf = compute_population_flows(
            cohorts=[
                {
                    "name": "cash_budget_electors",
                    "persons": electors,
                    "net_fiscal_per_person_aud": fiscal_pp,
                    "adds_to_population": False,
                }
            ],
            ramp_path=ramp,
        )
        cash = compute_service_reallocation(
            purchase_cut_b=scale_series(ramp, spend_b(electors, cut_pp)),
            informal_substitution_per_dollar=draw["cash_informal_substitution"],
            **care_common,
        )
        contributions.append(
            {
                "fiscal_nom_b": pf["fiscal_nom_b"],
                "cth_fiscal_nom_b": pf["fiscal_nom_b"],
                "output_b": cash["output_delta_b"],
                "labour_b": cash["informal_carer_output_b"],
            }
        )
        micro["module_c_electors_steady"] = electors
        micro["module_c_fiscal_saving_per_elector_aud"] = fiscal_pp
        micro["module_c_measured_purchase_cut_per_elector_aud"] = cut_pp

    tot = combine_clause_flows(contributions, keys=FLOW_KEYS, horizon=horizon)
    ftg = compute_flows_to_gni(
        fiscal_saving_nom_b=tot["fiscal_nom_b"],
        existing_resident_output_delta_b=tot["output_b"],
        labour_supply_delta_b=tot["labour_b"],
        population_delta=tot["population_delta"],
        existing_residents=src["existing_residents"].central,
        cpi=src["cpi"].central,
        meb_rate=draw["meb_rate"],
        real_borrowing_rate=asm["real_borrowing_rate"].central,
        offshore_debt_share=asm["offshore_debt_share"].central,
        debt_deferral_years=asm["debt_deferral_years"].central,
        fiscal_closure={
            "tax_cut_share": pol["fiscal_closure_tax_cut_share"].central,
            "debt_repay_share": pol["fiscal_closure_debt_repay_share"].central,
            "spending_share": pol["fiscal_closure_spending_share"].central,
        },
        discount_rates=disc_rates,
    )
    ftg["budget_impact"]["central"]["commonwealth_nom_saving_b"] = tot["cth_fiscal_nom_b"]
    ftg["budget_impact"]["central"]["commonwealth_ten_year_nom_b"] = sum(tot["cth_fiscal_nom_b"])
    ftg["budget_impact"]["central"]["state_spillover_cost_nom_b"] = tot["state_cost_nom_b"]
    ftg["budget_impact"]["central"]["state_ten_year_cost_nom_b"] = sum(tot["state_cost_nom_b"])
    micro["market_output_delta_steady_b"] = tot["output_b"][-1]
    micro["informal_carer_output_delta_steady_b"] = tot["labour_b"][-1]
    ftg["micro_diagnostics"] = micro
    return ftg


def _sampled_bands(inputs: dict) -> dict:
    src = inputs["sourced"]
    asm = inputs["assumptions"]
    names_src = ["meb_rate", "care_labour_share", "care_destination_ratio", "admin_destination_ratio"]
    names_asm = [
        "care_turnover_rate", "admin_turnover_rate", "non_participation_share", "transition_years_lost",
        "admin_labour_share", "admin_informal_substitution", "reg_hours_before", "reg_hours_after",
        "notification_system_cost_b", "automation_opex_saving_share", "sil_saving_share", "sil_spillover_share",
        "sil_informal_substitution", "cash_takeup_share", "cash_nonmeasured_share", "cash_informal_substitution",
        "pm_fee_months_avoided", "ramp_sr_share", "ramp_lr_share",
    ]
    out = {k: src[k] for k in names_src}
    out.update({k: asm[k] for k in names_asm})
    return out


def run_ndis_package(*, root: Path = ROOT, draws: int = CORE_MC_DRAWS) -> dict:
    """Central two outputs, joint MC with correlations, per-clause LOO and the module ledger."""
    inputs = load_ndis_inputs(root=root)
    src = inputs["sourced"]
    asm = inputs["assumptions"]
    inputs["derived"] = {
        "registered_non_shared_living_providers": derive(
            "subtract", [src["registered_providers"], src["registered_shared_living_providers"]], unit="providers"
        ),
        "zero_b": derive("subtract", [src["registration_net_cost_b"], src["registration_net_cost_b"]], unit="AUD_billions_per_year"),
        "one_event": derive("divide", [src["registered_providers"], src["registered_providers"]], unit="events_per_year"),
    }
    bands = _sampled_bands(inputs)
    central_draw = {k: b.central for k, b in bands.items()}
    correlations = {
        ("cash_takeup_share", "cash_nonmeasured_share"): asm["corr_cash_takeup_nonmeasured"].central,
        ("sil_saving_share", "sil_spillover_share"): asm["corr_sil_saving_spillover"].central,
    }

    central = evaluate_ndis_point(inputs, central_draw)
    mc = run_monte_carlo(
        bands,
        lambda d: evaluate_ndis_point(inputs, d)["economic_impact"]["central"]["npv_real_7pct_b"],
        correlations=correlations,
        draws=draws,
        seed=CORE_MC_SEED,
        stability_seeds=CORE_MC_STABILITY_SEEDS,
    )

    def _eval_subset(disabled: set[str]) -> tuple[float, float, list[float]]:
        pt = evaluate_ndis_point(inputs, central_draw, disabled_clauses=disabled)
        sub = run_monte_carlo(
            bands,
            lambda d: evaluate_ndis_point(inputs, d, disabled_clauses=disabled)["economic_impact"]["central"]["npv_real_7pct_b"],
            correlations=correlations,
            draws=draws,
            seed=CORE_MC_SEED,
        )
        return pt["budget_impact"]["central"]["ten_year_net_nom_b"], pt["economic_impact"]["central"]["npv_real_7pct_b"], sub["correlated_draws"]

    loo = run_per_clause_loo_cached(MECHANISMS, _eval_subset)
    sections_by_unit = {m["clause_unit"]: m["sections"] for m in MECHANISMS}
    for row in loo["clauses"]:
        row["sections"] = sections_by_unit[row["clause_unit"]]

    base_gni = central["economic_impact"]["central"]["npv_real_7pct_b"]
    base_bud = central["budget_impact"]["central"]["ten_year_net_nom_b"]
    module_specs = [
        (MODULE_A, "Module A — keep registration and prior audit for shared-living (SIL) providers", "Abuse or neglect in shared living going undetected without prior audit"),
        (MODULE_B, "Module B — SIL glide path: no resident's SIL funding falls by more than the set share a year", "Abrupt roster changes for residents with high and complex needs"),
        (MODULE_C, MODULE_C_SPEC["clause_unit"], "Loss of choice and control for participants who would rather manage a cash budget than acquitted services"),
    ]
    ledger = []
    for key, label, risk in module_specs:
        on = evaluate_ndis_point(inputs, central_draw, modules={key})
        ledger.append(
            {
                "module": key,
                "label": label,
                "risk_addressed": risk,
                "default": "off",
                "gni_npv_7pct_change_b": on["economic_impact"]["central"]["npv_real_7pct_b"] - base_gni,
                "budget_10yr_change_b": on["budget_impact"]["central"]["ten_year_net_nom_b"] - base_bud,
                "sections": MODULE_C_SPEC["sections"] if key == MODULE_C else [],
                "losers": MODULE_C_SPEC["losers"] if key == MODULE_C else [],
                "micro_diagnostics_with_module": on["micro_diagnostics"],
            }
        )

    from scripts.creativity_metrics import compute_creativity_metrics

    return {
        "package": "ndis_blind",
        "statute": "National Disability Insurance Scheme Act 2013 (Cth), Compilation No. 30 (C2026C00517); uncommenced amendments of C2026A00066 audited",
        "budget_impact": central["budget_impact"],
        "economic_impact": {
            "central": central["economic_impact"]["central"],
            "gni_npv_7pct_mc": mc["correlated"],
            "gni_npv_7pct_mc_uncorrelated": mc["uncorrelated"],
            "declared_correlations": {f"{a}__{b}": v for (a, b), v in correlations.items()},
            "uncertainty_by_input": mc["uncertainty_by_input"],
            "seed_stability": mc["seed_stability"],
        },
        "per_clause": loo["clauses"],
        "per_clause_interaction_residual_gni_b": loo["interaction_residual_gni_b"],
        "module_ledger": ledger,
        "diagnostics": central["diagnostics"],
        "micro_diagnostics": central["micro_diagnostics"],
        "non_market_outcomes_c2": [
            "Schedule 3: residents of shared living receive fewer one-to-one support hours; quality-of-life loss is not valued in GNI.",
            "Schedule 1: prior audit no longer screens provider quality; harm is handled after the fact by the Commission.",
            "Module C (off by default): electors would gain choice and control and lose acquittal protection against misuse of funds.",
            "Schedule 2: participants and families spend less time in planning and review (non-market time saving, not counted).",
        ],
        "long_run_side_line": {
            "status": "not_applicable",
            "reason": "No schedule changes early intervention or human-capital supports; the early-childhood idea was dropped (see dropped_ideas).",
        },
        "dropped_ideas": DROPPED_IDEAS,
        "creativity_metrics": compute_creativity_metrics(root.joinpath("packages", "ndis_blind")),
        "inputs": {
            "conventions": {k: b.to_dict() for k, b in inputs["conventions"].items()},
            "sourced": {k: b.to_dict() for k, b in inputs["sourced"].items()},
            "assumptions": {k: b.to_dict() for k, b in inputs["assumptions"].items()},
            "policy": {k: b.to_dict() for k, b in inputs["policy"].items()},
        },
        "hand_coded_report": [
            {
                "item": "product, scale_series, spend_b, workforce_from_spend",
                "reason": "Packages may not multiply outside registered functions; these are products of a phase-in path, a share or a head count by an annual amount.",
                "proposed_general_work": "A general `scale` / `amount_from_count` block (count x per-unit amount / unit constant) would remove all four.",
            },
            {
                "item": "cash_fiscal_saving_per_elector, cash_purchase_cut_per_elector",
                "reason": "Per-elector saving and measured-purchase cut for an opt-in discounted cash payment.",
                "proposed_general_work": "A general `cash_out_option` block: discount, admin fee avoided, share spent outside measured services, returning fiscal and purchase-cut per elector.",
            },
            {
                "item": "sil_glide_shares (Module B)",
                "reason": "Caps the yearly reduction share for a phased transition.",
                "proposed_general_work": "Add an optional per-year cap to `behavioural_ramp`.",
            },
            {
                "item": "zero_b and one_event via derive()",
                "reason": "The literal ban has no way to enter an exact zero or one; derived from a sourced figure minus or divided by itself.",
                "proposed_general_work": "Allow `policy()`-style named constants for structural zeros and ones, or let compliance_burden default frequency to one event.",
            },
        ],
        "missing_blocks": [
            {
                "block": "service_reallocation",
                "status": "added (core/blocks/service_reallocation.py, test-first in tests/test_blocks_run4.py)",
                "why": "No block valued measured care output removed at cost, worker re-employment net of turnover and displacement, and informal-carer substitution.",
            },
            {
                "block": "cost_shift_spillover",
                "status": "not built; spillover handled as a product in the package",
                "why": "A general block splitting a saving into Commonwealth saving and state cost by a spillover share would serve every Commonwealth program cut.",
            },
            {
                "block": "cash_out_option",
                "status": "not built; see hand_coded_report",
                "why": "Opt-in cash instead of acquitted services recurs in aged care, childcare and disability.",
            },
        ],
    }


def build_results(*, root: Path = ROOT) -> dict:
    """The full results payload (the only writer is main())."""
    return run_ndis_package(root=root)


def render_results(payload: dict) -> str:
    return json.dumps(payload, indent=2) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Run packages/ndis_blind and write its single results file.")
    ap.add_argument("--check", action="store_true", help="Fail if the committed results.json differs from a fresh run.")
    args = ap.parse_args()
    out_path = ROOT.joinpath("packages", "ndis_blind", "results.json")
    fresh = render_results(build_results())
    if args.check:
        if out_path.read_text(encoding="utf-8") != fresh:
            print(f"[FAIL] {out_path} is stale: re-run python packages/ndis_blind/model.py")
            return 1
        print(f"FRESH: {out_path}")
        return 0
    out_path.write_text(fresh, encoding="utf-8")
    payload = json.loads(fresh)
    print(f"Wrote {out_path}")
    print(f"  Ledger A (10-yr net nominal saving): ${payload['budget_impact']['central']['ten_year_net_nom_b']:.2f}B")
    print(f"  Ledger B (10-yr GNI NPV 7%): ${payload['economic_impact']['central']['npv_real_7pct_b']:.2f}B "
          f"(P10 ${payload['economic_impact']['gni_npv_7pct_mc']['p10']:.2f}B, P90 ${payload['economic_impact']['gni_npv_7pct_mc']['p90']:.2f}B)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
