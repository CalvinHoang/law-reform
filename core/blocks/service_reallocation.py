"""
Block: `service_reallocation` (`core/blocks/service_reallocation.py`)
=====================================================================
General block for any change in public purchases of a labour-intensive service that the
national accounts measure at cost (disability or aged care, childcare, hospital staffing,
agency administration). For a signed real purchase cut `c_t` (AUD billions, positive = less
purchased) and labour share `L`:
    measured_service_output_b[t] = -c_t                                  (output at cost removed)
    labour_b[t]                  = L * c_t
    reused_non_labour_b[t]       = c_t - labour_b[t]                     (other inputs used elsewhere)
    workers_released[t]          = labour_b[t] * 1e9 / annual_wage_aud
    new_release[t]               = workers_released[t] - workers_released[t-1]       (a flow)
    absorbed[t]                  = min(max(new_release[t], 0), turnover * baseline_workforce)
    displaced[t]                 = max(new_release[t], 0) - absorbed[t]
    transition_loss_b[t]         = displaced[t] * annual_wage_aud * transition_years_lost / 1e9
    reemployed_output_b[t]       = labour_b[t] * (1 - non_participation) * destination_output_ratio
    output_delta_b[t]            = -c_t + reused_non_labour_b[t] + reemployed_output_b[t] - transition_loss_b[t]
    informal_carer_output_b[t]   = -c_t * informal_substitution_per_dollar
`output_delta_b` is the change in market output of existing residents (pass to
`flows_to_gni` as `existing_resident_output_delta_b`); `informal_carer_output_b` is market
output lost when family carers replace paid care by giving up paid work (pass as
`labour_supply_delta_b`). The fiscal saving itself is NOT counted here: it enters
`flows_to_gni` as a fiscal flow, where only its excess burden is a GNI gain.
Only each year's NEW release can displace workers; normal turnover absorbs up to
`turnover * baseline_workforce` of it (stock-flow rule). A rise in purchases (c_t < 0)
displaces no one and draws workers from other jobs at the same output ratio.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Labour economics" (reallocation gain, displacement and turnover, transition costs,
      informal carers) and "Objective and accounting foundations" (care services are in
      GDP at cost; stocks and flows).
"""

from __future__ import annotations

from core.blocks import AUD_PER_BILLION, InputSpec, check_non_negative, check_share_unit, extract_central

BLOCK_ID = "service_reallocation"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("purchase_cut_b", "AUD_billions_per_year_sequence", "derived", False, "Signed real cut in purchases of the service, one per year (positive = less purchased)."),
    InputSpec("labour_share", "share_of_service_cost", "assumption", True, "Share of the service's cost paid as wages, in [0, 1]."),
    InputSpec("annual_wage_aud", "AUD_per_worker_per_year", "sourced", False, "Average annual wage of a worker in the service (> 0)."),
    InputSpec("baseline_workforce", "workers", "derived", False, "Workforce in the service before the change (>= 0)."),
    InputSpec("normal_turnover_rate", "annual_rate", "assumption", True, "Share of the workforce leaving each year in the baseline, in [0, 1]."),
    InputSpec("destination_output_ratio", "ratio", "sourced", True, "Output per worker in destination jobs relative to the service wage (>= 0)."),
    InputSpec("non_participation_share", "share_of_released_workers", "assumption", True, "Share of released workers who leave the labour force, in [0, 1]."),
    InputSpec("transition_years_lost", "years", "assumption", True, "Years of output lost per displaced worker while between jobs (>= 0)."),
    InputSpec("informal_substitution_per_dollar", "AUD_per_AUD", "assumption", True, "Market output informal carers give up per dollar of paid care removed (>= 0)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "service_reallocation_displaces_stock_not_flow",
    "service_reallocation_ignores_turnover",
    "service_reallocation_loses_non_labour_inputs",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "service_reallocation_displaces_stock_not_flow": ["test_service_reallocation_known_answer_and_flow_rule"],
    "service_reallocation_ignores_turnover": ["test_service_reallocation_known_answer_and_flow_rule"],
    "service_reallocation_loses_non_labour_inputs": ["test_service_reallocation_known_answer_and_flow_rule"],
}


def compute_service_reallocation(
    *,
    purchase_cut_b: list[float],
    labour_share: float,
    annual_wage_aud: float,
    baseline_workforce: float,
    normal_turnover_rate: float,
    destination_output_ratio: float,
    non_participation_share: float,
    transition_years_lost: float,
    informal_substitution_per_dollar: float,
) -> dict:
    """Year-by-year market-output change of existing residents when purchases of a service change."""
    if not purchase_cut_b:
        raise ValueError("purchase_cut_b must be non-empty")
    share_l = check_share_unit(extract_central(labour_share), "labour_share")
    wage = extract_central(annual_wage_aud)
    if wage <= 0.0:
        raise ValueError(f"annual_wage_aud must be > 0, got {wage}")
    workforce = check_non_negative(extract_central(baseline_workforce), "baseline_workforce")
    turnover = check_share_unit(extract_central(normal_turnover_rate), "normal_turnover_rate")
    ratio = check_non_negative(extract_central(destination_output_ratio), "destination_output_ratio")
    nilf = check_share_unit(extract_central(non_participation_share), "non_participation_share")
    trans_yrs = check_non_negative(extract_central(transition_years_lost), "transition_years_lost")
    informal = check_non_negative(extract_central(informal_substitution_per_dollar), "informal_substitution_per_dollar")

    turnover_capacity = turnover * workforce
    released: list[float] = []
    displaced: list[float] = []
    transition_b: list[float] = []
    output_b: list[float] = []
    measured_b: list[float] = []
    informal_b: list[float] = []
    prev_released = 0.0
    for c in purchase_cut_b:
        cut = extract_central(c)
        labour_b = share_l * cut
        reused_non_labour_b = cut - labour_b
        released_t = labour_b * AUD_PER_BILLION / wage
        new_release = released_t - prev_released
        absorbed = min(max(new_release, 0.0), turnover_capacity)
        displaced_t = max(new_release, 0.0) - absorbed
        trans_t = displaced_t * wage * trans_yrs / AUD_PER_BILLION
        reemployed_b = labour_b * (1.0 - nilf) * ratio
        released.append(released_t)
        displaced.append(displaced_t)
        transition_b.append(trans_t)
        measured_b.append(-cut)
        output_b.append(-cut + reused_non_labour_b + reemployed_b - trans_t)
        informal_b.append(-cut * informal)
        prev_released = released_t

    return {
        "measured_service_output_b": measured_b,
        "workers_released": released,
        "displaced_workers": displaced,
        "transition_loss_b": transition_b,
        "output_delta_b": output_b,
        "informal_carer_output_b": informal_b,
    }
