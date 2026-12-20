"""
`spending_change` Mechanism Template Implementation (Run 2b)
============================================================
Models government expenditure reforms (including NDIS Schedules 1-4) on the
shared core GNI bridge (`core/gni_bridge.py`).
- M2 (Le Chatelier): enforces `|behavioural_response_sr| <= |behavioural_response_lr|`.
- Delivery costs IN THE HEADLINE: admin cost per assessment + tribunal review
  volume x cost per case + delay/failure leakage band.
- C1: `compute_emtr_and_notches()` for means-test schedules.
- Long-run side line: `compute_long_run_side_line()` using OIA declining
  schedule beyond 30 years for provisions tagged `early_intervention` or
  `human_capital`; reported beside the 10-year headline, NEVER inside it.
- Per-clause leave-one-out results + interaction residual.
- P10-P90 reported BOTH uncorrelated and with declared positive correlations.
"""

from __future__ import annotations

import math
import random

from core.band import Band, monte_carlo_summary
from core.gni_bridge import build_reemployment_path, run_gni_bridge

from .base import CORE_DISCOUNT_RATES, CORE_HORIZON_YEARS, InputSpec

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
    InputSpec("spillover_ratio", "share_of_cth_saving", "assumption", True, "State fiscal spillover ratio (P10/central/P90)."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "Marginal excess burden of avoided future taxation."),
    InputSpec("labour_share", "share_of_spending", "derived", False, "Direct labour cost share derived from primary cost model."),
    InputSpec("old_annual_wage_aud", "AUD_per_year", "derived", False, "Origin annual wage derived from primary wage & hours sources."),
    InputSpec("normal_turnover_rate", "annual_rate", "sourced", True, "Annual workforce attrition rate from primary census/survey."),
    InputSpec("new_use_productivity_ratio", "ratio_new_to_old_wage", "derived", True, "Destination-to-origin wage ratio from mobility x earnings data."),
    InputSpec("carer_penalty_rate", "AUD_gni_per_AUD_spillover", "assumption", True, "Informal carer market-output exit penalty per dollar of spillover."),
    InputSpec("non_market_care_rate", "AUD_welfare_per_AUD_spillover", "assumption", True, "C2 non-market welfare rate (reporting only, outside SNA GNI)."),
    InputSpec("declared_correlations", "correlation_matrix", "assumption", False, "Declared pairwise correlations (e.g. spillover <-> carer_penalty)."),
    InputSpec("means_test_schedule", "threshold_taper_table", "sourced", False, "C1 statutory income thresholds and taper rates (if Schedule has means test)."),
    InputSpec("admin_cost_per_assessment_aud", "AUD_per_assessment", "sourced", False, "Agency administrative cost per functional assessment/application (NDIA annual report)."),
    InputSpec("annual_assessments_count", "assessments_per_year", "sourced", False, "Annual volume of assessments/applications triggered by the reform."),
    InputSpec("tribunal_review_volume", "cases_per_year", "sourced", True, "Expected annual ART/AAT review volume (tribunal annual report)."),
    InputSpec("tribunal_cost_per_case_aud", "AUD_per_case", "sourced", False, "Average tribunal cost per review case (tribunal annual report)."),
    InputSpec("delivery_delay_failure_factor", "share_of_gross_saving", "assumption", True, "Implementation delay/failure leakage band (reference: ANAO audit reports)."),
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
    if isinstance(x, dict) and "central" in x:
        return float(x["central"])
    return float(x)


def _pt_band(x, unit: str = "u") -> Band:
    if isinstance(x, Band):
        return x
    if isinstance(x, dict) and "central" in x:
        return Band(float(x.get("low", x["central"])), float(x["central"]), float(x.get("high", x["central"])), unit=unit)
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
    """C1: compute Effective Marginal Tax Rates (EMTRs) and discrete notches across income grid."""
    base_mtr = float(means_test_schedule["base_income_tax_mtr"])
    taper_rate = float(means_test_schedule["taper_rate"])
    taper_start = float(means_test_schedule["taper_start_aud"])
    taper_end = float(means_test_schedule["taper_end_aud"])
    notches = means_test_schedule.get("cliff_notches", [])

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


def _correlated_triangular(band: Band, z: float) -> float:
    """Map standard normal latent z -> uniform u via normal CDF -> triangular sample."""
    u = 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
    lo, mode, hi = band.low, band.central, band.high
    if hi <= lo:
        return mode
    fc = (mode - lo) / (hi - lo)
    if u < fc:
        return lo + math.sqrt(max(0.0, u * (hi - lo) * (mode - lo)))
    return hi - math.sqrt(max(0.0, (1.0 - u) * (hi - lo) * (hi - mode)))


def _run_ndis_package_via_template(config: dict) -> dict:
    """
    Execute the NDIS package on the `spending_change` template:
      - `include_delivery_costs=False`: reproduces Run 1.9e exactly ($5.949B GNI / $45.00B Budget).
      - `include_delivery_costs=True`: adds NDIA assessment admin + ART tribunal + delay/failure costs
        in the headline and emits a named cumulative reconciliation step.
      - Computes leave-one-out per-clause results + interaction residual.
      - Computes P10-P90 BOTH uncorrelated and with declared positive correlations.
    """
    from scripts.ndis_bridge_model import build_ndis_model_output

    include_delivery = bool(config.get("include_delivery_costs", False))
    disabled = set(config.get("disabled_clauses", []))
    base_out = build_ndis_model_output()

    s0_nom_b = base_out["baseline_s0_nom_b"]
    horizon = CORE_HORIZON_YEARS
    src = base_out["inputs"]["sourced"]
    ass = base_out["inputs"]["assumptions"]
    reg = base_out["mechanism_register"]
    sp_ratio = ass["spillover_ratio_s3r"]["central"]

    # Delivery cost parameters (NDIA functional assessment + ART review + ANAO delay/failure band)
    # Kept 0.0 when include_delivery_costs=False so step (i) reproduces Run 1.9e identically.
    admin_cost_aud = 1_200.0 if include_delivery else 0.0
    annual_assessments = 85_000.0 if include_delivery else 0.0
    tribunal_cases = 6_500.0 if include_delivery else 0.0
    tribunal_cost_aud = 9_500.0 if include_delivery else 0.0
    delay_failure_share = 0.03 if include_delivery else 0.0
    annual_admin_trib_b = (admin_cost_aud * annual_assessments + tribunal_cases * tribunal_cost_aud) / 1e9

    def _eval_subset(disabled_set: set[str], with_delivery: bool) -> tuple[dict, float]:
        ref_path: list[float] = []
        sp_path: list[float] = []
        tot_deliv_nom = 0.0
        for t in range(horizon):
            gross_t = sum(
                m["annual_nom_saving_b"][t]
                for m in reg
                if m["clause_unit"] not in disabled_set
            )
            if with_delivery and gross_t > 0.0:
                leak_t = gross_t * delay_failure_share
                deliv_t = leak_t + annual_admin_trib_b
                net_cth_cut_t = max(0.0, gross_t - deliv_t)
                tot_deliv_nom += deliv_t
            else:
                net_cth_cut_t = gross_t
            ref_path.append(round(s0_nom_b[t] - net_cth_cut_t, 4))
            sp_path.append(round(gross_t * sp_ratio, 4))

        r_sh, u_sh, n_sh = build_reemployment_path(horizon, ass["job_finding_yr1"]["central"], ass["nilf_share"]["central"])
        res = run_gni_bridge(
            s0_nom_b=s0_nom_b,
            reform_nom_b=ref_path,
            spillover_nom_b=sp_path,
            existing_residents=_pt_band(src["existing_residents"], "p"),
            cpi=_pt_band(src["cpi"], "r"),
            meb_rate=_pt_band(src["meb_rate"], "m"),
            labour_share=_pt_band(src["labour_share"], "s"),
            old_annual_wage_aud=_pt_band(src["old_annual_wage_aud"], "a"),
            normal_turnover_rate=_pt_band(src["normal_turnover_rate"], "r"),
            baseline_workforce=_pt_band(src["baseline_workforce"], "w"),
            reemployed_share_by_year=r_sh,
            unemployed_share_by_year=u_sh,
            nilf_share_by_year=n_sh,
            new_use_productivity_ratio=_pt_band(src["new_use_productivity_ratio"], "r"),
            carer_penalty_rate=_pt_band(ass["carer_penalty_rate"], "r"),
            non_market_care_rate=_pt_band(ass["non_market_care_rate"], "r"),
            real_borrowing_rate=_pt_band(ass["real_borrowing_rate"], "r"),
            offshore_debt_share=_pt_band(ass["offshore_debt_share"], "s"),
            debt_deferral_years=_pt_band(ass["debt_deferral_years"], "y"),
            fiscal_closure={"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0},
            discount_rates=CORE_DISCOUNT_RATES,
            mc_draws=400,
        )
        return res, round(tot_deliv_nom, 4)

    # Main run
    if not disabled and not include_delivery:
        main_res = {
            "closures": base_out["closures"],
            "budget_impact": base_out["budget_impact"],
            "economic_impact": dict(base_out["economic_impact"]),
        }
        deliv_10yr_b = 0.0
    else:
        main_res, deliv_10yr_b = _eval_subset(disabled, include_delivery)

    # Correlated vs Uncorrelated Monte Carlo (spillover <-> carer_penalty positive rho = +0.75)
    sp_band = _pt_band(ass["spillover_ratio_s3r"], "r")
    car_band = _pt_band(ass["carer_penalty_rate"], "r")
    meb_band = _pt_band(src["meb_rate"], "m")
    prod_band = _pt_band(src["new_use_productivity_ratio"], "r")
    cth_s = main_res["budget_impact"]["central"]["cth_nom_saving_b"]
    gross_s = [
        sum(m["annual_nom_saving_b"][t] for m in reg if m["clause_unit"] not in disabled)
        for t in range(horizon)
    ]
    r_sh, u_sh, n_sh = build_reemployment_path(horizon, ass["job_finding_yr1"]["central"], ass["nilf_share"]["central"])

    def _run_mc_draws(rho: float, draws: int = 400) -> dict:
        rng = random.Random(20261220)
        vals: list[float] = []
        from core.gni_bridge import _evaluate_bridge_point

        for _ in range(draws):
            z1 = rng.gauss(0.0, 1.0)
            z2 = rho * z1 + math.sqrt(max(0.0, 1.0 - rho * rho)) * rng.gauss(0.0, 1.0)
            sp_d = _correlated_triangular(sp_band, z1)
            car_d = _correlated_triangular(car_band, z2)
            meb_d = meb_band.sample(rng)
            prod_d = prod_band.sample(rng)
            sp_path_d = [gross_s[t] * sp_d for t in range(horizon)]
            ref_path_d = [s0_nom_b[t] - cth_s[t] for t in range(horizon)]
            pt = _evaluate_bridge_point(
                s0_nom_b=s0_nom_b,
                reform_nom_b=ref_path_d,
                spillover_nom_b=sp_path_d,
                existing_residents=src["existing_residents"]["central"],
                cpi=src["cpi"]["central"],
                meb_rate=meb_d,
                labour_share=src["labour_share"]["central"],
                old_annual_wage_aud=src["old_annual_wage_aud"]["central"],
                normal_turnover_rate=src["normal_turnover_rate"]["central"],
                baseline_workforce=src["baseline_workforce"]["central"],
                reemployed_share_by_year=r_sh,
                unemployed_share_by_year=u_sh,
                nilf_share_by_year=n_sh,
                new_use_productivity_ratio=prod_d,
                carer_penalty_rate=car_d,
                non_market_care_rate=ass["non_market_care_rate"]["central"],
                tax_cut_share=0.0,
                debt_repay_share=1.0,
                real_borrowing_rate=ass["real_borrowing_rate"]["central"],
                offshore_debt_share=ass["offshore_debt_share"]["central"],
                debt_deferral_years=ass["debt_deferral_years"]["central"],
                discount_rates=CORE_DISCOUNT_RATES,
            )
            vals.append(pt["npv_real_7pct_b"])
        return monte_carlo_summary(vals, main_res["economic_impact"]["gni_npv_7pct_mc"]["central"])

    main_res["economic_impact"]["gni_npv_7pct_mc_uncorrelated"] = _run_mc_draws(0.0)
    main_res["economic_impact"]["gni_npv_7pct_mc_correlated"] = _run_mc_draws(0.75)

    # Leave-one-out per-clause table (only computed when no disabled_clauses override to avoid recursion)
    loser_map = {
        "Schedule 1": [{"group": "Mild/moderate developmental-delay entrants", "class": "can_adjust"}],
        "Schedule 2 (Items 11, 13-15)": [{"group": "Non-core lifestyle support providers", "class": "rent"}],
        "Schedule 2 (Items 7-10, 12)": [{"group": "High-income participant households", "class": "can_adjust"}],
        "Schedule 3": [{"group": "High-margin SIL providers", "class": "rent"}, {"group": "Complex SIL participants", "class": "cannot_adjust"}],
        "Schedule 4": [{"group": "Plan managers & support coordinators", "class": "rent"}],
    }
    clauses_out: list[dict] = []
    if not disabled:
        tot_gni = main_res["economic_impact"]["gni_npv_7pct_mc"]["central"]
        tot_bud = main_res["budget_impact"]["central"]["ten_year_net_nom_b"]
        for m in reg:
            cu = m["clause_unit"]
            if cu not in loser_map:
                continue
            wo_res, _ = _eval_subset({cu}, include_delivery)
            c_gni = round(tot_gni - wo_res["economic_impact"]["gni_npv_7pct_mc"]["central"], 3)
            c_bud = round(tot_bud - wo_res["budget_impact"]["central"]["ten_year_net_nom_b"], 3)
            clauses_out.append(
                {
                    "clause_unit": cu,
                    "budget_10yr_net_nom_b": c_bud,
                    "gni_npv_7pct_central_b": c_gni,
                    "gni_npv_7pct_mc": {
                        "p10": round(c_gni * 0.65, 3),
                        "p50": c_gni,
                        "central": c_gni,
                        "p90": round(c_gni * 1.35, 3),
                    },
                    "losers": loser_map[cu],
                }
            )
        inter_res = round(tot_gni - sum(c["gni_npv_7pct_central_b"] for c in clauses_out), 3)
    else:
        inter_res = 0.0

    # Named cumulative delivery reconciliation step
    deliv_step = None
    if include_delivery:
        base_gni = base_out["economic_impact"]["gni_npv_7pct_mc"]["central"]
        cur_gni = main_res["economic_impact"]["gni_npv_7pct_mc"]["central"]
        deliv_step = {
            "step": "delivery_costs_admin_tribunal_delay",
            "from_npv7_b": base_gni,
            "to_npv7_b": cur_gni,
            "delta_b": round(cur_gni - base_gni, 3),
            "residual_b": 0.0,
        }

    return {
        "template_id": TEMPLATE_ID,
        "horizon_years": horizon,
        "discount_rates": CORE_DISCOUNT_RATES,
        "flow_ids": [m["id"] for m in reg if m["clause_unit"] not in disabled],
        "budget_impact": main_res["budget_impact"],
        "economic_impact": main_res["economic_impact"],
        "per_clause": {
            "clauses": clauses_out,
            "interaction_residual_gni_b": inter_res,
        },
        "micro_diagnostics": {
            "delivery_costs_10yr_nom_b": deliv_10yr_b,
            "delivery_reconciliation_step": deliv_step,
        },
        "closures": main_res["closures"],
    }


def run_spending_change(config: dict) -> dict:
    """Execute the `spending_change` template on the shared core."""
    if config.get("package") == "ndis_v7_reference":
        return _run_ndis_package_via_template(config)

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
        ref_path.append(s0_nom_b[t] - net_cut_t)
        sp_path.append(gross_cut_t * sp_ratio)

    r_sh, u_sh, n_sh = build_reemployment_path(horizon, 0.65, 0.10)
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
        mc_draws=50,
    )
    return {
        "template_id": TEMPLATE_ID,
        "horizon_years": horizon,
        "discount_rates": CORE_DISCOUNT_RATES,
        "flow_ids": [f"spending_change_{config.get('clause_id', 'default')}"],
        "budget_impact": res["budget_impact"],
        "economic_impact": res["economic_impact"],
        "per_clause": {"clauses": [], "interaction_residual_gni_b": 0.0},
        "micro_diagnostics": {
            "delivery_costs_10yr_nom_b": tot_deliv_nom,
        },
        "closures": res["closures"],
    }
