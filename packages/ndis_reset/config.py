"""
NDIS Delete/Reset Package Configuration (`packages/ndis_reset/config.py`)
=========================================================================
Clean-sheet Layer 1 Delete-first + Dynamic-Market NDIS package on `core/blocks/`.
Leaves legacy `packages/ndis/` untouched. Every numeric input enters exclusively
via `get()`, `convention()`, `assumption()`, or `derive()`.
"""

from __future__ import annotations

from pathlib import Path

from core import Band, assumption, band_from_bounds, convention, derive, get

ROOT = Path(__file__).resolve().parents[2]

MECHANISMS: list[dict] = [
    {
        "id": "ndis_reset_sch1_hard_catastrophic_cap",
        "clause_unit": "Schedule 1 (ss 24, 25, 29, 34AA Hard Catastrophic Cap)",
        "sections": ["24", "25", "29", "34A"],
        "recipe": "core/blocks/flows_to_gni.py",
        "theory_codes": ["M1", "M6", "M7", "C1", "D1", "D2"],
        "layer1_step": "delete",
        "losers": [
            {"group": "Non-catastrophic / developmental-delay households", "class": "can_adjust"},
            {"group": "Volume-billed allied-health therapy practices", "class": "rent"},
        ],
    },
    {
        "id": "ndis_reset_sch2_delete_price_guide_cash_vouchers",
        "clause_unit": "Schedule 2 (ss 32E, 43, 45C, 73E Cash Vouchers & Delete Intermediaries)",
        "sections": ["32E", "43", "45C", "73E"],
        "recipe": "core/templates/entry_barrier.py",
        "theory_codes": ["M1", "M2", "M3", "M7", "M8", "D2", "D3"],
        "layer1_step": "replace_with_market",
        "losers": [
            {"group": "Plan managers & support coordinators ($1.90B/yr)", "class": "rent"},
            {"group": "Above-market cap-anchored non-SIL providers", "class": "rent"},
        ],
    },
    {
        "id": "ndis_reset_sch3_competitive_sil_commissioning",
        "clause_unit": "Schedule 3 (ss 32HA, 99, 103, 209 Competitive SIL Block Tenders)",
        "sections": ["32H", "99", "103", "209"],
        "recipe": "core/templates/compliance_burden.py",
        "theory_codes": ["M2", "M6", "M7", "D2", "D3", "D4", "M9"],
        "layer1_step": "replace_with_market",
        "losers": [
            {"group": "High-margin integrated SIL/SDA conglomerates", "class": "rent"},
            {"group": "Complex SIL participants (safety floor in Module C)", "class": "cannot_adjust"},
        ],
    },
]


def load_ndis_reset_inputs(root: Path = ROOT) -> dict[str, dict[str, Band]]:
    """Load all sourced, convention, and assumption inputs for `packages/ndis_reset/`."""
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

    # Primary NDIA Q1 2026-27 & ART 2025-26 figures (all via get())
    total_payments_b = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Total \(\$m\) 16,188 13,099 11,265 4,791 4,442 1,236 748 760 ([\d,]+)", "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    sil_payments_b = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Total - SIL \(\$m\) 5,372 3,655 3,411 1,576 1,583 501 282 370 ([\d,]+)", "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    non_sil_payments_b = derive("subtract", [total_payments_b, sil_payments_b], unit="AUD_billions_per_year")
    plan_mgmt_b = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Capacity Building - Choice and Control 185 176 146 57 63 16 9 7 ([\d,]+)", "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    support_coord_b = get(
        "ndia_quarterly_report_q1_2026_27",
        {"type": "regex", "pattern": r"Capacity Building - Support Coordination 338 353 259 120 107 28 15 26 ([\d,]+)", "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    intermediary_spend_b = derive("sum", [plan_mgmt_b, support_coord_b], unit="AUD_billions_per_year")
    non_sil_ex_intermediary_b = derive("subtract", [non_sil_payments_b, intermediary_spend_b], unit="AUD_billions_per_year")
    art_ndis_lodgements = get(
        "art_annual_report_2025_26",
        {"type": "regex", "pattern": r"jurisdictional area\s+([\d,]+)\s+lodgements\s+8,082\s+finalisations"},
        unit="cases_per_year",
        root=root,
    )
    # Pre-NDIS PC 2011 anchor (verified via get())
    pc_2011_pre_ndis_cth_b = get(
        "pc_disability_care_support_2011_overview",
        {"type": "regex", "pattern": r"around \$(\d+\.\d+) billion, while state and territory"},
        unit="AUD_billions_per_year",
        root=root,
    )
    pc_2011_pre_ndis_state_b = get(
        "pc_disability_care_support_2011_overview",
        {"type": "regex", "pattern": r"\$(\d+\.\d+) billion — a total of over \$7 billion"},
        unit="AUD_billions_per_year",
        root=root,
    )
    pc_2011_pre_ndis_total_b = derive("sum", [pc_2011_pre_ndis_cth_b, pc_2011_pre_ndis_state_b], unit="AUD_billions_per_year")

    # Schedule 1: Hard catastrophic-only cap on non-SIL excess expansion
    sch1_non_sil_reset_share = assumption(
        "ndis_r_sch1_non_sil_reset_share",
        low=0.30, central=0.45, high=0.60,
        unit="share_of_non_sil",
        expires="2028-06-30",
        rationale="Share of non-SIL outlays removed by resetting eligibility to catastrophic permanent disability + hard s 34AA cap.",
        no_source_reason="NDIA does not publish participant-level microdata cross-tabulating severe/profound functional capacity against total plan spend.",
    )
    sch1_state_spillover_share = assumption(
        "ndis_r_sch1_state_spillover_share",
        low=0.08, central=0.15, high=0.25,
        unit="share_of_saving",
        expires="2028-06-30",
        rationale="State fiscal spillover on post-2013 non-catastrophic expansion (lower than acute SIL because pre-2013 Australia had no $20B hospital bed-block).",
        no_source_reason="No causal Australian panel study separates non-catastrophic NDIS exit spillovers from acute SIL spillovers.",
    )
    sch1_carer_exit_gni_loss_share = assumption(
        "ndis_r_sch1_carer_exit_loss_share",
        low=0.04, central=0.08, high=0.15,
        unit="share_of_saving",
        expires="2028-06-30",
        rationale="Honest SNA market-output loss from informal family carers reducing paid work per dollar of non-catastrophic cut.",
        no_source_reason="Requires linked PLIDA/NDIS causal study not publicly available.",
    )

    # Schedule 2: Delete s 45C price guide + s 43 intermediaries + s 73E low-risk registration
    sch2_intermediary_delete_share = assumption(
        "ndis_r_sch2_intermediary_delete_share",
        low=0.75, central=0.88, high=0.98,
        unit="share_of_intermediary",
        expires="2028-06-30",
        rationale="Share of $1.90B/yr plan-management and routine support-coordination fees deleted (zero hospital/carer spillover).",
        no_source_reason="Prospective share of residual complex-needs navigation retained.",
    )
    sch2_voucher_price_wedge_pct = assumption(
        "ndis_r_sch2_voucher_price_wedge_pct",
        low=0.04, central=0.08, high=0.14,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Price-cap-as-floor and registration-barrier markup removed on remaining non-SIL market via deregulated cash vouchers with 100% consumer price incentive.",
        no_source_reason="No Australian trial of uncapped-to-voucher price discovery exists under NDIS.",
    )
    sch2_elast_sr = assumption("ndis_r_sch2_elast_sr", low=0.20, central=0.35, high=0.55, unit="elasticity", expires="2028-06-30", rationale="SR non-SIL service response elasticity.", no_source_reason="Unobserved post-voucher SR elasticity.")
    sch2_elast_lr = assumption("ndis_r_sch2_elast_lr", low=0.50, central=0.80, high=1.20, unit="elasticity", expires="2028-06-30", rationale="LR non-SIL market supply/demand elasticity.", no_source_reason="Unobserved post-voucher LR elasticity.")
    sch2_rent_share = assumption("ndis_r_sch2_rent_share", low=0.30, central=0.50, high=0.70, unit="share_of_wedge", expires="2028-06-30", rationale="Share of NDIS price-cap markup that is provider rent vs real compliance/overhead cost.", no_source_reason="Provider profit margins are not audited across unregistered/registered providers.")
    sch2_rent_dissip = assumption("ndis_r_sch2_rent_dissip", low=0.20, central=0.40, high=0.60, unit="share_of_rent", expires="2028-06-30", rationale="Posner-Tullock rent dissipation in marketing/billing intermediaries (strictly < 1).", no_source_reason="Unobserved public-choice parameter.")
    sch2_pass_through = assumption("ndis_r_sch2_pass_through", low=0.50, central=0.75, high=0.95, unit="share_passed_to_consumers", expires="2028-06-30", rationale="Pass-through of deregulation savings to voucher-holding participants.", no_source_reason="Prospective voucher market pass-through.")

    # Schedule 3: Competitive regional SIL block commissioning + formula ART cap
    sch3_sil_tender_saving_share = assumption(
        "ndis_r_sch3_sil_tender_saving_share",
        low=0.15, central=0.25, high=0.35,
        unit="share_of_sil",
        expires="2028-06-30",
        rationale="Unit-cost reduction across $16.75B SIL cohort from competitive regional outcome-based block commissioning, shared-living defaults, and SDA separation.",
        no_source_reason="Competitive regional SIL block tenders have not yet been executed in Australia.",
    )
    sch3_sil_spillover_share = assumption(
        "ndis_r_sch3_sil_spillover_share",
        low=0.15, central=0.25, high=0.40,
        unit="share_of_saving",
        expires="2028-06-30",
        rationale="Residual state hospital/housing spillover on SIL commissioning efficiency gains.",
        no_source_reason="Spillover under commissioned outcome-floor tenders is unobserved.",
    )
    sch3_art_hours_before = assumption("ndis_r_art_hours_before", low=35.0, central=60.0, high=90.0, unit="hours_per_case", expires="2028-06-30", rationale="Combined participant/advocate/NDIA hours per discretionary ART NDIS review.", no_source_reason="ART does not publish private advocate/participant hours per case.")
    sch3_art_hours_after = assumption("ndis_r_art_hours_after", low=4.0, central=8.0, high=14.0, unit="hours_per_case", expires="2028-06-30", rationale="Residual review hours under objective formulaic tier classification.", no_source_reason="Prospective simplified review workflow.")
    sch3_art_tp_before = assumption("ndis_r_art_tp_before", low=5.0, central=7.0, high=10.0, unit="touchpoints_per_case", expires="2028-06-30", rationale="Internal review, conciliation, case conference, and ART hearing touchpoints.", no_source_reason="Statutory review workflow count.")
    sch3_art_tp_after = assumption("ndis_r_art_tp_after", low=1.0, central=1.0, high=2.0, unit="touchpoints_per_case", expires="2028-06-30", rationale="Single automated tier-verification check.", no_source_reason="Prospective workflow.")
    sch3_art_admin_saving_b = assumption("ndis_r_art_admin_saving_b", low=0.05, central=0.10, high=0.18, unit="AUD_billions_per_year", expires="2028-06-30", rationale="Annual NDIA legal + ART tribunal direct budget saving.", no_source_reason="External NDIA legal + ART NDIS marginal cost under formula cap is prospective.")

    ramp_sr = assumption("ndis_r_ramp_sr", low=0.25, central=0.40, high=0.55, unit="share_of_lr", expires="2028-06-30", rationale="Year-1 phase-in share of steady-state reset.", no_source_reason="Prospective statutory transition ramp.")
    ramp_lr = assumption("ndis_r_ramp_lr", low=0.85, central=1.00, high=1.00, unit="share_of_lr", expires="2028-06-30", rationale="Steady-state realization share.", no_source_reason="Prospective realization band.")
    real_borrowing_rate = assumption("ndis_r_real_borrowing_rate", low=0.015, central=0.020, high=0.030, unit="annual_real_rate", expires="2028-06-30", rationale="Real Commonwealth 10-year bond rate.", no_source_reason="Market-determined.")
    offshore_debt_share = assumption("ndis_r_offshore_debt_share", low=0.35, central=0.50, high=0.65, unit="share_of_debt", expires="2028-06-30", rationale="Non-resident share of marginal Commonwealth debt.", no_source_reason="Fluctuates over time.")
    corr_spill_carer = assumption("ndis_r_corr_spillover_carer", low=0.40, central=0.65, high=0.85, unit="correlation", expires="2028-06-30", rationale="Positive correlation between state spillover and informal carer labour-force exit.", no_source_reason="Unobserved joint covariance.")

    # Optional Module Ledger (off by default)
    mod_a_exempt_b = assumption("ndis_r_mod_a_low_inc_exempt_b", low=2.0, central=3.2, high=4.8, unit="AUD_billions_per_year", expires="2028-06-30", rationale="Optional Module A: <$165k household & DSP voucher co-payment exemption.", no_source_reason="Optional schedule; off by default.")
    mod_b_state_grant_b = assumption("ndis_r_mod_b_state_transition_b", low=2.5, central=4.0, high=6.0, unit="AUD_billions_per_year", expires="2028-06-30", rationale="Optional Module B: hard-capped State Foundational Supports block grant + 18-month transition.", no_source_reason="Optional intergovernmental schedule; off by default.")
    mod_c_safety_art_b = assumption("ndis_r_mod_c_sil_safety_art_b", low=1.2, central=2.0, high=3.2, unit="AUD_billions_per_year", expires="2028-06-30", rationale="Optional Module C: legacy ART merits review & prescriptive SIL safety-floor preservation.", no_source_reason="Optional safeguard schedule; off by default.")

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
            "total_payments_b": total_payments_b,
            "sil_payments_b": sil_payments_b,
            "non_sil_payments_b": non_sil_payments_b,
            "non_sil_ex_intermediary_b": non_sil_ex_intermediary_b,
            "intermediary_spend_b": intermediary_spend_b,
            "art_ndis_lodgements": art_ndis_lodgements,
            "pc_2011_pre_ndis_total_b": pc_2011_pre_ndis_total_b,
        },
        "assumptions": {
            "ndis_r_sch1_non_sil_reset_share": sch1_non_sil_reset_share,
            "ndis_r_sch1_state_spillover_share": sch1_state_spillover_share,
            "ndis_r_sch1_carer_exit_loss_share": sch1_carer_exit_gni_loss_share,
            "ndis_r_sch2_intermediary_delete_share": sch2_intermediary_delete_share,
            "ndis_r_sch2_voucher_price_wedge_pct": sch2_voucher_price_wedge_pct,
            "ndis_r_sch2_elast_sr": sch2_elast_sr,
            "ndis_r_sch2_elast_lr": sch2_elast_lr,
            "ndis_r_sch2_rent_share": sch2_rent_share,
            "ndis_r_sch2_rent_dissip": sch2_rent_dissip,
            "ndis_r_sch2_pass_through": sch2_pass_through,
            "ndis_r_sch3_sil_tender_saving_share": sch3_sil_tender_saving_share,
            "ndis_r_sch3_sil_spillover_share": sch3_sil_spillover_share,
            "ndis_r_art_hours_before": sch3_art_hours_before,
            "ndis_r_art_hours_after": sch3_art_hours_after,
            "ndis_r_art_tp_before": sch3_art_tp_before,
            "ndis_r_art_tp_after": sch3_art_tp_after,
            "ndis_r_art_admin_saving_b": sch3_art_admin_saving_b,
            "ndis_r_ramp_sr": ramp_sr,
            "ndis_r_ramp_lr": ramp_lr,
            "ndis_r_real_borrowing_rate": real_borrowing_rate,
            "ndis_r_offshore_debt_share": offshore_debt_share,
            "ndis_r_corr_spillover_carer": corr_spill_carer,
            "ndis_r_mod_a_low_inc_exempt_b": mod_a_exempt_b,
            "ndis_r_mod_b_state_transition_b": mod_b_state_grant_b,
            "ndis_r_mod_c_sil_safety_art_b": mod_c_safety_art_b,
        },
    }
