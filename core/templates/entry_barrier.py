"""
`entry_barrier` Mechanism Template Interface (Run 2a — Stub Only)
=================================================================
Models removal or streamlining of occupational licensing, quotas, and
restricted-entry barriers on the shared core.
- Micro & price-theory mechanics built directly into the headline path:
  - M2 (Le Chatelier): distinct short-run and long-run elasticities on the
    10-year time path (`|elasticity_lr| >= |elasticity_sr|`).
  - M3 (Pass-through): results computed at 0%, 50%, and 100% pass-through.
  - M8 (Posner–Tullock rents & implicit taxes): barrier wedge classified as an
    implicit tax; social gain = Harberger triangle (0.5 * wedge * delta_Q) +
    dissipated share of captured rent (`rent_dissipation_share` banded 0-100%);
    undissipated rent is a transfer, NEVER counted as a GNI gain.
  - M9 (Capitalisation): asset/licence value change is the capitalised PV of
    the rent flow — NEVER added to the annual flow gain; current holders who
    paid for the capitalised rent are recorded as `rent` losers.
  - M9 (Price caps & non-price rationing): when a binding price cap is present,
    non-price rationing cost (queues/quality degradation) is included in DWL
    rather than counted as a pure saving.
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

# Mechanism-applicable mutations for entry_barrier
MUTATION_SPECS: tuple[str, ...] = (
    "rent_counted_as_full_gain",        # M8 violation: undissipated rent added to GNI gain
    "wedge_counted_twice",              # Price wedge applied twice in DWL / resource gain
    "quantity_effect_sign_flipped",     # Removing barrier lowers output instead of raising it
    "capitalisation_added_to_flow",     # M9 violation: capitalised licence value added to annual GNI NPV
    "price_cap_zero_rationing_cost",    # M9 violation: binding price cap treated as pure saving with 0 rationing DWL
    "lr_elasticity_applied_year1",      # M2 violation: long-run elasticity applied in Year 1
)


def run_entry_barrier(config: dict) -> dict:
    """Execute the `entry_barrier` template on the shared core (Run 2b)."""
    raise NotImplementedError("Run 2b implementation pending")
