"""
Fair Work Reform Package Configuration (`packages/fair_work/config.py`)
=======================================================================
Every numeric input enters exclusively via `get()`, `convention()`, `assumption()`,
or `derive()` — zero unwrapped literals.
"""

from __future__ import annotations

from pathlib import Path

from core import Band, assumption, band_from_bounds, convention, derive, get

ROOT = Path(__file__).resolve().parents[2]

MECHANISMS: list[dict] = [
    {
        "id": "fw_sch1_delete_modern_awards",
        "clause_unit": "Schedule 1 (ss 134, 138 Delete Modern Awards; Simple Floor)",
        "sections": ["134", "138"],
        "recipe": "core/templates/entry_barrier.py",
        "theory_codes": ["M1", "M2", "M3", "M8", "D1", "D2"],
        "layer1_step": "delete",
        "losers": [
            {"group": "IR compliance & award-litigation intermediaries", "class": "rent"},
            {"group": "Incumbent protected large employers", "class": "rent"},
            {"group": "Incumbent inflexible penalty-rate beneficiaries", "class": "can_adjust"},
        ],
    },
    {
        "id": "fw_sch2_delete_boot_notify_contracts",
        "clause_unit": "Schedule 2 (ss 186, 193 Delete BOOT; Automatic Notification)",
        "sections": ["186", "193"],
        "recipe": "core/templates/compliance_burden.py",
        "theory_codes": ["M1", "M7", "D2", "D3"],
        "layer1_step": "delete",
        "losers": [
            {"group": "Enterprise-bargaining legal gatekeepers", "class": "rent"},
        ],
    },
    {
        "id": "fw_sch3_formula_severance_replace_s385",
        "clause_unit": "Schedule 3 (s 385 Replace Unfair Dismissal with Formula Severance)",
        "sections": ["385"],
        "recipe": "core/templates/compliance_burden.py",
        "theory_codes": ["M7", "D3", "M9"],
        "layer1_step": "replace_with_market",
        "losers": [
            {"group": "Unfair-dismissal tribunal advocacy intermediaries", "class": "rent"},
        ],
    },
]


def load_fair_work_inputs(root: Path = ROOT) -> dict[str, dict[str, Band]]:
    """Load all sourced, convention, and assumption inputs for `packages/fair_work/`."""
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

    existing_residents = get("abs_erp_australia_q", {"type": "abs_csv_latest", "scale": 1.0}, unit="persons", root=root)
    oia_hourly_wage = get("oia_rbm_framework_2026", {"type": "regex", "pattern": r"\$(\d+\.\d+)\s*per hour", "occurrence": 0}, unit="AUD_per_hour", root=root)
    cpi_whole = get("budget_2026_27_bp1_bs2", {"type": "regex", "pattern": r"Consumer price index\(e\)\s+2\.1\s+5\s+(\d+)\s+1/2", "scale": 0.01}, unit="annual_rate", root=root)
    cpi_half = get("budget_2026_27_bp1_bs2", {"type": "regex", "pattern": r"Consumer price index\(e\)\s+2\.1\s+5\s+2\s+(\d+)/2", "scale": 0.005}, unit="annual_rate", root=root)
    cpi = derive("sum", [cpi_whole, cpi_half], unit="annual_rate")

    meb_low = get("twp2015_01_cao_et_al_2015", {"type": "regex", "pattern": r"\(that is, personal income\) is (\d+) cents", "scale": 0.01}, unit="dollars_dwl_per_dollar_revenue", root=root)
    meb_central = get("tran_wende_2017_wp652", {"type": "regex", "pattern": r"compared to (\d+) cents and 24 cents for the personal income", "occurrence": 0, "scale": 0.01}, unit="dollars_dwl_per_dollar_revenue", root=root)
    meb_high = get("murphy_2025_ttpi_wp10", {"type": "regex", "pattern": r"tax surcharge, which has an MEB of (\d+) per cent", "scale": 0.01}, unit="dollars_dwl_per_dollar_revenue", root=root)
    meb_rate = band_from_bounds(meb_low, meb_high, central_band=meb_central, unit="dollars_dwl_per_dollar_revenue", formula="cao2015_low_tw2017_central_murphy2025_high")

    # ABS 5204 Table 5 FY25-26 Current Prices GVA (1-based csv_cell, $m -> $b)
    retail_gva_b = get("abs_5204_table5_gva_by_industry", {"type": "csv_cell", "row": 77, "col": 117, "scale": 0.001}, unit="AUD_billions_per_year", root=root)
    accom_gva_b = get("abs_5204_table5_gva_by_industry", {"type": "csv_cell", "row": 77, "col": 118, "scale": 0.001}, unit="AUD_billions_per_year", root=root)
    health_gva_b = get("abs_5204_table5_gva_by_industry", {"type": "csv_cell", "row": 77, "col": 127, "scale": 0.001}, unit="AUD_billions_per_year", root=root)
    # Deduct NDIS outlays (modelled separately in packages/ndis_reset/) to prevent cross-package double-counting
    ndis_payments_b = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Total \(\$m\) 16,188 13,099 11,265 4,791 4,442 1,236 748 760 ([\d,]+)", "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    health_ex_ndis_b = derive("subtract", [health_gva_b, ndis_payments_b], unit="AUD_billions_per_year")
    retail_accom_b = derive("sum", [retail_gva_b, accom_gva_b], unit="AUD_billions_per_year")
    # Public hospital / state-EA share of non-NDIS health GVA excluded from federal Modern Award base
    public_health_ea_share = assumption(
        "fw_public_health_state_ea_share",
        low=0.35, central=0.45, high=0.55,
        unit="share_of_health_gva",
        expires="2028-06-30",
        rationale="Share of non-NDIS Health/Care GVA covered by State public-hospital EAs rather than federal Modern Awards.",
        no_source_reason="ABS 5204 industry GVA does not disaggregate federal-award vs state-EA hospital output.",
    )

    # Schedule 1: Award rigidity wedge on award-heavy service GVA
    award_wedge_pct = assumption(
        "fw_award_rigidity_wedge_pct",
        low=0.008, central=0.018, high=0.032,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Real scheduling, classification, and unit-cost productivity wedge removed by deleting 120+ Modern Awards.",
        no_source_reason="Australia has no modern post-award counterfactual; banded conservatively across PC IR literature.",
    )
    fw_elast_sr = assumption(
        "fw_service_elast_sr",
        low=0.20, central=0.35, high=0.55,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Short-run labour/service output elasticity to award-rigidity removal.",
        no_source_reason="Empirical SR elasticity across award-covered sectors is a literature band.",
    )
    fw_elast_lr = assumption(
        "fw_service_elast_lr",
        low=0.55, central=0.85, high=1.25,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Long-run service output & labour-matching elasticity (Le Chatelier LR >= SR).",
        no_source_reason="Long-run post-award matching elasticity is unobserved.",
    )
    fw_rent_share = assumption(
        "fw_rent_share_of_wedge",
        low=0.25, central=0.45, high=0.65,
        unit="share_of_wedge",
        expires="2028-06-30",
        rationale="Share of award wedge that is pure transfer/rent vs real scheduling & compliance resource loss.",
        no_source_reason="Transfer vs deadweight scheduling split is not reported in ABS accounts.",
    )
    fw_rent_dissip = assumption(
        "fw_rent_dissipation_share",
        low=0.15, central=0.35, high=0.55,
        unit="share_of_rent",
        expires="2028-06-30",
        rationale="Posner-Tullock share of IR rents dissipated in lobbying, FWC hearings, and dispute overhead (strictly < 1).",
        no_source_reason="Rent dissipation share is an unobserved public-choice parameter.",
    )
    fw_pass_through = assumption(
        "fw_pass_through_rate",
        low=0.45, central=0.70, high=0.90,
        unit="share_passed_to_consumers",
        expires="2028-06-30",
        rationale="Share of service-sector cost reduction passed through to consumers and public care budgets.",
        no_source_reason="Pass-through varies across competitive retail/hospitality and funded care sectors.",
    )

    # Schedule 2: Delete BOOT & award-interpretation compliance across employing firms
    employing_firms = assumption(
        "fw_award_exposed_employing_firms",
        low=350000.0, central=500000.0, high=650000.0,
        unit="firms",
        expires="2028-06-30",
        rationale="Employing Australian businesses incurring annual award-classification, payroll-audit, and BOOT compliance costs.",
        no_source_reason="ABS business counts do not directly tag award-interpretation compliance exposure per firm.",
    )
    boot_hours_before = assumption(
        "fw_compliance_hours_before",
        low=24.0, central=42.0, high=65.0,
        unit="hours_per_firm_yr",
        expires="2028-06-30",
        rationale="Annual HR/payroll/legal hours per firm interpreting Modern Award schedules and BOOT rules.",
        no_source_reason="FWC/OIA do not publish a national audited firm-level award-hours census.",
    )
    boot_hours_after = assumption(
        "fw_compliance_hours_after",
        low=3.0, central=6.0, high=10.0,
        unit="hours_per_firm_yr",
        expires="2028-06-30",
        rationale="Residual annual payroll compliance hours under a single National Minimum Wage + NES floor.",
        no_source_reason="Post-repeal simple-floor compliance time is prospective.",
    )
    boot_tp_before = assumption(
        "fw_boot_touchpoints_before",
        low=3.0, central=5.0, high=8.0,
        unit="touchpoints_per_year",
        expires="2028-06-30",
        rationale="Annual award updates, classification audits, and FWC approval touchpoints per firm.",
        no_source_reason="Statutory workflow count.",
    )
    boot_tp_after = assumption(
        "fw_boot_touchpoints_after",
        low=1.0, central=1.0, high=1.5,
        unit="touchpoints_per_year",
        expires="2028-06-30",
        rationale="Single annual statutory minimum-wage indexation check.",
        no_source_reason="Prospective simplified workflow.",
    )
    fwc_admin_saving_b = assumption(
        "fw_fwc_admin_saving_b",
        low=0.04, central=0.08, high=0.14,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Annual Fair Work Commission / Ombudsman operating saving from deleting award reviews and BOOT approvals.",
        no_source_reason="FWC PBS does not disaggregate marginal award/BOOT operating costs under full repeal.",
    )

    # Schedule 3: Replace s 385 unfair dismissal litigation with formulaic severance
    s385_claims_yr = assumption(
        "fw_s385_annual_disputes",
        low=11000.0, central=15000.0, high=20000.0,
        unit="disputes_per_year",
        expires="2028-06-30",
        rationale="Annual FWC unfair-dismissal lodgements and pre-lodgement contested terminations.",
        no_source_reason="FWC annual report lodgement counts vary cyclically (~13k-16k/yr).",
    )
    s385_hours_before = assumption(
        "fw_s385_hours_before",
        low=45.0, central=75.0, high=115.0,
        unit="hours_per_dispute",
        expires="2028-06-30",
        rationale="Combined employer/management/legal hours per contested unfair-dismissal claim.",
        no_source_reason="Private employer legal and management time per FWC claim is not published.",
    )
    s385_hours_after = assumption(
        "fw_s385_hours_after",
        low=3.0, central=5.0, high=8.0,
        unit="hours_per_dispute",
        expires="2028-06-30",
        rationale="Standard administrative payroll verification under formulaic notice/severance.",
        no_source_reason="Prospective formula-severance workflow.",
    )
    s385_tp_before = assumption(
        "fw_s385_touchpoints_before",
        low=4.0, central=6.0, high=8.0,
        unit="touchpoints_per_dispute",
        expires="2028-06-30",
        rationale="Lodgement, conciliation, conference, hearing, and order touchpoints.",
        no_source_reason="Statutory tribunal workflow count.",
    )
    s385_tp_after = assumption(
        "fw_s385_touchpoints_after",
        low=1.0, central=1.0, high=1.5,
        unit="touchpoints_per_dispute",
        expires="2028-06-30",
        rationale="Single formulaic severance calculation.",
        no_source_reason="Prospective workflow.",
    )
    s385_tribunal_saving_b = assumption(
        "fw_s385_tribunal_saving_b",
        low=0.02, central=0.04, high=0.07,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Annual FWC tribunal administration saving from replacing s 385 merits hearings.",
        no_source_reason="Unit tribunal cost per s 385 hearing is not separately audited in PBS.",
    )

    real_borrowing_rate = assumption(
        "fw_real_borrowing_rate",
        low=0.015, central=0.020, high=0.030,
        unit="annual_real_rate",
        expires="2028-06-30",
        rationale="Real Commonwealth 10-year bond borrowing rate.",
        no_source_reason="Forward real yield curve is market-determined.",
    )
    offshore_debt_share = assumption(
        "fw_offshore_debt_share",
        low=0.35, central=0.50, high=0.65,
        unit="share_of_debt",
        expires="2028-06-30",
        rationale="Non-resident share of marginal Commonwealth debt issuance.",
        no_source_reason="Marginal offshore investor share fluctuates over time.",
    )
    corr_wedge_rent = assumption(
        "fw_corr_wedge_rent_share",
        low=0.15, central=0.35, high=0.55,
        unit="correlation",
        expires="2028-06-30",
        rationale="Positive correlation between award rigidity wedge size and rent share.",
        no_source_reason="Joint empirical covariance is unobserved.",
    )
    mod_a_eitc_b = assumption(
        "fw_mod_a_eitc_supplement_b",
        low=1.5, central=2.5, high=4.0,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Optional Module A: targeted Earned Income Tax Credit supplement for low-wage workers.",
        no_source_reason="Optional distributional module; off by default.",
    )
    mod_b_ea_grand_b = assumption(
        "fw_mod_b_ea_grandfather_cost_b",
        low=0.3, central=0.6, high=1.0,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Optional Module B: 24-month grandfathering transition for existing enterprise agreements.",
        no_source_reason="Optional transition schedule; off by default.",
    )

    return {
        "conventions": {
            "oia_r_low": oia_r_low,
            "oia_r_central": oia_r_central,
            "oia_r_high": oia_r_high,
        },
        "sourced": {
            "existing_residents": existing_residents,
            "oia_hourly_wage": oia_hourly_wage,
            "cpi": cpi,
            "meb_rate": meb_rate,
            "retail_accom_b": retail_accom_b,
            "health_ex_ndis_b": health_ex_ndis_b,
        },
        "assumptions": {
            "fw_public_health_state_ea_share": public_health_ea_share,
            "fw_award_rigidity_wedge_pct": award_wedge_pct,
            "fw_service_elast_sr": fw_elast_sr,
            "fw_service_elast_lr": fw_elast_lr,
            "fw_rent_share_of_wedge": fw_rent_share,
            "fw_rent_dissipation_share": fw_rent_dissip,
            "fw_pass_through_rate": fw_pass_through,
            "fw_award_exposed_employing_firms": employing_firms,
            "fw_compliance_hours_before": boot_hours_before,
            "fw_compliance_hours_after": boot_hours_after,
            "fw_boot_touchpoints_before": boot_tp_before,
            "fw_boot_touchpoints_after": boot_tp_after,
            "fw_fwc_admin_saving_b": fwc_admin_saving_b,
            "fw_s385_annual_disputes": s385_claims_yr,
            "fw_s385_hours_before": s385_hours_before,
            "fw_s385_hours_after": s385_hours_after,
            "fw_s385_touchpoints_before": s385_tp_before,
            "fw_s385_touchpoints_after": s385_tp_after,
            "fw_s385_tribunal_saving_b": s385_tribunal_saving_b,
            "fw_real_borrowing_rate": real_borrowing_rate,
            "fw_offshore_debt_share": offshore_debt_share,
            "fw_corr_wedge_rent_share": corr_wedge_rent,
            "fw_mod_a_eitc_supplement_b": mod_a_eitc_b,
            "fw_mod_b_ea_grandfather_cost_b": mod_b_ea_grand_b,
        },
    }
