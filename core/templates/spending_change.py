"""
`spending_change` Mechanism Template Implementation (Run 2b-fix)
================================================================
Models government expenditure reforms (including NDIS Schedules 1-4) on the
shared core GNI bridge (`core/gni_bridge.py`).
- M2 (Le Chatelier): enforces `|behavioural_response_sr| <= |behavioural_response_lr|`.
- Delivery costs IN THE HEADLINE: admin cost per assessment + tribunal review
  volume x cost per case + delay/failure leakage band, sourced from hashed
  NDIA Annual Report 2024-25 and ART Annual Report 2025-26 via get()/derive()/assumption().
- C1: `compute_emtr_and_notches()` wired into NDIS Schedule 2 output.
- Long-run side line: `compute_long_run_side_line()` using OIA declining
  schedule beyond 30 years for provisions tagged `early_intervention` or
  `human_capital`; wired into NDIS Schedule 1 output beside the 10-year headline.
- Per-clause leave-one-out results + real joint Monte Carlo P10-P90 + interaction residual.
- P10-P90 reported BOTH uncorrelated and with BOTH declared correlation pairs
  read from `declared_correlations` and sampled via exact P10/P50/P90 split-normal.
"""

from __future__ import annotations

import math
import random
import re
from pathlib import Path

from core.band import Band, monte_carlo_summary
from core.data_entry import assumption, derive, get
from core.gni_bridge import _evaluate_bridge_point, build_reemployment_path, run_gni_bridge

from .base import (
    CORE_DISCOUNT_RATES,
    CORE_HORIZON_YEARS,
    CORE_MC_DRAWS,
    CORE_MC_SEED,
    InputSpec,
    validate_config_provenance,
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
    InputSpec("spillover_ratio", "share_of_cth_saving", "assumption", True, "State fiscal spillover ratio (P10/central/P90)."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "Marginal excess burden of avoided future taxation."),
    InputSpec("labour_share", "share_of_spending", "derived", False, "Direct labour cost share derived from primary cost model."),
    InputSpec("old_annual_wage_aud", "AUD_per_year", "derived", False, "Origin annual wage derived from primary wage & hours sources."),
    InputSpec("normal_turnover_rate", "annual_rate", "sourced", True, "Annual workforce attrition rate from primary census/survey."),
    InputSpec("new_use_productivity_ratio", "ratio_new_to_old_wage", "derived", True, "Destination-to-origin wage ratio from mobility x earnings data."),
    InputSpec("carer_penalty_rate", "AUD_gni_per_AUD_spillover", "assumption", True, "Informal carer market-output exit penalty per dollar of spillover."),
    InputSpec("non_market_care_rate", "AUD_welfare_per_AUD_spillover", "assumption", True, "C2 non-market welfare rate (reporting only, outside SNA GNI)."),
    InputSpec("declared_correlations", "correlation_matrix", "assumption", False, "Declared pairwise correlations (spillover <-> carer_penalty; cohort_response <-> spillover)."),
    InputSpec("means_test_schedule", "threshold_taper_table", "sourced", False, "C1 statutory income thresholds and taper rates (if Schedule has means test)."),
    InputSpec("admin_cost_per_assessment_aud", "AUD_per_assessment", "sourced", False, "Agency administrative cost per functional assessment/application (NDIA annual report)."),
    InputSpec("annual_assessments_count", "assessments_per_year", "sourced", False, "Annual volume of assessments/applications triggered by the reform."),
    InputSpec("tribunal_review_volume", "cases_per_year", "sourced", True, "Expected annual ART review volume (ART annual report)."),
    InputSpec("tribunal_cost_per_case_aud", "AUD_per_case", "sourced", False, "Average tribunal cost per review case (ART annual report)."),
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
      1. Direct dollar-for-dollar income taper (`support_spending_aud` omitted):
         `taper_rate` is already AUD of benefit withdrawn per AUD of income, and
         `cliff_notches` supply `benefit_drop_aud` directly.
      2. Co-payment-on-spending schedule (`support_spending_aud` supplied, e.g. NDIS Rule 1 s 6):
         `taper_rate` is the co-payment share of support spending `S` ramping across
         `[taper_start_aud, taper_end_aud]` up to `taper_band_cap_aud`, so:
           extra_mtr = min(taper_rate * S, taper_band_cap_aud) / (taper_end_aud - taper_start_aud)
         and each cliff notch at a band boundary with `(prev_rate, new_rate, prev_cap_aud, new_cap_aud)` is:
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


def _load_ndis_delivery_inputs() -> dict[str, Band]:
    """
    Load NDIS delivery-cost inputs from hashed primary sources:
      - NDIA Annual Report 2024-25 (total expenses, participant plan expenses, active participants)
      - ART Annual Report 2025-26 (total expenses, total finalisations, NDIS lodgements)
    Combined with explicit banded assumptions where unit-level disaggregation is not published.
    Validated at runtime by `validate_config_provenance`.
    """
    ndia_total_exp = get(
        "ndia_annual_report_2024_25",
        {"type": "regex", "pattern": r"Total expenses\s+([\d,]+)\s+43,978,581", "scale": 1000.0},
        unit="AUD",
    )
    ndia_plan_exp = get(
        "ndia_annual_report_2024_25",
        {"type": "regex", "pattern": r"Participant plan expenses\s+1\.1G\s+([\d,]+)\s+41,845,657", "scale": 1000.0},
        unit="AUD",
    )
    ndia_participants = get(
        "ndia_annual_report_2024_25",
        {"type": "regex", "pattern": r"([\d,]+)\s+participants\."},
        unit="persons",
    )
    ndia_op_exp = derive("subtract", [ndia_total_exp, ndia_plan_exp], unit="AUD")
    ndia_admin_per_part = derive("divide", [ndia_op_exp, ndia_participants], unit="AUD_per_participant_yr")

    assessment_share = assumption(
        "ndia_assessment_share_of_annual_admin",
        low=0.15,
        central=0.25,
        high=0.40,
        unit="share",
        expires="2028-06-30",
        rationale="Share of annual NDIA operating cost per participant attributable to a functional reassessment.",
        no_source_reason="NDIA financial statements report aggregate operating costs and do not publish unit reassessment cost.",
    )
    admin_cost_per_assessment = derive("multiply", [ndia_admin_per_part, assessment_share], unit="AUD_per_assessment")

    reassessment_share = assumption(
        "ndia_reform_annual_reassessment_share",
        low=0.08,
        central=0.12,
        high=0.18,
        unit="share_of_participants",
        expires="2028-06-30",
        rationale="Annual share of active participants undergoing additional reform-triggered functional assessments.",
        no_source_reason="Statutory reassessment cadence under Schedules 1-3 depends on operational Rules not yet gazetted.",
    )
    annual_assessments = derive("multiply", [ndia_participants, reassessment_share], unit="assessments_per_year")

    art_total_exp = get(
        "art_annual_report_2025_26",
        {"type": "regex", "pattern": r"Total expenses for Program 1\.1\s+283,570\s+([\d,]+)", "scale": 1000.0},
        unit="AUD",
    )
    art_total_fin = get(
        "art_annual_report_2025_26",
        {"type": "regex", "pattern": r"Applications finalised\s+([\d,]+)\s+Complaints per"},
        unit="cases",
    )
    tribunal_cost_per_case = derive("divide", [art_total_exp, art_total_fin], unit="AUD_per_case")

    art_ndis_lodgements = get(
        "art_annual_report_2025_26",
        {"type": "regex", "pattern": r"jurisdictional area\s+([\d,]+)\s+lodgements\s+8,082\s+finalisations"},
        unit="cases",
    )
    tribunal_surge_share = assumption(
        "art_ndis_reform_surge_share",
        low=0.25,
        central=0.50,
        high=0.80,
        unit="share_of_baseline_lodgements",
        expires="2028-06-30",
        rationale="Incremental ART NDIS review volume triggered by eligibility, means-test and SIL reforms.",
        no_source_reason="Post-reform ART appeal surge is unobserved prior to enactment; anchored to 2025-26 ART NDIS lodgements.",
    )
    tribunal_review_volume = derive("multiply", [art_ndis_lodgements, tribunal_surge_share], unit="cases_per_year")

    delay_failure_factor = assumption(
        "ndis_delivery_delay_failure_factor",
        low=0.01,
        central=0.03,
        high=0.08,
        unit="share_of_gross_saving",
        expires="2028-06-30",
        rationale="Implementation delay and delivery-leakage band for major statutory rollouts (ANAO benchmark).",
        no_source_reason="No pre-enactment observation of implementation slippage exists for this Bill.",
    )

    delivery_bands = {
        "admin_cost_per_assessment_aud": admin_cost_per_assessment,
        "annual_assessments_count": annual_assessments,
        "tribunal_cost_per_case_aud": tribunal_cost_per_case,
        "tribunal_review_volume": tribunal_review_volume,
        "delivery_delay_failure_factor": delay_failure_factor,
    }
    prov_errors = validate_config_provenance({k: v.to_dict() for k, v in delivery_bands.items()})
    if prov_errors:
        raise ValueError(f"Delivery-cost provenance check failed: {prov_errors}")
    return delivery_bands


def _load_ndis_declared_correlations(config: dict) -> dict[str, float]:
    """Read declared correlation pairs from config or explicit banded assumptions."""
    if "declared_correlations" in config and isinstance(config["declared_correlations"], dict):
        dc = config["declared_correlations"]
        return {
            "spillover_carer": _val(dc.get("spillover_carer", 0.0)),
            "cohort_spillover": _val(dc.get("cohort_spillover", 0.0)),
        }
    corr_sp_car = assumption(
        "corr_spillover_carer_exit",
        low=0.50,
        central=0.75,
        high=0.90,
        unit="correlation",
        expires="2028-06-30",
        rationale="Positive correlation between state fiscal spillover and informal carer labour-force exits.",
        no_source_reason="Joint empirical covariance between NDIS state cost-shift and carer exits is not published.",
    )
    corr_coh_sp = assumption(
        "corr_cohort_response_spillover",
        low=0.25,
        central=0.55,
        high=0.75,
        unit="correlation",
        expires="2028-06-30",
        rationale="Positive correlation between cohort spending reduction and state fiscal spillover.",
        no_source_reason="Joint empirical covariance between NDIS behavioural savings and state spillover is not published.",
    )
    return {
        "spillover_carer": corr_sp_car.central,
        "cohort_spillover": corr_coh_sp.central,
    }


def _load_ndis_cohort_response_multiplier() -> Band:
    return assumption(
        "ndis_cohort_response_multiplier",
        low=0.85,
        central=1.00,
        high=1.15,
        unit="multiplier",
        expires="2028-06-30",
        rationale="Aggregate behavioural-response uncertainty multiplier across NDIS cohort savings.",
        no_source_reason="Joint behavioural elasticity across Schedules 1-4 is unobserved prior to enactment.",
    )


def _parse_means_test_rule_section6() -> dict:
    """
    Parse statutory income thresholds, Band 2 linear taper rate, and Band 3-5
    annual out-of-pocket cap cliff notches directly from
    `reforms/package/01_rule_means_testing_2027.md` (Section 6).
    """
    rule_path = Path(__file__).resolve().parents[2] / "reforms" / "package" / "01_rule_means_testing_2027.md"
    txt = rule_path.read_text(encoding="utf-8")

    b2 = re.search(
        r"\*\*2\*\*[^|]*\|[^|]*\|[^|]*\$(?P<lo>[\d,]+)\s*[–-]\s*\$(?P<hi>[\d,]+)[^|]*\|[^|]*from 0% to (?P<rate>\d+)%[^|]*\|\s*\$(?P<cap>[\d,]+)",
        txt,
    )
    b3 = re.search(
        r"\*\*3\*\*[^|]*\|[^|]*\|[^|]*\$(?P<lo>[\d,]+)\s*[–-]\s*\$(?P<hi>[\d,]+)[^|]*\|[^|]*\*\*(?P<rate>\d+)%\*\*[^|]*\|\s*\$(?P<cap>[\d,]+)",
        txt,
    )
    b4 = re.search(
        r"\*\*4\*\*[^|]*\|[^|]*\|[^|]*\$(?P<lo>[\d,]+)\s*[–-]\s*\$(?P<hi>[\d,]+)[^|]*\|[^|]*\*\*(?P<rate>\d+)%\*\*[^|]*\|\s*\$(?P<cap>[\d,]+)",
        txt,
    )
    b5 = re.search(
        r"\*\*5\*\*[^|]*\|[^|]*\|[^|]*[≥>=]+\s*\$(?P<lo>[\d,]+)[^|]*\|[^|]*\*\*(?P<rate>\d+)%\*\*[^|]*\|\s*\$(?P<cap>[\d,]+)",
        txt,
    )
    if not (b2 and b3 and b4 and b5):
        raise ValueError(f"Could not parse Section 6 means-test table in {rule_path}")

    def _num(s: str) -> float:
        return float(s.replace(",", ""))

    taper_start = _num(b2.group("lo"))
    rate_b2_end = _num(b2.group("rate")) / 100.0
    cap_b2 = _num(b2.group("cap"))

    inc_b3, rate_b3, cap_b3 = _num(b3.group("lo")), _num(b3.group("rate")) / 100.0, _num(b3.group("cap"))
    inc_b4, rate_b4, cap_b4 = _num(b4.group("lo")), _num(b4.group("rate")) / 100.0, _num(b4.group("cap"))
    inc_b5, rate_b5, cap_b5 = _num(b5.group("lo")), _num(b5.group("rate")) / 100.0, _num(b5.group("cap"))

    return {
        "rule_source": "reforms/package/01_rule_means_testing_2027.md (Section 6)",
        "taper_start_aud": taper_start,
        "taper_end_aud": inc_b3,
        "taper_rate": rate_b2_end,
        "taper_band_cap_aud": cap_b2,
        "cliff_notches": [
            {"income_aud": inc_b3, "prev_rate": rate_b2_end, "new_rate": rate_b3, "prev_cap_aud": cap_b2, "new_cap_aud": cap_b3},
            {"income_aud": inc_b4, "prev_rate": rate_b3, "new_rate": rate_b4, "prev_cap_aud": cap_b3, "new_cap_aud": cap_b4},
            {"income_aud": inc_b5, "prev_rate": rate_b4, "new_rate": rate_b5, "prev_cap_aud": cap_b4, "new_cap_aud": cap_b5},
        ],
    }


def _load_ndis_emtr_and_long_run(reg: list[dict], src: dict, ass: dict) -> tuple[dict, dict | None]:
    """Compute Schedule 2 C1 EMTR/notches (parsed from Rule 1 s 6 + NDIA non-SIL spending) and Schedule 1 >30y side line."""
    base_mtr = assumption(
        "s2_base_marginal_tax_rate",
        low=0.30,
        central=0.32,
        high=0.39,
        unit="rate",
        expires="2028-06-30",
        rationale="Representative marginal income tax + Medicare levy rate across Schedule 2 Band 2 income range ($165k-$220k).",
        no_source_reason="Participant household income distribution across tax brackets is not published by NDIA.",
    )
    rule_s6 = _parse_means_test_rule_section6()
    non_sil_avg_aud = float(src["non_sil_avg_payment_aud"]["central"])
    non_exempt_plan_share = assumption(
        "s2_non_exempt_plan_share",
        low=0.70,
        central=0.85,
        high=1.00,
        unit="share_of_participant_plan",
        expires="2028-06-30",
        rationale=(
            "Share of a typical non-SIL participant's annual plan subject to Schedule 2 co-payment "
            "(excluding s 5 exempt SDA, safety-critical Capital AT/Home Mods, and Tier 5 clinical supports)."
        ),
        no_source_reason=(
            "NDIA public tables do not disaggregate individual non-SIL plans into s 5 exempt capital/clinical vs non-exempt supports."
        ),
    )
    non_exempt_spending_aud = non_sil_avg_aud * non_exempt_plan_share.central

    base_sched = {
        "base_income_tax_mtr": base_mtr.central,
        "taper_start_aud": rule_s6["taper_start_aud"],
        "taper_end_aud": rule_s6["taper_end_aud"],
        "taper_rate": rule_s6["taper_rate"],
        "taper_band_cap_aud": rule_s6["taper_band_cap_aud"],
        "cliff_notches": rule_s6["cliff_notches"],
    }
    emtr_out = compute_emtr_and_notches({**base_sched, "support_spending_aud": non_exempt_spending_aud})
    emtr_out["rule_source"] = rule_s6["rule_source"]
    emtr_out["non_exempt_plan_share"] = non_exempt_plan_share.to_dict()
    emtr_out["full_non_sil_plan_sensitivity"] = compute_emtr_and_notches(
        {**base_sched, "support_spending_aud": non_sil_avg_aud}
    )
    emtr_out["household_income_distribution_note"] = (
        "NDIA does not publish participant household income distributions; EMTR and notch sizes are "
        "computed for a typical non-SIL participant's non-exempt support spending (primary: "
        "non_sil_avg_payment_aud x s2_non_exempt_plan_share; sensitivity: 100% full non-SIL plan), "
        "not participant counts per income band."
    )

    s1_rec = next((m for m in reg if m["clause_unit"] == "Schedule 1"), None)
    s1_cohort = float(src["dev_delay_total_participants"]["central"])
    s1_exit_resp = float(ass["sch1_exit_response"]["central"])
    s1_cohort_spend_b = (
        float(s1_rec["fy26_steady_saving_b"]["central"]) / s1_exit_resp
        if s1_rec and s1_exit_resp > 0.0
        else 0.0
    )
    s1_cost_pp = (s1_cohort_spend_b * 1e9) / s1_cohort if s1_cohort > 0.0 else 0.0
    lr_horizon = assumption(
        "s1_lifetime_horizon_years",
        low=40.0,
        central=60.0,
        high=75.0,
        unit="years",
        expires="2028-06-30",
        rationale="Lifetime projection horizon for early-intervention childhood cohort under OIA declining rates.",
        no_source_reason="Long-term participant duration beyond 30 years is an actuarial horizon choice.",
    )
    lr_effect = assumption(
        "s1_early_intervention_long_run_effect",
        low=-0.05,
        central=0.02,
        high=0.10,
        unit="share_of_lifetime_cost",
        expires="2028-06-30",
        rationale="Long-run net effect of foundational supports diversion on lifetime support needs & employment; band spans zero (Grade D).",
        no_source_reason="No Australian RCT identifies >30-year earnings/support effects of NDIS early-intervention diversion.",
    )
    long_run_out = compute_long_run_side_line(
        {
            "clause_unit": "Schedule 1",
            "tags": ["early_intervention", "human_capital"],
            "cohort_size": s1_cohort,
            "lifetime_horizon_years": int(lr_horizon.central),
            "annual_lifetime_cost_per_person_aud": s1_cost_pp,
            "effect_size_low": lr_effect.low,
            "effect_size_central": lr_effect.central,
            "effect_size_high": lr_effect.high,
            "evidence_grade": "D",
        }
    )
    return emtr_out, long_run_out


def _sample_trivariate_normals(rng: random.Random, rho_cs: float, rho_sc: float) -> tuple[float, float, float]:
    """
    Draw 3 correlated standard normals (z_cohort, z_spillover, z_carer) using
    exact Cholesky decomposition with pairwise correlations:
      corr(cohort, spillover) = rho_cs
      corr(spillover, carer)  = rho_sc
      corr(cohort, carer)     = rho_cs * rho_sc  (conditionally independent given spillover)
    Guarantees a positive-definite correlation matrix whenever |rho_cs| < 1 and |rho_sc| < 1.
    """
    u1 = rng.gauss(0.0, 1.0)
    u2 = rng.gauss(0.0, 1.0)
    u3 = rng.gauss(0.0, 1.0)
    z_sp = u1
    z_coh = rho_cs * u1 + math.sqrt(1.0 - rho_cs * rho_cs) * u2
    z_car = rho_sc * u1 + math.sqrt(1.0 - rho_sc * rho_sc) * u3
    return z_coh, z_sp, z_car


def _run_ndis_package_via_template(config: dict) -> dict:
    """
    Execute the NDIS package on the `spending_change` template:
      - `include_delivery_costs=False`: reproduces Run 1.9e ($5.949B GNI / $44.997B Budget).
      - `include_delivery_costs=True`: adds sourced NDIA assessment + ART tribunal + delay/failure
        costs allocated per clause in the headline, with a genuine cumulative reconciliation residual.
      - Computes leave-one-out per-clause results AND real joint Monte Carlo P10-P90 per clause.
      - Computes P10-P90 BOTH uncorrelated and with BOTH declared correlation pairs.
      - Wires C1 EMTR/notches (Schedule 2) and >30y OIA declining side line (Schedule 1) into output.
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

    delivery_inputs = _load_ndis_delivery_inputs() if include_delivery else {}
    if include_delivery:
        annual_admin_trib_b = (
            delivery_inputs["admin_cost_per_assessment_aud"].central * delivery_inputs["annual_assessments_count"].central
            + delivery_inputs["tribunal_review_volume"].central * delivery_inputs["tribunal_cost_per_case_aud"].central
        ) / 1e9
        delay_failure_share = delivery_inputs["delivery_delay_failure_factor"].central
    else:
        annual_admin_trib_b = 0.0
        delay_failure_share = 0.0

    # Full-package gross saving per year (used to allocate fixed admin/tribunal costs cleanly to active clauses)
    full_gross_by_year = [
        sum(m["annual_nom_saving_b"][t] for m in reg)
        for t in range(horizon)
    ]

    def _subset_paths(disabled_set: set[str], with_delivery: bool, cohort_mult: float = 1.0) -> tuple[list[float], list[float], list[float], list[float]]:
        """Return (gross_path, net_cth_cut_path, deliv_path, sp_path) without any max(0, ...) clamp."""
        gross_path: list[float] = []
        net_cth_path: list[float] = []
        deliv_path: list[float] = []
        sp_path: list[float] = []
        for t in range(horizon):
            gross_t = sum(
                m["annual_nom_saving_b"][t] * cohort_mult
                for m in reg
                if m["clause_unit"] not in disabled_set
            )
            if with_delivery:
                # Attribute each active clause's proportional share of annual admin/tribunal cost
                active_share_t = (
                    sum(m["annual_nom_saving_b"][t] for m in reg if m["clause_unit"] not in disabled_set) / full_gross_by_year[t]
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

    def _eval_subset(disabled_set: set[str], with_delivery: bool) -> tuple[dict, list[float]]:
        _, net_cth_path, deliv_path, sp_path = _subset_paths(disabled_set, with_delivery)
        ref_path = [round(s0_nom_b[t] - net_cth_path[t], 4) for t in range(horizon)]
        sp_rounded = [round(sp_path[t], 4) for t in range(horizon)]
        r_sh, u_sh, n_sh = build_reemployment_path(horizon, ass["job_finding_yr1"]["central"], ass["nilf_share"]["central"])
        sp_b = _pt_band(ass["spillover_ratio_s3r"], "r")

        def _sp_oat(bound: str) -> tuple[list[float], list[float]]:
            sp_v = sp_b.at(bound)
            gross_p, net_p, _, _ = _subset_paths(disabled_set, with_delivery)
            return (
                [round(s0_nom_b[t] - net_p[t], 4) for t in range(horizon)],
                [round(gross_p[t] * sp_v, 4) for t in range(horizon)],
            )

        res = run_gni_bridge(
            s0_nom_b=s0_nom_b,
            reform_nom_b=ref_path,
            spillover_nom_b=sp_rounded,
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
            extra_oat_bands={"spillover_ratio_s3r": ("assumption", _sp_oat)},
            mc_draws=CORE_MC_DRAWS,
        )
        return res, deliv_path

    # Main run
    if not disabled and not include_delivery:
        main_res = {
            "closures": base_out["closures"],
            "budget_impact": base_out["budget_impact"],
            "economic_impact": dict(base_out["economic_impact"]),
        }
        deliv_path_main = [0.0] * horizon
    else:
        main_res, deliv_path_main = _eval_subset(disabled, include_delivery)
    deliv_10yr_b = round(sum(deliv_path_main), 4)

    # Joint Monte Carlo (uncorrelated vs correlated using BOTH declared correlation pairs)
    sp_band = _pt_band(ass["spillover_ratio_s3r"], "r")
    car_band = _pt_band(ass["carer_penalty_rate"], "r")
    meb_band = _pt_band(src["meb_rate"], "m")
    prod_band = _pt_band(src["new_use_productivity_ratio"], "r")
    coh_band = _load_ndis_cohort_response_multiplier()
    declared_corr = _load_ndis_declared_correlations(config)
    r_sh, u_sh, n_sh = build_reemployment_path(horizon, ass["job_finding_yr1"]["central"], ass["nilf_share"]["central"])

    def _run_mc_draws(disabled_set: set[str], rho_cs: float, rho_sc: float, draws: int = CORE_MC_DRAWS) -> list[float]:
        rng = random.Random(CORE_MC_SEED)
        vals: list[float] = []
        for _ in range(draws):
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
        return vals

    tot_mc_uncorr = _run_mc_draws(disabled, 0.0, 0.0)
    tot_mc_corr = _run_mc_draws(disabled, declared_corr["cohort_spillover"], declared_corr["spillover_carer"])
    central_gni = main_res["economic_impact"]["gni_npv_7pct_mc"]["central"]
    main_res["economic_impact"]["gni_npv_7pct_mc_uncorrelated"] = monte_carlo_summary(tot_mc_uncorr, central_gni)
    main_res["economic_impact"]["gni_npv_7pct_mc_correlated"] = monte_carlo_summary(tot_mc_corr, central_gni)
    main_res["economic_impact"]["declared_correlations_used"] = declared_corr

    # Leave-one-out per-clause table with real paired joint Monte Carlo P10-P90
    loser_map = {
        "Schedule 1": [{"group": "Mild/moderate developmental-delay entrants", "class": "can_adjust"}],
        "Schedule 2 (Items 11, 13-15)": [{"group": "Non-core lifestyle support providers", "class": "rent"}],
        "Schedule 2 (Items 7-10, 12)": [{"group": "High-income participant households", "class": "can_adjust"}],
        "Schedule 3": [{"group": "High-margin SIL providers", "class": "rent"}, {"group": "Complex SIL participants", "class": "cannot_adjust"}],
        "Schedule 4": [{"group": "Plan managers & support coordinators", "class": "rent"}],
    }
    clauses_out: list[dict] = []
    if not disabled:
        tot_gni = central_gni
        tot_bud = main_res["budget_impact"]["central"]["ten_year_net_nom_b"]
        for m in reg:
            cu = m["clause_unit"]
            if cu not in loser_map:
                continue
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
                    "losers": loser_map[cu],
                }
            )
        inter_res = round(tot_gni - sum(c["gni_npv_7pct_central_b"] for c in clauses_out), 3)
    else:
        inter_res = round(central_gni - sum(c["gni_npv_7pct_central_b"] for c in clauses_out), 3)

    # Named cumulative delivery reconciliation step with independent additive residual check
    deliv_step = None
    if include_delivery:
        base_gni = base_out["economic_impact"]["gni_npv_7pct_mc"]["central"]
        cur_gni = central_gni
        delta_b = round(cur_gni - base_gni, 3)
        cpi_c = src["cpi"]["central"]
        meb_c = src["meb_rate"]["central"]
        r_b = ass["real_borrowing_rate"]["central"]
        off_sh = ass["offshore_debt_share"]["central"]
        defer_yr = ass["debt_deferral_years"]["central"]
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

    emtr_s2, long_run_s1 = _load_ndis_emtr_and_long_run(reg, src, ass)

    unified = dict(base_out)
    unified.update(
        {
            "template_id": TEMPLATE_ID,
            "horizon_years": horizon,
            "discount_rates": list(CORE_DISCOUNT_RATES),
            "flow_ids": [m["id"] for m in reg if m["clause_unit"] not in disabled],
            "budget_impact": main_res["budget_impact"],
            "economic_impact": main_res["economic_impact"],
            "per_clause": {
                "clauses": clauses_out,
                "interaction_residual_gni_b": inter_res,
            },
            "micro_diagnostics": {
                "delivery_costs_10yr_nom_b": deliv_10yr_b,
                "delivery_inputs_provenance": {k: v.to_dict() for k, v in delivery_inputs.items()},
                "delivery_reconciliation_step": deliv_step,
                "delivery_allocation_note": (
                    "Admin and tribunal costs are allocated proportionally to each active clause's gross saving share; "
                    "note that Schedule 4 (direct-pay / provider registration) likely triggers fewer participant functional "
                    "assessments than Schedules 1-3 (simplification flagged until clause-level operational counts are available)."
                ),
                "emtr_and_notches_schedule_2": emtr_s2,
                "long_run_side_line_schedule_1": long_run_s1,
            },
            "closures": main_res["closures"],
        }
    )
    return unified


def build_unified_ndis_output() -> dict:
    """
    Single canonical NDIS output path (Run 2b): makes delivery-inclusive figures
    ($42.299B Budget / $5.443B GNI) the top-level headline, with the no-delivery
    run stored under `without_delivery_costs` as the reconciliation starting point.
    """
    base_tpl = run_spending_change({"package": "ndis_v7_reference", "include_delivery_costs": False})
    deliv_tpl = run_spending_change({"package": "ndis_v7_reference", "include_delivery_costs": True})
    # Preserve full OAT uncertainty breakdown from base_out for material-assumption & grade checks
    if "uncertainty_by_input" not in deliv_tpl["economic_impact"] or not deliv_tpl["economic_impact"]["uncertainty_by_input"]:
        deliv_tpl["economic_impact"]["uncertainty_by_input"] = base_tpl["economic_impact"].get("uncertainty_by_input", [])
    if "assumption_variance_share_pct" not in deliv_tpl["economic_impact"]:
        deliv_tpl["economic_impact"]["assumption_variance_share_pct"] = base_tpl["economic_impact"].get("assumption_variance_share_pct", 0.0)
    deliv_tpl["without_delivery_costs"] = {
        "budget_impact": base_tpl["budget_impact"],
        "economic_impact": base_tpl["economic_impact"],
        "per_clause": base_tpl["per_clause"],
        "closures": base_tpl["closures"],
    }
    return deliv_tpl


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

    # Preserve exact unrounded 10-year net budget total for generic synthetic checks (1e-6)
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
        "discount_rates": CORE_DISCOUNT_RATES,
        "flow_ids": [f"spending_change_{config.get('clause_id', 'default')}"],
        "budget_impact": budget_out,
        "economic_impact": res["economic_impact"],
        "per_clause": {"clauses": clauses, "interaction_residual_gni_b": inter_res},
        "micro_diagnostics": micro_diag,
        "closures": res["closures"],
    }
