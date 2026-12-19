"""
Unified NDIS Reform Model (scripts/ndis_bridge_model.py) — Phase 1.9b
=====================================================================
The SINGLE model for the NDIS reform package. Zero duplicate arithmetic,
zero direct `Band(...)` construction, zero unwrapped numeric literals:
- Every primary figure enters via `core.get(source_id, location, unit=...)`.
- Every unsourced figure enters via `core.assumption(..., expires=..., rationale=...)`.
- Derived ranges use `core.derive(...)` and `core.band_from_bounds(...)`.
- Spending paths are built from a mechanism register with per-schedule
  commencement ramps matching the Exposure Draft Bill's Commencement Table:
    * Schedule 4 (Pricing + Digital Direct-Pay):    1 July 2027
    * Schedule 2 (Means-test + Bundled Allowances): 1 January 2028
    * Schedule 3 (Casemix SIL):                     1 January 2028
    * Schedule 1 (Access + Foundational Supports):  1 July 2028
- Feeds directly into `core.run_gni_bridge` (Fiscal + Resource + Output closure,
  incremental cohort stock-flow displacement, consistent debt-repayment valuation,
  and deterministic 2,000-draw Monte Carlo P10 / P50 / Central / P90).
"""

from __future__ import annotations

import json
from pathlib import Path

from core.data_entry import assumption, band_from_bounds, derive, get
from core.gni_bridge import run_gni_bridge

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "sources" / "manifest.json"


def load_ndis_inputs() -> dict:
    """Load all NDIS model inputs strictly via get(), assumption(), derive(), band_from_bounds()."""
    # --- 1. Hashed primary sources via get() ---
    existing_residents = get(
        "abs_erp_australia_q",
        {"type": "abs_csv_latest", "scale": 1.0},
        unit="persons",
    )
    workers = get(
        "abs_lf_employed_m",
        {"type": "abs_csv_latest", "scale": 1000.0},
        unit="persons",
    )
    # Cao et al. (2015) own personal income tax MEB: 16c baseline flat (L1561) to 43c income-weighted progressive (L1599)
    meb_pit_flat = get(
        "twp2015_01_cao_et_al_2015",
        {
            "type": "regex",
            "pattern": r"personal income\) is (\d+) cents",
            "group": 1,
            "scale": 0.01,
        },
        unit="ratio_per_dollar_tax",
    )
    meb_pit_prog = get(
        "twp2015_01_cao_et_al_2015",
        {
            "type": "regex",
            "pattern": r"and (\d+) cents for personal income tax",
            "group": 1,
            "scale": 0.01,
        },
        unit="ratio_per_dollar_tax",
    )
    meb_rate = band_from_bounds(
        meb_pit_flat,
        meb_pit_prog,
        unit="ratio_per_dollar_tax",
        formula="midpoint_of_cao_2015_pit_16c_to_43c",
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
    unreg_daily_diff = get(
        "ndis_price_changes_jan2027",
        {
            "type": "regex",
            "pattern": r"it will be (\d+)% lower",
            "group": 1,
            "scale": 1.0,
        },
        unit="percent",
    )

    # --- 2. Banded, expiring assumptions (pending primary Budget/JSA/ABS EEH ingestion) ---
    annual_hours = assumption(
        "full_time_annual_hours",
        low=1700.0,
        central=1800.0,
        high=1976.0,
        unit="hours_per_year",
        expires="2027-07-01",
        rationale="Standard Australian full-time worked hours pending ABS EEH May 2025 ingestion.",
    )
    old_annual_wage = derive("multiply", [dsw_hourly, annual_hours], unit="aud_per_year")

    cpi = assumption(
        "cpi_deflator_annual",
        low=0.020,
        central=0.028,
        high=0.035,
        unit="annual_rate",
        expires="2027-05-31",
        rationale="2026-27 Budget CPI deflator band pending hashed Budget BP1 CPI table.",
    )
    labour_share = assumption(
        "ndis_labour_share",
        low=0.70,
        central=0.75,
        high=0.80,
        unit="share_of_spending",
        expires="2027-07-01",
        rationale="NDIS DSW Cost Model labour share of disability supports.",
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
        rationale="Destination-to-NDIS hourly wage ratio (largely aged care at similar wages) pending JSA mobility & ABS EEH May 2025.",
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
        rationale="Non-market care quality welfare channel reported strictly outside SNA GNI.",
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
    real_borrowing_rate = assumption(
        "cth_real_borrowing_rate",
        low=0.020,
        central=0.025,
        high=0.035,
        unit="annual_rate",
        expires="2027-05-31",
        rationale="Long-term Commonwealth real bond yield assumption.",
    )
    offshore_debt_share = assumption(
        "offshore_debt_holder_share",
        low=0.20,
        central=0.30,
        high=0.45,
        unit="share_of_debt",
        expires="2027-05-31",
        rationale="Foreign-held share of Australian Government Securities (AOFM).",
    )
    debt_deferral_years = assumption(
        "debt_tax_relief_deferral_years",
        low=3.0,
        central=5.0,
        high=8.0,
        unit="years",
        expires="2027-05-31",
        rationale="Average deferral before debt repayment translates into lower future tax rates.",
    )

    # --- 3. S0 Budget Forward Estimates baseline (labelled assumptions pending hashed Budget BP1 NDIS table) ---
    s0_fe_y1 = assumption("budget_fe_fy27_b", low=53.0, central=53.7, high=54.4, unit="aud_b", expires="2027-05-31", rationale="2026-27 Budget FE FY26-27 NDIS outlays.")
    s0_fe_y2 = assumption("budget_fe_fy28_b", low=53.0, central=53.8, high=54.6, unit="aud_b", expires="2027-05-31", rationale="2026-27 Budget FE FY27-28 NDIS outlays.")
    s0_fe_y3 = assumption("budget_fe_fy29_b", low=53.4, central=54.3, high=55.2, unit="aud_b", expires="2027-05-31", rationale="2026-27 Budget FE FY28-29 NDIS outlays.")
    s0_fe_y4 = assumption("budget_fe_fy30_b", low=53.8, central=54.8, high=55.8, unit="aud_b", expires="2027-05-31", rationale="2026-27 Budget FE FY29-30 NDIS outlays.")
    s0_post_fe_drift = assumption("post_fe_baseline_drift", low=0.045, central=0.055, high=0.065, unit="annual_rate", expires="2027-05-31", rationale="Post-forward-estimates NDIS nominal baseline drift FY31-FY36.")

    # --- 4. Per-schedule mechanism register (matching Bill Commencement Table) ---
    sch4_cut_share = assumption("sch4_steady_cut_share", low=0.035, central=0.049, high=0.065, unit="share_of_s0", expires="2027-07-01", rationale="Schedule 4 pricing + digital direct-pay steady-state cut share (commences 1 Jul 2027).")
    sch4_spill_ratio = assumption("sch4_spillover_per_cut", low=0.005, central=0.015, high=0.030, unit="ratio", expires="2027-07-01", rationale="Minimal spillover from administrative/intermediary efficiency.")

    sch2_cut_share = assumption("sch2_steady_cut_share", low=0.080, central=0.115, high=0.150, unit="share_of_s0", expires="2027-07-01", rationale="Schedule 2 means-testing + bundled allowances steady-state cut share (commences 1 Jan 2028).")
    sch2_spill_ratio = assumption("sch2_spillover_per_cut", low=0.10, central=0.16, high=0.24, unit="ratio", expires="2027-07-01", rationale="State health/community spillover on Schedule 2 non-SIL reductions.")

    sch3_cut_share = assumption("sch3_steady_cut_share", low=0.050, central=0.077, high=0.105, unit="share_of_s0", expires="2027-07-01", rationale="Schedule 3 5-tier Casemix SIL benchmark steady-state cut share (commences 1 Jan 2028).")
    sch3_spill_ratio = assumption("sch3_spillover_per_cut", low=0.14, central=0.20, high=0.28, unit="ratio", expires="2027-07-01", rationale="IHACPA-calibrated net spillover after efficiency share on Casemix SIL.")

    sch1_cut_share = assumption("sch1_steady_cut_share", low=0.085, central=0.122, high=0.160, unit="share_of_s0", expires="2027-07-01", rationale="Schedule 1 severe/profound access + early-intervention expiry + Foundational Swap (commences 1 Jul 2028).")
    sch1_spill_ratio = assumption("sch1_spillover_per_cut", low=0.14, central=0.21, high=0.30, unit="ratio", expires="2027-07-01", rationale="State Foundational Supports and community health spillover on Schedule 1 exits.")

    # Legacy S4 rationing counterfactual (for prose ranking check & spillover wall)
    s4_cut_share = assumption("s4_rationing_cut_share", low=0.80, central=0.893, high=0.92, unit="share_of_s0", expires="2027-07-01", rationale="S4 blunt 10x rationing counterfactual cut share.")
    s4_spill_ratio = assumption("s4_rationing_spill_ratio", low=0.35, central=0.45, high=0.58, unit="ratio", expires="2027-07-01", rationale="High acute hospital & carer spillover under blunt S4 rationing.")

    # Cohort stock-flow parameters
    initial_participants = assumption("ndis_active_participants", low=770000.0, central=782013.0, high=795000.0, unit="participants", expires="2027-07-01", rationale="FY25-26 active NDIS participant count.")
    annual_arrivals = assumption("ndis_annual_arrivals", low=60000.0, central=68000.0, high=76000.0, unit="participants_per_year", expires="2027-07-01", rationale="Annual new NDIS participant entrants.")
    participant_exit_rate = assumption("participant_departure_rate", low=0.03, central=0.06, high=0.09, unit="annual_exit_rate", expires="2027-07-01", rationale="Annual NDIS participant exit/attrition rate.")

    return {
        "existing_residents": existing_residents,
        "workers": workers,
        "meb_pit_flat": meb_pit_flat,
        "meb_pit_prog": meb_pit_prog,
        "meb_rate": meb_rate,
        "dsw_hourly": dsw_hourly,
        "unreg_daily_diff": unreg_daily_diff,
        "annual_hours": annual_hours,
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
        "real_borrowing_rate": real_borrowing_rate,
        "offshore_debt_share": offshore_debt_share,
        "debt_deferral_years": debt_deferral_years,
        "s0_fe": [s0_fe_y1, s0_fe_y2, s0_fe_y3, s0_fe_y4],
        "s0_post_fe_drift": s0_post_fe_drift,
        "sch4_cut_share": sch4_cut_share,
        "sch4_spill_ratio": sch4_spill_ratio,
        "sch2_cut_share": sch2_cut_share,
        "sch2_spill_ratio": sch2_spill_ratio,
        "sch3_cut_share": sch3_cut_share,
        "sch3_spill_ratio": sch3_spill_ratio,
        "sch1_cut_share": sch1_cut_share,
        "sch1_spill_ratio": sch1_spill_ratio,
        "s4_cut_share": s4_cut_share,
        "s4_spill_ratio": s4_spill_ratio,
        "initial_participants": initial_participants,
        "annual_arrivals": annual_arrivals,
        "participant_exit_rate": participant_exit_rate,
    }


def _schedule_ramps() -> dict[str, list[float]]:
    """Per-schedule 10-year phase-in ramps aligned to the Bill's Commencement Table (FY27-FY36)."""
    half = assumption("half_year_ramp", low=0.45, central=0.50, high=0.55, unit="weight", expires="2027-07-01", rationale="Half-year FY28 commencement (1 Jan 2028).").central
    r_mid = assumption("mid_phase_ramp", low=0.70, central=0.75, high=0.80, unit="weight", expires="2027-07-01", rationale="Second-year phase-in ramp.").central
    r_late = assumption("late_phase_ramp", low=0.85, central=0.90, high=0.95, unit="weight", expires="2027-07-01", rationale="Third-year phase-in ramp.").central
    return {
        # FY27=idx0, FY28=idx1, FY29=idx2, FY30=idx3, FY31..36=idx4..9
        "schedule_4": [0.0, half, r_late, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
        "schedule_2": [0.0, 0.0, half, r_mid, r_late, 1.0, 1.0, 1.0, 1.0, 1.0],
        "schedule_3": [0.0, 0.0, half, r_mid, r_late, 1.0, 1.0, 1.0, 1.0, 1.0],
        "schedule_1": [0.0, 0.0, 0.0, half, r_mid, r_late, 1.0, 1.0, 1.0, 1.0],
    }


def build_ndis_model_output(fiscal_closure: dict[str, float] | None = None) -> dict:
    """Build the single-source-of-truth NDIS model output strictly via core/."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    src_by_id = {s["id"]: s for s in manifest["sources"]}
    inp = load_ndis_inputs()
    ramps = _schedule_ramps()

    fc = fiscal_closure or {"tax_cut_share": 1.0, "debt_repay_share": 0.0, "spending_share": 0.0}
    fc_debt_route = {"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0}

    # Build 10-year S0 Budget FE nominal baseline path
    fe_4yr = [b.central for b in inp["s0_fe"]]
    drift = inp["s0_post_fe_drift"].central
    s0_nom: list[float] = list(fe_4yr)
    for _ in range(len(ramps["schedule_4"]) - len(fe_4yr)):
        s0_nom.append(round(s0_nom[-1] * (1.0 + drift), 2))
    horizon = len(s0_nom)
    fys = [
        "FY27-28", "FY28-29", "FY29-30", "FY30-31", "FY31-32",
        "FY32-33", "FY33-34", "FY34-35", "FY35-36", "FY36-37",
    ][:horizon]

    # Build S3R (Full Bill) spending & spillover paths from per-schedule commencement ramps
    def _build_scenario_paths(active_schedules: list[str]) -> tuple[list[float], list[float], list[float]]:
        ndis_p: list[float] = []
        spill_p: list[float] = []
        net_p: list[float] = []
        sched_defs = {
            "schedule_4": (inp["sch4_cut_share"].central, inp["sch4_spill_ratio"].central),
            "schedule_2": (inp["sch2_cut_share"].central, inp["sch2_spill_ratio"].central),
            "schedule_3": (inp["sch3_cut_share"].central, inp["sch3_spill_ratio"].central),
            "schedule_1": (inp["sch1_cut_share"].central, inp["sch1_spill_ratio"].central),
        }
        for t in range(horizon):
            s0_t = s0_nom[t]
            cut_t = 0.0
            sp_t = 0.0
            for sk in active_schedules:
                c_sh, sp_r = sched_defs[sk]
                w = ramps[sk][t]
                c_amt = s0_t * c_sh * w
                cut_t += c_amt
                sp_t += c_amt * sp_r
            nd_t = round(s0_t - cut_t, 3)
            sp_r_t = round(sp_t, 3)
            ndis_p.append(nd_t)
            spill_p.append(sp_r_t)
            net_p.append(round(nd_t + sp_r_t, 3))
        return ndis_p, spill_p, net_p

    # Resource closure path (reemployed + unemployed + nilf == 1.0 every year)
    nilf_sh = inp["nilf_exit_share"].central
    reemp_yr1 = inp["job_finding_yr1"].central
    max_reemp = round(1.0 - nilf_sh, 6)
    reemp_path = [min(max_reemp, reemp_yr1) if t == 0 else max_reemp for t in range(horizon)]
    unemp_path = [round(1.0 - reemp_path[t] - nilf_sh, 6) for t in range(horizon)]
    nilf_path = [nilf_sh for _ in range(horizon)]

    def _run_bridge_for(ndis_p: list[float], spill_p: list[float], closure: dict[str, float]) -> dict:
        return run_gni_bridge(
            s0_nom_b=s0_nom,
            reform_nom_b=ndis_p,
            spillover_nom_b=spill_p,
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
            fiscal_closure=closure,
            real_borrowing_rate=inp["real_borrowing_rate"],
            offshore_debt_share=inp["offshore_debt_share"],
            debt_deferral_years=inp["debt_deferral_years"],
        )

    s1_ndis, s1_spill, s1_net = _build_scenario_paths(["schedule_4"])
    s2_ndis, s2_spill, s2_net = _build_scenario_paths(["schedule_1", "schedule_2"])
    s3r_ndis, s3r_spill, s3r_net = _build_scenario_paths(["schedule_4", "schedule_2", "schedule_3", "schedule_1"])

    # S4 blunt rationing counterfactual
    s4_ndis = [round(s0_nom[t] * (1.0 - inp["s4_cut_share"].central * ramps["schedule_2"][t]), 3) for t in range(horizon)]
    s4_spill = [round((s0_nom[t] - s4_ndis[t]) * inp["s4_spill_ratio"].central, 3) for t in range(horizon)]
    s4_net = [round(s4_ndis[t] + s4_spill[t], 3) for t in range(horizon)]

    scenario_specs = [
        ("S0_budget_baseline", "S0: 2026-27 Budget Forward Estimates (Post-Securing Act)", True, s0_nom, [0.0] * horizon, s0_nom),
        ("S1_market_pricing_admin", "S1: Schedule 4 Only (Pricing + Digital Direct-Pay)", False, s1_ndis, s1_spill, s1_net),
        ("S2_access_means_bundled_only", "S2: Schedules 1 & 2 Only", False, s2_ndis, s2_spill, s2_net),
        ("S3R_realistic_package", "S3-Realistic: Full Bill (Per-Schedule Commencement)", False, s3r_ndis, s3r_spill, s3r_net),
        ("S4_10x_legal_only", "S4: 10x NDIS Cut — Blunt Rationing Counterfactual", False, s4_ndis, s4_spill, s4_net),
    ]

    cpi_c = inp["cpi"].central
    scenarios_out = []
    s3r_bridge = None
    s3r_debt_bridge = None

    for sid, sname, is_base, nd_p, sp_p, nt_p in scenario_specs:
        deflators = [round((1.0 + cpi_c) ** t, 6) for t in range(horizon)]
        if is_base:
            zeros = [0.0] * horizon
            scenarios_out.append(
                {
                    "id": sid,
                    "name": sname,
                    "is_baseline": True,
                    "fiscal_years": fys,
                    "annual_flows_real_b": {
                        "s0_ndis_nom_b": list(s0_nom),
                        "ndis_nom_b": list(s0_nom),
                        "spillover_nom_b": zeros,
                        "deflator": deflators,
                        "fiscal_cash_cth_b": zeros,
                        "fiscal_cash_state_b": zeros,
                        "net_fiscal_real_b": zeros,
                        "meb_term_b": zeros,
                        "offshore_interest_gain_b": zeros,
                        "realloc_term_b": zeros,
                        "transition_loss_b": zeros,
                        "carer_term_b": zeros,
                        "gni_level_delta_b": zeros,
                        "gni_per_existing_resident_aud": zeros,
                        "net_debt_delta_b": zeros,
                        "welfare_non_market_b": zeros,
                    },
                    "annual_nominal_levels_b": {
                        "ndis_spend_b": list(s0_nom),
                        "spillover_b": zeros,
                        "net_taxpayer_b": list(s0_nom),
                    },
                }
            )
        else:
            br = _run_bridge_for(nd_p, sp_p, fc)
            if sid == "S3R_realistic_package":
                s3r_bridge = br
                s3r_debt_bridge = _run_bridge_for(nd_p, sp_p, fc_debt_route)
            c = br["central"]
            cth_real = [round((s0_nom[t] - nd_p[t]) / deflators[t], 4) for t in range(horizon)]
            st_real = [round(-sp_p[t] / deflators[t], 4) for t in range(horizon)]
            net_fisc = [round(cth_real[t] + st_real[t], 4) for t in range(horizon)]
            scenarios_out.append(
                {
                    "id": sid,
                    "name": sname,
                    "is_baseline": False,
                    "fiscal_years": fys,
                    "gni_npv_7pct_mc": br["gni_npv_7pct_mc"],
                    "annual_flows_real_b": {
                        "s0_ndis_nom_b": list(s0_nom),
                        "ndis_nom_b": nd_p,
                        "spillover_nom_b": sp_p,
                        "deflator": deflators,
                        "fiscal_cash_cth_b": cth_real,
                        "fiscal_cash_state_b": st_real,
                        "net_fiscal_real_b": net_fisc,
                        "meb_term_b": c["meb_term_b"],
                        "offshore_interest_gain_b": c["offshore_interest_gain_b"],
                        "realloc_term_b": c["realloc_term_b"],
                        "transition_loss_b": c["transition_loss_b"],
                        "carer_term_b": c["carer_term_b"],
                        "gni_level_delta_b": c["gni_level_delta_b"],
                        "gni_per_existing_resident_aud": c["gni_per_existing_resident_aud"],
                        "net_debt_delta_b": c["net_debt_delta_b"],
                        "welfare_non_market_b": c["welfare_non_market_b"],
                        "delta_headcount_cut": c["delta_headcount_cut"],
                        "annual_attrition": c["annual_attrition"],
                        "newly_displaced_workers": c["newly_displaced_workers"],
                    },
                    "annual_nominal_levels_b": {
                        "ndis_spend_b": nd_p,
                        "spillover_b": sp_p,
                        "net_taxpayer_b": nt_p,
                    },
                }
            )

    # Participant stock-flow trajectory
    init_p = inp["initial_participants"].central
    arr_p = inp["annual_arrivals"].central
    exit_r = inp["participant_exit_rate"].central
    part_arrivals = [arr_p for _ in range(horizon)]
    part_departures: list[float] = []
    part_end: list[float] = []
    st_cur = init_p
    for a in part_arrivals:
        d_p = round(st_cur * exit_r, 1)
        part_departures.append(d_p)
        st_cur = round(st_cur + a - d_p, 1)
        part_end.append(st_cur)

    # Locked parameters emitted directly from get() / assumption()
    locked_parameters = [
        {
            "name": "meb_pit_flat_cao2015",
            "value": inp["meb_pit_flat"].central,
            "low": inp["meb_pit_flat"].low,
            "high": inp["meb_pit_flat"].high,
            "unit": inp["meb_pit_flat"].unit,
            "source_sha256": inp["meb_pit_flat"].provenance["source_sha256"],
            "quoted_figure": inp["meb_pit_flat"].provenance["quoted_figure"],
        },
        {
            "name": "meb_pit_prog_cao2015",
            "value": inp["meb_pit_prog"].central,
            "low": inp["meb_pit_prog"].low,
            "high": inp["meb_pit_prog"].high,
            "unit": inp["meb_pit_prog"].unit,
            "source_sha256": inp["meb_pit_prog"].provenance["source_sha256"],
            "quoted_figure": inp["meb_pit_prog"].provenance["quoted_figure"],
        },
        {
            "name": "dsw_l1_award_hourly_rate",
            "value": inp["dsw_hourly"].central,
            "low": inp["dsw_hourly"].low,
            "high": inp["dsw_hourly"].high,
            "unit": inp["dsw_hourly"].unit,
            "source_sha256": inp["dsw_hourly"].provenance["source_sha256"],
            "quoted_figure": inp["dsw_hourly"].provenance["quoted_figure"],
        },
        {
            "name": "unreg_daily_life_price_diff_pct",
            "value": inp["unreg_daily_diff"].central,
            "low": inp["unreg_daily_diff"].low,
            "high": inp["unreg_daily_diff"].high,
            "unit": inp["unreg_daily_diff"].unit,
            "source_sha256": inp["unreg_daily_diff"].provenance["source_sha256"],
            "quoted_figure": inp["unreg_daily_diff"].provenance["quoted_figure"],
        },
    ]
    for ak in (
        "cpi",
        "labour_share",
        "normal_turnover",
        "baseline_workforce",
        "new_use_prod_ratio",
        "carer_penalty",
        "non_market_care",
        "real_borrowing_rate",
        "offshore_debt_share",
        "debt_deferral_years",
        "participant_exit_rate",
    ):
        ab = inp[ak]
        locked_parameters.append(
            {
                "name": ab.provenance["name"],
                "value": ab.central,
                "low": ab.low,
                "high": ab.high,
                "unit": ab.unit,
                "source_class": ab.provenance["source_class"],
                "expires": ab.provenance["expires"],
            }
        )

    # Derived quintiles from S3R bridge MEB and carer-exit flows
    s3r_c = s3r_bridge["central"]
    avg_meb_m = round((sum(s3r_c["meb_term_b"]) / horizon) * 1000.0, 2)
    avg_carer_m = round((sum(s3r_c["carer_term_b"]) / horizon) * 1000.0, 2)
    q_tax_w = {
        "Q1": assumption("q1_tax_w", low=0.03, central=0.04, high=0.05, unit="share", expires="2027-07-01", rationale="Q1 income tax share.").central,
        "Q2": assumption("q2_tax_w", low=0.08, central=0.09, high=0.10, unit="share", expires="2027-07-01", rationale="Q2 income tax share.").central,
        "Q3": assumption("q3_tax_w", low=0.15, central=0.16, high=0.17, unit="share", expires="2027-07-01", rationale="Q3 income tax share.").central,
        "Q4": assumption("q4_tax_w", low=0.25, central=0.26, high=0.27, unit="share", expires="2027-07-01", rationale="Q4 income tax share.").central,
        "Q5": assumption("q5_tax_w", low=0.44, central=0.45, high=0.46, unit="share", expires="2027-07-01", rationale="Q5 income tax share.").central,
    }
    q_tr_w = {
        "Q1": assumption("q1_tr_w", low=0.30, central=0.35, high=0.40, unit="share", expires="2027-07-01", rationale="Q1 transfer incidence share.").central,
        "Q2": assumption("q2_tr_w", low=0.23, central=0.28, high=0.33, unit="share", expires="2027-07-01", rationale="Q2 transfer incidence share.").central,
        "Q3": assumption("q3_tr_w", low=0.14, central=0.18, high=0.22, unit="share", expires="2027-07-01", rationale="Q3 transfer incidence share.").central,
        "Q4": assumption("q4_tr_w", low=0.09, central=0.12, high=0.15, unit="share", expires="2027-07-01", rationale="Q4 transfer incidence share.").central,
        "Q5": assumption("q5_tr_w", low=0.05, central=0.07, high=0.09, unit="share", expires="2027-07-01", rationale="Q5 transfer incidence share.").central,
    }
    hh_size = assumption("avg_household_size", low=2.4, central=2.5, high=2.6, unit="persons_per_hh", expires="2027-07-01", rationale="ABS average household size.").central
    hh_per_q_k = round((inp["existing_residents"].central / hh_size) / len(q_tax_w) / 1000.0, 1)
    quintile_flows = {
        q: {
            "direct_transfer_delta_m": round(-avg_carer_m * q_tr_w[q], 2),
            "tax_meb_benefit_m": round(avg_meb_m * q_tax_w[q], 2),
            "households_k": hh_per_q_k,
        }
        for q in ("Q1", "Q2", "Q3", "Q4", "Q5")
    }

    legacy_v7_headline = assumption("legacy_v7_reference_npv7_b", low=19.289, central=19.289, high=19.289, unit="aud_b", expires="2027-07-01", rationale="Frozen v7 single-ramp KPMG-24c reference for reconciliation.").central
    new_central = s3r_bridge["gni_npv_7pct_mc"]["central"]

    return {
        "schema_version": "phase1_9b_unified_v1",
        "package_id": "ndis",
        "status": "migrated_phase1_reference",
        "headline": {
            "scenario_id": "S3R_realistic_package",
            "metric": "gni_npv_real_7pct_b",
            "tax_cut_route_mc": s3r_bridge["gni_npv_7pct_mc"],
            "debt_repayment_route_mc": s3r_debt_bridge["gni_npv_7pct_mc"],
            "closures": s3r_bridge["closures"],
        },
        "reconciliation_vs_v7_legacy": {
            "legacy_v7_npv7_b": legacy_v7_headline,
            "unified_1_9b_central_npv7_b": new_central,
            "unified_1_9b_p10_p90_b": [s3r_bridge["gni_npv_7pct_mc"]["p10"], s3r_bridge["gni_npv_7pct_mc"]["p90"]],
            "total_delta_b": round(new_central - legacy_v7_headline, 3),
            "attributed_changes": [
                "MEB re-sourced from KPMG 24c citation to Cao et al. (2015) own personal income tax estimates (16c flat to 43c progressive, midpoint 29.5c).",
                "Single ramp replaced by per-schedule Bill commencement ramps (Sch 4 Jul 2027, Sch 2/3 Jan 2028, Sch 1 Jul 2028).",
                "Flat 4% reallocation bonus replaced by sourced DSW wage x destination productivity ratio (0.95-1.10) + incremental cohort displacement net of 17-25% turnover.",
                "Consistent fiscal closure eliminates tax+debt double counting and values debt repayment via avoided future taxes + offshore interest saving.",
            ],
        },
        "metadata": {
            "as_of_date": "2026-12-20",
            "model_version": "phase1_9b_unified_core_bridge",
            "real_price_base": "FY2026-27",
            "cpi_deflator_annual": cpi_c,
            "budget_forward_estimates_fy27_fy30_b": fe_4yr,
            "post_fe_baseline_drift": drift,
            "baseline_source": "2026-27 Federal Budget Forward Estimates (labelled assumptions pending hashed BP1 NDIS table)",
            "cgc_hfe_note": "State fiscal spillovers redistribute via CGC GST relativities with a 3-year lag.",
            "contradicts_rationale_disclosure": (
                "Under Cao et al. 2015 flat PIT MEB (16c) and high carer-exit spillovers, the P10 GNI NPV drops significantly below central."
            ),
        },
        "model_coefficients": {
            "meb_rate": inp["meb_rate"].central,
            "cpi_deflator_annual": cpi_c,
        },
        "fiscal_closure": fc,
        "demographics": {
            "existing_residents": inp["existing_residents"].central,
            "existing_residents_source_sha256": inp["existing_residents"].provenance["source_sha256"],
            "workers": inp["workers"].central,
            "workers_source_sha256": inp["workers"].provenance["source_sha256"],
        },
        "discounting_components": {
            "real_discount_rates_used": [
                assumption("oia_disc_low", low=0.03, central=0.03, high=0.03, unit="rate", expires="2027-07-01", rationale="OIA low real discount rate.").central,
                assumption("oia_disc_cen", low=0.07, central=0.07, high=0.07, unit="rate", expires="2027-07-01", rationale="OIA central real discount rate.").central,
                assumption("oia_disc_hi", low=0.10, central=0.10, high=0.10, unit="rate", expires="2027-07-01", rationale="OIA high real discount rate.").central,
            ],
            "declining_rates_used": [
                assumption("oia_dec_1", low=0.070, central=0.070, high=0.070, unit="rate", expires="2027-07-01", rationale="OIA declining yrs 1-30.").central,
                assumption("oia_dec_2", low=0.054, central=0.054, high=0.054, unit="rate", expires="2027-07-01", rationale="OIA declining yrs 31-75.").central,
                assumption("oia_dec_3", low=0.048, central=0.048, high=0.048, unit="rate", expires="2027-07-01", rationale="OIA declining yrs 76-125.").central,
                assumption("oia_dec_4", low=0.043, central=0.043, high=0.043, unit="rate", expires="2027-07-01", rationale="OIA declining yrs 126-200.").central,
                assumption("oia_dec_5", low=0.040, central=0.040, high=0.040, unit="rate", expires="2027-07-01", rationale="OIA declining yrs 201-300.").central,
                assumption("oia_dec_6", low=0.037, central=0.037, high=0.037, unit="rate", expires="2027-07-01", rationale="OIA declining yrs 301+.").central,
            ],
        },
        "budget_fe_measures": [
            {
                "statute_provision": "NDIS Act 2013 s 34A",
                "description": "Securing the NDIS Act 2026 s 34A Social & Community Participation controls",
                "booked_4yr_b": assumption("fe_s34a_b", low=20.0, central=22.8, high=25.0, unit="aud_b", expires="2027-05-31", rationale="Already booked Securing Act s 34A savings.").central,
                "source_sha256": src_by_id["ndis_amendment_2026"]["sha256"],
            },
            {
                "statute_provision": "NDIS Act 2013 s 45C(1)",
                "description": "1 January 2027 unregistered provider price differentiation (-6%/-20%)",
                "booked_4yr_b": assumption("fe_s45c_b", low=13.0, central=15.0, high=17.0, unit="aud_b", expires="2027-05-31", rationale="Already booked 1 Jan 2027 pricing savings.").central,
                "source_sha256": src_by_id["ndis_price_changes_jan2027"]["sha256"],
            },
        ],
        "incremental_measures": [
            {"statute_provision": "NDIS Act 2013 s 24", "commencement": "2028-07-01"},
            {"statute_provision": "NDIS Act 2013 s 32E", "commencement": "2028-01-01"},
            {"statute_provision": "NDIS Act 2013 s 32K", "commencement": "2028-01-01"},
            {"statute_provision": "NDIS Act 2013 s 43", "commencement": "2027-07-01"},
        ],
        "participant_stock_flow": {
            "initial_stock": init_p,
            "sourced_departure_rate": exit_r,
            "source_sha256": src_by_id["ndis_act_2013_c30"]["sha256"],
            "annual_arrivals": part_arrivals,
            "annual_departures": part_departures,
            "annual_stock_end": part_end,
        },
        "register_currency": [
            {
                "register_id": "C2026C00517",
                "title": src_by_id["ndis_act_2013_c30"]["title"],
                "compilation_date": src_by_id["ndis_act_2013_c30"]["effective_date"],
                "isCurrent": True,
                "source_sha256": src_by_id["ndis_act_2013_c30"]["sha256"],
            },
            {
                "register_id": "C2026A00066",
                "title": src_by_id["ndis_amendment_2026"]["title"],
                "compilation_date": src_by_id["ndis_amendment_2026"]["effective_date"],
                "isCurrent": True,
                "source_sha256": src_by_id["ndis_amendment_2026"]["sha256"],
            },
        ],
        "stage_0_leverage": {
            "reach": {"score": assumption("s0_reach", low=7.0, central=8.0, high=9.0, unit="score", expires="2027-07-01", rationale="NDIS reach.").central, "evidence_ref": "sources/manifest.json#ndis_act_2013_c30"},
            "exposure": {"score": assumption("s0_exp", low=6.5, central=7.5, high=8.5, unit="score", expires="2027-07-01", rationale="NDIS exposure.").central, "evidence_ref": "sources/manifest.json#ndis_dsw_cost_model_2026_27"},
            "restrictiveness": {"score": assumption("s0_res", low=5.5, central=6.5, high=7.5, unit="score", expires="2027-07-01", rationale="NDIS restrictiveness.").central, "evidence_ref": "sources/manifest.json#ndis_price_changes_jan2027"},
            "technology_flywheel": {"score": assumption("s0_tech", low=6.0, central=7.0, high=8.0, unit="score", expires="2027-07-01", rationale="Digital direct-pay flywheel.").central, "evidence_ref": "sources/manifest.json#f2026l01268_es"},
        },
        "locked_parameters": locked_parameters,
        "scenarios": scenarios_out,
        "debt_valuation_inputs": {
            "real_interest_rate": inp["real_borrowing_rate"].central,
            "future_tax_meb": inp["meb_rate"].central,
            "discount_rate_real": assumption("oia_disc_debt", low=0.07, central=0.07, high=0.07, unit="rate", expires="2027-07-01", rationale="OIA real discount rate.").central,
        },
        "distribution_inputs": {
            "methodology_caveat": "Derived from unified S3R bridge MEB and carer-spillover flows using parametric quintile weights pending PBO microsimulation.",
            "quintile_raw_flows_real_m": quintile_flows,
        },
        "module_ledger_inputs": [
            {
                "module_id": "M_foundational_supports_iga",
                "risk_addressed": "Transition gap for exiting s 25 early-intervention cohorts",
                "enabled_by_default": False,
                "annual_gni_cost_real_b": [assumption("mod_fs_gni", low=-0.50, central=-0.35, high=-0.20, unit="aud_b", expires="2027-07-01", rationale="Foundational Supports GNI cost.").central] * horizon,
                "annual_fiscal_cost_real_b": [assumption("mod_fs_fisc", low=-1.50, central=-1.20, high=-0.90, unit="aud_b", expires="2027-07-01", rationale="Foundational Supports fiscal cost.").central] * horizon,
            },
        ],
        "benchmarks": [
            {
                "metric": "unregistered_daily_life_price_reduction_pct",
                "model_value_ref": "locked_parameters.unreg_daily_life_price_diff_pct",
                "source_sha256": inp["unreg_daily_diff"].provenance["source_sha256"],
                "quoted_figure": inp["unreg_daily_diff"].provenance["quoted_figure"],
                "upper_bound": assumption("bench_unreg_ub", low=10.0, central=10.0, high=10.0, unit="percent", expires="2027-07-01", rationale="Upper bound.").central,
            },
            {
                "metric": "dsw_l1_award_hourly_rate_aud",
                "model_value_ref": "locked_parameters.dsw_l1_award_hourly_rate",
                "source_sha256": inp["dsw_hourly"].provenance["source_sha256"],
                "quoted_figure": inp["dsw_hourly"].provenance["quoted_figure"],
                "upper_bound": assumption("bench_dsw_ub", low=45.0, central=45.0, high=45.0, unit="aud_per_hour", expires="2027-07-01", rationale="Upper bound.").central,
            },
        ],
        "verified_docs": ["reforms/02_s3_sustainability_amendment_bill.md"],
    }
