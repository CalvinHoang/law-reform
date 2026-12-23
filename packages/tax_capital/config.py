"""
Tax & Capital Reform Package Configuration (`packages/tax_capital/config.py`)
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
        "id": "tax_sch1_cut_corporate_rate_delete_s23aa",
        "clause_unit": "Schedule 1 (ITRA ss 23, 23AA Flat 20% Company Rate)",
        "sections": ["23", "23AA"],
        "recipe": "core/templates/tax_change.py",
        "theory_codes": ["M1", "M2", "M3", "M7", "M9", "D1", "D2"],
        "layer1_step": "delete",
        "losers": [
            {"group": "Corporate tax-structuring intermediaries", "class": "rent"},
            {"group": "Foreign treasury revenue collectors", "class": "can_adjust"},
        ],
    },
    {
        "id": "tax_sch2_permanent_full_expensing_div40",
        "clause_unit": "Schedule 2 (ITAA ss 40-25, 40-80 Permanent Full Expensing)",
        "sections": ["40-25", "40-80"],
        "recipe": "core/templates/tax_change.py",
        "theory_codes": ["M2", "M7", "M9", "D2", "D3"],
        "layer1_step": "delete",
        "losers": [
            {"group": "Depreciation-schedule compliance intermediaries", "class": "rent"},
        ],
    },
    {
        "id": "tax_sch3_diamond_mirrlees_consumption_switch",
        "clause_unit": "Schedule 3 (ITRA s 12 Broad Consumption Tax Switch)",
        "sections": ["12"],
        "recipe": "core/templates/tax_change.py",
        "theory_codes": ["M2", "M3", "M7", "M9", "C1"],
        "layer1_step": "replace_with_market",
        "losers": [
            {"group": "Uncompensated final consumers (Module A addresses low-income)", "class": "can_adjust"},
        ],
    },
]


def load_tax_capital_inputs(root: Path = ROOT) -> dict[str, dict[str, Band]]:
    """Load all sourced, convention, and assumption inputs for `packages/tax_capital/`."""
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
    cpi_whole = get("budget_2026_27_bp1_bs2", {"type": "regex", "pattern": r"Consumer price index\(e\)\s+2\.1\s+5\s+(\d+)\s+1/2", "scale": 0.01}, unit="annual_rate", root=root)
    cpi_half = get("budget_2026_27_bp1_bs2", {"type": "regex", "pattern": r"Consumer price index\(e\)\s+2\.1\s+5\s+2\s+(\d+)/2", "scale": 0.005}, unit="annual_rate", root=root)
    cpi = derive("sum", [cpi_whole, cpi_half], unit="annual_rate")

    meb_low = get("twp2015_01_cao_et_al_2015", {"type": "regex", "pattern": r"\(that is, personal income\) is (\d+) cents", "scale": 0.01}, unit="dollars_dwl_per_dollar_revenue", root=root)
    meb_central = get("tran_wende_2017_wp652", {"type": "regex", "pattern": r"compared to (\d+) cents and 24 cents for the personal income", "occurrence": 0, "scale": 0.01}, unit="dollars_dwl_per_dollar_revenue", root=root)
    meb_high = get("murphy_2025_ttpi_wp10", {"type": "regex", "pattern": r"tax surcharge, which has an MEB of (\d+) per cent", "scale": 0.01}, unit="dollars_dwl_per_dollar_revenue", root=root)
    meb_rate = band_from_bounds(meb_low, meb_high, central_band=meb_central, unit="dollars_dwl_per_dollar_revenue", formula="cao2015_low_tw2017_central_murphy2025_high")

    # 2026-27 Budget BP1 Statement 5 Table 1 (1-based csv_cell, Col 23 = 2026-27 est $m -> $b)
    company_tax_rev_b = get(
        "budget_2026_27_bp1_s5_t1",
        {"type": "csv_cell", "row": 7, "col": 23, "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    gst_rev_b = get(
        "budget_2026_27_bp1_s5_t1",
        {"type": "csv_cell", "row": 11, "col": 23, "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    stat_corp_rate = convention(
        "itra_1986_s23_headline_company_rate",
        source_id="itra_1986_comp66",
        location={"type": "regex", "pattern": r"otherwise\u2014(\d+)%;", "occurrence": 0, "scale": 0.01},
        unit="share_of_price",
        rationale="Statutory headline company tax rate in ITRA 1986 s 23(2)(b) (30%).",
        root=root,
    )
    company_tax_base_b = derive("divide", [company_tax_rev_b, stat_corp_rate], unit="AUD_billions_per_year")

    # Statutory / policy rate parameters & behavioural elasticities (all banded assumptions)
    corp_rate_cut = assumption(
        "tax_corp_rate_change_pct",
        low=-0.10, central=-0.10, high=-0.099,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Policy lever: cut headline company tax rate by 10 percentage points (30% -> 20%).",
        no_source_reason="Statutory policy design parameter of the Bill.",
    )
    corp_elast_sr = assumption(
        "tax_corp_capital_elast_sr",
        low=0.30, central=0.50, high=0.75,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Short-run elasticity of corporate capital investment to statutory tax wedge.",
        no_source_reason="Empirical SR corporate capital elasticity spans 0.3-0.75 in small open economy CGE literature.",
    )
    corp_elast_lr = assumption(
        "tax_corp_capital_elast_lr",
        low=1.00, central=1.50, high=2.20,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Long-run mobile capital elasticity in a small open economy (Le Chatelier LR >= SR).",
        no_source_reason="Small open economy LR capital elasticity is a structural literature band (Murphy 2025 / Cao 2015).",
    )
    corp_supply_elast = assumption(
        "tax_corp_supply_elast",
        low=1.50, central=2.50, high=4.00,
        unit="elasticity",
        expires="2028-06-30",
        rationale="International capital supply elasticity to Australia (small open economy).",
        no_source_reason="Global capital supply elasticity is an unobserved structural parameter.",
    )
    franking_clawback_share = assumption(
        "tax_domestic_franking_clawback_share",
        low=0.25, central=0.35, high=0.45,
        unit="share_of_corp_rev_cut",
        expires="2028-06-30",
        rationale="Share of gross company tax cut clawed back via higher domestic personal/super top-up tax under Australian dividend imputation.",
        no_source_reason="Exact marginal franking-credit utilisation across resident vs foreign shareholders requires ATO microdata.",
    )

    # Schedule 2: Permanent full expensing (Div 40)
    expensing_base_share = assumption(
        "tax_expensing_eligible_base_share",
        low=0.35, central=0.45, high=0.55,
        unit="share_of_base",
        expires="2028-06-30",
        rationale="Share of corporate tax base represented by eligible depreciable capital investment.",
        no_source_reason="ATO corporate tax microdata on Div 40 depreciation pool is not published as a single scalar.",
    )
    expensing_base_b = derive("multiply", [company_tax_base_b, expensing_base_share], unit="AUD_billions_per_year")
    expensing_emtr_cut = assumption(
        "tax_expensing_emtr_reduction_pct",
        low=-0.045, central=-0.030, high=-0.015,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Effective marginal tax rate reduction on new capital from 100% immediate expensing vs Div 40 depreciation.",
        no_source_reason="Present-value depreciation timing wedge depends on asset-life mix and discount rate.",
    )
    expensing_existing_rate = assumption(
        "tax_expensing_existing_emtr_pct",
        low=0.18, central=0.20, high=0.22,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Post-Schedule-1 effective rate on depreciable capital prior to immediate expensing.",
        no_source_reason="Asset-weighted EMTR depends on firm financing mix.",
    )
    div40_compliance_saving_b = assumption(
        "tax_div40_compliance_saving_b",
        low=0.15, central=0.35, high=0.60,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Private & ATO annual compliance cost saving from deleting multi-year Div 40 depreciation registers.",
        no_source_reason="ATO does not publish audited compliance costs of Division 40 schedules alone.",
    )

    # Schedule 3: Broad consumption tax switch (Diamond-Mirrlees financing)
    gst_rate_existing = assumption(
        "tax_gst_existing_rate_pct",
        low=0.099, central=0.10, high=0.101,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Existing statutory GST rate (10%) on taxed consumption.",
        no_source_reason="Statutory rate anchor.",
    )
    gst_base_b = derive("divide", [gst_rev_b, gst_rate_existing], unit="AUD_billions_per_year")
    cons_rate_hike = assumption(
        "tax_consumption_rate_hike_pct",
        low=0.049, central=0.050, high=0.051,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Policy lever: +5 percentage point broad final-consumption tax switch (10% -> 15%) to finance corporate/capital tax deletion.",
        no_source_reason="Statutory policy design parameter of the Bill.",
    )
    cons_elast_sr = assumption(
        "tax_cons_elast_sr",
        low=0.10, central=0.18, high=0.28,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Short-run aggregate consumption elasticity to broad consumption tax.",
        no_source_reason="Aggregate consumption elasticity is a structural literature band.",
    )
    cons_elast_lr = assumption(
        "tax_cons_elast_lr",
        low=0.22, central=0.35, high=0.50,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Long-run aggregate consumption elasticity (substantially lower than mobile capital elasticity).",
        no_source_reason="Long-run broad consumption elasticity is a structural literature band.",
    )
    cons_supply_elast = assumption(
        "tax_cons_supply_elast",
        low=1.00, central=1.50, high=2.50,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Aggregate retail/consumption supply elasticity.",
        no_source_reason="Structural parameter for pass-through incidence.",
    )

    real_borrowing_rate = assumption(
        "tax_real_borrowing_rate",
        low=0.015, central=0.020, high=0.030,
        unit="annual_real_rate",
        expires="2028-06-30",
        rationale="Real Commonwealth 10-year bond borrowing rate.",
        no_source_reason="Forward real yield curve is market-determined.",
    )
    offshore_debt_share = assumption(
        "tax_offshore_debt_share",
        low=0.35, central=0.50, high=0.65,
        unit="share_of_debt",
        expires="2028-06-30",
        rationale="Non-resident share of marginal Commonwealth debt issuance.",
        no_source_reason="Marginal offshore investor share fluctuates over time.",
    )
    corr_elast = assumption(
        "tax_corr_corp_cons_elast",
        low=0.15, central=0.35, high=0.55,
        unit="correlation",
        expires="2028-06-30",
        rationale="Positive correlation between corporate capital and consumption behavioural elasticities.",
        no_source_reason="Joint macro elasticity covariance is unobserved.",
    )
    mod_a_comp_b = assumption(
        "tax_mod_a_low_income_comp_b",
        low=4.5, central=6.0, high=8.0,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Optional Module A: automatic low-income household GST compensation top-up via Services Australia/ATO.",
        no_source_reason="Optional distributional module; off by default.",
    )
    mod_b_phase_b = assumption(
        "tax_mod_b_phase_delay_cost_b",
        low=0.8, central=1.2, high=1.8,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Optional Module B: 3-year phased corporate-rate transition administrative & delayed-efficiency cost.",
        no_source_reason="Optional transition schedule; off by default.",
    )

    return {
        "conventions": {
            "oia_r_low": oia_r_low,
            "oia_r_central": oia_r_central,
            "oia_r_high": oia_r_high,
            "stat_corp_rate": stat_corp_rate,
        },
        "sourced": {
            "existing_residents": existing_residents,
            "cpi": cpi,
            "meb_rate": meb_rate,
            "company_tax_rev_b": company_tax_rev_b,
            "company_tax_base_b": company_tax_base_b,
            "gst_rev_b": gst_rev_b,
            "gst_base_b": gst_base_b,
            "expensing_base_b": expensing_base_b,
        },
        "assumptions": {
            "tax_corp_rate_change_pct": corp_rate_cut,
            "tax_corp_capital_elast_sr": corp_elast_sr,
            "tax_corp_capital_elast_lr": corp_elast_lr,
            "tax_corp_supply_elast": corp_supply_elast,
            "tax_domestic_franking_clawback_share": franking_clawback_share,
            "tax_expensing_eligible_base_share": expensing_base_share,
            "tax_expensing_emtr_reduction_pct": expensing_emtr_cut,
            "tax_expensing_existing_emtr_pct": expensing_existing_rate,
            "tax_div40_compliance_saving_b": div40_compliance_saving_b,
            "tax_gst_existing_rate_pct": gst_rate_existing,
            "tax_consumption_rate_hike_pct": cons_rate_hike,
            "tax_cons_elast_sr": cons_elast_sr,
            "tax_cons_elast_lr": cons_elast_lr,
            "tax_cons_supply_elast": cons_supply_elast,
            "tax_real_borrowing_rate": real_borrowing_rate,
            "tax_offshore_debt_share": offshore_debt_share,
            "tax_corr_corp_cons_elast": corr_elast,
            "tax_mod_a_low_income_comp_b": mod_a_comp_b,
            "tax_mod_b_phase_delay_cost_b": mod_b_phase_b,
        },
    }
