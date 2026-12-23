"""
Competition & Consumer Act 2010 Reform Package Configuration (`packages/competition_cca/config.py`)
=================================================================================================
Every numeric input enters exclusively via `get()`, `convention()`, `assumption()`,
or `derive()` — zero unwrapped literals.
"""

from __future__ import annotations

from pathlib import Path

from core import Band, assumption, band_from_bounds, convention, derive, get

ROOT = Path(__file__).resolve().parents[2]

MECHANISMS: list[dict] = [
    {
        "id": "cca_sch1_repeal_part_iva_mandatory_mergers",
        "clause_unit": "Schedule 1 (Part IVA, Div 1A & s 50(3) Repeal Mandatory Suspensory Mergers)",
        "sections": ["45AW", "45AY", "45AZA", "50", "51ABA", "51ABB", "51ABE"],
        "recipe": "core/templates/entry_barrier.py",
        "theory_codes": ["M1", "M2", "M3", "M6", "M7", "M8", "D1", "D2", "D3"],
        "layer1_step": "delete",
        "losers": [
            {"group": "Competition-law and economic merger-clearance consultancies", "class": "rent"},
            {"group": "Inefficient incumbent rivals shielded from scale consolidation", "class": "rent"},
        ],
    },
    {
        "id": "cca_sch2_repeal_part_iiia_access_regime",
        "clause_unit": "Schedule 2 (Part IIIA ss 44B, 44G, 44H Repeal National Access Regime)",
        "sections": ["44B", "44G", "44H"],
        "recipe": "core/templates/entry_barrier.py",
        "theory_codes": ["M1", "M2", "M3", "M8", "M9", "D1", "D2"],
        "layer1_step": "delete",
        "losers": [
            {"group": "Opportunistic third-party access seekers litigating private infrastructure", "class": "rent"},
            {"group": "Access-declaration legal and economic advisory practices", "class": "rent"},
        ],
    },
    {
        "id": "cca_sch3_repeal_part_ivb_mandatory_codes_and_ivba",
        "clause_unit": "Schedule 3 (Part IVB ss 51ACA, 51ACB, 51AE & Part IVBA s 52A Repeal Mandatory Codes)",
        "sections": ["51ACA", "51ACB", "51AE", "52A"],
        "recipe": "core/templates/compliance_burden.py",
        "theory_codes": ["M6", "M7", "M9", "D1", "D2", "D3", "D4"],
        "layer1_step": "delete",
        "losers": [
            {"group": "Incumbent media conglomerates receiving compulsory Part IVBA transfers", "class": "rent"},
            {"group": "Mandatory-code compliance and statutory mediation intermediaries", "class": "rent"},
            {"group": "Small franchisees and growers transitioning to contract law", "class": "can_adjust"},
        ],
    },
]


def load_cca_inputs(root: Path = ROOT) -> dict[str, dict[str, Band]]:
    """Load all sourced, convention, and assumption inputs for `packages/competition_cca/`."""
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

    # 2. Sourced macro & non-overlapping ABS 5204 industry GVA inputs (all via get())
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

    # PC (2024) NCP benchmark (lower bound $26B/yr GDP uplift) for external sanity check
    pc_ncp_gdp_low_b = get(
        "pc_ncp_modelling_2024",
        {"type": "regex", "pattern": r"estimated \$(\d+)\u201345 billion in 2023-24 dollars", "scale": 1.0},
        unit="AUD_billions_per_year",
        root=root,
    )

    # Non-overlapping ABS 5204 Table 5 FY25-26 Current Prices GVA ($m -> $b, 1-based csv_cell)
    # Explicitly excludes Mining (112), Utilities (114), Construction (115) [epbc_energy]
    # and Retail (117), Accom (118), Health (127) [fair_work] to prevent cross-package double-counting.
    manufacturing_gva_b = get("abs_5204_table5_gva_by_industry", {"type": "csv_cell", "row": 77, "col": 113, "scale": 0.001}, unit="AUD_billions_per_year", root=root)
    wholesale_gva_b = get("abs_5204_table5_gva_by_industry", {"type": "csv_cell", "row": 77, "col": 116, "scale": 0.001}, unit="AUD_billions_per_year", root=root)
    info_media_telco_gva_b = get("abs_5204_table5_gva_by_industry", {"type": "csv_cell", "row": 77, "col": 120, "scale": 0.001}, unit="AUD_billions_per_year", root=root)
    finance_ins_gva_b = get("abs_5204_table5_gva_by_industry", {"type": "csv_cell", "row": 77, "col": 121, "scale": 0.001}, unit="AUD_billions_per_year", root=root)
    prof_services_gva_b = get("abs_5204_table5_gva_by_industry", {"type": "csv_cell", "row": 77, "col": 123, "scale": 0.001}, unit="AUD_billions_per_year", root=root)

    corporate_scale_base_gva_b = derive(
        "sum",
        [manufacturing_gva_b, wholesale_gva_b, info_media_telco_gva_b, finance_ins_gva_b, prof_services_gva_b],
        unit="AUD_billions_per_year",
    )

    # Schedule 2 base: Transport, postal and warehousing (col 119, strictly non-overlapping)
    transport_logistics_gva_b = get("abs_5204_table5_gva_by_industry", {"type": "csv_cell", "row": 77, "col": 119, "scale": 0.001}, unit="AUD_billions_per_year", root=root)

    # 3. Schedule 1 assumptions: Repeal Part IVA mandatory suspensory mergers & s 50(3) entrenchment
    merger_exposed_share = assumption(
        "cca_merger_exposed_gva_share",
        low=0.15, central=0.25, high=0.35,
        unit="share_of_gva",
        expires="2028-06-30",
        rationale="Share of non-overlapping corporate GVA operating in deal-active, scale-contestable markets affected by Part IVA standstill delays and s 50(3) entrenchment chilling.",
        no_source_reason="ABS industry GVA does not tag M&A-contestable sub-sectors directly.",
    )
    merger_wedge_pct = assumption(
        "cca_merger_wedge_pct",
        low=0.004, central=0.009, high=0.016,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Real cost/scale-efficiency wedge from mandatory pre-merger standstills, filing delays, and chilled bolt-on/scale consolidation.",
        no_source_reason="Part IVA commenced 1 Jan 2026; empirical Australian post-Part-IVA productivity drag is not yet directly observed.",
    )
    merger_elast_sr = assumption(
        "cca_merger_elast_sr",
        low=0.20, central=0.35, high=0.55,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Short-run output elasticity to capital-reallocation and scale cost reductions.",
        no_source_reason="Empirical short-run industry elasticity is a literature band.",
    )
    merger_elast_lr = assumption(
        "cca_merger_elast_lr",
        low=0.55, central=0.85, high=1.25,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Long-run output elasticity once scale consolidation and capital deployment mature (Le Chatelier LR >= SR).",
        no_source_reason="Long-run scale-consolidation elasticity is unobserved.",
    )
    rent_share_of_wedge = assumption(
        "cca_rent_share_of_wedge",
        low=0.25, central=0.45, high=0.65,
        unit="share_of_wedge",
        expires="2028-06-30",
        rationale="Share of merger/access gatekeeping wedge that is incumbent rent vs real resource/delay loss.",
        no_source_reason="Transfer vs deadweight split is not reported in national accounts.",
    )
    rent_dissipation_share = assumption(
        "cca_rent_dissipation_share",
        low=0.15, central=0.35, high=0.55,
        unit="share_of_rent",
        expires="2028-06-30",
        rationale="Posner-Tullock share of rents dissipated in ACCC submissions, third-party competitor complaints, and legal hold-up (strictly < 1).",
        no_source_reason="Rent dissipation share is an unobserved public-choice parameter.",
    )
    pass_through_rate = assumption(
        "cca_pass_through_rate",
        low=0.45, central=0.70, high=0.90,
        unit="share_passed_to_consumers",
        expires="2028-06-30",
        rationale="Share of scale and logistics cost reductions passed through to downstream firms and consumers.",
        no_source_reason="Pass-through varies across tradable and domestic service markets.",
    )
    # Net fiscal impact of repealing Part IVA: ACCC admin savings NET of foregone Part IVA cost-recovery filing fees
    part_iva_net_fiscal_saving_b = assumption(
        "cca_part_iva_net_fiscal_saving_b",
        low=-0.015, central=0.005, high=0.025,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Net annual Commonwealth budget impact of repealing Part IVA: ACCC merger-assessment & Tribunal outlays saved, strictly net of foregone Part IVA cost-recovery filing fees (may be slightly negative if fees exceed marginal ACCC cost).",
        no_source_reason="Full-year 2026-27 Part IVA fee receipts vs marginal ACCC staffing costs are not yet published in final outturn.",
    )

    # 4. Schedule 2 assumptions: Repeal Part IIIA National Access Regime (with infrastructure buildout lead-time ramp)
    part_iiia_exposed_share = assumption(
        "cca_part_iiia_exposed_gva_share",
        low=0.20, central=0.30, high=0.45,
        unit="share_of_gva",
        expires="2028-06-30",
        rationale="Share of Transport, Postal & Warehousing GVA in private ports, rail networks, and bulk-handling terminals exposed to Part IIIA declaration risk.",
        no_source_reason="ABS 5204 does not split private contestable logistics facilities from road/postal sub-sectors.",
    )
    part_iiia_holdup_wedge_pct = assumption(
        "cca_part_iiia_holdup_wedge_pct",
        low=0.005, central=0.012, high=0.022,
        unit="share_of_price",
        expires="2028-06-30",
        rationale="Real infrastructure capacity/investment hold-up wedge caused by asymmetric Part IIIA declaration and forced-access pricing risk.",
        no_source_reason="Counterfactual private port/rail capital deployment without Part IIIA is unobserved.",
    )
    part_iiia_elast_sr = assumption(
        "cca_part_iiia_elast_sr",
        low=0.15, central=0.30, high=0.45,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Short-run logistics/infrastructure throughput elasticity.",
        no_source_reason="Empirical SR freight/port throughput elasticity is a literature band.",
    )
    part_iiia_elast_lr = assumption(
        "cca_part_iiia_elast_lr",
        low=0.50, central=0.80, high=1.15,
        unit="elasticity",
        expires="2028-06-30",
        rationale="Long-run infrastructure capacity elasticity once greenfield expansions complete.",
        no_source_reason="Long-run private infrastructure supply elasticity is unobserved.",
    )
    infra_lead_years = assumption(
        "cca_infra_lead_years",
        low=1.5, central=2.5, high=4.0,
        unit="years",
        expires="2028-06-30",
        rationale="Physical engineering and construction lead time before new private port/rail capacity unlocked by Part IIIA repeal enters service (zero output credited during lead years).",
        no_source_reason="Lead times vary across brownfield terminal upgrades (1.5y) and greenfield rail/port spurs (4.0y).",
    )
    part_iiia_admin_saving_b = assumption(
        "cca_part_iiia_admin_saving_b",
        low=0.005, central=0.012, high=0.022,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Annual NCC declaration-inquiry, Ministerial review, and ACCC Part IIIA arbitration administrative outlays saved.",
        no_source_reason="NCC/ACCC annual reports bundle Part IIIA overhead with general competition functions.",
    )

    # 5. Schedule 3 assumptions: Repeal Part IVB mandatory codes & Part IVBA News Media Bargaining Code (compliance_burden)
    code_exposed_firms = assumption(
        "cca_code_exposed_firms",
        low=65000.0, central=95000.0, high=130000.0,
        unit="firms",
        expires="2028-06-30",
        rationale="Australian B2B enterprises (franchisors/franchisees, grocery/dairy/horticulture/oil/wheat-port counterparties, and digital/media firms) incurring recurring mandatory Part IVB/IVBA code compliance.",
        no_source_reason="Franchise Disclosure Register and industry-code rosters do not publish a single deduplicated entity count across all mandatory codes.",
    )
    code_hours_before = assumption(
        "cca_code_hours_before",
        low=16.0, central=28.0, high=44.0,
        unit="hours_per_firm_yr",
        expires="2028-06-30",
        rationale="Annual executive, legal, and administrative hours per firm complying with mandatory disclosure updates, registry filings, dispute procedures, and code audits.",
        no_source_reason="No single ABS survey measures recurring annual Part IVB/IVBA compliance hours across all codes.",
    )
    code_hours_after = assumption(
        "cca_code_hours_after",
        low=3.0, central=6.0, high=10.0,
        unit="hours_per_firm_yr",
        expires="2028-06-30",
        rationale="Residual commercial-contract governance hours under standard contract law and voluntary opt-in codes.",
        no_source_reason="Post-repeal voluntary governance hours are unobserved.",
    )
    code_touchpoints_before = assumption(
        "cca_code_touchpoints_before",
        low=3.0, central=5.0, high=8.0,
        unit="touchpoints_per_firm_yr",
        expires="2028-06-30",
        rationale="Annual statutory touchpoints per regulated firm (registry filings, mandatory disclosure updates, ACCC information notices, compulsory mediation).",
        no_source_reason="Touchpoint count is a structured regulatory-audit range.",
    )
    code_touchpoints_after = assumption(
        "cca_code_touchpoints_after",
        low=0.2, central=0.5, high=1.0,
        unit="touchpoints_per_firm_yr",
        expires="2028-06-30",
        rationale="Post-repeal annual touchpoints (voluntary opt-in or general ex post ACL enforcement only).",
        no_source_reason="Post-repeal touchpoint count is a structural range.",
    )
    code_admin_saving_b = assumption(
        "cca_code_admin_saving_b",
        low=0.010, central=0.020, high=0.035,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Annual ACCC mandatory-code administration, Franchise Register maintenance, and Part IVBA bargaining-code oversight outlays saved.",
        no_source_reason="ACCC Portfolio Budget Statements do not disaggregate per-code staffing costs across all mandatory codes.",
    )

    # 6. Fiscal / debt conventions, MC correlations, and Optional Module parameters
    real_borrowing_rate = assumption(
        "cca_real_borrowing_rate",
        low=0.015, central=0.020, high=0.030,
        unit="annual_real_rate",
        expires="2028-06-30",
        rationale="Long-run real Australian Government 10-year borrowing rate.",
        no_source_reason="Forward real CGS yield is market-varying.",
    )
    offshore_debt_share = assumption(
        "cca_offshore_debt_share",
        low=0.45, central=0.50, high=0.60,
        unit="share_of_cgs",
        expires="2028-06-30",
        rationale="Share of Australian Government Securities held by non-residents (AOFM benchmark ~50%).",
        no_source_reason="AOFM non-resident holding share fluctuates quarterly.",
    )
    corr_wedge_rent = assumption(
        "cca_corr_wedge_rent_share",
        low=0.15, central=0.35, high=0.55,
        unit="correlation",
        expires="2028-06-30",
        rationale="Positive correlation between merger/access gatekeeping wedge size and incumbent rent share.",
        no_source_reason="Joint structural correlation is unobserved.",
    )
    corr_sch1_sch2_wedges = assumption(
        "cca_corr_sch1_sch2_wedges",
        low=0.10, central=0.30, high=0.50,
        unit="correlation",
        expires="2028-06-30",
        rationale="Positive correlation between Schedule 1 (merger gatekeeping) and Schedule 2 (Part IIIA access hold-up) wedges reflecting common capital-market responsiveness.",
        no_source_reason="Cross-schedule behavioural correlation is unobserved.",
    )

    # Optional Module Ledger parameters (strictly off by default)
    mod_a_informal_desk_annual_b = assumption(
        "cca_mod_a_informal_desk_annual_b",
        low=0.008, central=0.012, high=0.018,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Optional Module A: 2-year non-suspensory voluntary ACCC informal clearance desk operating cost ($12M/yr for 2 years).",
        no_source_reason="Policy design parameter for optional transitional schedule.",
    )
    mod_a_active_years = assumption(
        "cca_mod_a_active_years",
        low=1.5, central=2.0, high=3.0,
        unit="years",
        expires="2028-06-30",
        rationale="Optional Module A statutory sunset duration (24 months central, 1.5-3.0y sensitivity for wind-down).",
        no_source_reason="Statutory sunset parameter with wind-down sensitivity.",
    )
    mod_b_mediation_voucher_annual_b = assumption(
        "cca_mod_b_mediation_voucher_annual_b",
        low=0.015, central=0.025, high=0.040,
        unit="AUD_billions_per_year",
        expires="2028-06-30",
        rationale="Optional Module B: 2-year small-business franchise & agribusiness commercial-mediation transition voucher ($25M/yr for 2 years).",
        no_source_reason="Policy design parameter for optional transition module.",
    )
    mod_b_active_years = assumption(
        "cca_mod_b_active_years",
        low=1.5, central=2.0, high=3.0,
        unit="years",
        expires="2028-06-30",
        rationale="Optional Module B statutory sunset duration (24 months central covering 18-month transition + settlement tail).",
        no_source_reason="Statutory sunset parameter with settlement-tail sensitivity.",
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
            "pc_ncp_gdp_low_b": pc_ncp_gdp_low_b,
            "manufacturing_gva_b": manufacturing_gva_b,
            "wholesale_gva_b": wholesale_gva_b,
            "info_media_telco_gva_b": info_media_telco_gva_b,
            "finance_ins_gva_b": finance_ins_gva_b,
            "prof_services_gva_b": prof_services_gva_b,
            "corporate_scale_base_gva_b": corporate_scale_base_gva_b,
            "transport_logistics_gva_b": transport_logistics_gva_b,
        },
        "assumptions": {
            "cca_merger_exposed_gva_share": merger_exposed_share,
            "cca_merger_wedge_pct": merger_wedge_pct,
            "cca_merger_elast_sr": merger_elast_sr,
            "cca_merger_elast_lr": merger_elast_lr,
            "cca_rent_share_of_wedge": rent_share_of_wedge,
            "cca_rent_dissipation_share": rent_dissipation_share,
            "cca_pass_through_rate": pass_through_rate,
            "cca_part_iva_net_fiscal_saving_b": part_iva_net_fiscal_saving_b,
            "cca_part_iiia_exposed_gva_share": part_iiia_exposed_share,
            "cca_part_iiia_holdup_wedge_pct": part_iiia_holdup_wedge_pct,
            "cca_part_iiia_elast_sr": part_iiia_elast_sr,
            "cca_part_iiia_elast_lr": part_iiia_elast_lr,
            "cca_infra_lead_years": infra_lead_years,
            "cca_part_iiia_admin_saving_b": part_iiia_admin_saving_b,
            "cca_code_exposed_firms": code_exposed_firms,
            "cca_code_hours_before": code_hours_before,
            "cca_code_hours_after": code_hours_after,
            "cca_code_touchpoints_before": code_touchpoints_before,
            "cca_code_touchpoints_after": code_touchpoints_after,
            "cca_code_admin_saving_b": code_admin_saving_b,
            "cca_real_borrowing_rate": real_borrowing_rate,
            "cca_offshore_debt_share": offshore_debt_share,
            "cca_corr_wedge_rent_share": corr_wedge_rent,
            "cca_corr_sch1_sch2_wedges": corr_sch1_sch2_wedges,
            "cca_mod_a_informal_desk_annual_b": mod_a_informal_desk_annual_b,
            "cca_mod_a_active_years": mod_a_active_years,
            "cca_mod_b_mediation_voucher_annual_b": mod_b_mediation_voucher_annual_b,
            "cca_mod_b_active_years": mod_b_active_years,
        },
    }
