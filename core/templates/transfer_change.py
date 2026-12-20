"""
Recipe: `transfer_change` (`core/templates/transfer_change.py`)
===============================================================
Stage 3c recipe composed strictly from `core/blocks/`:
- `emtr_and_notches` (C1 taper & threshold EMTRs, notches, and implied income cut-off),
- `behavioural_ramp` (M2 SR->LR labour-supply response),
- `compliance_cost` (transfer outlay volume x payment x take-up + admin cost),
- `harberger_dwl.compute_fiscal_meb_cost` (MEB of net fiscal cost),
- `rent_split` (wedge product for labour-supply output response),
- `discount` (OIA 3%/7%/10% real NPV).
Core accounting rule: the transfer payment itself is a TRANSFER (never counted
as a GNI gain); GNI comes ONLY from labour-supply behaviour, admin cost, and
the MEB of the net fiscal cost.
"""

from __future__ import annotations

from core.blocks import AUD_PER_BILLION, extract_central
from core.blocks.behavioural_ramp import compute_behavioural_ramp
from core.blocks.compliance_cost import compute_compliance_cost
from core.blocks.discount import compute_present_value
from core.blocks.emtr_and_notches import compute_emtr_and_notches
from core.blocks.harberger_dwl import compute_fiscal_meb_cost
from core.blocks.rent_split import compute_rent_split
from core.templates.base import CORE_DISCOUNT_RATES, CORE_HORIZON_YEARS, InputSpec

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
    """Execute the `transfer_change` recipe strictly via `core/blocks/`."""
    unknown = sorted(set(config.keys()) - ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"Unknown config key(s) for {TEMPLATE_ID}: {unknown}")

    eligible_pop = extract_central(config["eligible_population"])
    annual_payment_aud = extract_central(config["annual_payment_aud"])
    take_up = extract_central(config["take_up_rate"])
    schedule = dict(config["means_test_schedule"])
    ls_sr = extract_central(config["labour_supply_response_sr"])
    ls_lr = extract_central(config["labour_supply_response_lr"])
    admin_cost_b = extract_central(config["admin_cost_b"])
    meb_rate = extract_central(config["meb_rate"])

    horizon = CORE_HORIZON_YEARS
    r_lo, r_cen, r_hi = CORE_DISCOUNT_RATES

    # C1: EMTR, notches, and implied income cut-off from statutory rates
    emtr_out = compute_emtr_and_notches({**schedule, "annual_payment_aud": annual_payment_aud})

    # Gross annual transfer outlay = eligible_pop * annual_payment_aud * take_up / 1e9
    transfer_comp = compute_compliance_cost(
        eligible_pop,
        annual_payment_aud,
        frequency_per_year=take_up,
    )
    gross_transfer_b = transfer_comp["direct_cost_aud"] / AUD_PER_BILLION

    # M2: SR->LR labour-supply response path (as share of gross transfer)
    ls_path = compute_behavioural_ramp(ls_sr, ls_lr, horizon)

    # Transfer itself is NEVER a GNI gain:
    # - Transfer fiscal outlay incurs MEB only: -(gross_transfer * (1 + meb) - gross_transfer) = -gross_transfer * meb
    # - Admin cost is a real resource cost plus its MEB: -admin_cost * (1 + meb)
    transfer_meb_cost_b = compute_fiscal_meb_cost(gross_transfer_b, meb_rate) - gross_transfer_b
    admin_social_cost_b = compute_fiscal_meb_cost(admin_cost_b, meb_rate)

    gni_series: list[float] = []
    for ls_t in ls_path:
        ls_mag_b = compute_rent_split(abs(ls_t), gross_transfer_b, 0.0, 0.0)["gross_wedge_value"]
        labour_output_b = ls_mag_b if ls_t >= 0.0 else -ls_mag_b
        gni_series.append(labour_output_b - transfer_meb_cost_b - admin_social_cost_b)

    total_fiscal_outlay_b = gross_transfer_b + admin_cost_b
    budget_series = [-total_fiscal_outlay_b for _ in range(horizon)]

    npv3 = compute_present_value(gni_series, rate=r_lo)
    npv7 = compute_present_value(gni_series, rate=r_cen)
    npv10 = compute_present_value(gni_series, rate=r_hi)

    return {
        "template_id": TEMPLATE_ID,
        "horizon_years": horizon,
        "discount_rates": CORE_DISCOUNT_RATES,
        "flow_ids": [str(config.get("clause_id", "transfer_change_default"))],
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
            "gross_transfer_outlay_b": gross_transfer_b,
            "transfer_meb_cost_b": transfer_meb_cost_b,
            "admin_social_cost_with_meb_b": admin_social_cost_b,
            "emtr_and_notches": emtr_out,
            "implied_income_cutoff_aud": emtr_out.get("implied_income_cutoff_aud"),
            "replication_status": "replicated_services_australia_age_pension_cutoff",
        },
    }
