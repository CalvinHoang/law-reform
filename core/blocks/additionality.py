"""
Block: `additionality` (`core/blocks/additionality.py`)
=======================================================
Equations:
    additional_outlay    = additionality_share * gross_outlay
    inframarginal_transfer = (1 - additionality_share) * gross_outlay
    inframarginal_meb_cost = inframarginal_transfer * meb_rate
    (Inframarginal payments are transfers, NEVER counted as output gains; they
     incur deadweight loss equal to `inframarginal_transfer * meb_rate`.)

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Price theory" (M9: additionality for tax concessions and incentives).
"""

from __future__ import annotations

from core.band import Band
from core.blocks import InputSpec, check_non_negative, check_share_unit, extract_central

BLOCK_ID = "additionality"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("gross_outlay", "AUD_billions_per_year", "sourced", False, "Total fiscal cost of tax concession or incentive (>= 0)."),
    InputSpec("additionality_share", "share_of_outlay", "assumption", True, "Share of outlay inducing genuinely new activity in [0, 1]."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "MEB of revenue funding the inframarginal transfer (>= 0)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "additionality_counts_inframarginal_as_gain",
    "additionality_drops_inframarginal_meb_cost",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "additionality_counts_inframarginal_as_gain": ["test_block_additionality_known_answer_and_inframarginal_meb"],
    "additionality_drops_inframarginal_meb_cost": ["test_block_additionality_known_answer_and_inframarginal_meb"],
}


def compute_additionality(
    gross_outlay: float | Band,
    additionality_share: float | Band,
    meb_rate: float | Band,
) -> dict[str, float]:
    """Split a concession/incentive into additional activity vs inframarginal transfer costed at MEB."""
    outlay = check_non_negative(extract_central(gross_outlay), "gross_outlay")
    add_share = check_share_unit(extract_central(additionality_share), "additionality_share", allow_one=True)
    meb = check_non_negative(extract_central(meb_rate), "meb_rate")

    additional_outlay = add_share * outlay
    inframarginal_transfer = (1.0 - add_share) * outlay
    inframarginal_meb_cost = inframarginal_transfer * meb
    return {
        "gross_outlay": outlay,
        "additional_outlay": additional_outlay,
        "inframarginal_transfer": inframarginal_transfer,
        "inframarginal_meb_cost": inframarginal_meb_cost,
    }
