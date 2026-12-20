"""
Block: `harberger_dwl` (`core/blocks/harberger_dwl.py`)
=======================================================
Equation:
    DWL = 0.5 * elasticity * (wedge ** 2) * market_value

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Price theory" (Harberger deadweight loss triangle).

Unit checks:
    - `wedge` must be a dimensionless share in [0, 1] (rejects percentage > 1, e.g. 25).
    - `elasticity` must be a non-negative magnitude (>= 0).
    - `market_value` must be non-negative (>= 0).
"""

from __future__ import annotations

from core.band import Band
from core.blocks import check_non_negative, check_share_unit, extract_central
from core.blocks import InputSpec

BLOCK_ID = "harberger_dwl"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("elasticity", "elasticity", "assumption", True, "Demand/supply elasticity magnitude (>= 0)."),
    InputSpec("wedge", "share_of_price", "sourced", True, "Tax or regulatory price wedge as a share in [0, 1]."),
    InputSpec("market_value", "AUD_billions_per_year", "sourced", False, "Affected market value/GVA (>= 0)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "harberger_missing_half",
    "harberger_linear_wedge_not_squared",
    "harberger_sign_flipped",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "harberger_missing_half": ["test_block_harberger_dwl_known_answer_properties_and_units"],
    "harberger_linear_wedge_not_squared": ["test_block_harberger_dwl_known_answer_properties_and_units"],
    "harberger_sign_flipped": ["test_block_harberger_dwl_known_answer_properties_and_units"],
}


def compute_harberger_dwl(
    elasticity: float | Band,
    wedge: float | Band,
    market_value: float | Band,
) -> float:
    """Compute Harberger triangle DWL = 0.5 * elasticity * wedge**2 * market_value."""
    e = check_non_negative(extract_central(elasticity), "elasticity")
    w = check_share_unit(extract_central(wedge), "wedge", allow_one=True)
    m = check_non_negative(extract_central(market_value), "market_value")
    return 0.5 * e * (w ** 2) * m


def compute_quantity_change_pct(
    elasticity: float | Band,
    wedge: float | Band,
) -> float:
    """Compute proportional quantity response delta_Q / Q = elasticity * wedge."""
    e = check_non_negative(extract_central(elasticity), "elasticity")
    w = check_share_unit(extract_central(wedge), "wedge", allow_one=True)
    return e * w


def compute_fiscal_meb_cost(
    direct_budget_cost_b: float | Band,
    meb_rate: float | Band,
) -> float:
    """Compute total social cost of a direct fiscal outlay inclusive of MEB: cost * (1 + meb_rate)."""
    cost = float(extract_central(direct_budget_cost_b))
    meb = check_non_negative(extract_central(meb_rate), "meb_rate")
    return cost * (1.0 + meb)
