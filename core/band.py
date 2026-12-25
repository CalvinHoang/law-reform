"""
First-class Range Quantity (`Band`) & Deterministic Monte Carlo Propagation
===========================================================================
Every economic quantity in the shared core is a `Band(low, central, high)`.
Bare point estimates cannot enter or exit the shared GNI bridge.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Band:
    low: float
    central: float
    high: float
    unit: str = "dimensionless"
    provenance: dict = field(default_factory=dict)
    min_bound: float | None = None
    max_bound: float | None = None

    def __post_init__(self) -> None:
        if not (self.low <= self.central <= self.high):
            raise ValueError(
                f"Invalid Band ordering: low={self.low} <= central={self.central} <= high={self.high} violated"
            )

    def _physical_bounds(self) -> tuple[float | None, float | None]:
        """Infer physical domain bounds so rates, shares, MEB, wages, and counts cannot go impossible."""
        u = (self.unit or "").lower()
        lo_b = self.min_bound
        hi_b = self.max_bound
        if lo_b is None and self.low >= 0.0 and not any(tok in u for tok in ("signed", "delta", "net")):
            lo_b = 0.0
        if hi_b is None and self.high <= 1.0 and (u == "s" or "share" in u or "prob" in u):
            hi_b = 1.0
        return lo_b, hi_b

    def at(self, bound: str) -> float:
        if bound == "low":
            return float(self.low)
        if bound == "central":
            return float(self.central)
        if bound == "high":
            return float(self.high)
        raise ValueError(f"Unknown bound: {bound!r}")

    def sample_from_z(self, z: float) -> float:
        """
        Map a standard normal draw `z ~ N(0, 1)` to a physically bounded split-normal
        sample where `low` is the 10th percentile (z = -1.2815515655), `central` is
        the 50th percentile (z = 0), and `high` is the 90th percentile (z = +1.2815515655).
        """
        if self.low == self.high:
            return float(self.central)
        z_90 = 1.2815515655446004
        if z < 0.0:
            raw = float(self.central + (self.central - self.low) * (z / z_90))
        else:
            raw = float(self.central + (self.high - self.central) * (z / z_90))
        lo_b, hi_b = self._physical_bounds()
        if lo_b is not None and raw < lo_b:
            raw = lo_b
        if hi_b is not None and raw > hi_b:
            raw = hi_b
        return raw

    def sample(self, rng: random.Random) -> float:
        if self.low == self.high:
            return float(self.central)
        return self.sample_from_z(rng.gauss(0.0, 1.0))

    def to_dict(self) -> dict:
        return {
            "low": self.low,
            "central": self.central,
            "high": self.high,
            "unit": self.unit,
            "provenance": dict(self.provenance),
        }


def monte_carlo_summary(samples: list[float], central: float) -> dict:
    """Return deterministic P10 / P50 / P90 summary alongside central estimate."""
    if not samples:
        return {"p10": central, "p50": central, "central": central, "p90": central}
    s = sorted(samples)
    n = len(s)

    def _pct(q: float) -> float:
        idx = min(n - 1, max(0, int(round(q * (n - 1)))))
        return round(s[idx], 3)

    return {
        "p10": _pct(0.10),
        "p50": _pct(0.50),
        "central": round(central, 3),
        "p90": _pct(0.90),
    }


def read_sensitivity_share_pct(row: dict) -> float | None:
    """
    Read normalised squared sensitivity share from an OAT row, preferring the descriptive
    `normalised_squared_sensitivity_share_pct` field and falling back to legacy `variance_share_pct`.
    Returns None if neither field is present (never substitutes 0.0 for missing data).
    """
    if not isinstance(row, dict):
        return None
    for key in ("normalised_squared_sensitivity_share_pct", "variance_share_pct"):
        val = row.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return float(val)
    return None


def scale_raw(value: float, factor: float) -> float:
    """Scale a raw extracted source value by its declared unit scale factor."""
    return float(value) * float(factor)


def relative_drift(old_val: float, new_val: float) -> float:
    """Compute relative change |new - old| / |old| for source-refresh drift checks."""
    return abs(float(new_val) - float(old_val)) / abs(float(old_val))


def midpoint(lo: float, hi: float) -> float:
    """Return rounded midpoint of two bounds."""
    return round((float(lo) + float(hi)) / 2.0, 6)


def multiply_bands(inputs: list[Band]) -> tuple[float, float, float]:
    """Interval multiplication for core.derive('multiply', ...)."""
    lo = cen = hi = 1.0
    for b in inputs:
        lo *= b.low
        cen *= b.central
        hi *= b.high
    return lo, cen, hi


def divide_bands(a: Band, b: Band) -> tuple[float, float, float]:
    """Interval division for core.derive('divide', ...)."""
    return a.low / b.high, a.central / b.central, a.high / b.low
