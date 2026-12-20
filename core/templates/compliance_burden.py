"""
Recipe: `compliance_burden` (`core/templates/compliance_burden.py`)
===================================================================
Stage 3c recipe composed strictly from `core/blocks/`:
- `compliance_cost` (hours x hourly_wage x frequency x affected, before vs after; D3 touchpoints),
- `harberger_dwl.compute_fiscal_meb_cost` (agency IT/admin fiscal cost with MEB),
- `discount` (OIA 3%/7%/10% real NPV).
"""

from __future__ import annotations

from core.blocks import AUD_PER_BILLION, extract_central
from core.blocks.compliance_cost import compute_compliance_cost
from core.blocks.discount import compute_present_value
from core.blocks.harberger_dwl import compute_fiscal_meb_cost
from core.templates.base import CORE_DISCOUNT_RATES, CORE_HORIZON_YEARS, InputSpec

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
    """Execute the `compliance_burden` recipe strictly via `core/blocks/`."""
    unknown = sorted(set(config.keys()) - ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"Unknown config key(s) for {TEMPLATE_ID}: {unknown}")

    entities = extract_central(config["affected_entities"])
    hours_before = extract_central(config["hours_before"])
    hours_after = extract_central(config["hours_after"])
    freq = extract_central(config["frequency_per_year"])
    wage = extract_central(config["hourly_wage_aud"])
    tp_before = extract_central(config["touchpoints_before"])
    tp_after = extract_central(config["touchpoints_after"])
    direct_budget_cost_b = extract_central(config.get("direct_budget_cost_b", 0.0))
    meb_rate = extract_central(config["meb_rate"])

    horizon = CORE_HORIZON_YEARS
    r_lo, r_cen, r_hi = CORE_DISCOUNT_RATES

    comp_before = compute_compliance_cost(
        entities,
        hours_before,
        hourly_wage_aud=wage,
        frequency_per_year=freq,
        touchpoints_before=tp_before,
        touchpoints_after=tp_after,
    )
    comp_after = compute_compliance_cost(
        entities,
        hours_after,
        hourly_wage_aud=wage,
        frequency_per_year=freq,
    )

    private_saving_b = (comp_before["direct_cost_aud"] - comp_after["direct_cost_aud"]) / AUD_PER_BILLION
    fiscal_social_cost_b = compute_fiscal_meb_cost(direct_budget_cost_b, meb_rate)
    annual_gni_b = private_saving_b - fiscal_social_cost_b

    budget_series = [-direct_budget_cost_b for _ in range(horizon)]
    gni_series = [annual_gni_b for _ in range(horizon)]

    npv3 = compute_present_value(gni_series, rate=r_lo)
    npv7 = compute_present_value(gni_series, rate=r_cen)
    npv10 = compute_present_value(gni_series, rate=r_hi)

    return {
        "template_id": TEMPLATE_ID,
        "horizon_years": horizon,
        "discount_rates": CORE_DISCOUNT_RATES,
        "flow_ids": [str(config.get("clause_id", "compliance_burden_default"))],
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
            "compliance_cost_before_b": comp_before["direct_cost_aud"] / AUD_PER_BILLION,
            "compliance_cost_after_b": comp_after["direct_cost_aud"] / AUD_PER_BILLION,
            "private_compliance_saving_b": private_saving_b,
            "fiscal_social_cost_with_meb_b": fiscal_social_cost_b,
            "touchpoints_before": comp_before["touchpoints_before"],
            "touchpoints_after": comp_before["touchpoints_after"],
            "touchpoints_delta": comp_before["touchpoints_delta"],
            "replication_status": "flagged_no_worked_entity_counts_in_oia_rbm",
        },
    }
