"""
General Economic Building Blocks (`core/blocks/`)
=================================================
Law-agnostic pure economic primitives. Every recipe in `core/templates/`
composes these blocks without inline multiplication, division, exponentiation,
discounting, sampling, or ramp logic.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.band import Band

VALID_SOURCE_TYPES = {"sourced", "convention", "assumption", "derived", "policy"}
CORE_HORIZON_YEARS = 10
CORE_DISCOUNT_RATES = (0.03, 0.07, 0.10)  # OIA real 3% / 7% / 10%
CORE_MC_DRAWS = 2000
CORE_MC_SEED = 20261220
CORE_MC_STABILITY_SEEDS = (101, 202)


@dataclass(frozen=True)
class InputSpec:
    name: str
    unit: str
    declared_source_type: str
    band_required: bool
    description: str

    def __post_init__(self) -> None:
        if self.declared_source_type not in VALID_SOURCE_TYPES:
            raise ValueError(
                f"Invalid declared_source_type {self.declared_source_type!r} for {self.name}"
            )

# Named unit-conversion constants permitted inside recipes under the Recipe Rule
AUD_PER_BILLION: float = 1e9
AUD_PER_MILLION: float = 1e6
PERCENT_SCALE: float = 100.0
FORTNIGHTS_PER_YEAR: float = 26.0

ALLOWED_UNIT_CONSTANTS: frozenset[str] = frozenset(
    {
        "AUD_PER_BILLION",
        "AUD_PER_MILLION",
        "PERCENT_SCALE",
        "FORTNIGHTS_PER_YEAR",
    }
)


def extract_central(x: float | int | Band | dict) -> float:
    """Extract the central scalar value from a Band, provenance dict, or float."""
    if isinstance(x, Band):
        return float(x.central)
    if isinstance(x, dict) and "central" in x:
        return float(x["central"])
    return float(x)


def to_band(x: float | int | Band | dict, unit: str = "u") -> Band:
    """Normalise a Band, provenance dict, or scalar into a Band preserving its unit."""
    if isinstance(x, Band):
        return x
    if isinstance(x, dict) and "central" in x:
        return Band(
            float(x.get("low", x["central"])),
            float(x["central"]),
            float(x.get("high", x["central"])),
            unit=str(x.get("unit") or unit),
            provenance=dict(x.get("provenance") or {}),
        )
    v = float(x)
    return Band(v, v, v, unit=unit)


def check_share_unit(val: float, name: str, *, allow_one: bool = True) -> float:
    """Validate a dimensionless share in [0, 1] (or [0, 1) when allow_one=False); rejects percentages like 25."""
    if val < 0.0 or (val > 1.0 if allow_one else val >= 1.0):
        bound = "[0, 1]" if allow_one else "[0, 1)"
        raise ValueError(f"Unit check failed for `{name}`: expected share in {bound}, got {val}")
    return val


def check_non_negative(val: float, name: str) -> float:
    """Validate a non-negative physical magnitude (>= 0)."""
    if val < 0.0:
        raise ValueError(f"Unit check failed for `{name}`: expected >= 0, got {val}")
    return val
