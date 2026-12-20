"""
NDIS Reference Package Configuration (`packages/ndis/config.py`)
================================================================
All NDIS-specific source locators, Rule 1 Section 6 parsing, clause loser maps,
and delivery-cost inputs live here — NEVER inside `core/` or `core/templates/`.
Produces a general multi-clause config dict passed to `core.templates.spending_change`.
"""

from __future__ import annotations

import re
from pathlib import Path

from core.band import Band
from core.blocks import AUD_PER_BILLION, PERCENT_SCALE, to_band
from core.data_entry import assumption, derive, get
from core.templates.base import validate_config_provenance
from core.templates.spending_change import run_spending_change
from packages.ndis.bridge_model import build_ndis_model_output

ROOT = Path(__file__).resolve().parents[2]
CLAUSE_SAVING_FUNCS: frozenset[str] = frozenset()

NDIS_LOSER_MAP: dict[str, list[dict]] = {
    "Schedule 1": [{"group": "Mild/moderate developmental-delay entrants", "class": "can_adjust"}],
    "Schedule 2 (Items 11, 13-15)": [{"group": "Non-core lifestyle support providers", "class": "rent"}],
    "Schedule 2 (Items 7-10, 12)": [{"group": "High-income participant households", "class": "can_adjust"}],
    "Schedule 3": [
        {"group": "High-margin SIL providers", "class": "rent"},
        {"group": "Complex SIL participants", "class": "cannot_adjust"},
    ],
    "Schedule 4": [{"group": "Plan managers & support coordinators", "class": "rent"}],
}


def load_ndis_delivery_inputs() -> dict[str, Band]:
    """
    Load NDIS delivery-cost inputs from hashed primary sources:
      - NDIA Annual Report 2024-25 (total expenses, participant plan expenses, active participants)
      - ART Annual Report 2025-26 (total expenses, total finalisations, NDIS lodgements)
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


def parse_means_test_rule_section6() -> dict:
    """
    Parse statutory income thresholds, Band 2 linear taper rate, and Band 3-5
    annual out-of-pocket cap cliff notches directly from
    `reforms/package/01_rule_means_testing_2027.md` (Section 6).
    """
    rule_path = ROOT / "reforms" / "package" / "01_rule_means_testing_2027.md"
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
    rate_b2_end = _num(b2.group("rate")) / PERCENT_SCALE
    cap_b2 = _num(b2.group("cap"))

    inc_b3, rate_b3, cap_b3 = _num(b3.group("lo")), _num(b3.group("rate")) / PERCENT_SCALE, _num(b3.group("cap"))
    inc_b4, rate_b4, cap_b4 = _num(b4.group("lo")), _num(b4.group("rate")) / PERCENT_SCALE, _num(b4.group("cap"))
    inc_b5, rate_b5, cap_b5 = _num(b5.group("lo")), _num(b5.group("rate")) / PERCENT_SCALE, _num(b5.group("cap"))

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


def build_ndis_spending_change_config(
    *,
    include_delivery_costs: bool = False,
    disabled_clauses: list[str] | None = None,
    declared_correlations: dict[str, float] | None = None,
) -> dict:
    """Build a law-agnostic multi-clause `spending_change` config dict for the NDIS reference package."""
    base_out = build_ndis_model_output()
    src = base_out["inputs"]["sourced"]
    ass = base_out["inputs"]["assumptions"]
    reg = base_out["mechanism_register"]

    if declared_correlations is None:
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
        declared_corr = {
            "spillover_carer": corr_sp_car.central,
            "cohort_spillover": corr_coh_sp.central,
        }
    else:
        declared_corr = dict(declared_correlations)

    cohort_mult = assumption(
        "ndis_cohort_response_multiplier",
        low=0.85,
        central=1.00,
        high=1.15,
        unit="multiplier",
        expires="2028-06-30",
        rationale="Aggregate behavioural-response uncertainty multiplier across NDIS cohort savings.",
        no_source_reason="Joint behavioural elasticity across Schedules 1-4 is unobserved prior to enactment.",
    )

    # Schedule 2 means-test config (parsed from Rule 1 s 6 + NDIA non-SIL average)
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
    rule_s6 = parse_means_test_rule_section6()
    non_sil_avg_band = to_band(src["non_sil_avg_payment_aud"], "AUD")
    non_sil_avg_aud = non_sil_avg_band.central
    non_exempt_spend_aud = derive("multiply", [non_sil_avg_band, non_exempt_plan_share], unit="AUD").central
    means_test_cfg = {
        "output_key": "emtr_and_notches_schedule_2",
        "base_income_tax_mtr": base_mtr.central,
        "support_spending_aud": non_exempt_spend_aud,
        "sensitivity_support_spending_aud": non_sil_avg_aud,
        "sensitivity_key": "full_non_sil_plan_sensitivity",
        "taper_start_aud": rule_s6["taper_start_aud"],
        "taper_end_aud": rule_s6["taper_end_aud"],
        "taper_rate": rule_s6["taper_rate"],
        "taper_band_cap_aud": rule_s6["taper_band_cap_aud"],
        "cliff_notches": rule_s6["cliff_notches"],
        "rule_source": rule_s6["rule_source"],
        "non_exempt_plan_share": non_exempt_plan_share.to_dict(),
        "household_income_distribution_note": (
            "NDIA does not publish participant household income distributions; EMTR and notch sizes are "
            "computed for a typical non-SIL participant's non-exempt support spending (primary: "
            "non_sil_avg_payment_aud x s2_non_exempt_plan_share; sensitivity: 100% full non-SIL plan), "
            "not participant counts per income band."
        ),
    }

    # Schedule 1 >30y OIA declining long-run side line
    s1_rec = next((m for m in reg if m["clause_unit"] == "Schedule 1"), None)
    s1_cohort_band = to_band(src["dev_delay_total_participants"], "persons")
    s1_exit_resp_band = to_band(ass["sch1_exit_response"], "share")
    s1_cohort = s1_cohort_band.central
    if s1_rec and s1_exit_resp_band.central > 0.0 and s1_cohort > 0.0:
        s1_steady_band = to_band(s1_rec["fy26_steady_saving_b"], "AUD_billions")
        s1_cohort_spend_band = derive("divide", [s1_steady_band, s1_exit_resp_band], unit="AUD_billions")
        s1_cost_pp = derive("divide", [s1_cohort_spend_band, s1_cohort_band], unit="AUD_billions_per_person").central * AUD_PER_BILLION
    else:
        s1_cost_pp = 0.0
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
    long_run_cfg = {
        "output_key": "long_run_side_line_schedule_1",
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

    clauses = [
        {
            "id": m["id"],
            "clause_unit": m["clause_unit"],
            "annual_nom_saving_b": m["annual_nom_saving_b"],
            "losers": NDIS_LOSER_MAP.get(m["clause_unit"], []),
        }
        for m in reg
        if m["clause_unit"] in NDIS_LOSER_MAP
    ]

    delivery_inputs = load_ndis_delivery_inputs() if include_delivery_costs else {}

    # Pass ONLY non-computed JSON-serializable metadata (never budget_impact, economic_impact, closures, or callables)
    package_metadata = {
        k: v
        for k, v in base_out.items()
        if k not in {"budget_impact", "economic_impact", "closures", "clause_bands", "clause_saving_recompute_fn"}
    }

    return {
        "package_metadata": package_metadata,
        "baseline_s0_nom_b": base_out["baseline_s0_nom_b"],
        "clauses": clauses,
        "clause_bands": base_out["clause_bands"],
        "clause_saving_recompute_fn": base_out["clause_saving_recompute_fn"],
        "disabled_clauses": list(disabled_clauses or []),
        "include_delivery_costs": include_delivery_costs,
        "delivery_inputs": delivery_inputs,
        "delivery_allocation_note": (
            "Admin and tribunal costs are allocated proportionally to each active clause's gross saving share; "
            "note that Schedule 4 (direct-pay / provider registration) likely triggers fewer participant functional "
            "assessments than Schedules 1-3 (simplification flagged until clause-level operational counts are available)."
        ),
        "spillover_ratio": ass["spillover_ratio_s3r"],
        "spillover_oat_key": "spillover_ratio_s3r",
        "existing_residents": src["existing_residents"],
        "cpi": src["cpi"],
        "meb_rate": src["meb_rate"],
        "labour_share": src["labour_share"],
        "old_annual_wage_aud": src["old_annual_wage_aud"],
        "normal_turnover_rate": src["normal_turnover_rate"],
        "baseline_workforce": src["baseline_workforce"],
        "job_finding_yr1": ass["job_finding_yr1"],
        "nilf_share": ass["nilf_share"],
        "new_use_productivity_ratio": src["new_use_productivity_ratio"],
        "carer_penalty_rate": ass["carer_penalty_rate"],
        "non_market_care_rate": ass["non_market_care_rate"],
        "real_borrowing_rate": ass["real_borrowing_rate"],
        "offshore_debt_share": ass["offshore_debt_share"],
        "debt_deferral_years": ass["debt_deferral_years"],
        "fiscal_closure": {"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0},
        "declared_correlations": declared_corr,
        "cohort_response_multiplier": cohort_mult,
        "means_test_schedule": means_test_cfg,
        "long_run_config": long_run_cfg,
    }


def build_unified_ndis_output() -> dict:
    """
    Single canonical NDIS output path: runs the general `spending_change` template
    with delivery costs as the top-level headline, storing the no-delivery baseline
    under `without_delivery_costs` as the reconciliation starting point.
    """
    base_tpl = run_spending_change(build_ndis_spending_change_config(include_delivery_costs=False))
    deliv_tpl = run_spending_change(build_ndis_spending_change_config(include_delivery_costs=True))
    if not deliv_tpl["economic_impact"].get("uncertainty_by_input"):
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
