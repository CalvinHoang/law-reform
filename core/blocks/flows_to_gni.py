"""
Block: `flows_to_gni` (`core/blocks/flows_to_gni.py`)
=====================================================
General GNI accounting block turning any reform's annual flows:
  - `fiscal_saving_nom_b` (nominal net fiscal saving; positive = budget improvement),
  - `existing_resident_output_delta_b` (real output/productivity gain accruing to existing residents),
  - `labour_supply_delta_b` (real labour-supply / complementarity GNI gain accruing to existing residents),
  - `population_delta` (annual population change relative to baseline),
  - `newcomer_own_income_b` (optional real income accruing to newcomers; diagnostic only, never
    counted as an existing-resident GNI gain)
into **real GNI per existing resident** with `budget_impact` and `economic_impact`
kept strictly separate.

Critical denominator rule:
  `gni_per_existing_resident_aud[t] = (gni_level_delta_b[t] * 1e9) / existing_residents`
  NEVER divides by `existing_residents + population_delta[t]`.
"""

from __future__ import annotations

from core.band import Band
from core.blocks import InputSpec, check_non_negative, check_share_unit, extract_central
from core.blocks.discount import compute_present_value

BLOCK_ID = "flows_to_gni"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("fiscal_saving_nom_b", "AUD_billions_per_year", "sourced", False, "Annual nominal net fiscal saving series."),
    InputSpec("existing_resident_output_delta_b", "AUD_billions_per_year", "sourced", False, "Annual real output/productivity delta accruing to existing residents."),
    InputSpec("labour_supply_delta_b", "AUD_billions_per_year", "sourced", False, "Annual real labour-supply GNI delta accruing to existing residents."),
    InputSpec("population_delta", "persons_per_year", "sourced", False, "Annual population change relative to baseline."),
    InputSpec("existing_residents", "persons", "sourced", False, "Baseline existing resident count (> 0; fixed denominator)."),
    InputSpec("cpi", "rate", "convention", False, "Annual CPI inflation rate for deflating nominal fiscal flows."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "Marginal excess burden of taxation (>= 0)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "flows_to_gni_divides_by_total_population",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "flows_to_gni_divides_by_total_population": [
        "test_flows_to_gni_population_change_uses_existing_residents_denominator",
    ],
}


def compute_flows_to_gni(
    *,
    fiscal_saving_nom_b: list[float],
    existing_resident_output_delta_b: list[float],
    labour_supply_delta_b: list[float],
    population_delta: list[float],
    existing_residents: float | Band,
    newcomer_own_income_b: list[float] | None = None,
    cpi: float | Band,
    meb_rate: float | Band,
    real_borrowing_rate: float | Band,
    offshore_debt_share: float | Band,
    debt_deferral_years: float | Band,
    fiscal_closure: dict[str, float],
    discount_rates: tuple[float, float, float],
) -> dict:
    """
    Convert any reform's annual flows into two strictly separate outputs:
      - `budget_impact` (nominal fiscal series + 10-year total),
      - `economic_impact` (real GNI level delta accruing to existing residents,
        real GNI per existing resident AUD, and 3%/7%/10% real NPV).
    """
    horizon = len(fiscal_saving_nom_b)
    if horizon == 0:
        raise ValueError("fiscal_saving_nom_b must be non-empty")
    if not (
        len(existing_resident_output_delta_b) == horizon
        and len(labour_supply_delta_b) == horizon
        and len(population_delta) == horizon
    ):
        raise ValueError("All flow series must have identical horizon length")
    if newcomer_own_income_b is not None and len(newcomer_own_income_b) != horizon:
        raise ValueError("newcomer_own_income_b must match horizon length")

    n_existing = extract_central(existing_residents)
    if n_existing <= 0.0:
        raise ValueError(f"existing_residents must be > 0, got {n_existing}")

    cpi_v = check_non_negative(extract_central(cpi), "cpi")
    meb_v = check_non_negative(extract_central(meb_rate), "meb_rate")
    r_borrow = check_non_negative(extract_central(real_borrowing_rate), "real_borrowing_rate")
    offshore = check_share_unit(extract_central(offshore_debt_share), "offshore_debt_share", allow_one=True)
    defer_yrs = check_non_negative(extract_central(debt_deferral_years), "debt_deferral_years")

    # No defaults: every economic input is passed by the caller, so none is a silent figure.
    missing_shares = sorted({"tax_cut_share", "debt_repay_share", "spending_share"} - set(fiscal_closure))
    if missing_shares:
        raise ValueError(f"fiscal_closure must give every share explicitly; missing {missing_shares}")
    tax_cut_sh = check_share_unit(float(fiscal_closure["tax_cut_share"]), "tax_cut_share", allow_one=True)
    debt_repay_sh = check_share_unit(float(fiscal_closure["debt_repay_share"]), "debt_repay_share", allow_one=True)
    spend_sh = check_share_unit(float(fiscal_closure["spending_share"]), "spending_share", allow_one=True)
    if abs((tax_cut_sh + debt_repay_sh + spend_sh) - 1.0) > 1e-6:
        raise ValueError("fiscal_closure shares must sum to 1.0")

    r_lo, r_cen, r_hi = discount_rates
    defer_factor = ((1.0 + r_borrow) ** defer_yrs) / ((1.0 + r_cen) ** defer_yrs)

    gni_level_delta_b: list[float] = []
    per_existing_aud: list[float] = []
    aggregate_gni_delta_b: list[float] = []
    fiscal_real_b: list[float] = []
    meb_gni_b: list[float] = []
    offshore_interest_b: list[float] = []

    cum_debt_saved_real = 0.0
    for t in range(horizon):
        f_nom = float(fiscal_saving_nom_b[t])
        f_real = f_nom / ((1.0 + cpi_v) ** t)
        fiscal_real_b.append(f_real)

        cum_debt_saved_real += debt_repay_sh * f_real
        meb_t = (tax_cut_sh * meb_v * f_real) + (debt_repay_sh * meb_v * f_real * defer_factor)
        off_t = cum_debt_saved_real * r_borrow * offshore
        meb_gni_b.append(meb_t)
        offshore_interest_b.append(off_t)

        out_t = float(existing_resident_output_delta_b[t])
        lab_t = float(labour_supply_delta_b[t])
        pop_t = float(population_delta[t])
        newcomer_t = float(newcomer_own_income_b[t]) if newcomer_own_income_b is not None else 0.0

        gni_t = out_t + lab_t + meb_t + off_t
        gni_level_delta_b.append(gni_t)
        # Existing residents ONLY as denominator (never n_existing + pop_t)
        per_existing_aud.append((gni_t * 1e9) / n_existing)
        aggregate_gni_delta_b.append(gni_t + newcomer_t)
        _ = pop_t  # retained explicitly for population-change accounting & mutation test

    npv3 = compute_present_value(gni_level_delta_b, rate=r_lo)
    npv7 = compute_present_value(gni_level_delta_b, rate=r_cen)
    npv10 = compute_present_value(gni_level_delta_b, rate=r_hi)

    return {
        "budget_impact": {
            "central": {
                "net_fiscal_nom_saving_b": [float(x) for x in fiscal_saving_nom_b],
                "ten_year_net_nom_b": sum(float(x) for x in fiscal_saving_nom_b),
            }
        },
        "economic_impact": {
            "central": {
                "gni_level_delta_b": gni_level_delta_b,
                "gni_per_existing_resident_aud": per_existing_aud,
                "npv_real_3pct_b": npv3,
                "npv_real_7pct_b": npv7,
                "npv_real_10pct_b": npv10,
            }
        },
        "diagnostics": {
            "existing_residents": n_existing,
            "population_delta": [float(x) for x in population_delta],
            "aggregate_gni_delta_b": aggregate_gni_delta_b,
            "fiscal_real_b": fiscal_real_b,
            "meb_gni_b": meb_gni_b,
            "offshore_interest_b": offshore_interest_b,
        },
    }
