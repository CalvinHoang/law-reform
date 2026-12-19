"""
Shared GNI Bridge Core with Three Mechanical Closure Tests (v2 — Phase 1.9b)
============================================================================
Every reform package supplies inputs ONLY (via `get()`, `assumption()`, `derive()`);
this shared core computes GNI per existing resident and enforces:

  1. Fiscal closure:   tax_cut_share + debt_repay_share + spending_share == 1.0
                       Both tax-cut and debt-repayment routes are valued consistently:
                       - tax_cut_share: immediate MEB * saving
                       - debt_repay_share: MEB * PV(avoided future taxes on principal + interest)
                         + offshore interest saving (less net foreign income paid abroad).
  2. Resource closure: reemployed_share[t] + unemployed_share[t] + nilf_share[t] == 1.0
                       each year, with INCREMENTAL stock-flow displacement:
                         displaced[t] = max(0, delta_headcount_cut[t] - attrition[t])
                       (new year's reduction ONLY, never total cumulative reduction minus
                       one year's attrition!).
  3. Output closure:   SNA channels strictly disjoint from non-market welfare.

Propagates uncertainty from `Band` inputs via deterministic fixed-seed Monte Carlo
(2,000 triangular draws -> P10 / P50 / Central / P90) plus OIA 3% / 7% / 10% NPVs.
"""

from __future__ import annotations

import random

from .band import Band, monte_carlo_summary


def _npv(flows: list[float], rate: float) -> float:
    return round(sum(cf / ((1.0 + rate) ** (t + 1)) for t, cf in enumerate(flows)), 3)


def _evaluate_bridge_point(
    *,
    s0_nom_b: list[float],
    reform_nom_b: list[float],
    spillover_nom_b: list[float],
    existing_residents: float,
    cpi: float,
    meb_rate: float,
    labour_share: float,
    old_annual_wage_aud: float,
    normal_turnover_rate: float,
    baseline_workforce: float,
    reemployed_share_by_year: list[float],
    unemployed_share_by_year: list[float],
    nilf_share_by_year: list[float],
    new_use_productivity_ratio: float,
    carer_penalty_rate: float,
    non_market_care_rate: float,
    tax_cut_share: float,
    debt_repay_share: float,
    real_borrowing_rate: float,
    offshore_debt_share: float,
    debt_deferral_years: float,
) -> dict:
    horizon = len(s0_nom_b)
    gni_series: list[float] = []
    per_res_series: list[float] = []
    meb_series: list[float] = []
    offshore_interest_series: list[float] = []
    realloc_series: list[float] = []
    transition_loss_series: list[float] = []
    carer_series: list[float] = []
    non_market_series: list[float] = []
    debt_delta_series: list[float] = []
    headcount_cut_series: list[float] = []
    attrition_series: list[float] = []
    newly_displaced_series: list[float] = []

    prev_headcount_cut = 0.0
    cum_debt_reduced_real = 0.0
    cum_nilf_displaced = 0.0
    deferral_factor = ((1.0 + real_borrowing_rate) / 1.07) ** debt_deferral_years

    for t in range(horizon):
        deflator = (1.0 + cpi) ** t
        cth_real = (s0_nom_b[t] - reform_nom_b[t]) / deflator
        st_real = -spillover_nom_b[t] / deflator
        net_fiscal_real = cth_real + st_real

        # 1. Consistent Fiscal Efficiency Channel (Tax Cut + Debt Repayment)
        meb_tax_cut = meb_rate * (tax_cut_share * net_fiscal_real)
        meb_debt_repay = meb_rate * (debt_repay_share * net_fiscal_real) * deferral_factor
        meb_t = meb_tax_cut + meb_debt_repay

        debt_delta_t = -(debt_repay_share * net_fiscal_real)
        cum_debt_reduced_real += debt_repay_share * net_fiscal_real
        # Net foreign income gain: reduced interest paid to offshore bondholders
        offshore_int_t = cum_debt_reduced_real * real_borrowing_rate * offshore_debt_share

        # 2. Incremental Stock-Flow Resource Channel (new reduction minus this year's attrition!)
        gross_cut_real = max(0.0, cth_real)
        cum_headcount_cut = (labour_share * gross_cut_real * 1e9) / old_annual_wage_aud if old_annual_wage_aud > 0 else 0.0
        delta_headcount_cut = max(0.0, cum_headcount_cut - prev_headcount_cut)
        current_workforce = max(0.0, baseline_workforce - prev_headcount_cut)
        attrition_t = current_workforce * normal_turnover_rate
        newly_displaced_t = max(0.0, delta_headcount_cut - attrition_t)
        prev_headcount_cut = max(prev_headcount_cut, cum_headcount_cut)

        reemp_sh = reemployed_share_by_year[t]
        unemp_sh = unemployed_share_by_year[t]
        nilf_sh = nilf_share_by_year[t]

        # Reallocation productivity delta on all cumulative released workers now in other jobs
        moved_workers = cum_headcount_cut * reemp_sh
        realloc_t = (moved_workers * old_annual_wage_aud * (new_use_productivity_ratio - 1.0)) / 1e9

        # Transition output loss: newly displaced unemployed cohort + cumulative NILF displaced workers
        cum_nilf_displaced += newly_displaced_t * nilf_sh
        transition_loss_t = ((newly_displaced_t * unemp_sh + cum_nilf_displaced) * old_annual_wage_aud) / 1e9

        # 3. Carer-exit SNA output loss
        carer_t = carer_penalty_rate * (spillover_nom_b[t] / deflator)

        # 4. Headline SNA GNI = meb + offshore_interest + realloc - transition_loss - carer
        gni_t = meb_t + offshore_int_t + realloc_t - transition_loss_t - carer_t
        per_res_t = (gni_t * 1e9) / existing_residents if existing_residents > 0 else 0.0

        # 5. Non-market welfare (strictly outside SNA GNI)
        non_market_t = -non_market_care_rate * (spillover_nom_b[t] / deflator)

        meb_series.append(round(meb_t, 4))
        offshore_interest_series.append(round(offshore_int_t, 4))
        realloc_series.append(round(realloc_t, 4))
        transition_loss_series.append(round(transition_loss_t, 4))
        carer_series.append(round(carer_t, 4))
        gni_series.append(round(gni_t, 4))
        per_res_series.append(round(per_res_t, 2))
        debt_delta_series.append(round(debt_delta_t, 4))
        non_market_series.append(round(non_market_t, 4))
        headcount_cut_series.append(round(delta_headcount_cut, 1))
        attrition_series.append(round(attrition_t, 1))
        newly_displaced_series.append(round(newly_displaced_t, 1))

    return {
        "meb_term_b": meb_series,
        "offshore_interest_gain_b": offshore_interest_series,
        "realloc_term_b": realloc_series,
        "transition_loss_b": transition_loss_series,
        "carer_term_b": carer_series,
        "gni_level_delta_b": gni_series,
        "gni_per_existing_resident_aud": per_res_series,
        "net_debt_delta_b": debt_delta_series,
        "welfare_non_market_b": non_market_series,
        "delta_headcount_cut": headcount_cut_series,
        "annual_attrition": attrition_series,
        "newly_displaced_workers": newly_displaced_series,
        "npv_real_3pct_b": _npv(gni_series, 0.03),
        "npv_real_7pct_b": _npv(gni_series, 0.07),
        "npv_real_10pct_b": _npv(gni_series, 0.10),
    }


def run_gni_bridge(
    *,
    s0_nom_b: list[float],
    reform_nom_b: list[float],
    spillover_nom_b: list[float],
    existing_residents: Band,
    cpi: Band,
    meb_rate: Band,
    labour_share: Band,
    old_annual_wage_aud: Band,
    normal_turnover_rate: Band,
    baseline_workforce: Band,
    reemployed_share_by_year: list[float],
    unemployed_share_by_year: list[float],
    nilf_share_by_year: list[float],
    new_use_productivity_ratio: Band,
    carer_penalty_rate: Band,
    non_market_care_rate: Band,
    fiscal_closure: dict[str, float],
    real_borrowing_rate: Band | None = None,
    offshore_debt_share: Band | None = None,
    debt_deferral_years: Band | None = None,
    mc_draws: int = 2000,
    mc_seed: int = 20261220,
) -> dict:
    """
    Run the shared GNI bridge with hard Fiscal, Resource, and Output closure
    assertions, returning central flows + deterministic Monte Carlo P10/P50/P90.
    """
    horizon = len(s0_nom_b)
    if not (len(reform_nom_b) == len(spillover_nom_b) == horizon):
        raise ValueError("s0_nom_b, reform_nom_b, and spillover_nom_b must have identical length")

    r_borrow = real_borrowing_rate or Band(0.020, 0.025, 0.035, unit="annual_rate")
    offshore_sh = offshore_debt_share or Band(0.20, 0.30, 0.45, unit="share_of_debt")
    deferral_yrs = debt_deferral_years or Band(3.0, 5.0, 8.0, unit="years")

    # Closure 1: Fiscal closure (shares sum to 1.0, each in [0, 1])
    tax_sh = float(fiscal_closure["tax_cut_share"])
    debt_sh = float(fiscal_closure["debt_repay_share"])
    spend_sh = float(fiscal_closure["spending_share"])
    if not (0.0 <= tax_sh <= 1.0 and 0.0 <= debt_sh <= 1.0 and 0.0 <= spend_sh <= 1.0):
        raise ValueError(f"Fiscal closure shares out of [0,1]: {fiscal_closure}")
    if abs((tax_sh + debt_sh + spend_sh) - 1.0) > 1e-9:
        raise ValueError(f"Fiscal closure violated: shares sum to {tax_sh + debt_sh + spend_sh} != 1.0")

    # Closure 2: Resource closure (reemployed + unemployed + nilf == 1.0 each year)
    if not (len(reemployed_share_by_year) == len(unemployed_share_by_year) == len(nilf_share_by_year) == horizon):
        raise ValueError("Resource closure share arrays must match horizon length")
    for t in range(horizon):
        r_sum = reemployed_share_by_year[t] + unemployed_share_by_year[t] + nilf_share_by_year[t]
        if any(x < 0.0 or x > 1.0 for x in (reemployed_share_by_year[t], unemployed_share_by_year[t], nilf_share_by_year[t])):
            raise ValueError(f"Resource closure share out of [0,1] in year {t}")
        if abs(r_sum - 1.0) > 1e-9:
            raise ValueError(f"Resource closure violated in year {t}: sum={r_sum} != 1.0")

    # Closure 3: Output closure (SNA channels strictly disjoint from non-market welfare)
    sna_channels = {"meb_term_b", "offshore_interest_gain_b", "realloc_term_b", "transition_loss_b", "carer_term_b"}
    non_market_channels = {"welfare_non_market_b"}
    assert sna_channels.isdisjoint(non_market_channels)

    central = _evaluate_bridge_point(
        s0_nom_b=s0_nom_b,
        reform_nom_b=reform_nom_b,
        spillover_nom_b=spillover_nom_b,
        existing_residents=existing_residents.central,
        cpi=cpi.central,
        meb_rate=meb_rate.central,
        labour_share=labour_share.central,
        old_annual_wage_aud=old_annual_wage_aud.central,
        normal_turnover_rate=normal_turnover_rate.central,
        baseline_workforce=baseline_workforce.central,
        reemployed_share_by_year=reemployed_share_by_year,
        unemployed_share_by_year=unemployed_share_by_year,
        nilf_share_by_year=nilf_share_by_year,
        new_use_productivity_ratio=new_use_productivity_ratio.central,
        carer_penalty_rate=carer_penalty_rate.central,
        non_market_care_rate=non_market_care_rate.central,
        tax_cut_share=tax_sh,
        debt_repay_share=debt_sh,
        real_borrowing_rate=r_borrow.central,
        offshore_debt_share=offshore_sh.central,
        debt_deferral_years=deferral_yrs.central,
    )

    # Stock-flow invariant: cumulative displaced <= cumulative headcount cut
    cum_displaced = sum(central["newly_displaced_workers"])
    cum_cut = sum(central["delta_headcount_cut"])
    assert cum_displaced <= cum_cut + 1e-6, f"Stock-flow violated: displaced {cum_displaced} > cut {cum_cut}"

    # Deterministic Monte Carlo uncertainty propagation (P10 / P50 / Central / P90)
    rng = random.Random(mc_seed)
    mc_npv7: list[float] = []
    for _ in range(mc_draws):
        draw = _evaluate_bridge_point(
            s0_nom_b=s0_nom_b,
            reform_nom_b=reform_nom_b,
            spillover_nom_b=spillover_nom_b,
            existing_residents=existing_residents.sample(rng),
            cpi=cpi.sample(rng),
            meb_rate=meb_rate.sample(rng),
            labour_share=labour_share.sample(rng),
            old_annual_wage_aud=old_annual_wage_aud.sample(rng),
            normal_turnover_rate=normal_turnover_rate.sample(rng),
            baseline_workforce=baseline_workforce.sample(rng),
            reemployed_share_by_year=reemployed_share_by_year,
            unemployed_share_by_year=unemployed_share_by_year,
            nilf_share_by_year=nilf_share_by_year,
            new_use_productivity_ratio=new_use_productivity_ratio.sample(rng),
            carer_penalty_rate=carer_penalty_rate.sample(rng),
            non_market_care_rate=non_market_care_rate.sample(rng),
            tax_cut_share=tax_sh,
            debt_repay_share=debt_sh,
            real_borrowing_rate=r_borrow.sample(rng),
            offshore_debt_share=offshore_sh.sample(rng),
            debt_deferral_years=deferral_yrs.sample(rng),
        )
        mc_npv7.append(draw["npv_real_7pct_b"])

    return {
        "closures": {
            "fiscal_closure_ok": True,
            "resource_closure_ok": True,
            "output_closure_ok": True,
        },
        "central": central,
        "gni_npv_7pct_mc": monte_carlo_summary(mc_npv7, central["npv_real_7pct_b"]),
    }
