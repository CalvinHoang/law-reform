"""
`spending_change` General Mechanism Template (`core/templates/spending_change.py`)
==================================================================================
Law-agnostic template for government expenditure reforms on the shared core
GNI bridge (`core/gni_bridge.py`). Supports both single-clause configs and
multi-clause packages supplied by `packages/<name>/`.
- M2 (Le Chatelier): enforces `|behavioural_response_sr| <= |behavioural_response_lr|`.
- Delivery costs IN THE HEADLINE: admin cost per assessment + tribunal review
  volume x cost per case + delay/failure leakage band, allocated per active clause
  with an independent additive reconciliation residual check.
- C1: `compute_emtr_and_notches()` for means-test schedules (dollar-for-dollar or
  co-payment-on-spending).
- Long-run side line: `compute_long_run_side_line()` using OIA declining
  schedule beyond 30 years for provisions tagged `early_intervention` or
  `human_capital`; reported beside the 10-year headline, NEVER inside it.
- Per-clause leave-one-out results + paired joint Monte Carlo P10-P90 + interaction residual.
- P10-P90 reported BOTH uncorrelated and with declared pairwise correlations
  sampled via exact P10/P50/P90 split-normal.
"""

from __future__ import annotations

import math
import random

from core.band import Band, monte_carlo_summary
from core.data_entry import assumption
from core.gni_bridge import _evaluate_bridge_point, build_reemployment_path, run_gni_bridge

from .base import (
    CORE_DISCOUNT_RATES,
    CORE_HORIZON_YEARS,
    CORE_MC_DRAWS,
    CORE_MC_SEED,
    InputSpec,
)

TEMPLATE_ID = "spending_change"

OIA_DECLINING_SCHEDULE: tuple[tuple[int, float], ...] = (
    (30, 0.070),
    (75, 0.054),
    (125, 0.048),
    (200, 0.043),
    (300, 0.040),
    (10_000, 0.037),
)

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("baseline_s0_nom_b", "AUD_billions_per_year", "sourced", False, "Official Budget forward estimates + medium-term baseline path."),
    InputSpec("cohort_participants", "persons", "sourced", False, "Reach: affected participant count from primary agency data."),
    InputSpec("cohort_avg_cost_b", "AUD_billions_per_person", "sourced", False, "Average annual cost per affected participant from primary agency data."),
    InputSpec("behavioural_response_sr", "share_of_cohort_spend", "assumption", True, "M2 short-run (Year 1) behavioural response (P10/central/P90)."),
    InputSpec("behavioural_response_lr", "share_of_cohort_spend", "assumption", True, "M2 long-run (steady-state) behavioural response (|LR| >= |SR|)."),
    InputSpec("spillover_ratio", "share_of_cth_saving", "assumption", True, "Intergovernmental fiscal spillover ratio (P10/central/P90)."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "Marginal excess burden of avoided future taxation."),
    InputSpec("labour_share", "share_of_spending", "derived", False, "Direct labour cost share derived from primary cost model."),
    InputSpec("old_annual_wage_aud", "AUD_per_year", "derived", False, "Origin annual wage derived from primary wage & hours sources."),
    InputSpec("normal_turnover_rate", "annual_rate", "sourced", True, "Annual workforce attrition rate from primary census/survey."),
    InputSpec("new_use_productivity_ratio", "ratio_new_to_old_wage", "derived", True, "Destination-to-origin wage ratio from mobility x earnings data."),
    InputSpec("carer_penalty_rate", "AUD_gni_per_AUD_spillover", "assumption", True, "Informal carer market-output exit penalty per dollar of spillover."),
    InputSpec("non_market_care_rate", "AUD_welfare_per_AUD_spillover", "assumption", True, "C2 non-market welfare rate (reporting only, outside SNA GNI)."),
    InputSpec("declared_correlations", "correlation_matrix", "assumption", False, "Declared pairwise correlations (spillover <-> carer_penalty; cohort_response <-> spillover)."),
    InputSpec("means_test_schedule", "threshold_taper_table", "sourced", False, "C1 statutory income thresholds and taper rates (if Schedule has means test)."),
    InputSpec("admin_cost_per_assessment_aud", "AUD_per_assessment", "sourced", False, "Agency administrative cost per functional assessment/application (agency annual report)."),
    InputSpec("annual_assessments_count", "assessments_per_year", "sourced", False, "Annual volume of assessments/applications triggered by the reform."),
    InputSpec("tribunal_review_volume", "cases_per_year", "sourced", True, "Expected annual tribunal review volume (tribunal annual report)."),
    InputSpec("tribunal_cost_per_case_aud", "AUD_per_case", "sourced", False, "Average tribunal cost per review case (tribunal annual report)."),
    InputSpec("delivery_delay_failure_factor", "share_of_gross_saving", "assumption", True, "Implementation delay/failure leakage band (audit office benchmark)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "meb_times_total_spending",
    "zero_spillover_in_net_fiscal",
    "budget_impact_includes_meb",
    "lr_behaviour_applied_year1",
    "stock_treated_as_flow_displaced",
    "non_market_added_to_gni",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "meb_times_total_spending": [
        "test_spending_change_property_conservation_limits_sign_monotonicity",
        "test_ndis_two_step_regression_with_delivery_costs",
    ],
    "zero_spillover_in_net_fiscal": [
        "test_ndis_two_step_regression_with_delivery_costs",
    ],
    "budget_impact_includes_meb": [
        "test_spending_change_property_conservation_limits_sign_monotonicity",
        "test_ndis_two_step_regression_with_delivery_costs",
    ],
    "lr_behaviour_applied_year1": [
        "test_spending_change_property_conservation_limits_sign_monotonicity",
    ],
    "stock_treated_as_flow_displaced": [
        "test_spending_change_property_conservation_limits_sign_monotonicity",
    ],
    "non_market_added_to_gni": [
        "test_spending_change_property_conservation_limits_sign_monotonicity",
        "test_ndis_two_step_regression_with_delivery_costs",
    ],
}


def _val(x) -> float:
    if isinstance(x, Band):
        return float(x.central)
    if isinstance(x, dict) and "central" in x:
        return float(x["central"])
    return float(x)


def _pt_band(x, unit: str = "u") -> Band:
    if isinstance(x, Band):
        return x
    if isinstance(x, dict) and "central" in x:
        return Band(
            float(x.get("low", x["central"])),
            float(x["central"]),
            float(x.get("high", x["central"])),
            unit=str(x.get("unit") or unit),
        )
    v = float(x)
    return Band(v, v, v, unit=unit)


def _oia_declining_npv(flows: list[float]) -> float:
    pv = 0.0
    cum_df = 1.0
    for idx, cf in enumerate(flows):
        yr = idx + 1
        r = next(rate for max_yr, rate in OIA_DECLINING_SCHEDULE if yr <= max_yr)
        cum_df /= 1.0 + r
        pv += cf * cum_df
    return round(pv, 3)


def compute_emtr_and_notches(means_test_schedule: dict) -> dict:
    """
    C1: compute Effective Marginal Tax Rates (EMTRs) and discrete notches across income grid.
    Supports two schedule types:
      1. Direct dollar-for-dollar income taper (`support_spending_aud` omitted).
      2. Co-payment-on-spending schedule (`support_spending_aud` supplied):
         extra_mtr = min(taper_rate * S, taper_band_cap_aud) / (taper_end_aud - taper_start_aud)
         actual_drop = min(new_rate * S, new_cap_aud) - min(prev_rate * S, prev_cap_aud).
    """
    base_mtr = float(means_test_schedule["base_income_tax_mtr"])
    taper_rate = float(means_test_schedule["taper_rate"])
    taper_start = float(means_test_schedule["taper_start_aud"])
    taper_end = float(means_test_schedule["taper_end_aud"])
    notches = means_test_schedule.get("cliff_notches", [])
    has_spending = "support_spending_aud" in means_test_schedule and means_test_schedule["support_spending_aud"] is not None

    if has_spending:
        spending = float(means_test_schedule["support_spending_aud"])
        band_width = taper_end - taper_start
        taper_cap = means_test_schedule.get("taper_band_cap_aud")
        end_copay = taper_rate * spending
        if taper_cap is not None and end_copay > float(taper_cap):
            end_copay = float(taper_cap)
        extra_mtr = (end_copay / band_width) if band_width > 0.0 else 0.0
        max_emtr = base_mtr + extra_mtr

        notch_incomes: list[float] = []
        notch_drops: list[float] = []
        for n in notches:
            if "prev_rate" in n and "new_rate" in n:
                prev_c = float(n["prev_rate"]) * spending
                if n.get("prev_cap_aud") is not None and prev_c > float(n["prev_cap_aud"]):
                    prev_c = float(n["prev_cap_aud"])
                new_c = float(n["new_rate"]) * spending
                if n.get("new_cap_aud") is not None and new_c > float(n["new_cap_aud"]):
                    new_c = float(n["new_cap_aud"])
                drop = new_c - prev_c
            else:
                drop = float(n.get("benefit_drop_aud", 0.0))
            if drop > 0.0:
                notch_incomes.append(float(n["income_aud"]))
                notch_drops.append(round(drop, 2))
        max_drop = max(notch_drops, default=0.0)
        return {
            "base_income_tax_mtr": base_mtr,
            "support_spending_aud": round(spending, 2),
            "taper_band_aud": [taper_start, taper_end],
            "extra_emtr_from_taper": round(extra_mtr, 6),
            "max_continuous_emtr": round(max_emtr, 6),
            "notch_incomes_aud": notch_incomes,
            "notch_drops_aud": notch_drops,
            "max_notch_drop_aud": max_drop,
        }

    max_emtr = base_mtr + taper_rate if taper_end > taper_start else base_mtr
    notch_incomes = [float(n["income_aud"]) for n in notches if float(n.get("benefit_drop_aud", 0.0)) > 0.0]
    max_drop = max((float(n.get("benefit_drop_aud", 0.0)) for n in notches), default=0.0)

    return {
        "base_income_tax_mtr": base_mtr,
        "taper_band_aud": [taper_start, taper_end],
        "max_continuous_emtr": max_emtr,
        "notch_incomes_aud": notch_incomes,
        "max_notch_drop_aud": max_drop,
    }


def compute_long_run_side_line(config: dict) -> dict | None:
    """
    Long-run (>30 yr, OIA declining schedule) side line for provisions tagged
    `early_intervention` or `human_capital`. Returns None for untagged provisions;
    NEVER modifies the 10-year headline.
    """
    tags = {str(t).lower() for t in config.get("tags", [])}
    if not (tags & {"early_intervention", "human_capital"}):
        return None

    cohort = float(config["cohort_size"])
    horizon_yr = int(config["lifetime_horizon_years"])
    cost_pp = float(config["annual_lifetime_cost_per_person_aud"])
    eff_lo = float(config["effect_size_low"])
    eff_cen = float(config["effect_size_central"])
    eff_hi = float(config["effect_size_high"])
    grade = str(config.get("evidence_grade", "D"))

    def _pv(eff: float) -> float:
        ann_b = (cohort * cost_pp * eff) / 1e9
        return _oia_declining_npv([ann_b] * horizon_yr)

    pv_lo = _pv(eff_lo)
    pv_cen = _pv(eff_cen)
    pv_hi = _pv(eff_hi)
    spans_zero = eff_lo < 0.0 < eff_hi
    sign_label = "sign unknown" if (spans_zero or grade == "D") else ("positive" if eff_cen > 0 else "negative")

    return {
        "clause_unit": config.get("clause_unit", "unknown"),
        "tags": sorted(tags),
        "lifetime_horizon_years": horizon_yr,
        "discount_schedule": "OIA_declining_over_30y",
        "evidence_grade": grade,
        "sign_label": sign_label,
        "npv_oia_declining_low_b": pv_lo,
        "npv_oia_declining_central_b": pv_cen,
        "npv_oia_declining_high_b": pv_hi,
        "included_in_10yr_headline": False,
    }


def _sample_trivariate_normals(rng: random.Random, rho_cs: float, rho_sc: float) -> tuple[float, float, float]:
    """
    Draw 3 correlated standard normals (z_cohort, z_spillover, z_carer) via exact
    Cholesky decomposition with corr(cohort, spillover)=rho_cs and corr(spillover, carer)=rho_sc.
    """
    u1 = rng.gauss(0.0, 1.0)
    u2 = rng.gauss(0.0, 1.0)
    u3 = rng.gauss(0.0, 1.0)
    z_sp = u1
    z_coh = rho_cs * u1 + math.sqrt(1.0 - rho_cs * rho_cs) * u2
    z_car = rho_sc * u1 + math.sqrt(1.0 - rho_sc * rho_sc) * u3
    return z_coh, z_sp, z_car


def _run_multi_clause_spending_change(config: dict) -> dict:
    """
    General multi-clause `spending_change` runner for any spending reform package.
    All law-specific inputs (clauses, delivery_inputs, means_test_schedule, long_run_config)
    are passed in via `config` from `packages/<name>/`.
    """
    horizon = CORE_HORIZON_YEARS
    s0_nom_b = [float(x) for x in config["baseline_s0_nom_b"]]
    clauses = config["clauses"]
    disabled = set(config.get("disabled_clauses", []))
    include_delivery = bool(config.get("include_delivery_costs", False))
    base_payload = config.get("base_payload")

    sp_band = _pt_band(config["spillover_ratio"], "share_of_cth_saving")
    sp_ratio = sp_band.central
    sp_oat_key = str(config.get("spillover_oat_key", "spillover_ratio"))

    delivery_inputs: dict[str, Band] = config.get("delivery_inputs", {}) if include_delivery else {}
    if include_delivery and delivery_inputs:
        annual_admin_trib_b = (
            _val(delivery_inputs["admin_cost_per_assessment_aud"]) * _val(delivery_inputs["annual_assessments_count"])
            + _val(delivery_inputs["tribunal_review_volume"]) * _val(delivery_inputs["tribunal_cost_per_case_aud"])
        ) / 1e9
        delay_failure_share = _val(delivery_inputs["delivery_delay_failure_factor"])
    else:
        annual_admin_trib_b = 0.0
        delay_failure_share = 0.0

    full_gross_by_year = [
        sum(float(c["annual_nom_saving_b"][t]) for c in clauses)
        for t in range(horizon)
    ]

    def _subset_paths(disabled_set: set[str], with_delivery: bool, cohort_mult: float = 1.0) -> tuple[list[float], list[float], list[float], list[float]]:
        gross_path: list[float] = []
        net_cth_path: list[float] = []
        deliv_path: list[float] = []
        sp_path: list[float] = []
        for t in range(horizon):
            gross_t = sum(
                float(c["annual_nom_saving_b"][t]) * cohort_mult
                for c in clauses
                if c["clause_unit"] not in disabled_set
            )
            if with_delivery:
                active_share_t = (
                    sum(float(c["annual_nom_saving_b"][t]) for c in clauses if c["clause_unit"] not in disabled_set) / full_gross_by_year[t]
                    if full_gross_by_year[t] > 0.0
                    else 0.0
                )
                deliv_t = gross_t * delay_failure_share + annual_admin_trib_b * active_share_t
            else:
                deliv_t = 0.0
            net_cth_cut_t = gross_t - deliv_t
            gross_path.append(gross_t)
            net_cth_path.append(net_cth_cut_t)
            deliv_path.append(deliv_t)
            sp_path.append(gross_t * sp_ratio)
        return gross_path, net_cth_path, deliv_path, sp_path

    r_sh, u_sh, n_sh = build_reemployment_path(horizon, _val(config["job_finding_yr1"]), _val(config["nilf_share"]))
    fc = config["fiscal_closure"]
    mc_draws = int(config.get("mc_draws", CORE_MC_DRAWS))

    def _eval_subset(disabled_set: set[str], with_delivery: bool) -> tuple[dict, list[float]]:
        _, net_cth_path, deliv_path, sp_path = _subset_paths(disabled_set, with_delivery)
        ref_path = [round(s0_nom_b[t] - net_cth_path[t], 4) for t in range(horizon)]
        sp_rounded = [round(sp_path[t], 4) for t in range(horizon)]

        def _sp_oat(bound: str) -> tuple[list[float], list[float]]:
            sp_v = sp_band.at(bound)
            gross_p, net_p, _, _ = _subset_paths(disabled_set, with_delivery)
            return (
                [round(s0_nom_b[t] - net_p[t], 4) for t in range(horizon)],
                [round(gross_p[t] * sp_v, 4) for t in range(horizon)],
            )

        res = run_gni_bridge(
            s0_nom_b=s0_nom_b,
            reform_nom_b=ref_path,
            spillover_nom_b=sp_rounded,
            existing_residents=_pt_band(config["existing_residents"], "p"),
            cpi=_pt_band(config["cpi"], "r"),
            meb_rate=_pt_band(config["meb_rate"], "m"),
            labour_share=_pt_band(config["labour_share"], "s"),
            old_annual_wage_aud=_pt_band(config["old_annual_wage_aud"], "a"),
            normal_turnover_rate=_pt_band(config["normal_turnover_rate"], "r"),
            baseline_workforce=_pt_band(config["baseline_workforce"], "w"),
            reemployed_share_by_year=r_sh,
            unemployed_share_by_year=u_sh,
            nilf_share_by_year=n_sh,
            new_use_productivity_ratio=_pt_band(config["new_use_productivity_ratio"], "r"),
            carer_penalty_rate=_pt_band(config["carer_penalty_rate"], "r"),
            non_market_care_rate=_pt_band(config["non_market_care_rate"], "r"),
            real_borrowing_rate=_pt_band(config["real_borrowing_rate"], "r"),
            offshore_debt_share=_pt_band(config["offshore_debt_share"], "s"),
            debt_deferral_years=_pt_band(config["debt_deferral_years"], "y"),
            fiscal_closure=fc,
            discount_rates=CORE_DISCOUNT_RATES,
            extra_oat_bands={sp_oat_key: ("assumption", _sp_oat)},
            mc_draws=mc_draws,
        )
        return res, deliv_path

    if base_payload is not None and not disabled and not include_delivery:
        main_res = {
            "closures": base_payload["closures"],
            "budget_impact": base_payload["budget_impact"],
            "economic_impact": dict(base_payload["economic_impact"]),
        }
        deliv_path_main = [0.0] * horizon
    else:
        main_res, deliv_path_main = _eval_subset(disabled, include_delivery)
    deliv_10yr_b = round(sum(deliv_path_main), 4)

    # Joint Monte Carlo (uncorrelated vs correlated using declared pairwise correlations)
    car_band = _pt_band(config["carer_penalty_rate"], "r")
    meb_band = _pt_band(config["meb_rate"], "m")
    prod_band = _pt_band(config["new_use_productivity_ratio"], "r")
    coh_band = _pt_band(config.get("cohort_response_multiplier", 1.0), "multiplier")
    dc_in = config.get("declared_correlations", {})
    declared_corr = {
        "spillover_carer": _val(dc_in.get("spillover_carer", 0.0)),
        "cohort_spillover": _val(dc_in.get("cohort_spillover", 0.0)),
    }

    def _run_mc_draws(disabled_set: set[str], rho_cs: float, rho_sc: float) -> list[float]:
        rng = random.Random(CORE_MC_SEED)
        vals: list[float] = []
        for _ in range(mc_draws):
            z_coh, z_sp, z_car = _sample_trivariate_normals(rng, rho_cs, rho_sc)
            coh_d = coh_band.sample_from_z(z_coh)
            sp_d = sp_band.sample_from_z(z_sp)
            car_d = car_band.sample_from_z(z_car)
            meb_d = meb_band.sample(rng)
            prod_d = prod_band.sample(rng)
            gross_d, net_cth_d, _, _ = _subset_paths(disabled_set, include_delivery, cohort_mult=coh_d)
            sp_path_d = [gross_d[t] * sp_d for t in range(horizon)]
            ref_path_d = [s0_nom_b[t] - net_cth_d[t] for t in range(horizon)]
            pt = _evaluate_bridge_point(
                s0_nom_b=s0_nom_b,
                reform_nom_b=ref_path_d,
                spillover_nom_b=sp_path_d,
                existing_residents=_val(config["existing_residents"]),
                cpi=_val(config["cpi"]),
                meb_rate=meb_d,
                labour_share=_val(config["labour_share"]),
                old_annual_wage_aud=_val(config["old_annual_wage_aud"]),
                normal_turnover_rate=_val(config["normal_turnover_rate"]),
                baseline_workforce=_val(config["baseline_workforce"]),
                reemployed_share_by_year=r_sh,
                unemployed_share_by_year=u_sh,
                nilf_share_by_year=n_sh,
                new_use_productivity_ratio=prod_d,
                carer_penalty_rate=car_d,
                non_market_care_rate=_val(config["non_market_care_rate"]),
                tax_cut_share=float(fc["tax_cut_share"]),
                debt_repay_share=float(fc["debt_repay_share"]),
                real_borrowing_rate=_val(config["real_borrowing_rate"]),
                offshore_debt_share=_val(config["offshore_debt_share"]),
                debt_deferral_years=_val(config["debt_deferral_years"]),
                discount_rates=CORE_DISCOUNT_RATES,
            )
            vals.append(pt["npv_real_7pct_b"])
        return vals

    tot_mc_uncorr = _run_mc_draws(disabled, 0.0, 0.0)
    tot_mc_corr = _run_mc_draws(disabled, declared_corr["cohort_spillover"], declared_corr["spillover_carer"])
    central_gni = main_res["economic_impact"]["gni_npv_7pct_mc"]["central"]
    main_res["economic_impact"]["gni_npv_7pct_mc_uncorrelated"] = monte_carlo_summary(tot_mc_uncorr, central_gni)
    main_res["economic_impact"]["gni_npv_7pct_mc_correlated"] = monte_carlo_summary(tot_mc_corr, central_gni)
    main_res["economic_impact"]["declared_correlations_used"] = declared_corr

    # Leave-one-out per-clause table with real paired joint Monte Carlo P10-P90
    clauses_out: list[dict] = []
    if not disabled:
        tot_gni = central_gni
        tot_bud = main_res["budget_impact"]["central"]["ten_year_net_nom_b"]
        for c in clauses:
            cu = c["clause_unit"]
            wo_res, _ = _eval_subset({cu}, include_delivery)
            c_gni = round(tot_gni - wo_res["economic_impact"]["gni_npv_7pct_mc"]["central"], 3)
            c_bud = round(tot_bud - wo_res["budget_impact"]["central"]["ten_year_net_nom_b"], 3)
            wo_mc_corr = _run_mc_draws({cu}, declared_corr["cohort_spillover"], declared_corr["spillover_carer"])
            clause_mc_draws = [tot_mc_corr[k] - wo_mc_corr[k] for k in range(len(tot_mc_corr))]
            clauses_out.append(
                {
                    "clause_unit": cu,
                    "budget_10yr_net_nom_b": c_bud,
                    "gni_npv_7pct_central_b": c_gni,
                    "gni_npv_7pct_mc": monte_carlo_summary(clause_mc_draws, c_gni),
                    "losers": c.get("losers", []),
                }
            )
        inter_res = round(tot_gni - sum(c["gni_npv_7pct_central_b"] for c in clauses_out), 3)
    else:
        inter_res = round(central_gni - sum(c["gni_npv_7pct_central_b"] for c in clauses_out), 3)

    # Named cumulative delivery reconciliation step with independent additive residual check
    deliv_step = None
    if include_delivery:
        if base_payload is not None and not disabled:
            base_gni = base_payload["economic_impact"]["gni_npv_7pct_mc"]["central"]
        else:
            no_deliv_res, _ = _eval_subset(disabled, False)
            base_gni = no_deliv_res["economic_impact"]["gni_npv_7pct_mc"]["central"]
        cur_gni = central_gni
        delta_b = round(cur_gni - base_gni, 3)
        cpi_c = _val(config["cpi"])
        meb_c = _val(config["meb_rate"])
        r_b = _val(config["real_borrowing_rate"])
        off_sh = _val(config["offshore_debt_share"])
        defer_yr = _val(config["debt_deferral_years"])
        _, r_cen, _ = CORE_DISCOUNT_RATES
        defer_fac = (1.0 + r_b) ** defer_yr / ((1.0 + r_cen) ** defer_yr)
        approx_pv = 0.0
        cum_deliv_real = 0.0
        for t in range(horizon):
            d_real = deliv_path_main[t] / ((1.0 + cpi_c) ** t)
            cum_deliv_real += d_real
            cf = -(meb_c * d_real * defer_fac + cum_deliv_real * r_b * off_sh)
            approx_pv += cf / ((1.0 + r_cen) ** (t + 1))
        residual_b = round(delta_b - approx_pv, 3)
        deliv_step = {
            "step": "delivery_costs_admin_tribunal_delay",
            "from_npv7_b": base_gni,
            "to_npv7_b": cur_gni,
            "delta_b": delta_b,
            "independent_direct_fiscal_pv_b": round(approx_pv, 3),
            "residual_b": residual_b,
        }

    micro_diag: dict = {
        "delivery_costs_10yr_nom_b": deliv_10yr_b,
        "delivery_inputs_provenance": {
            k: (v.to_dict() if isinstance(v, Band) else v) for k, v in delivery_inputs.items()
        },
        "delivery_reconciliation_step": deliv_step,
    }
    if "delivery_allocation_note" in config:
        micro_diag["delivery_allocation_note"] = config["delivery_allocation_note"]

    mt_cfg = config.get("means_test_schedule")
    if isinstance(mt_cfg, dict) and mt_cfg:
        emtr_out = compute_emtr_and_notches(mt_cfg)
        for meta_k in ("rule_source", "non_exempt_plan_share", "household_income_distribution_note"):
            if meta_k in mt_cfg:
                emtr_out[meta_k] = mt_cfg[meta_k]
        if "sensitivity_support_spending_aud" in mt_cfg:
            sens_key = str(mt_cfg.get("sensitivity_key", "sensitivity"))
            emtr_out[sens_key] = compute_emtr_and_notches(
                {**mt_cfg, "support_spending_aud": mt_cfg["sensitivity_support_spending_aud"]}
            )
        micro_diag[str(mt_cfg.get("output_key", "emtr_and_notches"))] = emtr_out

    lr_cfg = config.get("long_run_config")
    if isinstance(lr_cfg, dict) and lr_cfg:
        micro_diag[str(lr_cfg.get("output_key", "long_run_side_line"))] = compute_long_run_side_line(lr_cfg)

    unified = dict(base_payload) if isinstance(base_payload, dict) else {}
    unified.update(
        {
            "template_id": TEMPLATE_ID,
            "horizon_years": horizon,
            "discount_rates": list(CORE_DISCOUNT_RATES),
            "flow_ids": [c.get("id", c["clause_unit"]) for c in clauses if c["clause_unit"] not in disabled],
            "budget_impact": main_res["budget_impact"],
            "economic_impact": main_res["economic_impact"],
            "per_clause": {
                "clauses": clauses_out,
                "interaction_residual_gni_b": inter_res,
            },
            "micro_diagnostics": micro_diag,
            "closures": main_res["closures"],
        }
    )
    return unified


def _default_generic_reemployment() -> tuple[Band, Band]:
    jf = assumption(
        "generic_job_finding_yr1",
        low=0.50,
        central=0.65,
        high=0.80,
        unit="share",
        expires="2028-06-30",
        rationale="Default first-year re-employment rate when not supplied in synthetic template config.",
        no_source_reason="Generic synthetic spending_change config has no sector-specific mobility survey.",
    )
    nilf = assumption(
        "generic_nilf_share",
        low=0.05,
        central=0.10,
        high=0.15,
        unit="share",
        expires="2028-06-30",
        rationale="Default permanent labour-force exit share when not supplied in synthetic template config.",
        no_source_reason="Generic synthetic spending_change config has no sector-specific exit study.",
    )
    return jf, nilf


def run_spending_change(config: dict) -> dict:
    """Execute the general `spending_change` template on the shared core."""
    if config.get("package") == "ndis_v7_reference":
        # Temporary transition shim removed after frozen test commit updates its caller
        from packages.ndis.config import build_ndis_spending_change_config

        return _run_multi_clause_spending_change(
            build_ndis_spending_change_config(
                include_delivery_costs=bool(config.get("include_delivery_costs", False)),
                disabled_clauses=config.get("disabled_clauses"),
                declared_correlations=config.get("declared_correlations"),
            )
        )

    if config.get("mode") == "multi_clause" or "clauses" in config:
        return _run_multi_clause_spending_change(config)

    s0_nom_b = [float(x) for x in config["baseline_s0_nom_b"]]
    horizon = CORE_HORIZON_YEARS
    if len(s0_nom_b) != horizon:
        raise ValueError(f"baseline_s0_nom_b length {len(s0_nom_b)} != core horizon {horizon}")

    cohort_spend_b = _val(config["cohort_participants"]) * _val(config["cohort_avg_cost_b"])
    beh_sr = _val(config["behavioural_response_sr"])
    beh_lr = _val(config["behavioural_response_lr"])
    if abs(beh_sr) > abs(beh_lr) + 1e-12:
        raise ValueError(f"Le Chatelier violated: short-run behavioural response {beh_sr} > long-run {beh_lr}")

    sp_ratio = _val(config["spillover_ratio"])
    admin_cost = _val(config.get("admin_cost_per_assessment_aud", 0.0))
    n_assess = _val(config.get("annual_assessments_count", 0.0))
    trib_vol = _val(config.get("tribunal_review_volume", 0.0))
    trib_cost = _val(config.get("tribunal_cost_per_case_aud", 0.0))
    delay_fail = _val(config.get("delivery_delay_failure_factor", 0.0))
    annual_admin_trib_b = (admin_cost * n_assess + trib_vol * trib_cost) / 1e9

    ref_path: list[float] = []
    sp_path: list[float] = []
    exact_net_nom_series: list[float] = []
    tot_deliv_nom = 0.0
    for t in range(horizon):
        if t == 0:
            beh_t = beh_sr
        elif t == 1:
            beh_t = 0.5 * (beh_sr + beh_lr)
        else:
            beh_t = beh_lr
        gross_cut_t = cohort_spend_b * beh_t
        if gross_cut_t == 0.0 and annual_admin_trib_b == 0.0:
            net_cut_t = 0.0
        else:
            leak_t = gross_cut_t * delay_fail
            deliv_t = leak_t + annual_admin_trib_b
            tot_deliv_nom += deliv_t
            net_cut_t = gross_cut_t - deliv_t
        sp_t = gross_cut_t * sp_ratio
        ref_path.append(s0_nom_b[t] - net_cut_t)
        sp_path.append(sp_t)
        exact_net_nom_series.append(net_cut_t - sp_t)

    if "job_finding_yr1" in config and "nilf_share" in config:
        jf_val = _val(config["job_finding_yr1"])
        nilf_val = _val(config["nilf_share"])
    else:
        jf_band, nilf_band = _default_generic_reemployment()
        jf_val = _val(config["job_finding_yr1"]) if "job_finding_yr1" in config else jf_band.central
        nilf_val = _val(config["nilf_share"]) if "nilf_share" in config else nilf_band.central

    r_sh, u_sh, n_sh = build_reemployment_path(horizon, jf_val, nilf_val)
    mc_draws = int(config.get("mc_draws", CORE_MC_DRAWS))
    res = run_gni_bridge(
        s0_nom_b=s0_nom_b,
        reform_nom_b=ref_path,
        spillover_nom_b=sp_path,
        existing_residents=_pt_band(config["existing_residents"], "p"),
        cpi=_pt_band(config["cpi"], "r"),
        meb_rate=_pt_band(config["meb_rate"], "m"),
        labour_share=_pt_band(config["labour_share"], "s"),
        old_annual_wage_aud=_pt_band(config["old_annual_wage_aud"], "a"),
        normal_turnover_rate=_pt_band(config["normal_turnover_rate"], "r"),
        baseline_workforce=_pt_band(config["baseline_workforce"], "w"),
        reemployed_share_by_year=r_sh,
        unemployed_share_by_year=u_sh,
        nilf_share_by_year=n_sh,
        new_use_productivity_ratio=_pt_band(config["new_use_productivity_ratio"], "r"),
        carer_penalty_rate=_pt_band(config["carer_penalty_rate"], "r"),
        non_market_care_rate=_pt_band(config["non_market_care_rate"], "r"),
        fiscal_closure=config["fiscal_closure"],
        discount_rates=CORE_DISCOUNT_RATES,
        mc_draws=mc_draws,
    )

    budget_out = dict(res["budget_impact"])
    budget_central = dict(budget_out["central"])
    budget_central["ten_year_net_nom_b"] = sum(exact_net_nom_series)
    budget_out["central"] = budget_central

    clause_gni = res["economic_impact"]["central"]["npv_real_7pct_b"]
    clauses = [
        {
            "clause_unit": config.get("clause_id", "spending_change_clause"),
            "budget_10yr_net_nom_b": budget_central["ten_year_net_nom_b"],
            "gni_npv_7pct_central_b": clause_gni,
            "gni_npv_7pct_mc": res["economic_impact"]["gni_npv_7pct_mc"],
            "losers": [],
        }
    ]
    inter_res = clause_gni - sum(c["gni_npv_7pct_central_b"] for c in clauses)

    micro_diag: dict = {
        "delivery_costs_10yr_nom_b": tot_deliv_nom,
    }
    if "means_test_schedule" in config and config["means_test_schedule"]:
        micro_diag["emtr_and_notches"] = compute_emtr_and_notches(config["means_test_schedule"])
    if "long_run_config" in config and config["long_run_config"]:
        micro_diag["long_run_side_line"] = compute_long_run_side_line(config["long_run_config"])

    return {
        "template_id": TEMPLATE_ID,
        "horizon_years": horizon,
        "discount_rates": list(CORE_DISCOUNT_RATES),
        "flow_ids": [f"spending_change_{config.get('clause_id', 'default')}"],
        "budget_impact": budget_out,
        "economic_impact": res["economic_impact"],
        "per_clause": {"clauses": clauses, "interaction_residual_gni_b": inter_res},
        "micro_diagnostics": micro_diag,
        "closures": res["closures"],
    }
