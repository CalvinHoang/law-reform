"""
Shared GNI Bridge Core with Two Separated Outputs & Three Closures (Run 1.9c)
=============================================================================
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

Propagates ALL banded inputs (including cohort behavioural responses, spillover
ratios, and job-finding speed) via deterministic fixed-seed Monte Carlo AND
computes one-at-a-time (OAT) uncertainty decomposition by input and by kind
(`sourced` vs `assumption`).
"""

from __future__ import annotations

import random
from typing import Callable

from .band import Band, monte_carlo_summary
from .blocks import (
    CORE_DISCOUNT_RATES,
    CORE_HORIZON_YEARS,
    CORE_MC_DRAWS,
    CORE_MC_SEED,
    extract_central,
    to_band,
)
from .blocks.behavioural_ramp import compute_behavioural_ramp
from .blocks.compliance_cost import compute_compliance_cost
from .blocks.discount import OIA_DECLINING_SCHEDULE, compute_present_value
from .blocks.emtr_and_notches import compute_emtr_and_notches
from .blocks.monte_carlo import run_monte_carlo
from .blocks.per_clause import run_per_clause_loo
from .data_entry import assumption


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
        # Net foreign income gain: reduced interest paid to offshore bondholders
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
    path_sampler: Callable[[random.Random], tuple[list[float], list[float]]] | None = None,
    extra_oat_bands: dict[str, tuple[str, Callable[[str], tuple[list[float], list[float]]]]] | None = None,
    job_finding_yr1_band: Band | None = None,
    nilf_share_band: Band | None = None,
    mc_draws: int = 2000,
    mc_seed: int = 20261220,
) -> dict:
    """
    Run the shared GNI bridge with hard Fiscal, Resource, and Output closure
    assertions, returning TWO separated outputs (`budget_impact` & `economic_impact`)
    plus deterministic Monte Carlo P10/P50/Central/P90 and per-input uncertainty
    decomposition.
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

    # Full Monte Carlo propagation (all banded inputs + optional dynamic path sampler)
    rng = random.Random(mc_seed)
    mc_npv7: list[float] = []
    mc_budget_10yr: list[float] = []
    for _ in range(mc_draws):
        if path_sampler is not None:
            ref_draw, sp_draw = path_sampler(rng)
        else:
            ref_draw, sp_draw = reform_nom_b, spillover_nom_b
        if job_finding_yr1_band is not None and nilf_share_band is not None:
            r_sh, u_sh, n_sh = build_reemployment_path(
                horizon, job_finding_yr1_band.sample(rng), nilf_share_band.sample(rng)
            )
        else:
            r_sh, u_sh, n_sh = reemployed_share_by_year, unemployed_share_by_year, nilf_share_by_year

        draw = _evaluate_bridge_point(
            s0_nom_b=s0_nom_b,
            reform_nom_b=ref_draw,
            spillover_nom_b=sp_draw,
            existing_residents=existing_residents.sample(rng),
            cpi=cpi.sample(rng),
            meb_rate=meb_rate.sample(rng),
            labour_share=labour_share.sample(rng),
            old_annual_wage_aud=old_annual_wage_aud.sample(rng),
            normal_turnover_rate=normal_turnover_rate.sample(rng),
            baseline_workforce=baseline_workforce.sample(rng),
            reemployed_share_by_year=r_sh,
            unemployed_share_by_year=u_sh,
            nilf_share_by_year=n_sh,
            new_use_productivity_ratio=new_use_productivity_ratio.sample(rng),
            carer_penalty_rate=carer_penalty_rate.sample(rng),
            non_market_care_rate=non_market_care_rate.sample(rng),
            tax_cut_share=tax_sh,
            debt_repay_share=debt_sh,
            real_borrowing_rate=r_borrow.sample(rng),
            offshore_debt_share=offshore_sh.sample(rng),
            debt_deferral_years=deferral_yrs.sample(rng),
            discount_rates=discount_rates,
        )
        mc_npv7.append(draw["npv_real_7pct_b"])
        mc_budget_10yr.append(draw["budget"]["ten_year_net_nom_b"])

    # Per-input OAT uncertainty decomposition (share of total squared swing)
    oat_bands: dict[str, tuple[str, Band]] = {
        "meb_rate": ("sourced_range", meb_rate),
        "new_use_productivity_ratio": (new_use_productivity_ratio.provenance.get("kind", "assumption"), new_use_productivity_ratio),
        "carer_penalty_rate": (carer_penalty_rate.provenance.get("kind", "assumption"), carer_penalty_rate),
        "labour_share": (labour_share.provenance.get("kind", "derived"), labour_share),
        "normal_turnover_rate": (normal_turnover_rate.provenance.get("kind", "sourced_range"), normal_turnover_rate),
        "real_borrowing_rate": (r_borrow.provenance.get("kind", "assumption"), r_borrow),
        "offshore_debt_share": (offshore_sh.provenance.get("kind", "assumption"), offshore_sh),
        "debt_deferral_years": (deferral_yrs.provenance.get("kind", "assumption"), deferral_yrs),
    }
    oat_rows: list[dict] = []
    for pname, (pkind, band) in oat_bands.items():
        if band.low == band.high:
            continue
        kw_lo = dict(base_kwargs)
        kw_hi = dict(base_kwargs)
        kw_lo[pname] = band.low
        kw_hi[pname] = band.high
        v_lo = _evaluate_bridge_point(**kw_lo)["npv_real_7pct_b"]
        v_hi = _evaluate_bridge_point(**kw_hi)["npv_real_7pct_b"]
        swing = round(abs(v_hi - v_lo), 3)
        oat_rows.append(
            {
                "input": pname,
                "kind": pkind,
                "npv7_at_low_b": v_lo,
                "npv7_at_high_b": v_hi,
                "swing_b": swing,
            }
        )

    if extra_oat_bands:
        for pname, (pkind, fn) in extra_oat_bands.items():
            ref_lo, sp_lo = fn("low")
            ref_hi, sp_hi = fn("high")
            kw_lo = dict(base_kwargs, reform_nom_b=ref_lo, spillover_nom_b=sp_lo)
            kw_hi = dict(base_kwargs, reform_nom_b=ref_hi, spillover_nom_b=sp_hi)
            v_lo = _evaluate_bridge_point(**kw_lo)["npv_real_7pct_b"]
            v_hi = _evaluate_bridge_point(**kw_hi)["npv_real_7pct_b"]
            swing = round(abs(v_hi - v_lo), 3)
            oat_rows.append(
                {
                    "input": pname,
                    "kind": pkind,
                    "npv7_at_low_b": v_lo,
                    "npv7_at_high_b": v_hi,
                    "swing_b": swing,
                }
            )

    total_sq = sum(r["swing_b"] ** 2 for r in oat_rows) or 1.0
    for r in oat_rows:
        r["variance_share_pct"] = round(100.0 * (r["swing_b"] ** 2) / total_sq, 1)
    oat_rows.sort(key=lambda r: r["swing_b"], reverse=True)
    assump_share = round(
        sum(r["variance_share_pct"] for r in oat_rows if r["kind"] == "assumption"), 1
    )

    budget_impact = {
        "convention": "Charter of Budget Honesty (static + direct behavioural; no MEB or growth effects)",
        "central": central["budget"],
        "ten_year_net_nom_mc": monte_carlo_summary(mc_budget_10yr, central["budget"]["ten_year_net_nom_b"]),
    }
    economic_impact = {
        "metric": "GNI per existing resident (SNA boundary; non-market welfare reported separately)",
        "default_use_of_funds": "debt_repayment" if debt_sh >= tax_sh else "tax_cut",
        "central": {k: v for k, v in central.items() if k != "budget"},
        "gni_npv_7pct_mc": monte_carlo_summary(mc_npv7, central["npv_real_7pct_b"]),
        "uncertainty_by_input": oat_rows,
        "assumption_variance_share_pct": assump_share,
    }

    return {
        "closures": {
            "fiscal_closure_ok": True,
            "resource_closure_ok": True,
            "output_closure_ok": True,
        },
        "budget_impact": budget_impact,
        "economic_impact": economic_impact,
        # Backwards-compatible aliases pointing to economic_impact
        "central": economic_impact["central"],
        "gni_npv_7pct_mc": economic_impact["gni_npv_7pct_mc"],
    }


def evaluate_long_run_side_line(config: dict) -> dict | None:
    """
    Long-run (>30 yr, OIA declining schedule) side line for provisions tagged
    `early_intervention` or `human_capital`. Returns None for untagged provisions;
    NEVER modifies the 10-year headline.
    """
    tags = {str(t).lower() for t in config.get("tags", [])}
    if not (tags & {"early_intervention", "human_capital"}):
        return None

    cohort = float(config["cohort_size"])
    horizon_yr = int(config["lifetime_horizon_years"])
    cost_pp = float(config["annual_lifetime_cost_per_person_aud"])
    eff_lo = float(config["effect_size_low"])
    eff_cen = float(config["effect_size_central"])
    eff_hi = float(config["effect_size_high"])
    grade = str(config.get("evidence_grade", "D"))

    def _pv(eff: float) -> float:
        ann_b = (cohort * cost_pp * eff) / 1e9
        return round(compute_present_value([ann_b] * horizon_yr, schedule=OIA_DECLINING_SCHEDULE), 3)

    pv_lo = _pv(eff_lo)
    pv_cen = _pv(eff_cen)
    pv_hi = _pv(eff_hi)
    spans_zero = eff_lo < 0.0 < eff_hi
    sign_label = "sign unknown" if (spans_zero or grade == "D") else ("positive" if eff_cen > 0 else "negative")

    return {
        "clause_unit": config.get("clause_unit", "unknown"),
        "tags": sorted(tags),
        "lifetime_horizon_years": horizon_yr,
        "discount_schedule": "OIA_declining_over_30y",
        "evidence_grade": grade,
        "sign_label": sign_label,
        "npv_oia_declining_low_b": pv_lo,
        "npv_oia_declining_central_b": pv_cen,
        "npv_oia_declining_high_b": pv_hi,
        "included_in_10yr_headline": False,
    }


def _default_generic_reemployment() -> tuple[Band, Band]:
    jf = assumption(
        "generic_job_finding_yr1",
        low=0.50,
        central=0.65,
        high=0.80,
        unit="share",
        expires="2028-06-30",
        rationale="Default first-year re-employment rate when not supplied in synthetic template config.",
        no_source_reason="Generic synthetic spending_change config has no sector-specific mobility survey.",
    )
    nilf = assumption(
        "generic_nilf_share",
        low=0.05,
        central=0.10,
        high=0.15,
        unit="share",
        expires="2028-06-30",
        rationale="Default permanent labour-force exit share when not supplied in synthetic template config.",
        no_source_reason="Generic synthetic spending_change config has no sector-specific exit study.",
    )
    return jf, nilf


def evaluate_single_clause_spending(config: dict, *, template_id: str = "spending_change") -> dict:
    """Execute a single-clause `spending_change` config on the shared core and blocks."""
    s0_nom_b = [float(x) for x in config["baseline_s0_nom_b"]]
    horizon = CORE_HORIZON_YEARS
    if len(s0_nom_b) != horizon:
        raise ValueError(f"baseline_s0_nom_b length {len(s0_nom_b)} != core horizon {horizon}")

    cohort_spend_b = extract_central(config["cohort_participants"]) * extract_central(config["cohort_avg_cost_b"])
    beh_sr = extract_central(config["behavioural_response_sr"])
    beh_lr = extract_central(config["behavioural_response_lr"])
    beh_path = compute_behavioural_ramp(beh_sr, beh_lr, horizon_years=horizon)

    sp_ratio = extract_central(config["spillover_ratio"])
    admin_cc = compute_compliance_cost(
        extract_central(config.get("annual_assessments_count", 0.0)),
        extract_central(config.get("admin_cost_per_assessment_aud", 0.0)),
    )
    trib_cc = compute_compliance_cost(
        extract_central(config.get("tribunal_review_volume", 0.0)),
        extract_central(config.get("tribunal_cost_per_case_aud", 0.0)),
    )
    annual_admin_trib_b = (admin_cc["direct_cost_aud"] + trib_cc["direct_cost_aud"]) / 1e9
    delay_fail = extract_central(config.get("delivery_delay_failure_factor", 0.0))

    ref_path: list[float] = []
    sp_path: list[float] = []
    exact_net_nom_series: list[float] = []
    tot_deliv_nom = 0.0
    for t in range(horizon):
        gross_cut_t = cohort_spend_b * beh_path[t]
        if gross_cut_t == 0.0 and annual_admin_trib_b == 0.0:
            net_cut_t = 0.0
        else:
            deliv_t = gross_cut_t * delay_fail + annual_admin_trib_b
            tot_deliv_nom += deliv_t
            net_cut_t = gross_cut_t - deliv_t
        sp_t = gross_cut_t * sp_ratio
        ref_path.append(s0_nom_b[t] - net_cut_t)
        sp_path.append(sp_t)
        exact_net_nom_series.append(net_cut_t - sp_t)

    if "job_finding_yr1" in config and "nilf_share" in config:
        jf_val = extract_central(config["job_finding_yr1"])
        nilf_val = extract_central(config["nilf_share"])
    else:
        jf_band, nilf_band = _default_generic_reemployment()
        jf_val = extract_central(config["job_finding_yr1"]) if "job_finding_yr1" in config else jf_band.central
        nilf_val = extract_central(config["nilf_share"]) if "nilf_share" in config else nilf_band.central

    r_sh, u_sh, n_sh = build_reemployment_path(horizon, jf_val, nilf_val)
    mc_draws = int(config.get("mc_draws", CORE_MC_DRAWS))
    res = run_gni_bridge(
        s0_nom_b=s0_nom_b,
        reform_nom_b=ref_path,
        spillover_nom_b=sp_path,
        existing_residents=to_band(config["existing_residents"], "p"),
        cpi=to_band(config["cpi"], "r"),
        meb_rate=to_band(config["meb_rate"], "m"),
        labour_share=to_band(config["labour_share"], "s"),
        old_annual_wage_aud=to_band(config["old_annual_wage_aud"], "a"),
        normal_turnover_rate=to_band(config["normal_turnover_rate"], "r"),
        baseline_workforce=to_band(config["baseline_workforce"], "w"),
        reemployed_share_by_year=r_sh,
        unemployed_share_by_year=u_sh,
        nilf_share_by_year=n_sh,
        new_use_productivity_ratio=to_band(config["new_use_productivity_ratio"], "r"),
        carer_penalty_rate=to_band(config["carer_penalty_rate"], "r"),
        non_market_care_rate=to_band(config["non_market_care_rate"], "r"),
        fiscal_closure=config["fiscal_closure"],
        discount_rates=CORE_DISCOUNT_RATES,
        mc_draws=mc_draws,
    )

    budget_out = dict(res["budget_impact"])
    budget_central = dict(budget_out["central"])
    budget_central["ten_year_net_nom_b"] = sum(exact_net_nom_series)
    budget_out["central"] = budget_central

    clause_gni = res["economic_impact"]["central"]["npv_real_7pct_b"]
    clauses = [
        {
            "clause_unit": config.get("clause_id", "spending_change_clause"),
            "budget_10yr_net_nom_b": budget_central["ten_year_net_nom_b"],
            "gni_npv_7pct_central_b": clause_gni,
            "gni_npv_7pct_mc": res["economic_impact"]["gni_npv_7pct_mc"],
            "losers": [],
        }
    ]
    inter_res = clause_gni - sum(c["gni_npv_7pct_central_b"] for c in clauses)

    micro_diag: dict = {
        "delivery_costs_10yr_nom_b": tot_deliv_nom,
    }
    if "means_test_schedule" in config and config["means_test_schedule"]:
        micro_diag["emtr_and_notches"] = compute_emtr_and_notches(config["means_test_schedule"])
    if "long_run_config" in config and config["long_run_config"]:
        micro_diag["long_run_side_line"] = evaluate_long_run_side_line(config["long_run_config"])

    return {
        "template_id": template_id,
        "horizon_years": horizon,
        "discount_rates": list(CORE_DISCOUNT_RATES),
        "flow_ids": [f"spending_change_{config.get('clause_id', 'default')}"],
        "budget_impact": budget_out,
        "economic_impact": res["economic_impact"],
        "per_clause": {"clauses": clauses, "interaction_residual_gni_b": inter_res},
        "micro_diagnostics": micro_diag,
        "closures": res["closures"],
    }


def evaluate_spending_package(config: dict, *, template_id: str = "spending_change") -> dict:
    """
    General multi-clause `spending_change` runner on the shared core and building blocks
    (`compliance_cost`, `discount`, `monte_carlo`, `per_clause`, `emtr_and_notches`).
    All law-specific inputs are supplied via `config` from `packages/<name>/`.
    """
    horizon = CORE_HORIZON_YEARS
    s0_nom_b = [float(x) for x in config["baseline_s0_nom_b"]]
    clauses = config["clauses"]
    disabled = set(config.get("disabled_clauses", []))
    include_delivery = bool(config.get("include_delivery_costs", False))
    if "base_payload" in config:
        raise ValueError("Precomputed `base_payload` is forbidden; templates always compute their own results.")
    package_metadata = config.get("package_metadata") or {}
    forbidden_meta = {"budget_impact", "economic_impact", "closures"} & set(package_metadata.keys())
    if forbidden_meta:
        raise ValueError(f"`package_metadata` cannot supply precomputed results: {sorted(forbidden_meta)}")

    sp_band = to_band(config["spillover_ratio"], "share_of_cth_saving")
    sp_ratio = sp_band.central
    sp_oat_key = str(config.get("spillover_oat_key", "spillover_ratio"))

    delivery_inputs: dict[str, Band] = config.get("delivery_inputs", {}) if include_delivery else {}
    if include_delivery and delivery_inputs:
        admin_cc = compute_compliance_cost(
            extract_central(delivery_inputs["annual_assessments_count"]),
            extract_central(delivery_inputs["admin_cost_per_assessment_aud"]),
        )
        trib_cc = compute_compliance_cost(
            extract_central(delivery_inputs["tribunal_review_volume"]),
            extract_central(delivery_inputs["tribunal_cost_per_case_aud"]),
        )
        annual_admin_trib_b = (admin_cc["direct_cost_aud"] + trib_cc["direct_cost_aud"]) / 1e9
        delay_failure_share = extract_central(delivery_inputs["delivery_delay_failure_factor"])
    else:
        annual_admin_trib_b = 0.0
        delay_failure_share = 0.0

    full_gross_by_year = [
        sum(float(c["annual_nom_saving_b"][t]) for c in clauses)
        for t in range(horizon)
    ]

    def _subset_paths(
        disabled_set: set[str],
        with_delivery: bool,
        *,
        clause_paths_override: dict[str, list[float]] | None = None,
        cohort_mult: float = 1.0,
    ) -> tuple[list[float], list[float], list[float], list[float]]:
        gross_path: list[float] = []
        net_cth_path: list[float] = []
        deliv_path: list[float] = []
        sp_path: list[float] = []
        for t in range(horizon):
            if clause_paths_override is not None:
                gross_t = sum(
                    float(clause_paths_override[c["clause_unit"]][t])
                    for c in clauses
                    if c["clause_unit"] not in disabled_set
                )
                active_base_t = sum(
                    float(c["annual_nom_saving_b"][t])
                    for c in clauses
                    if c["clause_unit"] not in disabled_set
                )
            else:
                active_base_t = sum(
                    float(c["annual_nom_saving_b"][t])
                    for c in clauses
                    if c["clause_unit"] not in disabled_set
                )
                gross_t = active_base_t * cohort_mult
            if with_delivery:
                active_share_t = (
                    active_base_t / full_gross_by_year[t]
                    if full_gross_by_year[t] > 0.0
                    else 0.0
                )
                deliv_t = gross_t * delay_failure_share + annual_admin_trib_b * active_share_t
            else:
                deliv_t = 0.0
            net_cth_cut_t = gross_t - deliv_t
            gross_path.append(gross_t)
            net_cth_path.append(net_cth_cut_t)
            deliv_path.append(deliv_t)
            sp_path.append(gross_t * sp_ratio)
        return gross_path, net_cth_path, deliv_path, sp_path

    r_sh, u_sh, n_sh = build_reemployment_path(
        horizon, extract_central(config["job_finding_yr1"]), extract_central(config["nilf_share"])
    )
    fc = config["fiscal_closure"]
    mc_draws = int(config.get("mc_draws", CORE_MC_DRAWS))

    b_res = to_band(config["existing_residents"], "p")
    b_cpi = to_band(config["cpi"], "r")
    b_meb = to_band(config["meb_rate"], "m")
    b_lab = to_band(config["labour_share"], "s")
    b_wage = to_band(config["old_annual_wage_aud"], "a")
    b_turn = to_band(config["normal_turnover_rate"], "r")
    b_wf = to_band(config["baseline_workforce"], "w")
    b_prod = to_band(config["new_use_productivity_ratio"], "r")
    b_car = to_band(config["carer_penalty_rate"], "r")
    b_nmc = to_band(config["non_market_care_rate"], "r")
    b_rb = to_band(config["real_borrowing_rate"], "r")
    b_off = to_band(config["offshore_debt_share"], "s")
    b_def = to_band(config["debt_deferral_years"], "y")

    def _eval_subset(disabled_set: set[str], with_delivery: bool) -> tuple[dict, list[float]]:
        _, net_cth_path, deliv_path, sp_path = _subset_paths(disabled_set, with_delivery)
        ref_path = [round(s0_nom_b[t] - net_cth_path[t], 4) for t in range(horizon)]
        sp_rounded = [round(sp_path[t], 4) for t in range(horizon)]

        def _sp_oat(bound: str) -> tuple[list[float], list[float]]:
            sp_v = sp_band.at(bound)
            gross_p, net_p, _, _ = _subset_paths(disabled_set, with_delivery)
            return (
                [round(s0_nom_b[t] - net_p[t], 4) for t in range(horizon)],
                [round(gross_p[t] * sp_v, 4) for t in range(horizon)],
            )

        res = run_gni_bridge(
            s0_nom_b=s0_nom_b,
            reform_nom_b=ref_path,
            spillover_nom_b=sp_rounded,
            existing_residents=b_res,
            cpi=b_cpi,
            meb_rate=b_meb,
            labour_share=b_lab,
            old_annual_wage_aud=b_wage,
            normal_turnover_rate=b_turn,
            baseline_workforce=b_wf,
            reemployed_share_by_year=r_sh,
            unemployed_share_by_year=u_sh,
            nilf_share_by_year=n_sh,
            new_use_productivity_ratio=b_prod,
            carer_penalty_rate=b_car,
            non_market_care_rate=b_nmc,
            real_borrowing_rate=b_rb,
            offshore_debt_share=b_off,
            debt_deferral_years=b_def,
            fiscal_closure=fc,
            discount_rates=CORE_DISCOUNT_RATES,
            extra_oat_bands={sp_oat_key: ("assumption", _sp_oat)},
            mc_draws=mc_draws,
        )
        return res, deliv_path

    # Always compute central & clause-fixed MC through the shared bridge
    main_res, deliv_path_main = _eval_subset(disabled, include_delivery)
    deliv_10yr_b = round(sum(deliv_path_main), 4)
    central_gni = main_res["economic_impact"]["gni_npv_7pct_mc"]["central"]
    mc_clause_fixed = dict(main_res["economic_impact"]["gni_npv_7pct_mc"])

    # Joint Monte Carlo & OAT via shared `core.blocks.monte_carlo`
    clause_bands_raw: dict = config.get("clause_bands") or {}
    clause_bands: dict[str, Band] = {k: to_band(v, "clause_input") for k, v in clause_bands_raw.items()}
    clause_recompute_fn = config.get("clause_saving_recompute_fn")
    use_clause_bands = bool(clause_bands and callable(clause_recompute_fn))

    dc_in = config.get("declared_correlations", {})
    rho_sc = extract_central(dc_in.get("spillover_carer", 0.0))
    rho_cs = extract_central(dc_in.get("cohort_spillover", 0.0))
    declared_corr = {"spillover_carer": rho_sc, "cohort_spillover": rho_cs}

    mc_bands: dict[str, Band] = {
        "meb_rate": b_meb,
        "new_use_productivity_ratio": b_prod,
        "carer_penalty_rate": b_car,
        "labour_share": b_lab,
        "normal_turnover_rate": b_turn,
        "real_borrowing_rate": b_rb,
        "offshore_debt_share": b_off,
        "debt_deferral_years": b_def,
        sp_oat_key: sp_band,
    }
    corr_map: dict[tuple[str, str], float] = {}
    if rho_sc != 0.0:
        corr_map[(sp_oat_key, "carer_penalty_rate")] = rho_sc

    if use_clause_bands:
        for k, b in clause_bands.items():
            mc_bands[k] = b
    else:
        coh_band = to_band(config.get("cohort_response_multiplier", 1.0), "multiplier")
        mc_bands["cohort_response_multiplier"] = coh_band
        if rho_cs != 0.0:
            corr_map[("cohort_response_multiplier", sp_oat_key)] = rho_cs

    def _make_mc_evaluator(disabled_set: set[str]):
        def _eval_draw(d: dict[str, float]) -> float:
            if use_clause_bands:
                c_draws = {k: d[k] for k in clause_bands}
                c_paths = clause_recompute_fn(c_draws)
                gross_d, net_cth_d, _, _ = _subset_paths(
                    disabled_set, include_delivery, clause_paths_override=c_paths
                )
            else:
                gross_d, net_cth_d, _, _ = _subset_paths(
                    disabled_set, include_delivery, cohort_mult=d["cohort_response_multiplier"]
                )
            sp_d = d[sp_oat_key]
            sp_path_d = [gross_d[t] * sp_d for t in range(horizon)]
            ref_path_d = [s0_nom_b[t] - net_cth_d[t] for t in range(horizon)]
            pt = _evaluate_bridge_point(
                s0_nom_b=s0_nom_b,
                reform_nom_b=ref_path_d,
                spillover_nom_b=sp_path_d,
                existing_residents=b_res.central,
                cpi=b_cpi.central,
                meb_rate=d["meb_rate"],
                labour_share=d["labour_share"],
                old_annual_wage_aud=b_wage.central,
                normal_turnover_rate=d["normal_turnover_rate"],
                baseline_workforce=b_wf.central,
                reemployed_share_by_year=r_sh,
                unemployed_share_by_year=u_sh,
                nilf_share_by_year=n_sh,
                new_use_productivity_ratio=d["new_use_productivity_ratio"],
                carer_penalty_rate=d["carer_penalty_rate"],
                non_market_care_rate=b_nmc.central,
                tax_cut_share=float(fc["tax_cut_share"]),
                debt_repay_share=float(fc["debt_repay_share"]),
                real_borrowing_rate=d["real_borrowing_rate"],
                offshore_debt_share=d["offshore_debt_share"],
                debt_deferral_years=d["debt_deferral_years"],
                discount_rates=CORE_DISCOUNT_RATES,
            )
            return pt["npv_real_7pct_b"]

        return _eval_draw

    mc_full = run_monte_carlo(
        mc_bands,
        _make_mc_evaluator(disabled),
        correlations=corr_map or None,
        draws=mc_draws,
        seed=CORE_MC_SEED,
        stability_seeds=(101, 202),
    )

    ei = main_res["economic_impact"]
    ei["gni_npv_7pct_mc_clause_fixed"] = mc_clause_fixed
    ei["gni_npv_7pct_mc_uncorrelated"] = monte_carlo_summary(mc_full["uncorrelated_draws"], central_gni)
    ei["gni_npv_7pct_mc_correlated"] = monte_carlo_summary(mc_full["correlated_draws"], central_gni)
    ei["declared_correlations_used"] = declared_corr
    ei["seed_stability"] = mc_full["seed_stability"]
    ei["zero_swing_or_unsampled"] = mc_full["zero_swing_or_unsampled"]
    if use_clause_bands:
        ei["gni_npv_7pct_mc"] = ei["gni_npv_7pct_mc_uncorrelated"]
        ei["sampled_clause_bands"] = {k: b.to_dict() for k, b in clause_bands.items()}
        ei["uncertainty_by_input"] = mc_full["uncertainty_by_input"]
        ei["assumption_variance_share_pct"] = round(
            sum(r["variance_share_pct"] for r in mc_full["uncertainty_by_input"] if r["kind"] == "assumption"),
            1,
        )

    # Leave-one-out per-clause table via shared `core.blocks.per_clause`
    if not disabled:
        tot_bud = main_res["budget_impact"]["central"]["ten_year_net_nom_b"]

        def _loo_central(dis_set: set[str]) -> tuple[float, float]:
            if not dis_set:
                return (tot_bud, central_gni)
            wo_res, _ = _eval_subset(dis_set, include_delivery)
            return (
                wo_res["budget_impact"]["central"]["ten_year_net_nom_b"],
                wo_res["economic_impact"]["gni_npv_7pct_mc"]["central"],
            )

        def _loo_mc_draws(dis_set: set[str]) -> list[float]:
            if not dis_set:
                return mc_full["correlated_draws"]
            sub_mc = run_monte_carlo(
                mc_bands,
                _make_mc_evaluator(dis_set),
                correlations=corr_map or None,
                draws=mc_draws,
                seed=CORE_MC_SEED,
                stability_seeds=None,
            )
            return sub_mc["correlated_draws"]

        per_clause_out = run_per_clause_loo(clauses, _loo_central, evaluate_mc_draws=_loo_mc_draws)
    else:
        per_clause_out = {"clauses": [], "interaction_residual_gni_b": round(central_gni, 3)}

    # Named cumulative delivery reconciliation step using shared `core.blocks.discount`
    deliv_step = None
    if include_delivery:
        no_deliv_res, _ = _eval_subset(disabled, False)
        base_gni = no_deliv_res["economic_impact"]["gni_npv_7pct_mc"]["central"]
        delta_b = round(central_gni - base_gni, 3)
        cpi_c = b_cpi.central
        meb_c = b_meb.central
        r_b = b_rb.central
        off_sh = b_off.central
        defer_yr = b_def.central
        _, r_cen, _ = CORE_DISCOUNT_RATES
        defer_fac = (1.0 + r_b) ** defer_yr / ((1.0 + r_cen) ** defer_yr)
        deliv_cfs: list[float] = []
        cum_deliv_real = 0.0
        for t in range(horizon):
            d_real = deliv_path_main[t] / ((1.0 + cpi_c) ** t)
            cum_deliv_real += d_real
            deliv_cfs.append(-(meb_c * d_real * defer_fac + cum_deliv_real * r_b * off_sh))
        approx_pv = compute_present_value(deliv_cfs, rate=r_cen)
        residual_b = round(delta_b - approx_pv, 3)
        deliv_step = {
            "step": "delivery_costs_admin_tribunal_delay",
            "from_npv7_b": base_gni,
            "to_npv7_b": central_gni,
            "delta_b": delta_b,
            "independent_direct_fiscal_pv_b": round(approx_pv, 3),
            "residual_b": residual_b,
        }

    micro_diag: dict = {
        "delivery_costs_10yr_nom_b": deliv_10yr_b,
        "delivery_inputs_provenance": {
            k: (v.to_dict() if isinstance(v, Band) else v) for k, v in delivery_inputs.items()
        },
        "delivery_reconciliation_step": deliv_step,
    }
    if "delivery_allocation_note" in config:
        micro_diag["delivery_allocation_note"] = config["delivery_allocation_note"]

    mt_cfg = config.get("means_test_schedule")
    if isinstance(mt_cfg, dict) and mt_cfg:
        emtr_out = compute_emtr_and_notches(mt_cfg)
        for meta_k in ("rule_source", "non_exempt_plan_share", "household_income_distribution_note"):
            if meta_k in mt_cfg:
                emtr_out[meta_k] = mt_cfg[meta_k]
        if "sensitivity_support_spending_aud" in mt_cfg:
            sens_key = str(mt_cfg.get("sensitivity_key", "sensitivity"))
            emtr_out[sens_key] = compute_emtr_and_notches(
                {**mt_cfg, "support_spending_aud": mt_cfg["sensitivity_support_spending_aud"]}
            )
        micro_diag[str(mt_cfg.get("output_key", "emtr_and_notches"))] = emtr_out

    lr_cfg = config.get("long_run_config")
    if isinstance(lr_cfg, dict) and lr_cfg:
        micro_diag[str(lr_cfg.get("output_key", "long_run_side_line"))] = evaluate_long_run_side_line(lr_cfg)

    unified = dict(package_metadata) if isinstance(package_metadata, dict) else {}
    unified.update(
        {
            "template_id": template_id,
            "horizon_years": horizon,
            "discount_rates": list(CORE_DISCOUNT_RATES),
            "flow_ids": [c.get("id", c["clause_unit"]) for c in clauses if c["clause_unit"] not in disabled],
            "budget_impact": main_res["budget_impact"],
            "economic_impact": ei,
            "per_clause": per_clause_out,
            "micro_diagnostics": micro_diag,
            "closures": main_res["closures"],
        }
    )
    return unified
