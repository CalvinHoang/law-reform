"""
Recipe Interface: `compliance_burden` (`core/templates/compliance_burden.py`)
=============================================================================
Stage 3c recipe composed from `core/blocks/`:
- `compliance_cost` (hours x hourly_wage x frequency x affected, before vs after; D3 touchpoints),
- `discount` (OIA 3%/7%/10% real NPV).
"""

from __future__ import annotations

from core.templates.base import InputSpec

TEMPLATE_ID = "compliance_burden"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("affected_entities", "count", "sourced", False, "Number of affected firms or individuals (>= 0)."),
    InputSpec("hours_before", "hours", "sourced", False, "Compliance hours per event before reform (>= 0)."),
    InputSpec("hours_after", "hours", "sourced", False, "Compliance hours per event after reform (>= 0)."),
    InputSpec("frequency_per_year", "events_per_year", "sourced", False, "Compliance events per entity per year (>= 0)."),
    InputSpec("hourly_wage_aud", "AUD_per_hour", "sourced", False, "Scaled hourly labour cost (AUD/hr, e.g. OIA RBM $91.54/hr)."),
    InputSpec("touchpoints_before", "touchpoints_per_year", "sourced", False, "State interactions per entity per year before reform (D3)."),
    InputSpec("touchpoints_after", "touchpoints_per_year", "sourced", False, "State interactions per entity per year after reform (D3)."),
    InputSpec("direct_budget_cost_b", "AUD_billions_per_year", "sourced", False, "Direct agency IT/admin cost change (Charter of Budget Honesty)."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "MEB applied to direct fiscal cost change."),
)

ALLOWED_KEYS: frozenset[str] = frozenset(spec.name for spec in INPUT_SPECS) | {"clause_id"}

MUTATION_SPECS: tuple[str, ...] = (
    "compliance_burden_flips_saving_sign",
    "compliance_burden_drops_touchpoints_delta",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "compliance_burden_flips_saving_sign": ["test_recipe_compliance_burden_known_answer_properties_and_oia_replication"],
    "compliance_burden_drops_touchpoints_delta": ["test_recipe_compliance_burden_known_answer_properties_and_oia_replication"],
}


def run_compliance_burden(config: dict) -> dict:
    """Execute the `compliance_burden` recipe (Run 3a interface only — implemented in Run 3c)."""
    raise NotImplementedError("Run 3a interface only — implemented in Run 3c")
