"""
Block: `rationing_cost` and `capitalised_value` (`core/blocks/rationing_cost.py`)
=================================================================================
Equations:
    rationing_dwl       = (cap_gap * market_value) * rationing_cost_share   (if cap_gap > 0 else 0)
    capitalised_buyout  = capitalised_value_b                               (loser buyout sizing ONLY; NEVER in annual GNI)

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Price theory" (M9: capitalisation, price caps and non-price rationing).
"""

from __future__ import annotations

from core.band import Band
from core.blocks import check_non_negative, check_share_unit, extract_central
from core.blocks import InputSpec

BLOCK_ID = "rationing_cost"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("cap_gap", "share_of_price", "assumption", False, "Binding price cap gap below market-clearing price, in [0, 1]."),
    InputSpec("market_value", "AUD_billions_per_year", "sourced", False, "Affected market value (>= 0)."),
    InputSpec("rationing_cost_share", "share_of_cap_transfer", "assumption", True, "Queue/quality rationing DWL share in (0, 1] when cap_gap > 0."),
    InputSpec("capitalised_value_b", "AUD_billions", "sourced", False, "Observed capitalised licence/asset value (>= 0; excluded from annual GNI)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "rationing_zero_dwl_under_binding_cap",
    "capitalised_value_marked_in_annual_gni",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "rationing_zero_dwl_under_binding_cap": ["test_block_rationing_and_capitalised_value"],
    "capitalised_value_marked_in_annual_gni": ["test_block_rationing_and_capitalised_value"],
}


def compute_rationing_cost(
    cap_gap: float | Band,
    market_value: float | Band,
    rationing_cost_share: float | Band,
) -> float:
    """Compute non-price rationing DWL under a binding price cap; raises if cap_gap > 0 and rationing_cost_share <= 0."""
    gap = check_share_unit(extract_central(cap_gap), "cap_gap", allow_one=True)
    mkt = check_non_negative(extract_central(market_value), "market_value")
    rsh = check_share_unit(extract_central(rationing_cost_share), "rationing_cost_share", allow_one=True)
    if gap > 0.0 and rsh <= 0.0:
        raise ValueError("M9 violation: binding price cap requires positive rationing_cost_share (queues/quality DWL)")
    if gap == 0.0:
        return 0.0
    return (gap * mkt) * rsh


def compute_capitalised_value(capitalised_value_b: float | Band) -> dict[str, float | bool]:
    """Return loser buyout sizing record with `included_in_annual_gni=False` (M9)."""
    val = check_non_negative(extract_central(capitalised_value_b), "capitalised_value_b")
    return {
        "capitalised_buyout_sizing_b": val,
        "included_in_annual_gni": False,
    }
