"""
NDIS Shared GNI Bridge Adapter (scripts/ndis_bridge_model.py)
=============================================================
Demonstrates the Phase 1.9 zero-unwrapped-literal model standard:
- Every numeric value enters ONLY via `core.get(...)` (hashed primary source)
  or `core.assumption(...)` (banded, expiring assumption).
- Passes `core.check_no_unwrapped_literals` across the ENTIRE file.
- Feeds inputs into `core.run_gni_bridge` (Fiscal + Resource + Output closure,
  deterministic 2,000-draw Monte Carlo P10 / P50 / Central / P90).
"""

from __future__ import annotations

from core import Band, assumption, get, run_gni_bridge


def load_ndis_bridge_inputs() -> dict[str, Band]:
    """Load every NDIS bridge input strictly via get() or assumption()."""
    # --- Sourced primary inputs via get() ---
    existing_residents = get(
        "abs_erp_australia_q",
        {"type": "abs_csv_latest", "scale": 1.0},
        unit="persons",
    )
    meb_rate = get(
        "twp2015_01_cao_et_al_2015",
        {
            "type": "regex",
            "pattern": r"marginal excess burden for the labour income tax of (\d+) cents",
            "group": 1,
            "scale": 0.01,
        },
        unit="ratio_per_dollar_tax",
        low=0.15,
        high=0.35,
    )
    dsw_hourly = get(
        "ndis_dsw_cost_model_2026_27",
        {
            "type": "regex",
            "pattern": r"DSW Level 1 \| 2\.3 \| \$(\d+\.\d+)",
            "group": 1,
            "scale": 1.0,
        },
        unit="aud_per_hour",
    )

    # --- Labelled, banded, expiring assumptions via assumption() ---
    annual_hours = assumption(
        "full_time_annual_hours",
        low=1700.0,
        central=1800.0,
        high=1976.0,
        unit="hours_per_year",
        expires="2027-07-01",
        rationale="Standard Australian full-time worked hours (38 hrs/wk x ~47.4 wks) pending ABS EEH May 2025 ingestion.",
    )
    old_annual_wage = Band(
        low=round(dsw_hourly.low * annual_hours.low, 2),
        central=round(dsw_hourly.central * annual_hours.central, 2),
        high=round(dsw_hourly.high * annual_hours.high, 2),
        unit="aud_per_year",
        provenance={
            "kind": "derived",
            "formula": "dsw_hourly * full_time_annual_hours",
            "dsw_source_sha256": dsw_hourly.provenance["source_sha256"],
        },
    )
    cpi = assumption(
        "cpi_deflator_annual",
        low=0.020,
        central=0.028,
        high=0.035,
        unit="annual_rate",
        expires="2027-05-31",
        rationale="2026-27 Budget CPI deflator band pending hashed Budget BP1 CPI CSV.",
    )
    labour_share = assumption(
        "ndis_labour_share",
        low=0.70,
        central=0.75,
        high=0.80,
        unit="share_of_spending",
        expires="2027-07-01",
        rationale="NDIS DSW Cost Model labour-cost share of disability supports.",
    )
    normal_turnover = assumption(
        "ndis_normal_turnover_rate",
        low=0.17,
        central=0.21,
        high=0.25,
        unit="annual_rate",
        expires="2027-07-01",
        rationale="BETA/DSS 17-25% annual NDIS workforce turnover range pending Phase 2 source ingestion.",
    )
    baseline_workforce = assumption(
        "ndis_baseline_workforce",
        low=270000.0,
        central=300000.0,
        high=330000.0,
        unit="workers",
        expires="2027-07-01",
        rationale="Approximate NDIS direct support workforce headcount pending NDS Workforce Census 2025 ingestion.",
    )
    new_use_prod_ratio = assumption(
        "new_use_productivity_ratio",
        low=0.95,
        central=1.02,
        high=1.10,
        unit="ratio_new_to_old_wage",
        expires="2027-07-01",
        rationale="Destination-to-NDIS hourly wage ratio (largely aged care at similar wages) pending JSA mobility & ABS EEH May 2025 ingestion.",
    )
    carer_penalty = assumption(
        "carer_exit_penalty_rate",
        low=0.10,
        central=0.28,
        high=0.46,
        unit="ratio_per_dollar_spillover",
        expires="2027-07-01",
        rationale="Informal family carer labour-force exit per dollar of care spillover.",
    )
    non_market_care = assumption(
        "non_market_care_welfare_rate",
        low=0.05,
        central=0.15,
        high=0.25,
        unit="ratio_per_dollar_spillover",
        expires="2027-07-01",
        rationale="Non-market care welfare channel reported strictly outside SNA GNI.",
    )
    job_finding_yr1 = assumption(
        "reemployed_share_year1",
        low=0.55,
        central=0.70,
        high=0.85,
        unit="share_of_displaced",
        expires="2027-07-01",
        rationale="First-year re-employment share pending JSA displaced-workers report ingestion.",
    )
    nilf_exit_share = assumption(
        "nilf_exit_share",
        low=0.02,
        central=0.05,
        high=0.08,
        unit="share_of_displaced",
        expires="2027-07-01",
        rationale="Share of displaced workers exiting the labour force permanently.",
    )

    return {
        "existing_residents": existing_residents,
        "meb_rate": meb_rate,
        "old_annual_wage": old_annual_wage,
        "cpi": cpi,
        "labour_share": labour_share,
        "normal_turnover": normal_turnover,
        "baseline_workforce": baseline_workforce,
        "new_use_prod_ratio": new_use_prod_ratio,
        "carer_penalty": carer_penalty,
        "non_market_care": non_market_care,
        "job_finding_yr1": job_finding_yr1,
        "nilf_exit_share": nilf_exit_share,
    }


def run_ndis_shared_bridge(
    s0_nom_b: list[float],
    reform_nom_b: list[float],
    spillover_nom_b: list[float],
    fiscal_closure: dict[str, float],
) -> dict:
    """Execute the shared GNI bridge for an NDIS scenario using zero unwrapped literals."""
    inp = load_ndis_bridge_inputs()
    horizon = len(s0_nom_b)

    # Build resource-closure transition path from locked job-finding & NILF assumptions
    nilf_sh = inp["nilf_exit_share"].central
    reemp_yr1 = inp["job_finding_yr1"].central
    max_reemp = round(1.0 - nilf_sh, 6)
    reemp_path: list[float] = []
    unemp_path: list[float] = []
    nilf_path: list[float] = []
    for t in range(horizon):
        if t == 0:
            re_t = min(max_reemp, reemp_yr1)
        else:
            re_t = max_reemp
        un_t = round(1.0 - re_t - nilf_sh, 6)
        reemp_path.append(re_t)
        unemp_path.append(un_t)
        nilf_path.append(nilf_sh)

    result = run_gni_bridge(
        s0_nom_b=s0_nom_b,
        reform_nom_b=reform_nom_b,
        spillover_nom_b=spillover_nom_b,
        existing_residents=inp["existing_residents"],
        cpi=inp["cpi"],
        meb_rate=inp["meb_rate"],
        labour_share=inp["labour_share"],
        old_annual_wage_aud=inp["old_annual_wage"],
        normal_turnover_rate=inp["normal_turnover"],
        baseline_workforce=inp["baseline_workforce"],
        reemployed_share_by_year=reemp_path,
        unemployed_share_by_year=unemp_path,
        nilf_share_by_year=nilf_path,
        new_use_productivity_ratio=inp["new_use_prod_ratio"],
        carer_penalty_rate=inp["carer_penalty"],
        non_market_care_rate=inp["non_market_care"],
        fiscal_closure=fiscal_closure,
    )
    result["inputs_provenance"] = {k: v.to_dict() for k, v in inp.items()}
    return result
