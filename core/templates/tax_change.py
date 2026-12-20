"""
Recipe Interface: `tax_change` (`core/templates/tax_change.py`)
===============================================================
Stage 3c recipe composed from `core/blocks/`:
- `harberger_dwl` (tax-wedge deadweight loss),
- `behavioural_ramp` (M2 SR->LR elasticity ramp),
- `pass_through` (M3 0/50/100% + elasticity-implied central incidence),
- `compliance_cost` (M7 Slemrod-Yitzhaki admin + compliance inside excess burden),
- `additionality` (M9 for tax concessions/incentives),
- `discount` (OIA 3%/7%/10% real NPV).
Flags taxes on intermediate inputs (Diamond-Mirrlees) for reviewer review.
"""

from __future__ import annotations

from core.templates.base import InputSpec

TEMPLATE_ID = "tax_change"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("tax_base_b", "AUD_billions_per_year", "sourced", False, "Annual tax base affected (AUD billions)."),
    InputSpec("tax_rate_change_pct", "share_of_price", "sourced", True, "Statutory tax rate change as a share in [0, 1] (negative for tax cut)."),
    InputSpec("existing_tax_rate_pct", "share_of_price", "sourced", False, "Pre-existing tax rate on the same base in [0, 1]."),
    InputSpec("demand_elasticity_sr", "elasticity", "assumption", True, "M2 short-run demand elasticity magnitude (>= 0)."),
    InputSpec("demand_elasticity_lr", "elasticity", "assumption", True, "M2 long-run demand elasticity magnitude (>= SR)."),
    InputSpec("supply_elasticity", "elasticity", "assumption", True, "Supply elasticity magnitude (>= 0) for M3 implied incidence."),
    InputSpec("admin_compliance_cost_b", "AUD_billions_per_year", "sourced", False, "Annual public admin + private compliance cost change."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "MEB applied to net fiscal revenue change."),
    InputSpec("is_intermediate_input_tax", "boolean", "sourced", False, "Diamond-Mirrlees flag: True if tax falls on business intermediate inputs."),
    InputSpec("concession_outlay_b", "AUD_billions_per_year", "sourced", False, "Optional tax concession/incentive outlay (M9 additionality)."),
    InputSpec("additionality_share", "share_of_outlay", "assumption", True, "Optional share of concession inducing new activity in [0, 1]."),
)

ALLOWED_KEYS: frozenset[str] = frozenset(spec.name for spec in INPUT_SPECS) | {"clause_id", "touchpoints_before", "touchpoints_after"}

MUTATION_SPECS: tuple[str, ...] = (
    "tax_change_drops_harberger_dwl",
    "tax_change_counts_inframarginal_concession_as_gain",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "tax_change_drops_harberger_dwl": ["test_recipe_tax_change_known_answer_properties_and_replication"],
    "tax_change_counts_inframarginal_concession_as_gain": ["test_recipe_tax_change_known_answer_properties_and_replication"],
}


def run_tax_change(config: dict) -> dict:
    """Execute the `tax_change` recipe (Run 3a interface only — implemented in Run 3c)."""
    raise NotImplementedError("Run 3a interface only — implemented in Run 3c")
