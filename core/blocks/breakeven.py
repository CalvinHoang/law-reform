"""
Block: `breakeven` (`core/blocks/breakeven.py`)
===============================================
General economic primitive for reforms whose main productivity, investment, or
competition-harm channel cannot be directly measured from administrative microdata.

Instead of inventing an unsourced macro price wedge and multiplying it by an industry
GVA base inside an identified floor, this block computes the exact breakeven wedge
required for a reform to be net GNI-positive given:
  - `identified_net_flow_b`: strictly sourced annual net GNI flow (compliance savings +
    fiscal MEB net of any ex post enforcement offset; may be negative, zero, or positive);
  - `harm_b`: annual bounded Type II / competition / transition harm (>= 0);
  - `exposed_base_b`: annual exposed market, GVA, or program spend base (> 0);
  - `benchmark_wedge_pct` (optional): external empirical benchmark wedge/productivity lift
    in (0, 1] for plausibility comparison (`plausibility_ratio = breakeven / benchmark`).

Equations:
    net_gap_to_cover_b = harm_b - identified_net_flow_b
    if net_gap_to_cover_b <= 0:
        already_net_positive = True
        breakeven_wedge_pct  = 0.0
    else:
        already_net_positive = False
        breakeven_wedge_pct  = net_gap_to_cover_b / exposed_base_b
    plausibility_ratio = breakeven_wedge_pct / benchmark_wedge_pct  (when benchmark > 0)
"""

from __future__ import annotations

from core.band import Band
from core.blocks import InputSpec, check_non_negative, check_share_unit, extract_central

BLOCK_ID = "breakeven"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec(
        "identified_net_flow_b",
        "AUD_billions_per_year",
        "sourced",
        False,
        "Strictly sourced annual net GNI flow (compliance + fiscal MEB minus ex post enforcement offset).",
    ),
    InputSpec(
        "harm_b",
        "AUD_billions_per_year",
        "assumption",
        True,
        "Annual bounded harm or Type II residual risk (>= 0).",
    ),
    InputSpec(
        "exposed_base_b",
        "AUD_billions_per_year",
        "sourced",
        False,
        "Annual exposed market, industry GVA, or program spend base (> 0).",
    ),
    InputSpec(
        "benchmark_wedge_pct",
        "share_of_base",
        "sourced",
        False,
        "Optional empirical benchmark wedge or productivity lift in (0, 1] for plausibility comparison.",
    ),
)

MUTATION_SPECS: tuple[str, ...] = (
    "breakeven_ignores_harm",
    "breakeven_flips_identified_flow_sign",
    "breakeven_multiplies_instead_of_divides_base",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "breakeven_ignores_harm": ["test_breakeven_known_answer_and_properties"],
    "breakeven_flips_identified_flow_sign": ["test_breakeven_known_answer_and_properties"],
    "breakeven_multiplies_instead_of_divides_base": ["test_breakeven_known_answer_and_properties"],
}


def compute_breakeven(
    identified_net_flow_b: float | Band,
    harm_b: float | Band,
    exposed_base_b: float | Band,
    *,
    benchmark_wedge_pct: float | Band | None = None,
) -> dict[str, float | bool | None]:
    """Compute the breakeven wedge/productivity lift required for net GNI >= 0."""
    ident = float(extract_central(identified_net_flow_b))
    harm = check_non_negative(extract_central(harm_b), "harm_b")
    base = float(extract_central(exposed_base_b))
    if base <= 0.0:
        raise ValueError(f"Unit check failed for `exposed_base_b`: expected > 0, got {base}")

    bench: float | None = None
    if benchmark_wedge_pct is not None:
        bench = check_share_unit(extract_central(benchmark_wedge_pct), "benchmark_wedge_pct", allow_one=True)
        if bench <= 0.0:
            raise ValueError(f"Unit check failed for `benchmark_wedge_pct`: expected > 0, got {bench}")

    net_gap_b = harm - ident
    if net_gap_b <= 0.0:
        already_net_positive = True
        breakeven_wedge = 0.0
    else:
        already_net_positive = False
        breakeven_wedge = net_gap_b / base

    plausibility_ratio: float | None = None
    within_benchmark: bool | None = None
    if bench is not None:
        plausibility_ratio = breakeven_wedge / bench
        within_benchmark = breakeven_wedge <= bench

    return {
        "identified_net_flow_b": ident,
        "harm_b": harm,
        "exposed_base_b": base,
        "net_gap_to_cover_b": net_gap_b,
        "already_net_positive": already_net_positive,
        "breakeven_wedge_pct": breakeven_wedge,
        "benchmark_wedge_pct": bench,
        "plausibility_ratio": plausibility_ratio,
        "within_benchmark": within_benchmark,
    }


def compute_breakeven_band(
    identified_net_flow_b: float | Band,
    harm_band: Band,
    exposed_base_b: float | Band,
    *,
    benchmark_wedge_pct: float | Band | None = None,
) -> dict[str, dict[str, float | bool | None]]:
    """Evaluate breakeven across low, central, and high (stress) harm bounds."""
    if not isinstance(harm_band, Band):
        raise TypeError("harm_band must be a core.band.Band")
    return {
        "low_harm": compute_breakeven(
            identified_net_flow_b, harm_band.low, exposed_base_b, benchmark_wedge_pct=benchmark_wedge_pct
        ),
        "central_harm": compute_breakeven(
            identified_net_flow_b, harm_band.central, exposed_base_b, benchmark_wedge_pct=benchmark_wedge_pct
        ),
        "high_harm": compute_breakeven(
            identified_net_flow_b, harm_band.high, exposed_base_b, benchmark_wedge_pct=benchmark_wedge_pct
        ),
    }
