"""
`entry_barrier` Mechanism Template Interface (Run 2a-fix — Stub Only)
=====================================================================
Models removal or streamlining of occupational licensing, quotas, and
restricted-entry barriers on the shared core.
"""

from __future__ import annotations

from .base import InputSpec

TEMPLATE_ID = "entry_barrier"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("affected_market_size_b", "AUD_billions_per_year", "sourced", False, "Reach: annual revenue/GVA of the affected licensed/restricted market."),
    InputSpec("price_wedge_pct", "share_of_price", "sourced", True, "Implicit tax / regulatory cost or markup wedge removed (e.g. 0.008 for 0.8% PC L2.1)."),
    InputSpec("demand_elasticity_sr", "elasticity", "assumption", True, "M2 short-run (Year 1) demand/supply elasticity magnitude (>= 0)."),
    InputSpec("demand_elasticity_lr", "elasticity", "assumption", True, "M2 long-run (steady-state) elasticity magnitude (>= demand_elasticity_sr)."),
    InputSpec("rent_share_of_wedge", "share_of_wedge", "assumption", True, "Share of the price wedge that is a transfer/rent vs real resource/productivity cost."),
    InputSpec("rent_dissipation_share", "share_of_rent", "assumption", True, "M8 Posner-Tullock share of rent dissipated in rent-seeking (banded strictly inside (0, 1))."),
    InputSpec("pass_through_rate", "share_passed_to_consumers", "assumption", False, "M3 pass-through rate; template always emits 0%, 50%, 100% sensitivities."),
    InputSpec("capitalised_licence_value_b", "AUD_billions", "sourced", False, "M9 observed market value of tradeable licences/rights (for loser buyout sizing; NEVER added to annual flow)."),
    InputSpec("binding_price_cap_gap_pct", "share_of_price", "assumption", False, "M9 optional binding price cap gap below market-clearing price (0.0 if no cap)."),
    InputSpec("rationing_cost_share", "share_of_cap_transfer", "assumption", True, "M9 non-price rationing deadweight loss share (queues/quality) when binding_price_cap_gap_pct > 0."),
    InputSpec("direct_budget_cost_b", "AUD_billions_per_year", "sourced", False, "Direct administrative/fiscal cost or fee revenue change (Charter of Budget Honesty)."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "MEB applied to direct fiscal impact only (never double-counted on market output)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "rent_counted_as_full_gain",
    "wedge_counted_twice",
    "quantity_effect_sign_flipped",
    "capitalisation_added_to_flow",
    "price_cap_zero_rationing_cost",
    "lr_elasticity_applied_year1",
)

# Explicit map: mutation -> test(s) in tests/test_templates_run2a.py expected to fail
MUTATION_TEST_MAP: dict[str, list[str]] = {
    "rent_counted_as_full_gain": [
        "test_entry_barrier_known_answer_harberger_and_posner_tullock",
        "test_entry_barrier_m2_m3_m8_m9_and_seeded_failures",
    ],
    "wedge_counted_twice": [
        "test_entry_barrier_known_answer_harberger_and_posner_tullock",
        "test_pc_2024_ncp_l2_1_scale_identity_replication_from_abs_gva",
    ],
    "quantity_effect_sign_flipped": [
        "test_entry_barrier_known_answer_harberger_and_posner_tullock",
        "test_entry_barrier_property_limits_sign_monotonicity_scale",
    ],
    "capitalisation_added_to_flow": [
        "test_entry_barrier_m2_m3_m8_m9_and_seeded_failures",
    ],
    "price_cap_zero_rationing_cost": [
        "test_entry_barrier_m2_m3_m8_m9_and_seeded_failures",
    ],
    "lr_elasticity_applied_year1": [
        "test_entry_barrier_known_answer_harberger_and_posner_tullock",
        "test_entry_barrier_m2_m3_m8_m9_and_seeded_failures",
    ],
}


def run_entry_barrier(config: dict) -> dict:
    """Execute the `entry_barrier` template on the shared core (Run 2b)."""
    raise NotImplementedError("Run 2b implementation pending")
