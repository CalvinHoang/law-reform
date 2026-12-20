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
