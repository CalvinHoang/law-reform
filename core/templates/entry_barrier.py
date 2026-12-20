"""
`entry_barrier` Recipe (`core/templates/entry_barrier.py`)
==========================================================
Pure recipe composed from `core/blocks/`:
- `behavioural_ramp` (M2 Le Chatelier SR->LR elasticity path)
- `rent_split` (M8 Posner-Tullock resource saving + dissipated vs undissipated rent)
- `harberger_dwl` (Harberger triangle deadweight loss)
- `rationing_cost` & `capitalised_value` (M9 binding cap rationing & buyout sizing)
- `pass_through` (M3 0/50/100% consumer/producer incidence)
- `compliance_cost` (M7 direct public fiscal cost + MEB)
- `discount` (OIA 3%/7%/10% real NPV)
Obeys the Run 3 Recipe Rule (zero inline *, /, ** or local helper functions).
"""

from __future__ import annotations

from core.blocks import AUD_PER_BILLION, extract_central
from core.blocks.behavioural_ramp import compute_behavioural_ramp
from core.blocks.compliance_cost import compute_compliance_cost
from core.blocks.discount import compute_present_value
from core.blocks.harberger_dwl import compute_harberger_dwl, compute_quantity_change_pct
from core.blocks.pass_through import compute_pass_through
from core.blocks.rationing_cost import compute_capitalised_value, compute_rationing_cost
from core.blocks.rent_split import compute_rent_split
from core.templates.base import (
    CORE_DISCOUNT_RATES,
    CORE_HORIZON_YEARS,
    InputSpec,
    check_entry_barrier_closures,
)

TEMPLATE_ID = "entry_barrier"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("affected_market_size_b", "AUD_billions_per_year", "sourced", False, "Reach: annual revenue/GVA of the affected licensed/restricted market."),
    InputSpec("price_wedge_pct", "share_of_price", "sourced", True, "Implicit tax / regulatory cost or markup wedge removed."),
    InputSpec("demand_elasticity_sr", "elasticity", "assumption", True, "M2 short-run (Year 1) demand/supply elasticity magnitude (>= 0)."),
    InputSpec("demand_elasticity_lr", "elasticity", "assumption", True, "M2 long-run (steady-state) elasticity magnitude (>= demand_elasticity_sr)."),
    InputSpec("rent_share_of_wedge", "share_of_wedge", "assumption", True, "Share of the price wedge that is a transfer/rent vs real resource/productivity cost."),
    InputSpec("rent_dissipation_share", "share_of_rent", "assumption", True, "M8 Posner-Tullock share of rent dissipated in rent-seeking (banded in [0, 1))."),
    InputSpec("pass_through_rate", "share_passed_to_consumers", "assumption", False, "M3 pass-through rate; recipe always emits 0%, 50%, 100% sensitivities."),
    InputSpec("capitalised_licence_value_b", "AUD_billions", "sourced", False, "M9 observed market value of tradeable licences/rights (loser buyout sizing only; NEVER added to annual flow)."),
    InputSpec("binding_price_cap_gap_pct", "share_of_price", "assumption", False, "M9 optional binding price cap gap below market-clearing price (0.0 if no cap)."),
    InputSpec("rationing_cost_share", "share_of_cap_transfer", "assumption", True, "M9 non-price rationing deadweight loss share when binding_price_cap_gap_pct > 0."),
    InputSpec("direct_budget_cost_b", "AUD_billions_per_year", "sourced", False, "Direct administrative/fiscal cost or fee revenue change (Charter of Budget Honesty)."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "MEB applied to direct fiscal impact (required whenever direct_budget_cost_b != 0)."),
)

ALLOWED_KEYS: frozenset[str] = frozenset(spec.name for spec in INPUT_SPECS) | {"clause_id", "ramp_weights"}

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


def run_entry_barrier(config: dict) -> dict:
    """Execute the `entry_barrier` recipe by composing `core/blocks/`."""
    unknown = set(config.keys()) - ALLOWED_KEYS
    if unknown:
        raise ValueError(f"Unknown config key(s) in entry_barrier: {sorted(unknown)}")

    market_b = extract_central(config["affected_market_size_b"])
    wedge = extract_central(config["price_wedge_pct"])
    e_sr = extract_central(config["demand_elasticity_sr"])
    e_lr = extract_central(config["demand_elasticity_lr"])
    rent_share = extract_central(config["rent_share_of_wedge"])
    rent_dissip = extract_central(config["rent_dissipation_share"])
    cap_val_b = extract_central(config.get("capitalised_licence_value_b", 0.0))
    cap_gap = extract_central(config.get("binding_price_cap_gap_pct", 0.0))
    rationing_share = extract_central(config.get("rationing_cost_share", 0.0))
    direct_budget_cost_b = extract_central(config.get("direct_budget_cost_b", 0.0))

    if "meb_rate" in config:
        meb_rate = extract_central(config["meb_rate"])
    elif direct_budget_cost_b != 0.0:
        raise ValueError("entry_barrier requires explicit `meb_rate` whenever direct_budget_cost_b != 0")
    else:
        meb_rate = 0.0

    horizon = CORE_HORIZON_YEARS
    r_low, r_cen, r_high = CORE_DISCOUNT_RATES

    # Compose pure building blocks (zero inline multiplication/division/exponentiation)
    e_path = compute_behavioural_ramp(e_sr, e_lr, horizon, ramp_weights=config.get("ramp_weights"))
    split = compute_rent_split(wedge, market_b, rent_share, rent_dissip)
    rationing_dwl_b = compute_rationing_cost(cap_gap, market_b, rationing_share)
    cap_rec = compute_capitalised_value(cap_val_b)
    pt = compute_pass_through(split["gross_wedge_value"])
    fisc = compute_compliance_cost(1.0, direct_budget_cost_b * AUD_PER_BILLION, meb_rate=meb_rate)
    fiscal_gni_b = -fisc["social_cost_with_meb_aud"] / AUD_PER_BILLION

    dwl_series = [compute_harberger_dwl(e_path[t], wedge, market_b) for t in range(horizon)]
    gni_series = [
        split["resource_saving"] + dwl_series[t] + split["dissipated_rent_gain"] - rationing_dwl_b + fiscal_gni_b
        for t in range(horizon)
    ]
    budget_net_series = [-direct_budget_cost_b for _ in range(horizon)]

    npv_3 = compute_present_value(gni_series, rate=r_low)
    npv_7 = compute_present_value(gni_series, rate=r_cen)
    npv_10 = compute_present_value(gni_series, rate=r_high)

    dq_lr = compute_quantity_change_pct(e_lr, wedge)

    clauses = [
        {
            "clause_unit": config.get("clause_id", "entry_barrier_reform"),
            "budget_10yr_net_nom_b": sum(budget_net_series),
            "gni_npv_7pct_central_b": npv_7,
            "losers": [
                {
                    "group": "Incumbent licence/quota holders",
                    "class": "rent",
                    "annual_undissipated_rent_loss_b": split["undissipated_rent_transfer"],
                    "capitalised_buyout_sizing_b": cap_rec["capitalised_buyout_sizing_b"],
                }
            ],
        }
    ]
    interaction_residual_gni_b = npv_7 - sum(c["gni_npv_7pct_central_b"] for c in clauses)

    result = {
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
            "interaction_residual_note": "Single-clause recipe; multi-clause interaction residual applies only when multiple clauses are combined.",
        },
        "micro_diagnostics": {
            "harberger_dwl_sr_b": dwl_series[0],
            "harberger_dwl_lr_b": dwl_series[-1],
            "delta_quantity_pct_lr": dq_lr,
            "resource_saving_b": split["resource_saving"],
            "dissipated_rent_gain_b": split["dissipated_rent_gain"],
            "undissipated_rent_transfer_b": split["undissipated_rent_transfer"],
            "capitalised_loser_buyout_b": cap_rec["capitalised_buyout_sizing_b"],
            "price_cap_rationing_dwl_b": rationing_dwl_b,
            "direct_fiscal_gni_impact_b": fiscal_gni_b,
            "pass_through_sensitivities": pt["sensitivities"],
        },
    }
    result["closures"] = check_entry_barrier_closures(config, result)
    return result
