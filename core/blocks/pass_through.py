"""
Block: `pass_through` (`core/blocks/pass_through.py`)
=====================================================
Equations:
    For each pass-through rate p in {0.0, 0.5, 1.0}:
        consumer_benefit = p * gross_price_change
        producer_retained = (1 - p) * gross_price_change
    Optional elasticity-implied central consumer incidence:
        p_implied = supply_elasticity / (supply_elasticity + demand_elasticity)
    Conservation: consumer_benefit + producer_retained == gross_price_change.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Price theory" (M3: pass-through and incidence).
"""

from __future__ import annotations

from core.band import Band
from core.blocks import check_non_negative, extract_central
from core.blocks import InputSpec

BLOCK_ID = "pass_through"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("gross_price_change", "AUD_billions_per_year", "derived", False, "Total price-change transfer pool (>= 0)."),
    InputSpec("supply_elasticity", "elasticity", "assumption", False, "Optional supply elasticity magnitude (>= 0) for implied incidence."),
    InputSpec("demand_elasticity", "elasticity", "assumption", False, "Optional demand elasticity magnitude (>= 0) for implied incidence."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "pass_through_breaks_conservation",
    "pass_through_inverts_elasticity_formula",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "pass_through_breaks_conservation": ["test_block_pass_through_conservation_and_implied_incidence"],
    "pass_through_inverts_elasticity_formula": ["test_block_pass_through_conservation_and_implied_incidence"],
}


def compute_pass_through(
    gross_price_change: float | Band,
    *,
    supply_elasticity: float | Band | None = None,
    demand_elasticity: float | Band | None = None,
) -> dict:
    """Emit 0%/50%/100% pass-through sensitivities plus optional elasticity-implied central incidence."""
    g = check_non_negative(extract_central(gross_price_change), "gross_price_change")
    sens = {
        "0%": {"consumer_benefit": 0.0, "producer_retained": g, "consumer_benefit_b": 0.0, "producer_retained_b": g},
        "50%": {"consumer_benefit": 0.5 * g, "producer_retained": 0.5 * g, "consumer_benefit_b": 0.5 * g, "producer_retained_b": 0.5 * g},
        "100%": {"consumer_benefit": g, "producer_retained": 0.0, "consumer_benefit_b": g, "producer_retained_b": 0.0},
    }
    out: dict = {"sensitivities": sens}
    if supply_elasticity is not None and demand_elasticity is not None:
        es = check_non_negative(extract_central(supply_elasticity), "supply_elasticity")
        ed = check_non_negative(extract_central(demand_elasticity), "demand_elasticity")
        denom = es + ed
        p_imp = (es / denom) if denom > 0.0 else 0.5
        out["implied_consumer_share"] = p_imp
        out["implied_central"] = {
            "consumer_benefit": p_imp * g,
            "producer_retained": (1.0 - p_imp) * g,
        }
    return out
