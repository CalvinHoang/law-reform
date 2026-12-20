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

    def __post_init__(self) -> None:
        if not (self.low <= self.central <= self.high):
            raise ValueError(
                f"Invalid Band ordering: low={self.low} <= central={self.central} <= high={self.high} violated"
            )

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
        Map a standard normal draw `z ~ N(0, 1)` to a split-normal sample where
        `low` is the exact 10th percentile (z = -1.2815515655), `central` is the
        50th percentile (z = 0), and `high` is the exact 90th percentile (z = +1.2815515655).
        """
        if self.low == self.high:
            return float(self.central)
        z_90 = 1.2815515655446004
        if z < 0.0:
            return float(self.central + (self.central - self.low) * (z / z_90))
        return float(self.central + (self.high - self.central) * (z / z_90))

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
