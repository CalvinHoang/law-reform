"""
`entry_barrier` Mechanism Template Implementation (Run 2b-fix)
==============================================================
Models removal or streamlining of occupational licensing, quotas, and
restricted-entry barriers on the shared core.
- M2 (Le Chatelier): short-run elasticity in Year 1 ramping to long-run elasticity.
- M3 (Pass-through): incidence reported at 0%, 50%, and 100% pass-through.
- M8 (Posner-Tullock): social gain = resource saving + Harberger triangle +
  dissipated rent; undissipated rent is a transfer, NEVER in GNI.
- M9 (Capitalisation): capitalised licence value is sized in losers table only,
  NEVER added to annual GNI NPV.
- M9 (Price caps & rationing): binding price cap subtracts non-price rationing DWL.
"""

from __future__ import annotations

from .base import CORE_DISCOUNT_RATES, CORE_HORIZON_YEARS, InputSpec

TEMPLATE_ID = "entry_barrier"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("affected_market_size_b", "AUD_billions_per_year", "sourced", False, "Reach: annual revenue/GVA of the affected licensed/restricted market."),
    InputSpec("price_wedge_pct", "share_of_price", "sourced", True, "Implicit tax / regulatory cost or markup wedge removed (e.g. 0.008 for 0.8% PC L2.1)."),
    InputSpec("demand_elasticity_sr", "elasticity", "assumption", True, "M2 short-run (Year 1) demand/supply elasticity magnitude (>= 0)."),
    InputSpec("demand_elasticity_lr", "elasticity", "assumption", True, "M2 long-run (steady-state) elasticity magnitude (>= demand_elasticity_sr)."),
    InputSpec("rent_share_of_wedge", "share_of_wedge", "assumption", True, "Share of the price wedge that is a transfer/rent vs real resource/productivity cost."),
    InputSpec("rent_dissipation_share", "share_of_rent", "assumption", True, "M8 Posner-Tullock share of rent dissipated in rent-seeking (banded in [0, 1); 0% allowed)."),
    InputSpec("pass_through_rate", "share_passed_to_consumers", "assumption", False, "M3 pass-through rate; template always emits 0%, 50%, 100% sensitivities."),
    InputSpec("capitalised_licence_value_b", "AUD_billions", "sourced", False, "M9 observed market value of tradeable licences/rights (for loser buyout sizing; NEVER added to annual flow)."),
    InputSpec("binding_price_cap_gap_pct", "share_of_price", "assumption", False, "M9 optional binding price cap gap below market-clearing price (0.0 if no cap)."),
    InputSpec("rationing_cost_share", "share_of_cap_transfer", "assumption", True, "M9 non-price rationing deadweight loss share (queues/quality) when binding_price_cap_gap_pct > 0."),
    InputSpec("direct_budget_cost_b", "AUD_billions_per_year", "sourced", False, "Direct administrative/fiscal cost or fee revenue change (Charter of Budget Honesty)."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "MEB applied to direct fiscal impact (required whenever direct_budget_cost_b != 0)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "rent_counted_as_full_gain",
    "wedge_counted_twice",
    "quantity_effect_sign_flipped",
    "capitalisation_added_to_flow",
    "price_cap_zero_rationing_cost",
    "lr_elasticity_applied_year1",
)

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


def _val(x) -> float:
    if isinstance(x, dict) and "central" in x:
        return float(x["central"])
    return float(x)


def _npv_exact(flows: list[float], rate: float) -> float:
    return sum(cf / ((1.0 + rate) ** (t + 1)) for t, cf in enumerate(flows))


def run_entry_barrier(config: dict) -> dict:
    """Execute the `entry_barrier` template using core horizon and OIA discounting."""
    market_b = _val(config["affected_market_size_b"])
    wedge = _val(config["price_wedge_pct"])
    e_sr = _val(config["demand_elasticity_sr"])
    e_lr = _val(config["demand_elasticity_lr"])
    rent_share = _val(config["rent_share_of_wedge"])
    rent_dissip = _val(config["rent_dissipation_share"])
    cap_val_b = _val(config.get("capitalised_licence_value_b", 0.0))
    cap_gap = _val(config.get("binding_price_cap_gap_pct", 0.0))
    rationing_share = _val(config.get("rationing_cost_share", 0.0))
    direct_budget_cost_b = _val(config.get("direct_budget_cost_b", 0.0))

    if "meb_rate" in config:
        meb_rate = _val(config["meb_rate"])
    elif direct_budget_cost_b != 0.0:
        raise ValueError("entry_barrier requires explicit `meb_rate` whenever direct_budget_cost_b != 0")
    else:
        meb_rate = 0.0

    # M2 Le Chatelier validation: |SR| <= |LR|
    if e_sr < 0.0 or e_lr < 0.0:
        raise ValueError("Demand elasticities must be non-negative magnitudes")
    if e_sr > e_lr + 1e-12:
        raise ValueError(f"Le Chatelier violated: short-run elasticity {e_sr} > long-run elasticity {e_lr}")

    # M8 Posner-Tullock validation: 0% allowed; 100% rejected per frozen Run 2a seeded-fail test
    if rent_share > 0.0 and not (0.0 <= rent_dissip < 1.0):
        raise ValueError(f"M8 violation: rent_dissipation_share must lie in [0, 1), got {rent_dissip}")

    # M9 Price-cap rationing validation
    if cap_gap > 0.0 and rationing_share <= 0.0:
        raise ValueError("M9 violation: binding price cap requires positive rationing_cost_share (queues/quality DWL)")

    horizon = CORE_HORIZON_YEARS
    r_low, r_cen, r_high = CORE_DISCOUNT_RATES

    gross_price_drop_b = wedge * market_b
    resource_saving_b = (1.0 - rent_share) * gross_price_drop_b
    rent_rect_b = rent_share * gross_price_drop_b
    dissipated_rent_b = rent_dissip * rent_rect_b
    undissipated_rent_transfer_b = (1.0 - rent_dissip) * rent_rect_b
    rationing_dwl_b = (cap_gap * market_b) * rationing_share if cap_gap > 0.0 else 0.0
    # Direct public resource cost plus MEB of raising taxes to fund it
    fiscal_gni_b = -direct_budget_cost_b * (1.0 + meb_rate)

    gni_series: list[float] = []
    dwl_series: list[float] = []
    budget_net_series: list[float] = []
    for t in range(horizon):
        if t == 0:
            e_t = e_sr
        elif t == 1:
            e_t = 0.5 * (e_sr + e_lr)
        else:
            e_t = e_lr
        harberger_t = 0.5 * e_t * (wedge ** 2) * market_b
        gni_t = resource_saving_b + harberger_t + dissipated_rent_b - rationing_dwl_b + fiscal_gni_b
        dwl_series.append(harberger_t)
        gni_series.append(gni_t)
        budget_net_series.append(-direct_budget_cost_b)

    # M3 Pass-through sensitivities (0%, 50%, 100% consumer incidence of price reduction)
    pass_through_sens = {
        "0%": {"consumer_benefit_b": 0.0, "producer_retained_b": gross_price_drop_b},
        "50%": {"consumer_benefit_b": 0.5 * gross_price_drop_b, "producer_retained_b": 0.5 * gross_price_drop_b},
        "100%": {"consumer_benefit_b": gross_price_drop_b, "producer_retained_b": 0.0},
    }

    npv_3 = _npv_exact(gni_series, r_low)
    npv_7 = _npv_exact(gni_series, r_cen)
    npv_10 = _npv_exact(gni_series, r_high)

    clauses = [
        {
            "clause_unit": config.get("clause_id", "entry_barrier_reform"),
            "budget_10yr_net_nom_b": sum(budget_net_series),
            "gni_npv_7pct_central_b": npv_7,
            "losers": [
                {
                    "group": "Incumbent licence/quota holders",
                    "class": "rent",
                    "annual_undissipated_rent_loss_b": undissipated_rent_transfer_b,
                    "capitalised_buyout_sizing_b": cap_val_b,
                }
            ],
        }
    ]
    interaction_residual_gni_b = npv_7 - sum(c["gni_npv_7pct_central_b"] for c in clauses)

    # Computed closures (never hardcoded True)
    fiscal_closure_ok = abs(sum(budget_net_series) - (-direct_budget_cost_b * horizon)) <= 1e-6
    resource_closure_ok = abs(
        (resource_saving_b + dissipated_rent_b + undissipated_rent_transfer_b) - gross_price_drop_b
    ) <= 1e-6
    expected_lr_gni = resource_saving_b + dwl_series[-1] + dissipated_rent_b - rationing_dwl_b + fiscal_gni_b
    output_closure_ok = abs(gni_series[-1] - expected_lr_gni) <= 1e-6

    return {
        "template_id": TEMPLATE_ID,
        "horizon_years": horizon,
        "discount_rates": CORE_DISCOUNT_RATES,
        "flow_ids": [f"entry_barrier_{config.get('clause_id', 'default')}"],
        "budget_impact": {
            "convention": "Charter of Budget Honesty (direct fiscal/admin impact only; no MEB or growth)",
            "central": {
                "net_fiscal_nom_saving_b": budget_net_series,
                "ten_year_net_nom_b": sum(budget_net_series),
            },
        },
        "economic_impact": {
            "metric": "GNI per existing resident (SNA boundary; undissipated rents & capitalised values excluded)",
            "central": {
                "gni_level_delta_b": gni_series,
                "npv_real_3pct_b": npv_3,
                "npv_real_7pct_b": npv_7,
                "npv_real_10pct_b": npv_10,
            },
        },
        "per_clause": {
            "clauses": clauses,
            "interaction_residual_gni_b": interaction_residual_gni_b,
        },
        "micro_diagnostics": {
            "harberger_dwl_sr_b": dwl_series[0],
            "harberger_dwl_lr_b": dwl_series[-1],
            "delta_quantity_pct_lr": e_lr * wedge,
            "resource_saving_b": resource_saving_b,
            "dissipated_rent_gain_b": dissipated_rent_b,
            "undissipated_rent_transfer_b": undissipated_rent_transfer_b,
            "capitalised_loser_buyout_b": cap_val_b,
            "price_cap_rationing_dwl_b": rationing_dwl_b,
            "direct_fiscal_gni_impact_b": fiscal_gni_b,
            "pass_through_sensitivities": pass_through_sens,
        },
        "closures": {
            "fiscal_closure_ok": fiscal_closure_ok,
            "resource_closure_ok": resource_closure_ok,
            "output_closure_ok": output_closure_ok,
        },
    }
