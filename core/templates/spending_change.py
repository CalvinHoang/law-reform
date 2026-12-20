"""
`spending_change` Mechanism Template Interface (Run 2a — Stub Only)
===================================================================
Models government expenditure reforms (e.g. NDIS Schedules 1-4) on the shared
core GNI bridge.
- Outputs: Budget impact (Charter of Budget Honesty, no MEB/growth),
  Economic impact (GNI per existing resident, P10/P50/P90 with and without
  declared correlations), per-clause leave-one-out results + interaction residual,
  and C1 EMTR/notch diagnostics wherever a means test or threshold exists.
- Micro scope: M2 (short-run vs long-run behavioural response on time path),
  C1 (EMTR & notches on Schedule 2 means test), C2 (non-market reporting only).
- NOT applicable to `spending_change`: M8 rent dissipation (no market-entry rents).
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
)

# Mechanism-applicable mutations ONLY (no rent dissipation on spending_change)
MUTATION_SPECS: tuple[str, ...] = (
    "meb_times_total_spending",       # MEB multiplied by total S0 instead of net fiscal saving
    "zero_spillover_in_net_fiscal",   # State spillover dropped from net fiscal saving
    "budget_impact_includes_meb",     # MEB leaked into Charter of Budget Honesty output
    "lr_behaviour_applied_year1",     # M2 violation: long-run behavioural response applied in Year 1
    "stock_treated_as_flow_displaced",# Cumulative headcount cut minus 1-yr attrition instead of incremental
    "non_market_added_to_gni",        # C2 violation: non-market care added into SNA GNI headline
)


def run_spending_change(config: dict) -> dict:
    """Execute the `spending_change` template on the shared core (Run 2b)."""
    raise NotImplementedError("Run 2b implementation pending")


def compute_emtr_and_notches(means_test_schedule: dict) -> dict:
    """C1: compute Effective Marginal Tax Rates (EMTRs) and discrete notches across income grid (Run 2b)."""
    raise NotImplementedError("Run 2b implementation pending")
