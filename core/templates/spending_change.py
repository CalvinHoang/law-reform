"""
`spending_change` General Mechanism Recipe (`core/templates/spending_change.py`)
==============================================================================
Pure recipe over the shared core (`core/gni_bridge.py`) and building blocks
(`compliance_cost`, `behavioural_ramp`, `emtr_and_notches`, `discount`,
`monte_carlo`, `per_clause`). Zero inline arithmetic, zero law-specific logic,
and strict schema validation (`ALLOWED_KEYS`, no `mode` key).
"""

from __future__ import annotations

from core.blocks import InputSpec
from core.blocks.discount import OIA_DECLINING_SCHEDULE
from core.blocks.emtr_and_notches import compute_emtr_and_notches
from core.gni_bridge import (
    evaluate_long_run_side_line as compute_long_run_side_line,
    evaluate_single_clause_spending,
    evaluate_spending_package,
)

TEMPLATE_ID = "spending_change"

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

ALLOWED_KEYS: frozenset[str] = frozenset({
    "baseline_s0_nom_b",
    "cohort_participants",
    "cohort_avg_cost_b",
    "behavioural_response_sr",
    "behavioural_response_lr",
    "spillover_ratio",
    "spillover_oat_key",
    "existing_residents",
    "cpi",
    "meb_rate",
    "labour_share",
    "old_annual_wage_aud",
    "normal_turnover_rate",
    "baseline_workforce",
    "new_use_productivity_ratio",
    "carer_penalty_rate",
    "non_market_care_rate",
    "real_borrowing_rate",
    "offshore_debt_share",
    "debt_deferral_years",
    "fiscal_closure",
    "admin_cost_per_assessment_aud",
    "annual_assessments_count",
    "tribunal_review_volume",
    "tribunal_cost_per_case_aud",
    "delivery_delay_failure_factor",
    "job_finding_yr1",
    "nilf_share",
    "mc_draws",
    "clause_id",
    "means_test_schedule",
    "long_run_config",
    "long_run_effect_size_central",
    "package_metadata",
    "clauses",
    "disabled_clauses",
    "include_delivery_costs",
    "delivery_inputs",
    "delivery_allocation_note",
    "declared_correlations",
    "cohort_response_multiplier",
    "clause_bands",
    "clause_saving_recompute_fn",
})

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

__all__ = [
    "ALLOWED_KEYS",
    "INPUT_SPECS",
    "MUTATION_SPECS",
    "MUTATION_TEST_MAP",
    "OIA_DECLINING_SCHEDULE",
    "TEMPLATE_ID",
    "compute_emtr_and_notches",
    "compute_long_run_side_line",
    "run_spending_change",
]


def run_spending_change(config: dict) -> dict:
    """Execute the `spending_change` recipe on the shared core and building blocks."""
    unknown = set(config.keys()) - ALLOWED_KEYS
    if unknown:
        raise ValueError(f"Unknown config keys for spending_change recipe: {sorted(unknown)}")
    if "clauses" in config:
        return evaluate_spending_package(config, template_id=TEMPLATE_ID)
    return evaluate_single_clause_spending(config, template_id=TEMPLATE_ID)
