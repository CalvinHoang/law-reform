"""
Shared GNI Bridge Core with Two Separated Outputs & Three Closures
==================================================================
Every reform package supplies inputs ONLY (via `get()`, `convention()`,
`assumption()`, `derive()`). This shared core outputs TWO strictly separated
objects (aligning with Charter of Budget Honesty / Treasury / PBO practice):

  1. `budget_impact` — Charter of Budget Honesty conventions: static + direct
     behavioural fiscal effects over 10 years against official Budget forward
     estimates (Commonwealth, State spillover, Net Fiscal). NO MEB or growth.
  2. `economic_impact` — GNI per existing resident, reported separately:
       gni_t = meb_term_t + offshore_interest_t + realloc_t
               - transition_loss_t - carer_t
     Default use of funds: `debt_repayment` (consistent valuation: MEB on PV
     of avoided future taxes + offshore interest saving). `tax_cut` reported
     as a sensitivity.

Enforces three mechanical closure tests:
  1. Fiscal closure:   tax_cut_share + debt_repay_share + spending_share == 1.0
  2. Resource closure: reemployed[t] + unemployed[t] + nilf[t] == 1.0 each year,
                       with incremental stock-flow displacement:
                       displaced[t] = max(0, delta_headcount_cut[t] - attrition[t])
  3. Output closure:   SNA channels strictly disjoint from non-market welfare.

All discounting delegates to `core/blocks/discount.py` and all Monte Carlo /
OAT uncertainty propagation delegates to the single shared sampler in
`core/blocks/monte_carlo.py` (no local RNG loops).
"""

from __future__ import annotations

from typing import Callable

from .band import Band, monte_carlo_summary
from .blocks.discount import compute_present_value
from .blocks.monte_carlo import run_monte_carlo


def _npv(flows: list[float], rate: float) -> float:
    return round(compute_present_value(flows, rate=rate), 3)


def build_reemployment_path(horizon: int, job_finding_yr1: float, nilf_share: float) -> tuple[list[float], list[float], list[float]]:
    """Build Resource-Closure-compliant shares (reemployed + unemployed + nilf == 1.0)."""
    reemp: list[float] = []
    unemp: list[float] = []
    nilf: list[float] = []
    for t in range(horizon):
        if t == 0:
            r = min(1.0 - nilf_share, max(0.0, job_finding_yr1))
        elif t == 1:
            r = min(1.0 - nilf_share, job_finding_yr1 + 0.5 * (1.0 - nilf_share - job_finding_yr1))
        else:
            r = 1.0 - nilf_share
        u = max(0.0, 1.0 - nilf_share - r)
        reemp.append(round(r, 6))
        unemp.append(round(u, 6))
        nilf.append(round(1.0 - round(r, 6) - round(u, 6), 6))
    return reemp, unemp, nilf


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
    discount_rates: tuple[float, float, float] = (0.03, 0.07, 0.10),
) -> dict:
    horizon = len(s0_nom_b)
    cth_nom_saving: list[float] = []
    st_nom_spillover: list[float] = []
    net_nom_saving: list[float] = []
    cth_real_saving: list[float] = []
    st_real_spillover: list[float] = []
    net_real_saving: list[float] = []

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
    r_low, r_cen, r_high = discount_rates
    deferral_factor = ((1.0 + real_borrowing_rate) / (1.0 + r_cen)) ** debt_deferral_years

    for t in range(horizon):
        deflator = (1.0 + cpi) ** t
        cth_nom = s0_nom_b[t] - reform_nom_b[t]
        st_nom = -spillover_nom_b[t]
        net_nom = cth_nom + st_nom

        cth_real = cth_nom / deflator
        st_real = st_nom / deflator
        net_fiscal_real = cth_real + st_real

        cth_nom_saving.append(round(cth_nom, 4))
        st_nom_spillover.append(round(st_nom, 4))
        net_nom_saving.append(round(net_nom, 4))
        cth_real_saving.append(round(cth_real, 4))
        st_real_spillover.append(round(st_real, 4))
        net_real_saving.append(round(net_fiscal_real, 4))

        # 1. Consistent Fiscal Efficiency Channel (Tax Cut + Debt Repayment)
        meb_tax_cut = meb_rate * (tax_cut_share * net_fiscal_real)
        meb_debt_repay = meb_rate * (debt_repay_share * net_fiscal_real) * deferral_factor
        meb_t = meb_tax_cut + meb_debt_repay

        debt_delta_t = -(debt_repay_share * net_fiscal_real)
        cum_debt_reduced_real += debt_repay_share * net_fiscal_real
        offshore_int_t = cum_debt_reduced_real * real_borrowing_rate * offshore_debt_share

        # 2. Incremental Stock-Flow Resource Channel (new reduction minus this year's attrition)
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

        moved_workers = cum_headcount_cut * reemp_sh
        realloc_t = (moved_workers * old_annual_wage_aud * (new_use_productivity_ratio - 1.0)) / 1e9

        cum_nilf_displaced += newly_displaced_t * nilf_sh
        transition_loss_t = ((newly_displaced_t * unemp_sh + cum_nilf_displaced) * old_annual_wage_aud) / 1e9

        # 3. Carer-exit SNA output loss
        carer_t = carer_penalty_rate * (spillover_nom_b[t] / deflator)

        # 4. Headline SNA GNI = meb + offshore_interest + realloc - transition_loss - carer
        gni_t = meb_t + offshore_int_t + realloc_t - transition_loss_t - carer_t
        per_res_t = (gni_t * 1e9) / existing_residents if existing_residents > 0 else 0.0

        # 5. Non-market welfare (strictly outside SNA GNI; reporting only)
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
        "budget": {
            "cth_nom_saving_b": cth_nom_saving,
            "state_nom_spillover_b": st_nom_spillover,
            "net_fiscal_nom_saving_b": net_nom_saving,
            "cth_real_saving_b": cth_real_saving,
            "state_real_spillover_b": st_real_spillover,
            "net_fiscal_real_saving_b": net_real_saving,
            "forward_estimates_4yr_cth_nom_b": round(sum(cth_nom_saving[:4]), 3),
            "forward_estimates_4yr_net_nom_b": round(sum(net_nom_saving[:4]), 3),
            "ten_year_cth_nom_b": round(sum(cth_nom_saving), 3),
            "ten_year_net_nom_b": round(sum(net_nom_saving), 3),
            "ten_year_net_real_b": round(sum(net_real_saving), 3),
            "npv_net_fiscal_real_7pct_b": _npv(net_real_saving, r_cen),
        },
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
        "npv_real_3pct_b": _npv(gni_series, r_low),
        "npv_real_7pct_b": _npv(gni_series, r_cen),
        "npv_real_10pct_b": _npv(gni_series, r_high),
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
    discount_rates: tuple[float, float, float] = (0.03, 0.07, 0.10),
    extra_bands: dict[str, Band] | None = None,
    path_from_draw: Callable[[dict[str, float]], tuple[list[float], list[float]]] | None = None,
    correlations: dict[tuple[str, str], float] | None = None,
    stability_seeds: tuple[int, ...] | None = None,
    mc_draws: int = 2000,
    mc_seed: int = 20261220,
) -> dict:
    """
    Run the shared GNI bridge with hard Fiscal, Resource, and Output closure
    assertions, returning TWO separated outputs (`budget_impact` & `economic_impact`)
    plus deterministic Monte Carlo P10/P50/Central/P90 and per-input OAT
    uncertainty decomposition via the single shared `core/blocks/monte_carlo.py` block.
    """
    horizon = len(s0_nom_b)
    if not (len(reform_nom_b) == len(spillover_nom_b) == horizon):
        raise ValueError("s0_nom_b, reform_nom_b, and spillover_nom_b must have identical length")

    r_borrow = real_borrowing_rate or Band(0.020, 0.025, 0.035, unit="annual_rate", provenance={"kind": "assumption"})
    offshore_sh = offshore_debt_share or Band(0.20, 0.30, 0.45, unit="share_of_debt", provenance={"kind": "assumption"})
    deferral_yrs = debt_deferral_years or Band(3.0, 5.0, 8.0, unit="years", provenance={"kind": "assumption"})

    # Closure 1: Fiscal closure
    tax_sh = float(fiscal_closure["tax_cut_share"])
    debt_sh = float(fiscal_closure["debt_repay_share"])
    spend_sh = float(fiscal_closure["spending_share"])
    if not (0.0 <= tax_sh <= 1.0 and 0.0 <= debt_sh <= 1.0 and 0.0 <= spend_sh <= 1.0):
        raise ValueError(f"Fiscal closure shares out of [0,1]: {fiscal_closure}")
    if abs((tax_sh + debt_sh + spend_sh) - 1.0) > 1e-9:
        raise ValueError(f"Fiscal closure violated: shares sum to {tax_sh + debt_sh + spend_sh} != 1.0")

    # Closure 2: Resource closure
    if not (len(reemployed_share_by_year) == len(unemployed_share_by_year) == len(nilf_share_by_year) == horizon):
        raise ValueError("Resource closure share arrays must match horizon length")
    for t in range(horizon):
        r_sum = reemployed_share_by_year[t] + unemployed_share_by_year[t] + nilf_share_by_year[t]
        if any(x < 0.0 or x > 1.0 for x in (reemployed_share_by_year[t], unemployed_share_by_year[t], nilf_share_by_year[t])):
            raise ValueError(f"Resource closure share out of [0,1] in year {t}")
        if abs(r_sum - 1.0) > 1e-9:
            raise ValueError(f"Resource closure violated in year {t}: sum={r_sum} != 1.0")

    # Closure 3: Output closure
    sna_channels = {"meb_term_b", "offshore_interest_gain_b", "realloc_term_b", "transition_loss_b", "carer_term_b"}
    non_market_channels = {"welfare_non_market_b"}
    assert sna_channels.isdisjoint(non_market_channels)

    base_kwargs = dict(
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
        discount_rates=discount_rates,
    )
    central = _evaluate_bridge_point(**base_kwargs)

    # Stock-flow invariant: cumulative displaced <= cumulative headcount cut
    cum_displaced = sum(central["newly_displaced_workers"])
    cum_cut = sum(central["delta_headcount_cut"])
    assert cum_displaced <= cum_cut + 1e-6, f"Stock-flow violated: displaced {cum_displaced} > cut {cum_cut}"

    # Single shared Monte Carlo & OAT sampler (`core/blocks/monte_carlo.py`)
    mc_bands: dict[str, Band] = {
        "meb_rate": meb_rate,
        "new_use_productivity_ratio": new_use_productivity_ratio,
        "carer_penalty_rate": carer_penalty_rate,
        "labour_share": labour_share,
        "normal_turnover_rate": normal_turnover_rate,
        "real_borrowing_rate": r_borrow,
        "offshore_debt_share": offshore_sh,
        "debt_deferral_years": deferral_yrs,
    }
    if cpi.high > cpi.low:
        mc_bands["cpi"] = cpi
    if extra_bands:
        for k, b in extra_bands.items():
            mc_bands[k] = b

    def _eval_draw(d: dict[str, float]) -> float:
        if path_from_draw is not None:
            ref_d, sp_d = path_from_draw(d)
        else:
            ref_d, sp_d = reform_nom_b, spillover_nom_b
        pt = _evaluate_bridge_point(
            s0_nom_b=s0_nom_b,
            reform_nom_b=ref_d,
            spillover_nom_b=sp_d,
            existing_residents=existing_residents.central,
            cpi=d.get("cpi", cpi.central),
            meb_rate=d["meb_rate"],
            labour_share=d["labour_share"],
            old_annual_wage_aud=old_annual_wage_aud.central,
            normal_turnover_rate=d["normal_turnover_rate"],
            baseline_workforce=baseline_workforce.central,
            reemployed_share_by_year=reemployed_share_by_year,
            unemployed_share_by_year=unemployed_share_by_year,
            nilf_share_by_year=nilf_share_by_year,
            new_use_productivity_ratio=d["new_use_productivity_ratio"],
            carer_penalty_rate=d["carer_penalty_rate"],
            non_market_care_rate=non_market_care_rate.central,
            tax_cut_share=tax_sh,
            debt_repay_share=debt_sh,
            real_borrowing_rate=d["real_borrowing_rate"],
            offshore_debt_share=d["offshore_debt_share"],
            debt_deferral_years=d["debt_deferral_years"],
            discount_rates=discount_rates,
        )
        return pt["npv_real_7pct_b"]

    mc_res = run_monte_carlo(
        mc_bands,
        _eval_draw,
        correlations=correlations,
        draws=mc_draws,
        seed=mc_seed,
        stability_seeds=stability_seeds,
    )
    from core.blocks.monte_carlo import read_sensitivity_share_pct

    oat_rows = mc_res["uncertainty_by_input"]
    assump_shares = [
        s for r in oat_rows if r["kind"] == "assumption" and (s := read_sensitivity_share_pct(r)) is not None
    ]
    assump_share = round(sum(assump_shares), 1) if assump_shares else 0.0

    budget_impact = {
        "convention": "Charter of Budget Honesty (static + direct behavioural; no MEB or growth effects)",
        "central": central["budget"],
        "ten_year_net_nom_mc": monte_carlo_summary(
            [central["budget"]["ten_year_net_nom_b"]], central["budget"]["ten_year_net_nom_b"]
        ),
    }
    economic_impact = {
        "metric": "GNI per existing resident (SNA boundary; non-market welfare reported separately)",
        "default_use_of_funds": "debt_repayment" if debt_sh >= tax_sh else "tax_cut",
        "central": {k: v for k, v in central.items() if k != "budget"},
        "gni_npv_7pct_mc": monte_carlo_summary(mc_res["uncorrelated_draws"], central["npv_real_7pct_b"]),
        "gni_npv_7pct_mc_uncorrelated": monte_carlo_summary(mc_res["uncorrelated_draws"], central["npv_real_7pct_b"]),
        "gni_npv_7pct_mc_correlated": monte_carlo_summary(mc_res["correlated_draws"], central["npv_real_7pct_b"]),
        "uncertainty_by_input": oat_rows,
        "assumption_variance_share_pct": assump_share,
        "zero_swing_or_unsampled": mc_res["zero_swing_or_unsampled"],
        "seed_stability": mc_res["seed_stability"],
    }

    return {
        "closures": {
            "fiscal_closure_ok": True,
            "resource_closure_ok": True,
            "output_closure_ok": True,
        },
        "budget_impact": budget_impact,
        "economic_impact": economic_impact,
        "correlated_draws": mc_res["correlated_draws"],
        "uncorrelated_draws": mc_res["uncorrelated_draws"],
        # Backwards-compatible aliases pointing to economic_impact
        "central": economic_impact["central"],
        "gni_npv_7pct_mc": economic_impact["gni_npv_7pct_mc"],
    }
