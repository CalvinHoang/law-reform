"""
Recipe: `tax_change` (`core/templates/tax_change.py`)
=====================================================
Stage 3c recipe composed strictly from `core/blocks/`:
- `harberger_dwl` (tax-wedge deadweight loss + fiscal MEB),
- `rent_split` (wedge rectangle revenue magnitude),
- `behavioural_ramp` (M2 SR->LR elasticity ramp),
- `pass_through` (M3 0/50/100% + elasticity-implied central incidence),
- `compliance_cost` (M7 Slemrod-Yitzhaki admin + compliance & D3 touchpoints),
- `additionality` (M9 for tax concessions/incentives),
- `discount` (OIA 3%/7%/10% real NPV).
Flags taxes on intermediate inputs (Diamond-Mirrlees) for reviewer review.
"""

from __future__ import annotations

from core.blocks import extract_central
from core.blocks.additionality import compute_additionality
from core.blocks.behavioural_ramp import compute_behavioural_ramp
from core.blocks.compliance_cost import compute_compliance_cost
from core.blocks.discount import compute_present_value
from core.blocks.harberger_dwl import compute_fiscal_meb_cost, compute_harberger_dwl
from core.blocks.pass_through import compute_pass_through
from core.blocks.rent_split import compute_rent_split
from core.templates.base import (
    CORE_DISCOUNT_RATES,
    CORE_HORIZON_YEARS,
    InputSpec,
)

TEMPLATE_ID = "tax_change"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("tax_base_b", "AUD_billions_per_year", "sourced", False, "Annual tax base affected (AUD billions)."),
    InputSpec("tax_rate_change_pct", "share_of_price", "sourced", True, "Statutory tax rate change as a share in [-1, 1] (negative for tax cut)."),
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
    """Execute the `tax_change` recipe strictly via `core/blocks/`."""
    unknown = sorted(set(config.keys()) - ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"Unknown config key(s) for {TEMPLATE_ID}: {unknown}")

    tax_base_b = extract_central(config["tax_base_b"])
    rate_change = extract_central(config["tax_rate_change_pct"])
    existing_rate = extract_central(config.get("existing_tax_rate_pct", 0.0))
    e_sr = extract_central(config["demand_elasticity_sr"])
    e_lr = extract_central(config["demand_elasticity_lr"])
    supply_e = extract_central(config["supply_elasticity"])
    admin_cost_b = extract_central(config.get("admin_compliance_cost_b", 0.0))
    meb_rate = extract_central(config["meb_rate"])
    is_intermediate = bool(config.get("is_intermediate_input_tax", False))
    concession_outlay_b = extract_central(config.get("concession_outlay_b", 0.0))
    add_share = extract_central(config.get("additionality_share", 1.0))
    tp_before = extract_central(config.get("touchpoints_before", 0.0))
    tp_after = extract_central(config.get("touchpoints_after", 0.0))

    new_rate = existing_rate + rate_change
    if new_rate < 0.0 or new_rate > 1.0:
        raise ValueError(f"Resulting tax rate {new_rate} outside [0, 1]")

    horizon = CORE_HORIZON_YEARS
    r_lo, r_cen, r_hi = CORE_DISCOUNT_RATES

    # M2 SR->LR elasticity ramp
    e_path = compute_behavioural_ramp(e_sr, e_lr, horizon)

    # Harberger DWL change per year (positive = extra deadweight loss from tax hike)
    dwl_change_path = [
        compute_harberger_dwl(e_t, new_rate, tax_base_b)
        - compute_harberger_dwl(e_t, existing_rate, tax_base_b)
        for e_t in e_path
    ]
    harberger_dwl_lr_b = dwl_change_path[-1]

    # Gross mechanical revenue change magnitude via wedge rectangle block
    gross_rev_mag_b = compute_rent_split(abs(rate_change), tax_base_b, 0.0, 0.0)["gross_wedge_value"]
    gross_rev_change_b = gross_rev_mag_b if rate_change >= 0.0 else -gross_rev_mag_b

    # M3 pass-through sensitivities & elasticity-implied central incidence
    pt = compute_pass_through(
        gross_rev_mag_b,
        supply_elasticity=supply_e,
        demand_elasticity=e_lr,
    )

    # M7 admin + compliance cost inside excess burden & D3 touchpoints
    comp = compute_compliance_cost(
        1.0,
        admin_cost_b,
        meb_rate=meb_rate,
        touchpoints_before=tp_before,
        touchpoints_after=tp_after,
    )
    admin_social_cost_b = compute_fiscal_meb_cost(admin_cost_b, meb_rate)

    # M9 additionality for tax concessions / incentives
    add = compute_additionality(concession_outlay_b, add_share, meb_rate)
    inframarginal_meb_cost_b = add["inframarginal_meb_cost"]

    # Annual Budget and GNI flows (inframarginal transfer is NEVER a GNI gain)
    net_fiscal_annual_b = gross_rev_change_b - concession_outlay_b - admin_cost_b
    budget_series = [net_fiscal_annual_b for _ in range(horizon)]
    gni_series = [
        -(dwl_t + admin_social_cost_b + inframarginal_meb_cost_b)
        for dwl_t in dwl_change_path
    ]

    npv3 = compute_present_value(gni_series, rate=r_lo)
    npv7 = compute_present_value(gni_series, rate=r_cen)
    npv10 = compute_present_value(gni_series, rate=r_hi)

    return {
        "template_id": TEMPLATE_ID,
        "horizon_years": horizon,
        "discount_rates": CORE_DISCOUNT_RATES,
        "flow_ids": [str(config.get("clause_id", "tax_change_default"))],
        "budget_impact": {
            "central": {
                "net_fiscal_nom_saving_b": budget_series,
                "ten_year_net_nom_b": sum(budget_series),
            }
        },
        "economic_impact": {
            "central": {
                "gni_level_delta_b": gni_series,
                "npv_real_3pct_b": npv3,
                "npv_real_7pct_b": npv7,
                "npv_real_10pct_b": npv10,
            }
        },
        "micro_diagnostics": {
            "harberger_dwl_lr_b": harberger_dwl_lr_b,
            "inframarginal_meb_cost_b": inframarginal_meb_cost_b,
            "additional_outlay_b": add["additional_outlay"],
            "inframarginal_transfer_b": add["inframarginal_transfer"],
            "admin_social_cost_with_meb_b": admin_social_cost_b,
            "diamond_mirrlees_intermediate_tax_flag": is_intermediate,
            "pass_through_sensitivities": pt["sensitivities"],
            "pass_through_implied_central": pt.get("implied_central"),
            "touchpoints_before": comp["touchpoints_before"],
            "touchpoints_after": comp["touchpoints_after"],
            "touchpoints_delta": comp["touchpoints_delta"],
            "replication_status": "flagged_cge_not_partial_eq",
        },
    }
