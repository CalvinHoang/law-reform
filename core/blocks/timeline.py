"""
Block: `timeline` (`core/blocks/timeline.py`)
=============================================
When a reform's flows happen, and how nominal amounts grow while they do.

Equations (financial years run 1 July to 30 June):
    window_start = 1 July of the financial year containing `as_of` (the costing date), so the
                   ten-year window is the current Budget year plus nine.
    year t covers [window_start + t years, window_start + t + 1 years).
    in_force_t   = share of the days of year t on or after `commencement`.
    Commencement before the costing date is rejected: no saving may be booked for a day that
    has already passed, so a part-elapsed year counts only the days after commencement.

    commencement ramp: behavioural ramp counted from the year the measure commences,
        r_k = sr + w_k (lr - sr) for k = t - c (c = first year with in_force > 0),
        value_t = in_force_t * r_k, and 0 before commencement.

    growth index: index_t = prod_{s < t + offset} (1 + growth_s), i.e. (1 + g)^(t + offset) for a
        constant rate; offset is the number of years from the price base of the package's
        per-unit amounts to the first window year, so index_0 = 1 when they coincide.

    scale_series: elementwise product of a series and a factor path of the same length.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Objective and accounting foundations" (Budget window, nominal vs real) and "Price theory"
    (M2: short-run vs long-run responses).
"""

from __future__ import annotations

from datetime import date

from core.band import Band
from core.blocks import InputSpec, check_share_unit, extract_central

BLOCK_ID = "timeline"
FY_START_MONTH = 7

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("as_of", "date", "policy", False, "Costing date: figures are as at this date; nothing before it is booked."),
    InputSpec("commencement", "date", "policy", False, "Date the measure commences (the Bill's commencement provision)."),
    InputSpec("horizon_years", "years", "convention", False, "Number of financial years in the window (> 0)."),
    InputSpec("growth", "annual_rate", "sourced", False, "Nominal growth rate of a per-unit amount (constant or a path)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "timeline_books_years_before_commencement",
    "timeline_ignores_part_year",
    "timeline_flat_growth_index",
)


def _fy_start(d: date) -> date:
    return date(d.year if d.month >= FY_START_MONTH else d.year - 1, FY_START_MONTH, 1)


def _shift_years(d: date, n: int) -> date:
    return date(d.year + n, d.month, d.day)


def compute_in_force_path(*, as_of: date, commencement: date, horizon_years: int) -> dict:
    """Financial-year labels and the share of each year in force, from a costing date and commencement."""
    if horizon_years <= 0:
        raise ValueError(f"horizon_years must be > 0, got {horizon_years}")
    if commencement < as_of:
        raise ValueError(
            f"commencement {commencement.isoformat()} is before the costing date {as_of.isoformat()}: "
            "savings cannot be booked for days that have already passed"
        )
    start = _fy_start(as_of)
    labels: list[str] = []
    shares: list[float] = []
    for t in range(horizon_years):
        y0, y1 = _shift_years(start, t), _shift_years(start, t + 1)
        labels.append(f"{y0.year}-{str(y1.year)[-2:]}")
        days = (y1 - y0).days
        live = (y1 - max(y0, commencement)).days
        shares.append(min(max(live, 0) / days, 1.0))
    return {
        "as_of": as_of.isoformat(),
        "commencement": commencement.isoformat(),
        "window_start": start.isoformat(),
        "fy_labels": labels,
        "in_force": shares,
    }


def compute_commencement_ramp(
    sr_value: float | Band,
    lr_value: float | Band,
    in_force: list[float],
    *,
    ramp_weights: tuple[float, ...] | list[float] | None = None,
) -> list[float]:
    """Behavioural ramp that starts in the year of commencement and is scaled by the share in force."""
    sr = extract_central(sr_value)
    lr = extract_central(lr_value)
    if abs(sr) > abs(lr) + 1e-12:
        raise ValueError(f"Le Chatelier violated: short-run {sr} > long-run {lr}")
    shares = [check_share_unit(float(s), f"in_force[{t}]") for t, s in enumerate(in_force)]
    first = next((t for t, s in enumerate(shares) if s > 0), len(shares))
    out: list[float] = []
    for t, s in enumerate(shares):
        if t < first:
            out.append(0.0)
            continue
        k = t - first
        if ramp_weights is None:
            w = 0.0 if k == 0 else (0.5 if k == 1 else 1.0)
        else:
            w = check_share_unit(float(ramp_weights[k]), f"ramp_weights[{k}]")
        out.append(s * (sr + w * (lr - sr)))
    return out


def compute_growth_index(growth: float | Band | list[float], horizon_years: int, *, offset_years: int = 0) -> list[float]:
    """Cumulative nominal growth index for each window year (1.0 at the price base)."""
    if horizon_years <= 0:
        raise ValueError(f"horizon_years must be > 0, got {horizon_years}")
    if offset_years < 0:
        raise ValueError("offset_years must be >= 0")
    if isinstance(growth, list):
        if len(growth) != horizon_years + offset_years:
            raise ValueError(f"growth path length {len(growth)} != horizon {horizon_years} + offset {offset_years}")
        rates = [float(g) for g in growth]
    else:
        rates = [extract_central(growth)] * (horizon_years + offset_years)
    idx: list[float] = []
    level = 1.0
    for i, g in enumerate(rates):
        if g <= -1.0:
            raise ValueError(f"growth rate {g} <= -100%")
        if i >= offset_years:
            idx.append(level)
        level = level * (1.0 + g)
    return idx


def scale_series(series: list[float], factors: list[float]) -> list[float]:
    """Elementwise product of a yearly series and a factor path of the same length."""
    if len(series) != len(factors):
        raise ValueError(f"series length {len(series)} != factors length {len(factors)}")
    return [float(a) * float(b) for a, b in zip(series, factors)]
