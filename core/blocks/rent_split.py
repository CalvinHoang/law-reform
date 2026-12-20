"""
Block: `rent_split` (`core/blocks/rent_split.py`)
=================================================
Equations:
    gross_wedge_value   = wedge * market_value
    resource_saving     = (1 - rent_share) * gross_wedge_value
    rent_rectangle      = rent_share * gross_wedge_value
    dissipated_rent     = dissipation_share * rent_rectangle          # real GNI gain
    undissipated_rent   = (1 - dissipation_share) * rent_rectangle    # transfer, NEVER in GNI

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Public choice and rents" (M8: Posner-Tullock rent dissipation).
"""

from __future__ import annotations

from core.band import Band
from core.templates.base import InputSpec

BLOCK_ID = "rent_split"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("wedge", "share_of_price", "sourced", True, "Price wedge as share in [0, 1]."),
    InputSpec("market_value", "AUD_billions_per_year", "sourced", False, "Affected market value/GVA (>= 0)."),
    InputSpec("rent_share", "share_of_wedge", "assumption", True, "Share of wedge that is rent vs real resource cost, in [0, 1]."),
    InputSpec("dissipation_share", "share_of_rent", "assumption", True, "Posner-Tullock rent dissipation share in [0, 1) (M8)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "rent_split_counts_undissipated_as_gain",
    "rent_split_double_counts_resource_saving",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "rent_split_counts_undissipated_as_gain": ["test_block_rent_split_known_answer_properties_and_seeded"],
    "rent_split_double_counts_resource_saving": ["test_block_rent_split_known_answer_properties_and_seeded"],
}


def compute_rent_split(
    wedge: float | Band,
    market_value: float | Band,
    rent_share: float | Band,
    dissipation_share: float | Band,
) -> dict[str, float]:
    """Split a price wedge into resource_saving, dissipated_rent_gain, and undissipated_rent_transfer."""
    raise NotImplementedError("Run 3a interface only — implemented in Run 3b")
