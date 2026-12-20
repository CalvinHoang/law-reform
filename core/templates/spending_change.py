"""
`spending_change` Mechanism Template Interface (Run 2a-fix — Stub Only)
=======================================================================
Models government expenditure reforms (e.g. NDIS Schedules 1-4) on the shared
core GNI bridge, including:
  - Delivery costs IN THE HEADLINE: admin cost per assessment/application,
    tribunal review volume x cost per case, and delay/failure band.
  - Per-clause leave-one-out results + interaction residual.
  - P10-P90 reported BOTH with and without declared correlations.
  - C1 EMTR & notch diagnostics wherever a means test exists.
  - Long-run side line (OIA declining schedule beyond 30 years) for provisions
    tagged `early_intervention` / `human_capital` (NDIS Schedule 1 only);
    reported beside the 10-year headline, NEVER inside it.
  - NOT applicable to `spending_change`: M8 rent dissipation.
"""

from __future__ import annotations

from .base import InputSpec

TEMPLATE_ID = "spending_change"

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
    # Delivery costs (in the headline; Run 2a-fix B.1)
    InputSpec("admin_cost_per_assessment_aud", "AUD_per_assessment", "sourced", False, "Agency administrative cost per functional assessment/application (NDIA annual report)."),
    InputSpec("annual_assessments_count", "assessments_per_year", "sourced", False, "Annual volume of assessments/applications triggered by the reform."),
    InputSpec("tribunal_review_volume", "cases_per_year", "sourced", True, "Expected annual ART/AAT review volume (tribunal annual report)."),
    InputSpec("tribunal_cost_per_case_aud", "AUD_per_case", "sourced", False, "Average tribunal cost per review case (tribunal annual report)."),
    InputSpec("delivery_delay_failure_factor", "share_of_gross_saving", "assumption", True, "Implementation delay/failure leakage band (reference: ANAO audit reports)."),
)

# Mechanism-applicable mutations ONLY (no rent dissipation on spending_change)
MUTATION_SPECS: tuple[str, ...] = (
    "meb_times_total_spending",
    "zero_spillover_in_net_fiscal",
    "budget_impact_includes_meb",
    "lr_behaviour_applied_year1",
    "stock_treated_as_flow_displaced",
    "non_market_added_to_gni",
)

# Explicit map: mutation -> test(s) in tests/test_templates_run2a.py expected to fail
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


def run_spending_change(config: dict) -> dict:
    """Execute the `spending_change` template on the shared core (Run 2b)."""
    raise NotImplementedError("Run 2b implementation pending")


def compute_emtr_and_notches(means_test_schedule: dict) -> dict:
    """C1: compute Effective Marginal Tax Rates (EMTRs) and discrete notches across income grid (Run 2b)."""
    raise NotImplementedError("Run 2b implementation pending")


def compute_long_run_side_line(config: dict) -> dict | None:
    """
    Long-run (>30 yr, OIA declining schedule) side line for provisions tagged
    `early_intervention` or `human_capital` (NDIS Schedule 1 only in Run 2).
    Returns None for untagged provisions; NEVER modifies the 10-year headline.
    """
    raise NotImplementedError("Run 2b implementation pending")
