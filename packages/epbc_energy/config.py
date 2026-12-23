"""
EPBC & Energy Reform Package Configuration (`packages/epbc_energy/config.py`)
=============================================================================
Every numeric input enters exclusively via `get()`, `convention()`, `assumption()`,
or `derive()` — zero unwrapped literals.
"""

from __future__ import annotations

from pathlib import Path

from core import Band, assumption, band_from_bounds, convention, derive, get

ROOT = Path(__file__).resolve().parents[2]

MECHANISMS: list[dict] = [
    {
        "id": "epbc_sch1_delete_nuclear_ban",
        "clause_unit": "Schedule 1 (s 140A Delete Nuclear Ban)",
        "sections": ["140A"],
        "recipe": "core/templates/entry_barrier.py",
        "theory_codes": ["M1", "M2", "M3", "M8"],
        "layer1_step": "delete",
        "losers": [
            {"group": "High-cost incumbent peak generators", "class": "rent"},
        ],
    },
    {
        "id": "epbc_sch2_delete_federal_veto_90d_clock",
        "clause_unit": "Schedule 2 (ss 67, 75, 130, 134 Notify-Over-Permit & 90d Clock)",
        "sections": ["67", "75", "130", "134"],
        "recipe": "core/templates/entry_barrier.py",
        "theory_codes": ["M1", "M2", "M7", "M8", "D1", "D2", "D3"],
        "layer1_step": "delete",
        "losers": [
            {"group": "Incumbent protected project operators", "class": "rent"},
            {"group": "Federal EIS approval consultancies", "class": "rent"},
        ],
    },
    {
        "id": "epbc_sch3_single_touch_state_devolution",
        "clause_unit": "Schedule 3 (s 146 Automatic Single-Touch State Accreditation)",
        "sections": ["146"],
        "recipe": "core/templates/compliance_burden.py",
        "theory_codes": ["M7", "D2", "D3", "D4"],
        "layer1_step": "automate",
        "losers": [
            {"group": "Duplicative federal assessment intermediaries", "class": "rent"},
            {"group": "Legacy dual-tier federal bureaucracy", "class": "can_adjust"},
        ],
    },
]


def load_epbc_inputs(root: Path = ROOT) -> dict[str, dict[str, Band]]:
    """Load all sourced, convention, and assumption inputs for `packages/epbc_energy/`."""
    # 1. Official OIA discounting conventions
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

    # 2. Sourced macro & industry GVA inputs (all via get())
    existing_residents = get("abs_erp_australia_q", {"type": "abs_csv_latest", "scale": 1.0}, unit="persons", root=root)
    oia_hourly_wage = get(
        "oia_rbm_framework_2026",
        {"type": "regex", "pattern": r"\$(\d+\.\d+)\s*per hour", "occurrence": 0},
        unit="AUD_per_hour",
        root=root,
    )
    cpi_whole = get(
        "budget_2026_27_bp1_bs2",
        {"type": "regex", "pattern": r"Consumer price index\(e\)\s+2\.1\s+5\s+(\d+)\s+1/2", "scale": 0.01},
        unit="annual_rate",
        root=root,
    )
    cpi_half = get(
        "budget_2026_27_bp1_bs2",
        {"type": "regex", "pattern": r"Consumer price index\(e\)\s+2\.1\s+5\s+2\s+(\d+)/2", "scale": 0.005},
        unit="annual_rate",
        root=root,
    )
    cpi = derive("sum", [cpi_whole, cpi_half], unit="annual_rate")

    meb_low = get("twp2015_01_cao_et_al_2015", {"type": "regex", "pattern": r"\(that is, personal income\) is (\d+) cents", "scale": 0.01}, unit="dollars_dwl_per_dollar_revenue", root=root)
    meb_central = get("tran_wende_2017_wp652", {"type": "regex", "pattern": r"compared to (\d+) cents and 24 cents for the personal income", "occurrence": 0, "scale": 0.01}, unit="dollars_dwl_per_dollar_revenue", root=root)
    meb_high = get("murphy_2025_ttpi_wp10", {"type": "regex", "pattern": r"tax surcharge, which has an MEB of (\d+) per cent", "scale": 0.01}, unit="dollars_dwl_per_dollar_revenue", root=root)
    meb_rate = band_from_bounds(meb_low, meb_high, central_band=meb_central, unit="dollars_dwl_per_dollar_revenue", formula="cao2015_low_tw2017_central_murphy2025_high")

    # ABS 5204 Table 5 FY25-26 Current Prices GVA ($m -> $b, 1-based csv_cell)
    utilities_gva_b = get(
        "abs_5204_table5_gva_by_industry",
        {"type": "csv_cell", "row": 77, "col": 114, "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    mining_gva_b = get(
        "abs_5204_table5_gva_by_industry",
        {"type": "csv_cell", "row": 77, "col": 112, "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    construction_gva_b = get(
        "abs_5204_table5_gva_by_industry",
        {"type": "csv_cell", "row": 77, "col": 115, "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    major_project_base_gva_b = derive("sum", [mining_gva_b, construction_gva_b], unit="AUD_billions_per_year")

    # 3. Genuine structural / behavioural assumptions (banded, never bare literals)
    nuclear_wedge_pct = assumption(
        "epbc_s140a_nuclear_price_wedge_pct",
        low=0.015, central=0.035, high=0.065,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Long-run electricity cost wedge removed by repealing s 140A civil nuclear ban (applied after construction lead time; excludes AI-compute/industrial dynamism).",
        no_source_reason="Australia has zero domestic civil nuclear operational outturn due to the s 140A prohibition.",
    )
    nuclear_lead_years = assumption(
        "epbc_nuclear_construction_lead_years",
        low=6.0, central=7.0, high=9.0,
        unit="years",
        expires="2028-06-30",
        rationale="Minimum civil nuclear licensing and construction lead time before first grid generation ramps in Years 8-10.",
        no_source_reason="Australia has no domestic commercial nuclear buildout history; OECD SMR/large-reactor lead times span 6-12+ years.",
    )
    nuclear_elast_sr = assumption(
        "epbc_nuclear_elast_sr",
        low=0.10, central=0.20, high=0.35,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Short-run electricity demand/supply response magnitude.",
        no_source_reason="Post-repeal short-run response depends on private investment lead times.",
    )
    nuclear_elast_lr = assumption(
        "epbc_nuclear_elast_lr",
        low=0.40, central=0.70, high=1.10,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Long-run electricity demand/industrial load response magnitude (Le Chatelier LR >= SR).",
        no_source_reason="Long-run industrial load elasticity under firm baseload supply is unobserved domestically.",
    )
    epbc_exposed_share = assumption(
        "epbc_major_project_exposed_gva_share",
        low=0.12, central=0.20, high=0.30,
        unit="share_of_gva",
        expires="2028-06-30",
        rationale="Share of Mining + Construction GVA exposed to EPBC controlled-action referral delays.",
        no_source_reason="DCCEEW portal lists 8,150 referrals without project-level GVA linkage.",
    )
    epbc_exposed_gva_b = derive("multiply", [major_project_base_gva_b, epbc_exposed_share], unit="AUD_billions_per_year")

    epbc_delay_wedge_pct = assumption(
        "epbc_approval_delay_wedge_pct",
        low=0.015, central=0.030, high=0.055,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Implicit capital-cost & delay wedge removed by notify-over-permit + 90-day deemed-approval clock.",
        no_source_reason="Project-level IRR delay losses across EPBC referrals are not published by DCCEEW.",
    )
    epbc_elast_sr = assumption(
        "epbc_project_elast_sr",
        low=0.20, central=0.35, high=0.55,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Short-run project supply elasticity to permitting cost removal.",
        no_source_reason="No natural experiment of a federal 90-day deemed-approval clock exists in Australia.",
    )
    epbc_elast_lr = assumption(
        "epbc_project_elast_lr",
        low=0.60, central=1.00, high=1.50,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Long-run capital supply elasticity to permitting certainty (Le Chatelier LR >= SR).",
        no_source_reason="Long-run project pipeline elasticity is an unobserved structural parameter.",
    )
    rent_share_of_wedge = assumption(
        "epbc_rent_share_of_wedge",
        low=0.10, central=0.25, high=0.45,
        unit="share_of_wedge",
        expires="2028-06-30",
        rationale="Share of permitting/ban wedge that is incumbent rent vs real resource/delay cost.",
        no_source_reason="Incumbent rent vs deadweight delay decomposition is not directly reported in ABS accounts.",
    )
    rent_dissipation_share = assumption(
        "epbc_rent_dissipation_share",
        low=0.20, central=0.40, high=0.60,
        unit="share_of_rent",
        expires="2028-06-30",
        rationale="Posner-Tullock share of regulatory rent dissipated in lobbying and legal/EIS contests (strictly < 1).",
        no_source_reason="Rent dissipation share is an unobserved public-choice parameter.",
    )
    pass_through_rate = assumption(
        "epbc_pass_through_rate",
        low=0.40, central=0.65, high=0.90,
        unit="share_passed_to_consumers",
        expires="2028-06-30",
        rationale="Share of cost reduction passed through to downstream energy and construction buyers.",
        no_source_reason="Downstream pass-through varies across wholesale electricity and infrastructure markets.",
    )

    # Schedule 3: Single-touch state accreditation compliance savings
    annual_epbc_referrals = assumption(
        "epbc_annual_active_referrals",
        low=280.0, central=360.0, high=450.0,
        unit="referrals_per_year",
        expires="2028-06-30",
        rationale="Annual EPBC referrals subject to dual federal-state assessment (anchored to 8,150 total portal referrals over ~24 yrs).",
        no_source_reason="Annual prospective referral inflow fluctuates with commodity and energy investment cycles.",
    )
    hours_before = assumption(
        "epbc_compliance_hours_before",
        low=1200.0, central=2200.0, high=3500.0,
        unit="hours_per_referral",
        expires="2028-06-30",
        rationale="Proponent executive/engineering/legal hours per duplicative federal assessment.",
        no_source_reason="DCCEEW does not publish audited proponent compliance hours per referral.",
    )
    hours_after = assumption(
        "epbc_compliance_hours_after",
        low=80.0, central=150.0, high=250.0,
        unit="hours_per_referral",
        expires="2028-06-30",
        rationale="Residual notification hours under automatic single-touch state accreditation.",
        no_source_reason="Post-reform notification workflow is prospective.",
    )
    tp_before = assumption(
        "epbc_touchpoints_before",
        low=6.0, central=8.0, high=12.0,
        unit="touchpoints_per_year",
        expires="2028-06-30",
        rationale="Federal referral, RFI, stop-clock, variation, and audit touchpoints per project.",
        no_source_reason="Touchpoint count is a statutory workflow count.",
    )
    tp_after = assumption(
        "epbc_touchpoints_after",
        low=1.0, central=1.0, high=2.0,
        unit="touchpoints_per_year",
        expires="2028-06-30",
        rationale="Single automated state-accredited notification touchpoint.",
        no_source_reason="Post-reform notify-over-permit workflow is prospective.",
    )
    fed_admin_saving_b = assumption(
        "epbc_fed_admin_saving_b",
        low=0.06, central=0.12, high=0.20,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Annual Commonwealth assessment/NEPA administration saving from deleting duplicative federal approvals.",
        no_source_reason="DCCEEW PBS does not disaggregate marginal referral-processing savings under single-touch repeal.",
    )
    real_borrowing_rate = assumption(
        "epbc_real_borrowing_rate",
        low=0.015, central=0.020, high=0.030,
        unit="annual_real_rate",
        expires="2028-06-30",
        rationale="Real Commonwealth 10-year bond borrowing rate.",
        no_source_reason="Forward real yield curve is market-determined.",
    )
    offshore_debt_share = assumption(
        "epbc_offshore_debt_share",
        low=0.35, central=0.50, high=0.65,
        unit="share_of_debt",
        expires="2028-06-30",
        rationale="Non-resident share of marginal Commonwealth debt issuance (AOFM benchmark).",
        no_source_reason="Marginal offshore investor share fluctuates over time.",
    )
    # Optional Module Ledger cost inputs (off by default)
    mod_a_offset_fund_b = assumption(
        "epbc_mod_a_offset_fund_b",
        low=0.15, central=0.25, high=0.40,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Optional Module A: voluntary high-conservation landholder biodiversity offset fund.",
        no_source_reason="Optional policy schedule; off by default.",
    )
    mod_b_arpansa_b = assumption(
        "epbc_mod_b_arpansa_b",
        low=0.05, central=0.10, high=0.18,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Optional Module B: expanded ARPANSA civil nuclear safety & waste licensing capacity.",
        no_source_reason="Optional institutional schedule; off by default.",
    )

    corr_wedges = assumption(
        "epbc_corr_nuclear_delay_wedges",
        low=0.15, central=0.35, high=0.55,
        unit="correlation",
        expires="2028-06-30",
        rationale="Positive correlation between nuclear energy wedge and federal permitting delay wedge.",
        no_source_reason="Joint empirical covariance across unrepealed statutory wedges is unobserved.",
    )
    corr_rents = assumption(
        "epbc_corr_rent_share_dissipation",
        low=0.20, central=0.40, high=0.60,
        unit="correlation",
        expires="2028-06-30",
        rationale="Positive correlation between rent share of regulatory wedge and Posner-Tullock rent dissipation.",
        no_source_reason="Joint rent-dissipation covariance is an unobserved public-choice parameter.",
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
            "utilities_gva_b": utilities_gva_b,
            "mining_gva_b": mining_gva_b,
            "construction_gva_b": construction_gva_b,
            "major_project_base_gva_b": major_project_base_gva_b,
            "epbc_exposed_gva_b": epbc_exposed_gva_b,
        },
        "assumptions": {
            "epbc_s140a_nuclear_price_wedge_pct": nuclear_wedge_pct,
            "epbc_nuclear_construction_lead_years": nuclear_lead_years,
            "epbc_nuclear_elast_sr": nuclear_elast_sr,
            "epbc_nuclear_elast_lr": nuclear_elast_lr,
            "epbc_major_project_exposed_gva_share": epbc_exposed_share,
            "epbc_approval_delay_wedge_pct": epbc_delay_wedge_pct,
            "epbc_project_elast_sr": epbc_elast_sr,
            "epbc_project_elast_lr": epbc_elast_lr,
            "epbc_rent_share_of_wedge": rent_share_of_wedge,
            "epbc_rent_dissipation_share": rent_dissipation_share,
            "epbc_pass_through_rate": pass_through_rate,
            "epbc_annual_active_referrals": annual_epbc_referrals,
            "epbc_compliance_hours_before": hours_before,
            "epbc_compliance_hours_after": hours_after,
            "epbc_touchpoints_before": tp_before,
            "epbc_touchpoints_after": tp_after,
            "epbc_fed_admin_saving_b": fed_admin_saving_b,
            "epbc_real_borrowing_rate": real_borrowing_rate,
            "epbc_offshore_debt_share": offshore_debt_share,
            "epbc_mod_a_offset_fund_b": mod_a_offset_fund_b,
            "epbc_mod_b_arpansa_b": mod_b_arpansa_b,
            "epbc_corr_nuclear_delay_wedges": corr_wedges,
            "epbc_corr_rent_share_dissipation": corr_rents,
        },
    }
