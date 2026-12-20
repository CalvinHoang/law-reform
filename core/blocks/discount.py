"""
Block: `discount` (`core/blocks/discount.py`)
=============================================
Equations:
    Flat real rate `r`:
        PV = sum_{t=0..N-1} flow_t / (1 + r)^(t + 1)
    OIA declining schedule (years 1-30: 7.0%, 31-75: 5.4%, 76-125: 4.8%,
    126-200: 4.3%, 201-300: 4.0%, 301+: 3.7%):
        DF_t = prod_{k=1..t} 1 / (1 + r_k),  PV = sum_{t=1..N} flow_{t-1} * DF_t
    NO rounding inside this block; round only when writing final output.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Objective and accounting foundations" & "Actuarial and human-capital economics".
"""

from __future__ import annotations

from core.blocks import check_share_unit
from core.blocks import InputSpec

BLOCK_ID = "discount"

OIA_DECLINING_SCHEDULE: tuple[tuple[int, float], ...] = (
    (30, 0.070),
    (75, 0.054),
    (125, 0.048),
    (200, 0.043),
    (300, 0.040),
    (10_000, 0.037),
)

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("flows", "AUD_billions_sequence", "derived", False, "Annual real cash/economic flow sequence."),
    InputSpec("rate", "annual_real_rate", "convention", False, "Flat real discount rate in [0, 1) (mutually exclusive with schedule)."),
    InputSpec("schedule", "rate_schedule", "convention", False, "Optional declining discount schedule tuple of (max_year, rate)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "discount_uses_zero_based_exponent",
    "discount_ignores_declining_schedule_after_yr30",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "discount_uses_zero_based_exponent": ["test_block_discount_flat_declining_and_validator_agreement"],
    "discount_ignores_declining_schedule_after_yr30": ["test_block_discount_flat_declining_and_validator_agreement"],
}


def compute_present_value(
    flows: list[float] | tuple[float, ...],
    *,
    rate: float | None = None,
    schedule: tuple[tuple[int, float], ...] | None = None,
) -> float:
    """Compute exact unrounded present value under either a flat rate or a declining schedule."""
    if (rate is None) == (schedule is None):
        raise ValueError("Specify exactly one of `rate` or `schedule` in compute_present_value")

    if rate is not None:
        r = check_share_unit(float(rate), "rate", allow_one=False)
        return sum(float(cf) / ((1.0 + r) ** (t + 1)) for t, cf in enumerate(flows))

    assert schedule is not None
    pv = 0.0
    cum_df = 1.0
    for idx, cf in enumerate(flows):
        yr = idx + 1
        r_t = next(r for max_yr, r in schedule if yr <= max_yr)
        check_share_unit(float(r_t), f"schedule[{yr}]", allow_one=False)
        cum_df /= 1.0 + float(r_t)
        pv += float(cf) * cum_df
    return pv
