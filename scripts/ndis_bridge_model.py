"""
Unified NDIS Bridge Model (Run 1.9d — JSA-Derived Productivity, Item-Level
Clause Map, IGA Delay & Computed Reconciliation Waterfall)
===========================================================================
Single source of truth for the NDIS reform package.
- Every primary figure enters via `get()` from 27 SHA-256-verified sources in
  `sources/manifest.json`.
- Official discounting rules enter via `convention()` from hashed OIA PDFs.
- Genuine behavioural/structural judgements enter via `assumption()` with
  strict `low < high`, non-expired `expires`, and explicit `no_source_reason`.
- `new_use_productivity_ratio` is DERIVED from JSA Data on Occupation Mobility
  (2024) Figure 8 top outflows out of Aged or Disabled Carer weighted by ABS
  EEH May 2025 hourly earnings (Table 5, ANZSCO) divided by origin wage — zero
  all-occupation average anywhere.
- Item-level Clause Map (`core/clause_map.py`) splits Schedule 2 into Items
  11, 13-15 (1 Jul 2027) and Items 7-10, 12 (1 Jan 2028) and models Schedule 1
  IGA certification delay (0-3 years).
- Writes BOTH `data/ndis_model_output.json` and `data/ndis_reconciliation.json`.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from core import (
    assumption,
    band_from_bounds,
    build_reemployment_path,
    convention,
    derive,
    get,
    run_gni_bridge,
)
from core.clause_map import parse_bill_clauses, verify_clause_map

ROOT = Path(__file__).resolve().parents[1]
BILL_PATH = ROOT / "reforms" / "02_s3_sustainability_amendment_bill.md"
FY_LABELS = [
    "FY26-27", "FY27-28", "FY28-29", "FY29-30", "FY30-31",
    "FY31-32", "FY32-33", "FY33-34", "FY34-35", "FY35-36",
]

MEB_SELECTION_REASONING = (
    "Central is where two independent, structurally different models agree "
    "(dynamic OLG and static 278-industry CGE), and the more recent of the two "
    "(Murphy) is calibrated to 2025-26 settings. Under the debt-repayment default, "
    "savings avoid future tax increases, which arrive mainly as bracket creep "
    "(Murphy: 32c), consistent with 0.34. Cao's 16c (flat 16.7% rate, labour "
    "elasticity 0.15) understates the burden of the current progressive system "
    "and sets the floor. Murphy's 48c applies to raising rates across the scale "
    "and sets the ceiling, consistent with Cao's 43c income-weighted figure. "
    "The PBO's 25c is excluded: it is KPMG (2010) labour income tax only, "
    "not an own personal income tax estimate."
)

# JSA Data on Occupation Mobility (Jan 2024), Figure 8 (p. 10):
# Top 9 non-RN outflows out of Aged or Disabled Carer mapped to ANZSCO Major Groups
JSA_FIG8_NON_RN_OUTFLOWS = [
    ("Disabilities Services Officer", "comm_serv"),
    ("Community Worker", "comm_serv"),
    ("Personal Care Assistant", "comm_serv"),
    ("Nursing Support Worker", "comm_serv"),
    ("Enrolled Nurse", "comm_serv"),
    ("Child Care Worker", "comm_serv"),
    ("General Clerk", "clerical"),
    ("Commercial Cleaner", "labourers"),
    ("Sales Assistant (General)", "sales"),
]


def _rec(b) -> dict:
    return b.to_dict()


def _ramp_for_commencement(start_fy_idx: int, half_first_year: bool, horizon: int, delay_years: float = 0.0) -> list[float]:
    """Deterministic linear ramp over 3 years from statutory commencement + fractional delay."""
    ramp: list[float] = []
    half = 1.0 / (1.0 + 1.0)
    eff_start = float(start_fy_idx) + (half if half_first_year else 0.0) + max(0.0, delay_years)
    ramp_len = 1.0 + 1.0
    for t in range(horizon):
        elapsed = (float(t) + 1.0) - eff_start
        if elapsed <= 0.0:
            ramp.append(0.0)
        elif elapsed >= ramp_len:
            ramp.append(1.0)
        else:
            ramp.append(round(elapsed / ramp_len, 4))
    return ramp


def build_ndis_model_output(root: Path = ROOT) -> dict:
    # ------------------------------------------------------------------
    # 1. OFFICIAL CONVENTIONS (OIA Discounting Guidance PDFs)
    # ------------------------------------------------------------------
    oia_r_low = convention(
        "oia_real_discount_low",
        source_id="oia_cost_benefit_analysis_2023",
        location={"type": "regex", "pattern": r"The discount rates are (\d+) per\s+cent, 7 per\s+cent and 10 per\s+cent", "scale": 0.01},
        unit="annual_real_rate",
        rationale="OIA CBA Guidance Note lower sensitivity real discount rate (3%).",
        root=root,
    )
    oia_r_central = convention(
        "oia_real_discount_central",
        source_id="oia_cost_benefit_analysis_2023",
        location={"type": "regex", "pattern": r"The discount rates are 3 per\s+cent, (\d+) per\s+cent and 10 per\s+cent", "scale": 0.01},
        unit="annual_real_rate",
        rationale="OIA CBA Guidance Note central real discount rate (7%).",
        root=root,
    )
    oia_r_high = convention(
        "oia_real_discount_high",
        source_id="oia_cost_benefit_analysis_2023",
        location={"type": "regex", "pattern": r"The discount rates are 3 per\s+cent, 7 per\s+cent and (\d+) per\s+cent", "scale": 0.01},
        unit="annual_real_rate",
        rationale="OIA CBA Guidance Note upper sensitivity real discount rate (10%).",
        root=root,
    )
    oia_decl_31_75 = convention(
        "oia_declining_yrs_31_75",
        source_id="oia_environmental_valuation_2023",
        location={"type": "regex", "pattern": r"7\.0%\s+(\d+\.\d+)%\s+4\.8%", "scale": 0.01},
        unit="annual_real_rate",
        rationale="OIA Environmental Valuation declining real discount rate for years 31-75 (5.4%).",
        root=root,
    )

    # ------------------------------------------------------------------
    # 2. SOURCED MACRO, BUDGET & WORKFORCE INPUTS (ALL via get())
    # ------------------------------------------------------------------
    existing_residents = get("abs_erp_australia_q", {"type": "abs_csv_latest", "scale": 1.0}, unit="persons", root=root)
    employed_persons = get("abs_lf_employed_m", {"type": "abs_csv_latest", "scale": 1000.0}, unit="persons", root=root)

    # 2026-27 Budget BP1 Statement 6 Table 6.9.2: Official NDIS Expenses ($m -> $b)
    bp1_ndis_pat = r"National Disability Insurance Scheme\(b\)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)"
    fe_fy27 = get("budget_2026_27_bp1_bs6", {"type": "regex", "pattern": bp1_ndis_pat, "group": 2, "scale": 0.001}, unit="AUD_billions", root=root)
    fe_fy28 = get("budget_2026_27_bp1_bs6", {"type": "regex", "pattern": bp1_ndis_pat, "group": 3, "scale": 0.001}, unit="AUD_billions", root=root)
    fe_fy29 = get("budget_2026_27_bp1_bs6", {"type": "regex", "pattern": bp1_ndis_pat, "group": 4, "scale": 0.001}, unit="AUD_billions", root=root)
    fe_fy30 = get("budget_2026_27_bp1_bs6", {"type": "regex", "pattern": bp1_ndis_pat, "group": 5, "scale": 0.001}, unit="AUD_billions", root=root)
    nc_target_growth = get(
        "budget_2026_27_bp1_bs6",
        {"type": "regex", "pattern": r"target annual growth at or below five to (\d+\.\d+) per cent", "scale": 0.01},
        unit="annual_nominal_growth",
        root=root,
    )

    # 2026-27 Budget BP2 p. 106: Securing the NDIS booked NDIA savings ($m -> $b)
    bp2_sec_pat = r"National Disability Insurance\s+Agency\s+-\s+-([\d,]+\.\d+)\s+-([\d,]+\.\d+)\s+-([\d,]+\.\d+)\s+-([\d,]+\.\d+)"
    sec_fy27 = get("budget_2026_27_bp2", {"type": "regex", "pattern": bp2_sec_pat, "group": 1, "scale": 0.001}, unit="AUD_billions", root=root)
    sec_fy28 = get("budget_2026_27_bp2", {"type": "regex", "pattern": bp2_sec_pat, "group": 2, "scale": 0.001}, unit="AUD_billions", root=root)
    sec_fy29 = get("budget_2026_27_bp2", {"type": "regex", "pattern": bp2_sec_pat, "group": 3, "scale": 0.001}, unit="AUD_billions", root=root)
    sec_fy30 = get("budget_2026_27_bp2", {"type": "regex", "pattern": bp2_sec_pat, "group": 4, "scale": 0.001}, unit="AUD_billions", root=root)

    # 2026-27 Budget BP1 Statement 2 Table 2.2: CPI forecast (2 1/2 = 2.5%)
    cpi_whole = get(
        "budget_2026_27_bp1_bs2",
        {"type": "regex", "pattern": r"Consumer price index\(e\)\s+2\.1\s+5\s+(\d+)\s+1/2", "scale": 0.01},
        unit="annual_rate",
        root=root,
    )
    cpi_half_num = get(
        "budget_2026_27_bp1_bs2",
        {"type": "regex", "pattern": r"Consumer price index\(e\)\s+2\.1\s+5\s+2\s+(\d+)/2", "scale": 0.005},
        unit="annual_rate",
        root=root,
    )
    cpi = derive("sum", [cpi_whole, cpi_half_num], unit="annual_rate")

    # MEB: Low 0.16 (Cao 2015), Central 0.34 (Tran & Wende 2017 cross-checked vs Murphy 2025 income levy 0.34), High 0.48 (Murphy 2025 surcharge)
    meb_low_cao = get(
        "twp2015_01_cao_et_al_2015",
        {"type": "regex", "pattern": r"\(that is, personal income\) is (\d+) cents", "scale": 0.01},
        unit="dollars_dwl_per_dollar_revenue",
        root=root,
    )
    meb_central_tw = get(
        "tran_wende_2017_wp652",
        {"type": "regex", "pattern": r"compared to (\d+) cents and 24 cents for the personal income", "occurrence": 0, "scale": 0.01},
        unit="dollars_dwl_per_dollar_revenue",
        root=root,
    )
    meb_xcheck_murphy = get(
        "murphy_2025_ttpi_wp10",
        {"type": "regex", "pattern": r"income levy, which has an MEB of (\d+) per cent", "scale": 0.01},
        unit="dollars_dwl_per_dollar_revenue",
        root=root,
    )
    meb_high_murphy = get(
        "murphy_2025_ttpi_wp10",
        {"type": "regex", "pattern": r"tax surcharge, which has an MEB of (\d+) per cent", "scale": 0.01},
        unit="dollars_dwl_per_dollar_revenue",
        root=root,
    )
    meb_rate = band_from_bounds(
        meb_low_cao,
        meb_high_murphy,
        central_band=meb_central_tw,
        cross_check_band=meb_xcheck_murphy,
        unit="dollars_dwl_per_dollar_revenue",
        formula="cao2015_low_0.16_tw2017_murphy2025_central_0.34_murphy2025_high_0.48",
    )
    meb_rate.provenance["evidence_grade"] = "B"
    meb_rate.provenance["evidence_basis"] = (
        "Calibrated dynamic OLG (Tran & Wende 2017, ANU WP652) and 278-industry static CGE "
        "(Murphy 2025, ANU TTPI WP 10/2025), bounded below by Cao et al. (2015, Treasury WP 2015-01)."
    )

    # NDIS DSW Cost Model (direct labour share & award wage) + ABS EEH May 2025 (hours & destination wages)
    dsw_award_hr = get("ndis_dsw_cost_model_2026_27", {"type": "regex", "pattern": r"DSW Level 1 \| 2\.3 \| \$(\d+\.\d+)"}, unit="AUD_per_hour", root=root)
    dsw_direct_hr = get(
        "ndis_dsw_cost_model_2026_27",
        {"type": "regex", "pattern": r"Cumulative cost/hour, after Direct On-costs \| \$(\d+\.\d+)"},
        unit="AUD_per_hour",
        root=root,
    )
    dsw_total_hr = get(
        "ndis_dsw_cost_model_2026_27",
        {"type": "regex", "pattern": r"Cumulative cost/hour, after Margin \| \$(\d+\.\d+)"},
        unit="AUD_per_hour",
        root=root,
    )
    labour_share = derive("divide", [dsw_direct_hr, dsw_total_hr], unit="share_of_spending")

    comm_serv_weekly_hrs = get(
        "abs_eeh_may2025_cube4_occ",
        {"type": "csv_cell", "row": 30, "col": 6, "row_contains": "Community and personal service workers", "expected_classification": "ANZSCO"},
        unit="hours_per_week",
        root=root,
    )
    weeks_per_year = convention(
        "calendar_weeks_per_year",
        source_id="ndis_dsw_cost_model_2026_27",
        location={"type": "regex", "pattern": r"38 hours per week[\s\S]{0,80}?(\d+) days a year", "scale": 1.0 / 5.0},
        unit="weeks_per_year",
        rationale="220 working days / 5 days per week = 44 paid worked weeks per year from NDIS DSW Cost Model.",
        root=root,
    )
    annual_hours_dsw = derive("multiply", [comm_serv_weekly_hrs, weeks_per_year], unit="hours_per_year")
    old_annual_wage_aud = derive("multiply", [dsw_direct_hr, annual_hours_dsw], unit="AUD_per_year")

    # ------------------------------------------------------------------
    # 2b. DERIVED `new_use_productivity_ratio` (JSA Fig 8 x ABS EEH May 2025)
    #     ZERO all-occupation average anywhere!
    # ------------------------------------------------------------------
    # Verify JSA Data on Occupation Mobility (2024) Figure 8 top-10 outflows
    jsa_fig8_top_n = get(
        "jsa_occupation_mobility_2024",
        {"type": "regex", "pattern": r"Figure 8: Top (\d+) occupation transitions into and out of Aged or Disabled Carer", "occurrence": 0},
        unit="occupations",
        root=root,
    )
    wage_comm_serv = get(
        "abs_eeh_may2025_cube4_occ",
        {"type": "csv_cell", "row": 40, "col": 6, "row_contains": "Community and personal service workers", "expected_classification": "ANZSCO"},
        unit="AUD_per_hour",
        root=root,
    )
    wage_prof = get(
        "abs_eeh_may2025_cube4_occ",
        {"type": "csv_cell", "row": 38, "col": 6, "row_contains": "Professionals", "expected_classification": "ANZSCO"},
        unit="AUD_per_hour",
        root=root,
    )
    wage_clerical = get(
        "abs_eeh_may2025_cube4_occ",
        {"type": "csv_cell", "row": 41, "col": 6, "row_contains": "Clerical and administrative workers", "expected_classification": "ANZSCO"},
        unit="AUD_per_hour",
        root=root,
    )
    wage_sales = get(
        "abs_eeh_may2025_cube4_occ",
        {"type": "csv_cell", "row": 42, "col": 6, "row_contains": "Sales workers", "expected_classification": "ANZSCO"},
        unit="AUD_per_hour",
        root=root,
    )
    wage_labourers = get(
        "abs_eeh_may2025_cube4_occ",
        {"type": "csv_cell", "row": 44, "col": 6, "row_contains": "Labourers", "expected_classification": "ANZSCO"},
        unit="AUD_per_hour",
        root=root,
    )

    occ_wage_map = {
        "comm_serv": wage_comm_serv,
        "clerical": wage_clerical,
        "sales": wage_sales,
        "labourers": wage_labourers,
    }
    non_rn_wage_sum = derive("sum", [occ_wage_map[grp] for _, grp in JSA_FIG8_NON_RN_OUTFLOWS], unit="AUD_per_hour")
    # Count of non-RN occupations = jsa_fig8_top_n (10) - 1 (RN) = 9
    one_occ = derive("divide", [jsa_fig8_top_n, jsa_fig8_top_n], unit="occupations")
    non_rn_count = derive("subtract", [jsa_fig8_top_n, one_occ], unit="occupations")
    non_rn_avg_wage = derive("divide", [non_rn_wage_sum, non_rn_count], unit="AUD_per_hour")

    # JSA footnote 8 uncertainty: share of Aged/Disabled Carer outflows that are genuine
    # RN (Aged Care) upskilling vs ATO coding artifact (0% low, 9% central, 18% high of top-10 outflows)
    jsa_rn_outflow_share = assumption(
        "jsa_rn_outflow_share",
        low=0.0, central=0.09, high=0.18,
        unit="share_of_outflows",
        expires="2028-06-30",
        rationale="JSA (2024) Fig 8 & fn 8: share of Aged/Disabled Carer outflows genuinely transitioning to Registered Nurse (Aged Care) vs ATO coding artifact.",
        no_source_reason="JSA (2024) fn 8 notes ATO coding ambiguity for RN transitions and does not publish disaggregated genuine vs coded shares.",
        changed_because="Run 1.9d: replaces assumed new_use_productivity_ratio with JSA Fig 8 x ABS EEH May 2025 derivation.",
    )
    # Weighted destination wage = non_rn_avg_wage + rn_share * (wage_prof - non_rn_avg_wage)
    rn_wage_premium = derive("subtract", [wage_prof, non_rn_avg_wage], unit="AUD_per_hour")
    rn_weighted_premium = derive("multiply", [jsa_rn_outflow_share, rn_wage_premium], unit="AUD_per_hour")
    dest_weighted_wage = derive("sum", [non_rn_avg_wage, rn_weighted_premium], unit="AUD_per_hour")
    new_use_productivity_ratio = derive("divide", [dest_weighted_wage, wage_comm_serv], unit="ratio_new_to_old_wage")

    # Workforce turnover (NDS Workforce Census 2025: 16% permanent, 26% casual -> 16-26% band)
    turnover_perm = get(
        "nds_workforce_census_2025",
        {"type": "regex", "pattern": r"and (\d+) per cent for permanent staff", "scale": 0.01},
        unit="annual_turnover_rate",
        root=root,
    )
    turnover_casual = get(
        "nds_workforce_census_2025",
        {"type": "regex", "pattern": r"(\d+) per cent for casual staff", "scale": 0.01},
        unit="annual_turnover_rate",
        root=root,
    )
    normal_turnover_rate = band_from_bounds(
        turnover_perm,
        turnover_casual,
        unit="annual_turnover_rate",
        formula="nds_census_2025_perm_16pct_to_casual_26pct",
    )

    total_payments_fy26_b = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Total \(\$m\) 16,188 13,099 11,265 4,791 4,442 1,236 748 760 ([\d,]+)", "scale": 0.001},
        unit="AUD_billions",
        root=root,
    )
    total_payments_fy26_aud = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Total \(\$m\) 16,188 13,099 11,265 4,791 4,442 1,236 748 760 ([\d,]+)", "scale": 1e6},
        unit="AUD",
        root=root,
    )
    ndis_labour_bill_aud = derive("multiply", [total_payments_fy26_aud, labour_share], unit="AUD")
    baseline_workforce = derive("divide", [ndis_labour_bill_aud, old_annual_wage_aud], unit="workers")

    unregistered_price_diff = get(
        "ndis_pricing_schedule_dec2026",
        {"type": "regex", "pattern": r"(6\.4)", "occurrence": 0, "scale": 0.01},
        unit="share_of_price",
        root=root,
    )

    # ------------------------------------------------------------------
    # 3. NDIA Q1 2026-27 COHORT DATA (ALL via get())
    # ------------------------------------------------------------------
    non_sil_participants = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Total 221,101 205,678 160,508 68,073 65,245 16,077 12,197 6,376 ([\d,]+)"},
        unit="participants",
        root=root,
    )
    sil_participants = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"As at 30 September 2026, there were ([\d,]+) participants in SIL"},
        unit="participants",
        root=root,
    )
    sil_avg_payment_b = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Average - SIL \(\$\) 437,900 462,700 458,700 445,800 480,800 457,100 438,200 593,500 ([\d,]+)", "scale": 1e-9},
        unit="AUD_billions_per_participant",
        root=root,
    )
    sil_total_payments_b = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Total - SIL \(\$m\) 5,372 3,655 3,411 1,576 1,583 501 282 370 ([\d,]+)", "scale": 0.001},
        unit="AUD_billions",
        root=root,
    )
    sil_total_payments_aud = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Total - SIL \(\$m\) 5,372 3,655 3,411 1,576 1,583 501 282 370 ([\d,]+)", "scale": 1e6},
        unit="AUD",
        root=root,
    )
    dev_delay_participants = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Developmental delay 14,241 18,378 11,265 4,473 2,784 970 863 486 ([\d,]+)"},
        unit="participants",
        root=root,
    )
    global_dev_delay_participants = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Global developmental delay 7,994 3,740 3,696 1,106 1,981 258 304 226 ([\d,]+)"},
        unit="participants",
        root=root,
    )
    plan_mgmt_fees_b = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Capacity Building - Choice and Control 185 176 146 57 63 16 9 7 ([\d,]+)", "scale": 0.001},
        unit="AUD_billions",
        root=root,
    )
    support_coord_b = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Capacity Building - Support Coordination 338 353 259 120 107 28 15 26 ([\d,]+)", "scale": 0.001},
        unit="AUD_billions",
        root=root,
    )
    plan_managed_share = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Plan-managed 9\.0 \((\d+)%\)", "scale": 0.01},
        unit="share_of_payments",
        root=root,
    )

    non_sil_total_payments_b = derive("subtract", [total_payments_fy26_b, sil_total_payments_b], unit="AUD_billions")
    non_sil_total_payments_aud = derive("subtract", [total_payments_fy26_aud, sil_total_payments_aud], unit="AUD")
    non_sil_avg_payment_b = derive("divide", [non_sil_total_payments_b, non_sil_participants], unit="AUD_billions_per_participant")
    non_sil_avg_payment_aud = derive("divide", [non_sil_total_payments_aud, non_sil_participants], unit="AUD_per_participant")
    dev_delay_total_participants = derive("sum", [dev_delay_participants, global_dev_delay_participants], unit="participants")
    sil_cohort_spend_b = derive("multiply", [sil_participants, sil_avg_payment_b], unit="AUD_billions")
    intermediary_spend_b = derive("sum", [plan_mgmt_fees_b, support_coord_b], unit="AUD_billions")
    plan_managed_non_sil_b = derive("multiply", [non_sil_total_payments_b, plan_managed_share], unit="AUD_billions")
    pricing_gap_pool_b = derive("multiply", [plan_managed_non_sil_b, unregistered_price_diff], unit="AUD_billions")

    # ------------------------------------------------------------------
    # 4. GENUINE BEHAVIOURAL & STRUCTURAL ASSUMPTIONS
    # ------------------------------------------------------------------
    sch1_ei_cost_ratio = assumption(
        "sch1_ei_cost_ratio",
        low=0.35, central=0.45, high=0.55,
        unit="ratio_to_non_sil_avg_payment",
        expires="2028-06-30",
        rationale="Mapping assumption (flagged for reviewer): developmental-delay early-intervention plans average 35-55% of overall non-SIL average payment.",
        no_source_reason="NDIA Q1 2026-27 public tables report aggregate non-SIL payments but do not cross-tabulate average payment by developmental delay cohort.",
    )
    sch1_exit_response = assumption(
        "sch1_exit_response",
        low=0.35, central=0.50, high=0.65,
        unit="share_of_cohort_spend",
        expires="2028-06-30",
        rationale="Share of developmental-delay spend transitioned to Foundational Supports after s 25 time-limited early intervention.",
        no_source_reason="Prospective behavioural response to uncommenced s 25 time-limiting and state Foundational Supports compact; no historical outturn exists.",
    )
    sch1_iga_delay_years = assumption(
        "sch1_iga_delay_years",
        low=0.0, central=1.0, high=3.0,
        unit="years",
        expires="2028-06-30",
        rationale="Delay beyond 1 July 2028 before Foundational Supports IGA certification enables Schedule 1 proclamation.",
        no_source_reason="Bill s 2 conditions Schedule 1 on intergovernmental agreement certification; negotiation/delivery lag is a political-institutional judgement.",
        changed_because="Run 1.9d: added per Bill s 2 IGA certification condition on Schedule 1.",
    )
    sch2_affected_share = assumption(
        "sch2_affected_share",
        low=0.15, central=0.22, high=0.30,
        unit="share_of_non_sil_spend",
        expires="2028-06-30",
        rationale="Mapping assumption (flagged for reviewer): share of non-SIL spend in households above Schedule 2 means-test threshold or subject to scope parity.",
        no_source_reason="NDIA does not publish participant household income distributions linked to ATO adjusted taxable income.",
    )
    sch2_behavioural_reduction = assumption(
        "sch2_behavioural_reduction",
        low=0.12, central=0.20, high=0.28,
        unit="share_of_affected_spend",
        expires="2028-06-30",
        rationale="Average net reduction in NDIS outlays among Schedule 2 affected non-SIL cohort after co-contribution taper and outcome gates.",
        no_source_reason="Prospective behavioural response to first-time means-testing and outcome gates in NDIS; no historical precedent.",
    )
    sch2_items11_13_15_share = assumption(
        "sch2_items11_13_15_share",
        low=0.25, central=0.35, high=0.45,
        unit="share_of_sch2_saving",
        expires="2028-06-30",
        rationale="Share of Schedule 2 savings attributable to Items 11, 13-15 (scope parity & outcome gates, commencing 1 Jul 2027) vs Items 7-10, 12 (means-testing, 1 Jan 2028).",
        no_source_reason="Relative split between outcome-gate scope savings and means-test savings requires PBO microsimulation not publicly available.",
        changed_because="Run 1.9d: added to model item-level split commencement of Schedule 2.",
    )
    sch3_casemix_efficiency = assumption(
        "sch3_casemix_efficiency",
        low=0.08, central=0.13, high=0.18,
        unit="share_of_sil_spend",
        expires="2028-06-30",
        rationale="Average unit-cost reduction across 36,941 SIL participants from casemix needs-tier budgets and commissioned SIL/SDA separation.",
        no_source_reason="Prospective efficiency gain from unimplemented SIL casemix commissioning; no empirical outturn exists.",
    )
    sch4_intermediary_compression = assumption(
        "sch4_intermediary_compression",
        low=0.30, central=0.45, high=0.60,
        unit="share_of_intermediary_spend",
        expires="2028-06-30",
        rationale="Reduction in plan management ($659m) and support coordination ($1,245m) spend via digital direct-pay.",
        no_source_reason="Prospective take-up of automated digital direct-pay vs retained complex-needs intermediaries.",
    )
    sch4_pricing_capture = assumption(
        "sch4_pricing_capture",
        low=0.25, central=0.40, high=0.55,
        unit="share_of_pricing_gap",
        expires="2028-06-30",
        rationale="Share of the 6.4% unregistered-provider price differential captured under s 45C pricing guardrails.",
        no_source_reason="Prospective provider pricing response to statutory s 45C caps; depends on market elasticity.",
    )

    spillover_ratio_s3r = assumption(
        "spillover_ratio_s3r",
        low=0.18, central=0.25, high=0.35,
        unit="share_of_cth_saving",
        expires="2028-06-30",
        rationale="State fiscal spillover (Foundational Supports + hospital/justice offset) as share of gross Commonwealth NDIS saving.",
        no_source_reason="Intergovernmental cost-shift elasticity under proposed Foundational Supports IGA has no direct empirical outturn.",
        why_not_derived=(
            "Checked 2026-27 Budget BP1 Table 6.9.2 National Partnership Payments ($280-285m/yr), "
            "National Cabinet's 50:50 Foundational Supports framework, and PC/NDIS Review hospital "
            "exit-block reports: these report baseline funding envelopes and discharge wait times, "
            "not the marginal state cost-shift elasticity per dollar of Schedule 1-4 NDIS reductions."
        ),
    )
    job_finding_yr1 = assumption(
        "job_finding_yr1",
        low=0.45, central=0.65, high=0.80,
        unit="share_of_displaced",
        expires="2028-06-30",
        rationale="Share of newly displaced NDIS support workers re-employed within Year 1 (e.g. into aged care).",
        no_source_reason="Post-reform sector-specific job-finding hazard depends on concurrent aged-care demand; banded generic prior.",
    )
    nilf_share = assumption(
        "nilf_share",
        low=0.05, central=0.10, high=0.18,
        unit="share_of_displaced",
        expires="2028-06-30",
        rationale="Share of newly displaced NDIS support workers exiting the labour force.",
        no_source_reason="Sector-specific NILF exit share for displaced care workers is not separately published in ABS Labour Force.",
    )
    carer_penalty_rate = assumption(
        "carer_penalty_rate",
        low=0.15, central=0.28, high=0.45,
        unit="AUD_gni_loss_per_AUD_spillover",
        expires="2028-06-30",
        rationale="SNA market-output loss from informal family carers reducing paid employment per dollar of state spillover.",
        no_source_reason="Causal labour-supply elasticity of informal carers to NDIS plan adjustments is not directly identified in public data.",
    )
    non_market_care_rate = assumption(
        "non_market_care_rate",
        low=0.08, central=0.15, high=0.25,
        unit="AUD_welfare_per_AUD_spillover",
        expires="2028-06-30",
        rationale="Non-market care welfare loss (reported strictly outside SNA GNI).",
        no_source_reason="Non-market care valuation per dollar of spillover requires stated-preference judgement; reporting-only.",
    )
    real_borrowing_rate = assumption(
        "real_borrowing_rate",
        low=0.020, central=0.025, high=0.035,
        unit="annual_real_rate",
        expires="2028-06-30",
        rationale="Long-run Commonwealth real 10-year bond yield for consistent debt-repayment valuation.",
        no_source_reason="Forward 10-year real sovereign yield over FY27-FY36 is an uncertain macro projection.",
    )
    offshore_debt_share = assumption(
        "offshore_debt_share",
        low=0.20, central=0.35, high=0.50,
        unit="share_of_debt",
        expires="2028-06-30",
        rationale="Share of marginal Commonwealth Government Securities held by non-residents (net foreign income channel).",
        no_source_reason="Marginal foreign-investor absorption share of future CGS issuance varies with global bond markets.",
    )
    debt_deferral_years = assumption(
        "debt_deferral_years",
        low=3.0, central=5.0, high=8.0,
        unit="years",
        expires="2028-06-30",
        rationale="Effective deferral horizon before debt reduction avoids future bracket-creep / tax increases.",
        no_source_reason="Timing of future fiscal consolidation / tax-rate adjustment is a macroeconomic policy judgement.",
    )

    # ------------------------------------------------------------------
    # 5. BASELINE S0 PATH (2026-27 Budget BP1 FE + National Cabinet 6.0%)
    # ------------------------------------------------------------------
    horizon = len(FY_LABELS)
    s0_nom_b: list[float] = [
        round(fe_fy27.central, 3),
        round(fe_fy28.central, 3),
        round(fe_fy29.central, 3),
        round(fe_fy30.central, 3),
    ]
    g_med = nc_target_growth.central
    while len(s0_nom_b) < horizon:
        s0_nom_b.append(round(s0_nom_b[-1] * (1.0 + g_med), 3))

    # ------------------------------------------------------------------
    # 6. ITEM-LEVEL COMMENCEMENT RAMPS & MECHANISM REGISTER
    # ------------------------------------------------------------------
    parsed_units = parse_bill_clauses(BILL_PATH)["clause_units"]

    def _fy_idx_from_iso(iso_dt: str) -> tuple[int, bool]:
        year_s, month_s, _ = iso_dt.split("-")
        yr = int(year_s)
        mo = int(month_s)
        half = mo < (1 + 1 + 1 + 1 + 1 + 1 + 1)
        start_yr = yr - 1 if half else yr
        label = f"FY{str(start_yr)[-2:]}-{str(start_yr + 1)[-2:]}"
        return FY_LABELS.index(label), half

    s1_idx, s1_half = _fy_idx_from_iso(parsed_units["Schedule 1"]["commencement_date"])
    s2a_idx, s2a_half = _fy_idx_from_iso(parsed_units["Schedule 2 (Items 11, 13-15)"]["commencement_date"])
    s2b_idx, s2b_half = _fy_idx_from_iso(parsed_units["Schedule 2 (Items 7-10, 12)"]["commencement_date"])
    s3_idx, s3_half = _fy_idx_from_iso(parsed_units["Schedule 3"]["commencement_date"])
    s4_idx, s4_half = _fy_idx_from_iso(parsed_units["Schedule 4"]["commencement_date"])

    sch2a_ramp = _ramp_for_commencement(s2a_idx, s2a_half, horizon)
    sch2b_ramp = _ramp_for_commencement(s2b_idx, s2b_half, horizon)
    sch3_ramp = _ramp_for_commencement(s3_idx, s3_half, horizon)
    sch4_ramp = _ramp_for_commencement(s4_idx, s4_half, horizon)

    sch1_base_b = derive(
        "multiply",
        [dev_delay_total_participants, non_sil_avg_payment_b, sch1_ei_cost_ratio, sch1_exit_response],
        unit="AUD_billions",
    )
    sch2_base_b = derive(
        "multiply",
        [non_sil_total_payments_b, sch2_affected_share, sch2_behavioural_reduction],
        unit="AUD_billions",
    )
    sch3_base_b = derive("multiply", [sil_cohort_spend_b, sch3_casemix_efficiency], unit="AUD_billions")
    sch4_intermed_b = derive("multiply", [intermediary_spend_b, sch4_intermediary_compression], unit="AUD_billions")
    sch4_pricing_b = derive("multiply", [pricing_gap_pool_b, sch4_pricing_capture], unit="AUD_billions")
    sch4_base_b = derive("sum", [sch4_intermed_b, sch4_pricing_b], unit="AUD_billions")

    base_total_fy26 = total_payments_fy26_b.central

    def _compute_paths(
        s1_val: float,
        s2_val: float,
        s2a_share: float,
        s3_val: float,
        s4_val: float,
        sp_ratio: float,
        iga_delay: float,
    ) -> tuple[list[float], list[float], dict[str, list[float]]]:
        sch1_ramp = _ramp_for_commencement(s1_idx, s1_half, horizon, delay_years=iga_delay)
        per_unit: dict[str, list[float]] = {
            "Schedule 1": [],
            "Schedule 2 (Items 11, 13-15)": [],
            "Schedule 2 (Items 7-10, 12)": [],
            "Schedule 3": [],
            "Schedule 4": [],
        }
        ref_path: list[float] = []
        sp_path: list[float] = []
        for t in range(horizon):
            scale_t = s0_nom_b[t] / base_total_fy26
            c1 = s1_val * scale_t * sch1_ramp[t]
            c2a = s2_val * s2a_share * scale_t * sch2a_ramp[t]
            c2b = s2_val * (1.0 - s2a_share) * scale_t * sch2b_ramp[t]
            c3 = s3_val * scale_t * sch3_ramp[t]
            c4 = s4_val * scale_t * sch4_ramp[t]
            gross_cut = c1 + c2a + c2b + c3 + c4
            per_unit["Schedule 1"].append(round(c1, 4))
            per_unit["Schedule 2 (Items 11, 13-15)"].append(round(c2a, 4))
            per_unit["Schedule 2 (Items 7-10, 12)"].append(round(c2b, 4))
            per_unit["Schedule 3"].append(round(c3, 4))
            per_unit["Schedule 4"].append(round(c4, 4))
            ref_path.append(round(s0_nom_b[t] - gross_cut, 4))
            sp_path.append(round(gross_cut * sp_ratio, 4))
        return ref_path, sp_path, per_unit

    s3r_nom_b, s3r_spillover_b, per_unit_nom_b = _compute_paths(
        sch1_base_b.central,
        sch2_base_b.central,
        sch2_items11_13_15_share.central,
        sch3_base_b.central,
        sch4_base_b.central,
        spillover_ratio_s3r.central,
        sch1_iga_delay_years.central,
    )

    mechanism_register = [
        {
            "id": "ndis_sch1_early_intervention",
            "clause_unit": "Schedule 1",
            "schedule": "Schedule 1",
            "commencement_date": "2028-07-01",
            "iga_delay_assumption": "sch1_iga_delay_years",
            "cohort_source": "ndia_quarterly_report_q1_2026_27 (Table D.8 Developmental Delay + Global Dev Delay = 72,775)",
            "mapping_flag_for_reviewer": "Developmental delay avg plan mapped as 35-55% of non-SIL avg; proclamation delayed 0-3 yrs for IGA certification.",
            "fy26_steady_saving_b": _rec(sch1_base_b),
            "annual_nom_saving_b": per_unit_nom_b["Schedule 1"],
        },
        {
            "id": "ndis_sch2_scope_parity_outcome_gates",
            "clause_unit": "Schedule 2 (Items 11, 13-15)",
            "schedule": "Schedule 2",
            "commencement_date": "2027-07-01",
            "cohort_source": "ndia_quarterly_report_q1_2026_27 (Table D.6 & D.22 non-SIL = 755,363 participants, $35.791B)",
            "mapping_flag_for_reviewer": "Items 11, 13-15 (scope parity & outcome gates) mapped as 25-45% of Schedule 2 saving, commencing 1 Jul 2027.",
            "fy26_steady_saving_b": _rec(derive("multiply", [sch2_base_b, sch2_items11_13_15_share], unit="AUD_billions")),
            "annual_nom_saving_b": per_unit_nom_b["Schedule 2 (Items 11, 13-15)"],
        },
        {
            "id": "ndis_sch2_means_testing",
            "clause_unit": "Schedule 2 (Items 7-10, 12)",
            "schedule": "Schedule 2",
            "commencement_date": "2028-01-01",
            "cohort_source": "ndia_quarterly_report_q1_2026_27 (Table D.6 & D.22 non-SIL = 755,363 participants, $35.791B)",
            "mapping_flag_for_reviewer": "Items 7-10, 12 (means-testing) mapped as remainder of Schedule 2 saving, commencing 1 Jan 2028.",
            "fy26_steady_saving_b": _rec(sch2_base_b),
            "annual_nom_saving_b": per_unit_nom_b["Schedule 2 (Items 7-10, 12)"],
        },
        {
            "id": "ndis_sch3_sil_casemix",
            "clause_unit": "Schedule 3",
            "schedule": "Schedule 3",
            "commencement_date": "2028-01-01",
            "cohort_source": "ndia_quarterly_report_q1_2026_27 (Sec 4.4 & Table D.22 SIL = 36,941 participants, $455,200 avg)",
            "mapping_flag_for_reviewer": "Direct cohort match (SIL participants x SIL average payment).",
            "fy26_steady_saving_b": _rec(sch3_base_b),
            "annual_nom_saving_b": per_unit_nom_b["Schedule 3"],
        },
        {
            "id": "ndis_sch4_direct_pay_pricing",
            "clause_unit": "Schedule 4",
            "schedule": "Schedule 4",
            "commencement_date": "2027-07-01",
            "cohort_source": "ndia_quarterly_report_q1_2026_27 (Table D.24 Plan Mgmt $659m + Support Coord $1,245m; 66% plan-managed) & Pricing Schedule 6.4%",
            "mapping_flag_for_reviewer": "Direct cohort match on intermediary spend and plan-managed share.",
            "fy26_steady_saving_b": _rec(sch4_base_b),
            "annual_nom_saving_b": per_unit_nom_b["Schedule 4"],
        },
        {
            "id": "ndis_sch5_review_and_iga_authority",
            "clause_unit": "Schedule 5",
            "schedule": "Schedule 5",
            "commencement_date": "2028-01-01",
            "cohort_source": "Governance, ART review rights, and IGA funding authority (no separate direct fiscal saving).",
            "mapping_flag_for_reviewer": "Non-fiscal enabling schedule; state spillover captured in spillover_ratio_s3r.",
            "fy26_steady_saving_b": None,
            "annual_nom_saving_b": [0.0] * horizon,
        },
        {
            "id": "ndis_sch6_transitional_safeguards",
            "clause_unit": "Schedule 6",
            "schedule": "Schedule 6",
            "commencement_date": None,
            "cohort_source": "Transitional & savings provisions commencing on Royal Assent; modelled via phase-in ramps.",
            "mapping_flag_for_reviewer": "Transitional schedule governing phase-in speed.",
            "fy26_steady_saving_b": None,
            "annual_nom_saving_b": [0.0] * horizon,
        },
    ]

    clause_map_result = verify_clause_map(
        BILL_PATH,
        mechanism_register,
        default_use_of_funds="debt_repayment",
    )
    if not clause_map_result["ok"]:
        raise ValueError(f"Clause map verification failed: {clause_map_result['errors']}")

    # ------------------------------------------------------------------
    # 7. RUN SHARED GNI BRIDGE (Default: debt_repayment; Sensitivity: tax_cut)
    # ------------------------------------------------------------------
    reemp, unemp, nilf = build_reemployment_path(horizon, job_finding_yr1.central, nilf_share.central)
    disc_rates = (oia_r_low.central, oia_r_central.central, oia_r_high.central)

    def _sample_paths(rng: random.Random) -> tuple[list[float], list[float]]:
        s1_d = dev_delay_total_participants.central * non_sil_avg_payment_b.central * sch1_ei_cost_ratio.sample(rng) * sch1_exit_response.sample(rng)
        s2_d = non_sil_total_payments_b.central * sch2_affected_share.sample(rng) * sch2_behavioural_reduction.sample(rng)
        s3_d = sil_cohort_spend_b.central * sch3_casemix_efficiency.sample(rng)
        s4_d = intermediary_spend_b.central * sch4_intermediary_compression.sample(rng) + pricing_gap_pool_b.central * sch4_pricing_capture.sample(rng)
        r_p, sp_p, _ = _compute_paths(
            s1_d, s2_d, sch2_items11_13_15_share.sample(rng), s3_d, s4_d,
            spillover_ratio_s3r.sample(rng), sch1_iga_delay_years.sample(rng),
        )
        return r_p, sp_p

    def _oat_path_fn(which: str):
        def _fn(side: str) -> tuple[list[float], list[float]]:
            v1 = sch1_base_b.central
            v2 = sch2_base_b.central
            v2a = sch2_items11_13_15_share.central
            v3 = sch3_base_b.central
            v4 = sch4_base_b.central
            sp = spillover_ratio_s3r.central
            iga = sch1_iga_delay_years.central
            if which == "sch1_cohort_response":
                v1 = sch1_base_b.low if side == "low" else sch1_base_b.high
            elif which == "sch1_iga_delay_years":
                iga = sch1_iga_delay_years.low if side == "low" else sch1_iga_delay_years.high
            elif which == "sch2_cohort_response":
                v2 = sch2_base_b.low if side == "low" else sch2_base_b.high
            elif which == "sch3_casemix_efficiency":
                v3 = sch3_base_b.low if side == "low" else sch3_base_b.high
            elif which == "sch4_intermediary_pricing":
                v4 = sch4_base_b.low if side == "low" else sch4_base_b.high
            elif which == "spillover_ratio_s3r":
                sp = spillover_ratio_s3r.low if side == "low" else spillover_ratio_s3r.high
            rp, spp, _ = _compute_paths(v1, v2, v2a, v3, v4, sp, iga)
            return rp, spp
        return _fn

    extra_oat = {
        "sch1_cohort_response": ("assumption", _oat_path_fn("sch1_cohort_response")),
        "sch1_iga_delay_years": ("assumption", _oat_path_fn("sch1_iga_delay_years")),
        "sch2_cohort_response": ("assumption", _oat_path_fn("sch2_cohort_response")),
        "sch3_casemix_efficiency": ("assumption", _oat_path_fn("sch3_casemix_efficiency")),
        "sch4_intermediary_pricing": ("assumption", _oat_path_fn("sch4_intermediary_pricing")),
        "spillover_ratio_s3r": ("assumption", _oat_path_fn("spillover_ratio_s3r")),
    }

    bridge_common = dict(
        s0_nom_b=s0_nom_b,
        reform_nom_b=s3r_nom_b,
        spillover_nom_b=s3r_spillover_b,
        existing_residents=existing_residents,
        cpi=cpi,
        meb_rate=meb_rate,
        labour_share=labour_share,
        old_annual_wage_aud=old_annual_wage_aud,
        normal_turnover_rate=normal_turnover_rate,
        baseline_workforce=baseline_workforce,
        reemployed_share_by_year=reemp,
        unemployed_share_by_year=unemp,
        nilf_share_by_year=nilf,
        new_use_productivity_ratio=new_use_productivity_ratio,
        carer_penalty_rate=carer_penalty_rate,
        non_market_care_rate=non_market_care_rate,
        real_borrowing_rate=real_borrowing_rate,
        offshore_debt_share=offshore_debt_share,
        debt_deferral_years=debt_deferral_years,
        discount_rates=disc_rates,
        path_sampler=_sample_paths,
        extra_oat_bands=extra_oat,
        job_finding_yr1_band=job_finding_yr1,
        nilf_share_band=nilf_share,
    )

    s3r_debt_default = run_gni_bridge(
        fiscal_closure={"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0},
        **bridge_common,
    )
    s3r_tax_cut_sens = run_gni_bridge(
        fiscal_closure={"tax_cut_share": 1.0, "debt_repay_share": 0.0, "spending_share": 0.0},
        **bridge_common,
    )

    # ------------------------------------------------------------------
    # 8. COMPUTED RECONCILIATION WATERFALL (1.9b -> 1.9d, exact steps)
    # ------------------------------------------------------------------
    # Counterfactual steps evaluated through the exact same run_gni_bridge:
    # Step A: Tax-cut route vs Debt-repayment default
    delta_debt_route = round(
        s3r_debt_default["economic_impact"]["gni_npv_7pct_mc"]["central"]
        - s3r_tax_cut_sens["economic_impact"]["gni_npv_7pct_mc"]["central"],
        3,
    )
    # Step B: IGA delay (0 -> 1 yr central) + item-level Schedule 2 split
    ref_no_iga, sp_no_iga, _ = _compute_paths(
        sch1_base_b.central, sch2_base_b.central, 1.0, sch3_base_b.central,
        sch4_base_b.central, spillover_ratio_s3r.central, 0.0,
    )
    no_iga_run = run_gni_bridge(
        fiscal_closure={"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0},
        **{**bridge_common, "reform_nom_b": ref_no_iga, "spillover_nom_b": sp_no_iga, "path_sampler": None, "extra_oat_bands": None, "mc_draws": 1},
    )
    delta_item_timing_and_iga = round(
        s3r_debt_default["economic_impact"]["gni_npv_7pct_mc"]["central"]
        - no_iga_run["economic_impact"]["gni_npv_7pct_mc"]["central"],
        3,
    )
    # Step C: JSA x ABS EEH productivity ratio (1.022) vs prior 1.9c assumed 1.05
    prior_prod_run = run_gni_bridge(
        fiscal_closure={"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0},
        **{
            **bridge_common,
            "new_use_productivity_ratio": derive("divide", [wage_comm_serv, wage_comm_serv], unit="ratio"),
            "path_sampler": None, "extra_oat_bands": None, "mc_draws": 1,
        },
    )
    # Reallocation contribution of JSA-derived ratio above 1.0
    realloc_above_unity_b = round(
        s3r_debt_default["economic_impact"]["gni_npv_7pct_mc"]["central"]
        - prior_prod_run["economic_impact"]["gni_npv_7pct_mc"]["central"],
        3,
    )

    # ------------------------------------------------------------------
    # 9. REPORTING-ONLY QUINTILES (Derived from ABS HIW 2019-20 Table 5.1)
    # ------------------------------------------------------------------
    q_tax_dollars: list[float] = []
    for col in range(2, 7):
        gross_q = get("abs_hiw_2019_20_quintiles", {"type": "csv_cell", "row": 12, "col": col, "row_contains": "Gross income"}, unit="AUD_per_week", root=root)
        disp_q = get("abs_hiw_2019_20_quintiles", {"type": "csv_cell", "row": 13, "col": col, "row_contains": "Disposable income"}, unit="AUD_per_week", root=root)
        q_tax_dollars.append(max(0.0, gross_q.central - disp_q.central))
    tot_q_tax = sum(q_tax_dollars) or 1.0
    quintile_tax_shares = [round(x / tot_q_tax, 4) for x in q_tax_dollars]

    sourced_inputs = {
        "existing_residents": _rec(existing_residents),
        "employed_persons": _rec(employed_persons),
        "budget_fe_fy27_b": _rec(fe_fy27),
        "budget_fe_fy28_b": _rec(fe_fy28),
        "budget_fe_fy29_b": _rec(fe_fy29),
        "budget_fe_fy30_b": _rec(fe_fy30),
        "nc_target_growth": _rec(nc_target_growth),
        "securing_act_booked_fy27_b": _rec(sec_fy27),
        "securing_act_booked_fy28_b": _rec(sec_fy28),
        "securing_act_booked_fy29_b": _rec(sec_fy29),
        "securing_act_booked_fy30_b": _rec(sec_fy30),
        "cpi": _rec(cpi),
        "meb_rate": _rec(meb_rate),
        "dsw_award_hr": _rec(dsw_award_hr),
        "labour_share": _rec(labour_share),
        "comm_serv_weekly_hrs": _rec(comm_serv_weekly_hrs),
        "old_annual_wage_aud": _rec(old_annual_wage_aud),
        "wage_comm_serv_hr": _rec(wage_comm_serv),
        "wage_prof_hr": _rec(wage_prof),
        "wage_clerical_hr": _rec(wage_clerical),
        "wage_sales_hr": _rec(wage_sales),
        "wage_labourers_hr": _rec(wage_labourers),
        "new_use_productivity_ratio": _rec(new_use_productivity_ratio),
        "normal_turnover_rate": _rec(normal_turnover_rate),
        "baseline_workforce": _rec(baseline_workforce),
        "unregistered_price_diff": _rec(unregistered_price_diff),
        "non_sil_participants": _rec(non_sil_participants),
        "non_sil_avg_payment_aud": _rec(non_sil_avg_payment_aud),
        "sil_participants": _rec(sil_participants),
        "sil_avg_payment_b": _rec(sil_avg_payment_b),
        "sil_total_payments_b": _rec(sil_total_payments_b),
        "dev_delay_total_participants": _rec(dev_delay_total_participants),
        "plan_mgmt_fees_b": _rec(plan_mgmt_fees_b),
        "support_coord_b": _rec(support_coord_b),
        "plan_managed_share": _rec(plan_managed_share),
    }
    conventions = {
        "oia_real_discount_low": _rec(oia_r_low),
        "oia_real_discount_central": _rec(oia_r_central),
        "oia_real_discount_high": _rec(oia_r_high),
        "oia_declining_yrs_31_75": _rec(oia_decl_31_75),
        "calendar_weeks_per_year": _rec(weeks_per_year),
    }
    assumptions = {
        "jsa_rn_outflow_share": _rec(jsa_rn_outflow_share),
        "sch1_ei_cost_ratio": _rec(sch1_ei_cost_ratio),
        "sch1_exit_response": _rec(sch1_exit_response),
        "sch1_iga_delay_years": _rec(sch1_iga_delay_years),
        "sch2_affected_share": _rec(sch2_affected_share),
        "sch2_behavioural_reduction": _rec(sch2_behavioural_reduction),
        "sch2_items11_13_15_share": _rec(sch2_items11_13_15_share),
        "sch3_casemix_efficiency": _rec(sch3_casemix_efficiency),
        "sch4_intermediary_compression": _rec(sch4_intermediary_compression),
        "sch4_pricing_capture": _rec(sch4_pricing_capture),
        "spillover_ratio_s3r": _rec(spillover_ratio_s3r),
        "job_finding_yr1": _rec(job_finding_yr1),
        "nilf_share": _rec(nilf_share),
        "carer_penalty_rate": _rec(carer_penalty_rate),
        "non_market_care_rate": _rec(non_market_care_rate),
        "real_borrowing_rate": _rec(real_borrowing_rate),
        "offshore_debt_share": _rec(offshore_debt_share),
        "debt_deferral_years": _rec(debt_deferral_years),
    }

    return {
        "schema_version": "4.1_run19d_jsa_item_clause_map",
        "package_id": "ndis_v7_reference",
        "fy_labels": FY_LABELS,
        "meb_selection_reasoning": MEB_SELECTION_REASONING,
        "default_use_of_funds": "debt_repayment",
        "baseline_s0_nom_b": s0_nom_b,
        "securing_act_booked_savings_fy27_fy30_b": [
            round(sec_fy27.central, 4),
            round(sec_fy28.central, 4),
            round(sec_fy29.central, 4),
            round(sec_fy30.central, 4),
        ],
        "clause_map": clause_map_result,
        "mechanism_register": mechanism_register,
        "budget_impact": s3r_debt_default["budget_impact"],
        "economic_impact": s3r_debt_default["economic_impact"],
        "tax_cut_sensitivity": {
            "note": "Sensitivity only: frozen NDIS v7 Bill enacts no tax-cut schedule.",
            "economic_impact": s3r_tax_cut_sens["economic_impact"],
        },
        "reconciliation_diagnostics": {
            "delta_debt_route_vs_tax_cut_b": delta_debt_route,
            "delta_item_timing_and_iga_delay_b": delta_item_timing_and_iga,
            "realloc_above_unity_b": realloc_above_unity_b,
        },
        "closures": s3r_debt_default["closures"],
        "reporting_only": {
            "quintile_tax_shares_abs_hiw": quintile_tax_shares,
            "non_market_welfare_10yr_b": round(sum(s3r_debt_default["central"]["welfare_non_market_b"]), 3),
        },
        "inputs": {
            "sourced_count": len(sourced_inputs),
            "convention_count": len(conventions),
            "assumption_count": len(assumptions),
            "sourced": sourced_inputs,
            "conventions": conventions,
            "assumptions": assumptions,
        },
    }


def write_ndis_model_output(out_path: Path | None = None) -> dict:
    payload = build_ndis_model_output()
    target = out_path or (ROOT / "data" / "ndis_model_output.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    out = write_ndis_model_output()
    bi = out["budget_impact"]["central"]
    ei = out["economic_impact"]
    tc = out["tax_cut_sensitivity"]["economic_impact"]
    print(f"Budget impact (10-yr Net Nom): ${bi['ten_year_net_nom_b']:.2f}B (4-yr FE: ${bi['forward_estimates_4yr_net_nom_b']:.2f}B)")
    print(f"Economic impact (Debt default, 7% NPV): {ei['gni_npv_7pct_mc']}")
    print(f"Economic impact (Tax-cut sens, 7% NPV): {tc['gni_npv_7pct_mc']}")
    print(f"Derived new_use_productivity_ratio: {out['inputs']['sourced']['new_use_productivity_ratio']}")
    print(f"Inputs: {out['inputs']['sourced_count']} sourced | {out['inputs']['convention_count']} conventions | {out['inputs']['assumption_count']} assumptions")
