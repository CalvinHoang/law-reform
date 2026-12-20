"""
Block: `compliance_cost` (`core/blocks/compliance_cost.py`)
===========================================================
Equations:
    Mode A (case-based admin/tribunal):
        direct_cost_aud = volume * unit_cost_aud
    Mode B (time-based regulatory compliance, OIA RBM):
        direct_cost_aud = affected_count * frequency_per_year * hours_per_event * hourly_wage_aud
    Delay/failure leakage:
        leakage_aud = gross_saving_aud * delay_failure_share
    Total compliance/delivery cost:
        total_cost_aud = direct_cost_aud + leakage_aud
    Excess burden (M7, Slemrod-Yitzhaki):
        social_cost_with_meb_aud = total_cost_aud * (1 + meb_rate)
    Touchpoints (D3):
        touchpoints_delta = touchpoints_after - touchpoints_before

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Public finance" (M7: administration & compliance costs in excess burden) and
      "Law and economics and regulatory design" (D3: touchpoints).
"""

from __future__ import annotations

from core.band import Band
from core.blocks import check_non_negative, check_share_unit, extract_central
from core.blocks import InputSpec

BLOCK_ID = "compliance_cost"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("volume_or_affected", "count", "sourced", False, "Annual cases/assessments or number of affected persons/firms (>= 0)."),
    InputSpec("unit_cost_or_hours", "AUD_or_hours", "sourced", False, "Unit cost per case (AUD) or time required per event (hours) (>= 0)."),
    InputSpec("hourly_wage_aud", "AUD_per_hour", "sourced", False, "Optional hourly labour cost (AUD/hr, e.g. OIA RBM scaled rate) for time-based mode."),
    InputSpec("frequency_per_year", "events_per_year", "sourced", False, "Events per affected person/firm per year (default 1.0)."),
    InputSpec("delay_failure_share", "share_of_gross_saving", "assumption", True, "Implementation delay/failure leakage share in [0, 1]."),
    InputSpec("gross_saving_aud", "AUD", "derived", False, "Gross annual fiscal saving (AUD) to which delay_failure_share applies."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "MEB applied to public admin cost (M7 Slemrod-Yitzhaki)."),
    InputSpec("touchpoints_before", "touchpoints_per_year", "sourced", False, "State interactions per affected person/firm per year before reform (D3)."),
    InputSpec("touchpoints_after", "touchpoints_per_year", "sourced", False, "State interactions per affected person/firm per year after reform (D3)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "compliance_cost_drops_meb_excess_burden",
    "compliance_cost_drops_delay_leakage",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "compliance_cost_drops_meb_excess_burden": ["test_block_compliance_cost_case_and_time_modes_and_d3"],
    "compliance_cost_drops_delay_leakage": ["test_block_compliance_cost_case_and_time_modes_and_d3"],
}


def compute_compliance_cost(
    volume_or_affected: float | Band,
    unit_cost_or_hours: float | Band,
    *,
    hourly_wage_aud: float | Band | None = None,
    frequency_per_year: float | Band = 1.0,
    delay_failure_share: float | Band = 0.0,
    gross_saving_aud: float | Band = 0.0,
    meb_rate: float | Band = 0.0,
    touchpoints_before: float | Band = 0.0,
    touchpoints_after: float | Band = 0.0,
) -> dict[str, float]:
    """Compute direct compliance/delivery cost, delay leakage, MEB-inclusive social cost, and D3 touchpoint delta."""
    vol = check_non_negative(extract_central(volume_or_affected), "volume_or_affected")
    uc = check_non_negative(extract_central(unit_cost_or_hours), "unit_cost_or_hours")
    freq = check_non_negative(extract_central(frequency_per_year), "frequency_per_year")
    delay = check_share_unit(extract_central(delay_failure_share), "delay_failure_share", allow_one=True)
    gross = check_non_negative(extract_central(gross_saving_aud), "gross_saving_aud")
    meb = check_non_negative(extract_central(meb_rate), "meb_rate")
    tp_b = check_non_negative(extract_central(touchpoints_before), "touchpoints_before")
    tp_a = check_non_negative(extract_central(touchpoints_after), "touchpoints_after")

    if hourly_wage_aud is not None:
        wage = check_non_negative(extract_central(hourly_wage_aud), "hourly_wage_aud")
        direct = vol * freq * uc * wage
    else:
        direct = vol * freq * uc

    leakage = gross * delay
    total = direct + leakage
    social_with_meb = total * (1.0 + meb)
    return {
        "direct_cost_aud": direct,
        "leakage_aud": leakage,
        "total_cost_aud": total,
        "social_cost_with_meb_aud": social_with_meb,
        "touchpoints_before": tp_b,
        "touchpoints_after": tp_a,
        "touchpoints_delta": tp_a - tp_b,
    }


def compute_delivery_cost_path(
    clauses: list[dict],
    disabled_set: set[str],
    *,
    horizon: int,
    with_delivery: bool,
    annual_admin_trib_b: float,
    delay_failure_share: float,
    spillover_ratio: float,
    clause_paths_override: dict[str, list[float]] | None = None,
    cohort_mult: float = 1.0,
) -> dict[str, list[float]]:
    """
    Aggregate active-clause nominal savings and compute annual delivery costs
    (delay/failure leakage via `compute_compliance_cost` + proportional admin/tribunal
    allocation across active clauses) and state fiscal spillovers.
    """
    full_gross_by_year = [
        sum(float(c["annual_nom_saving_b"][t]) for c in clauses)
        for t in range(horizon)
    ]
    gross_path: list[float] = []
    net_cth_path: list[float] = []
    deliv_path: list[float] = []
    sp_path: list[float] = []

    for t in range(horizon):
        active_base_t = sum(
            float(c["annual_nom_saving_b"][t])
            for c in clauses
            if c["clause_unit"] not in disabled_set
        )
        if clause_paths_override is not None:
            gross_t = sum(
                float(clause_paths_override[c["clause_unit"]][t])
                for c in clauses
                if c["clause_unit"] not in disabled_set
            )
        else:
            gross_t = active_base_t * float(cohort_mult)

        if with_delivery:
            active_share_t = (
                active_base_t / full_gross_by_year[t]
                if full_gross_by_year[t] > 0.0
                else 0.0
            )
            cc = compute_compliance_cost(
                active_share_t,
                annual_admin_trib_b * 1e9,
                delay_failure_share=delay_failure_share,
                gross_saving_aud=max(0.0, gross_t) * 1e9,
            )
            deliv_t = cc["total_cost_aud"] / 1e9
        else:
            deliv_t = 0.0

        gross_path.append(gross_t)
        net_cth_path.append(gross_t - deliv_t)
        deliv_path.append(deliv_t)
        sp_path.append(gross_t * float(spillover_ratio))

    return {
        "gross_path": gross_path,
        "net_cth_path": net_cth_path,
        "delivery_path": deliv_path,
        "spillover_path": sp_path,
    }


def compute_single_clause_delivery_path(
    cohort_participants: float | Band,
    cohort_avg_cost_b: float | Band,
    beh_path: list[float],
    *,
    annual_admin_trib_b: float,
    delay_failure_share: float,
    spillover_ratio: float,
) -> dict[str, list[float]]:
    """Compute annual gross, delivery-cost, net Commonwealth, and spillover paths for a single-clause spending reform."""
    cohort_spend_b = extract_central(cohort_participants) * extract_central(cohort_avg_cost_b)
    gross_path: list[float] = []
    net_cth_path: list[float] = []
    deliv_path: list[float] = []
    sp_path: list[float] = []
    exact_net_nom_series: list[float] = []

    for beh_t in beh_path:
        gross_cut_t = cohort_spend_b * float(beh_t)
        if gross_cut_t == 0.0 and annual_admin_trib_b == 0.0:
            deliv_t = 0.0
            net_cut_t = 0.0
        else:
            cc = compute_compliance_cost(
                1.0,
                annual_admin_trib_b * 1e9,
                delay_failure_share=delay_failure_share,
                gross_saving_aud=max(0.0, gross_cut_t) * 1e9,
            )
            deliv_t = cc["total_cost_aud"] / 1e9
            net_cut_t = gross_cut_t - deliv_t
        sp_t = gross_cut_t * float(spillover_ratio)
        gross_path.append(gross_cut_t)
        net_cth_path.append(net_cut_t)
        deliv_path.append(deliv_t)
        sp_path.append(sp_t)
        exact_net_nom_series.append(net_cut_t - sp_t)

    return {
        "gross_path": gross_path,
        "net_cth_path": net_cth_path,
        "delivery_path": deliv_path,
        "spillover_path": sp_path,
        "exact_net_nom_series": exact_net_nom_series,
    }


def make_delivery_path_sampler(
    s0_nom_b: list[float],
    clauses: list[dict],
    disabled_set: set[str],
    *,
    horizon: int,
    with_delivery: bool,
    annual_admin_trib_b: float,
    delay_failure_share: float,
    spillover_key: str,
    clause_band_keys: tuple[str, ...] = (),
    clause_recompute_fn=None,
):
    """
    Build a `(draw_dict) -> (reform_nom_b, spillover_nom_b)` sampler callback
    for `core/blocks/monte_carlo.py` via `compute_delivery_cost_path`.
    """
    def _sample(d: dict[str, float]) -> tuple[list[float], list[float]]:
        if clause_band_keys and clause_recompute_fn is not None:
            c_paths = clause_recompute_fn({k: d[k] for k in clause_band_keys})
            p = compute_delivery_cost_path(
                clauses,
                disabled_set,
                horizon=horizon,
                with_delivery=with_delivery,
                annual_admin_trib_b=annual_admin_trib_b,
                delay_failure_share=delay_failure_share,
                spillover_ratio=d[spillover_key],
                clause_paths_override=c_paths,
            )
        else:
            p = compute_delivery_cost_path(
                clauses,
                disabled_set,
                horizon=horizon,
                with_delivery=with_delivery,
                annual_admin_trib_b=annual_admin_trib_b,
                delay_failure_share=delay_failure_share,
                spillover_ratio=d[spillover_key],
                cohort_mult=d["cohort_response_multiplier"],
            )
        return (
            [s0_nom_b[t] - p["net_cth_path"][t] for t in range(horizon)],
            p["spillover_path"],
        )

    return _sample
