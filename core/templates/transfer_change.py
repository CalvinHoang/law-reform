"""
Recipe Interface: `transfer_change` (`core/templates/transfer_change.py`)
=========================================================================
Stage 3c recipe composed from `core/blocks/`:
- `emtr_and_notches` (C1 taper & threshold EMTRs and notches),
- `behavioural_ramp` (M2 SR->LR labour-supply response),
- `compliance_cost` (admin & review cost inside excess burden),
- `discount` (OIA 3%/7%/10% real NPV).
Core accounting rule: the transfer payment itself is a TRANSFER (never counted
as a GNI gain); GNI comes ONLY from labour-supply behaviour, admin cost, and
the MEB of the net fiscal cost.
"""

from __future__ import annotations

from core.templates.base import InputSpec

TEMPLATE_ID = "transfer_change"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("eligible_population", "persons", "sourced", False, "Eligible recipient count (>= 0)."),
    InputSpec("annual_payment_aud", "AUD_per_person", "sourced", False, "Annual transfer payment per recipient (>= 0)."),
    InputSpec("take_up_rate", "share_of_eligible", "assumption", True, "Share of eligible population taking up payment in [0, 1]."),
    InputSpec("means_test_schedule", "threshold_taper_table", "sourced", False, "C1 statutory thresholds, taper rate, and notches."),
    InputSpec("labour_supply_response_sr", "share_of_transfer", "assumption", True, "M2 short-run labour-supply output response as share of transfer."),
    InputSpec("labour_supply_response_lr", "share_of_transfer", "assumption", True, "M2 long-run labour-supply output response (|LR| >= |SR|)."),
    InputSpec("admin_cost_b", "AUD_billions_per_year", "sourced", False, "Annual agency delivery/assessment cost (AUD billions)."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "MEB applied to net fiscal cost (M7)."),
)

ALLOWED_KEYS: frozenset[str] = frozenset(spec.name for spec in INPUT_SPECS) | {"clause_id"}

MUTATION_SPECS: tuple[str, ...] = (
    "transfer_change_counts_transfer_as_gni_gain",
    "transfer_change_skips_emtr_computation",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "transfer_change_counts_transfer_as_gni_gain": ["test_recipe_transfer_change_known_answer_properties_and_sa_replication"],
    "transfer_change_skips_emtr_computation": ["test_recipe_transfer_change_known_answer_properties_and_sa_replication"],
}


def run_transfer_change(config: dict) -> dict:
    """Execute the `transfer_change` recipe (Run 3a interface only — implemented in Run 3c)."""
    raise NotImplementedError("Run 3a interface only — implemented in Run 3c")
