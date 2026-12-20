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
        return round(compute_present_value([ann_b] * horizon_yr, schedule=OIA_DECLINING_SCHEDULE), 3)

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


def compute_delivery_reconciliation_step(
    base_gni_b: float,
    cur_gni_b: float,
    deliv_path_nom_b: list[float],
    *,
    cpi: float,
    meb_rate: float,
    real_borrowing_rate: float,
    offshore_debt_share: float,
    debt_deferral_years: float,
    discount_rate: float,
) -> dict:
    """
    Compute the named cumulative delivery-cost reconciliation step and an
    independent direct-fiscal PV check using `compute_present_value`.
    """
    delta_b = round(cur_gni_b - base_gni_b, 3)
    defer_fac = ((1.0 + real_borrowing_rate) ** debt_deferral_years) / ((1.0 + discount_rate) ** debt_deferral_years)
    deliv_cfs: list[float] = []
    cum_deliv_real = 0.0
    for t, d_nom in enumerate(deliv_path_nom_b):
        d_real = float(d_nom) / ((1.0 + cpi) ** t)
        cum_deliv_real += d_real
        deliv_cfs.append(-(meb_rate * d_real * defer_fac + cum_deliv_real * real_borrowing_rate * offshore_debt_share))
    approx_pv = compute_present_value(deliv_cfs, rate=discount_rate)
    residual_b = round(delta_b - approx_pv, 3)
    return {
        "step": "delivery_costs_admin_tribunal_delay",
        "from_npv7_b": base_gni_b,
        "to_npv7_b": cur_gni_b,
        "delta_b": delta_b,
        "independent_direct_fiscal_pv_b": round(approx_pv, 3),
        "residual_b": residual_b,
    }
