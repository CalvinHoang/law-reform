"""
Sourced Inputs, Conventions, Assumptions & Mechanism Config for `research/competition_cca/`
==========================================================================================
Competition and Consumer Act 2010 (Cth) — Delete-first Federal reform package:
  - Schedule 1: Repeal Part IVA mandatory suspensory merger control (ss 51ABA-51ABZZU),
    repeal ss 50(5B), 50A(7A), 88(1A); restore ex post s 50/50A and voluntary s 88.
  - Schedule 2: Repeal Part IIIA National Access Regime (ss 44AA-44ZZR); preserve existing
    declarations/undertakings via Schedule 4 Transitional & Savings.
  - Schedule 3: Repeal mandatory B2B industry codes under Part IVB (s 51ACA, s 51ACB, s 51AE)
    while retaining voluntary opt-in industry codes and intact s 46 / ACL remedies.

Every primary figure enters via `get()` from SHA-256-verified sources in `sources/manifest.json`.
Every official discounting convention enters via `convention()`.
Every parametric judgement enters via `assumption()` with strict `low < high`, expiry,
rationale, and `no_source_reason`.
"""

from __future__ import annotations

from pathlib import Path

from core.data_entry import (
    assumption,
    band_from_bounds,
    convention,
    derive,
    get,
    policy,
    policy_date,
    structural,
)

ROOT = Path(__file__).resolve().parents[2]

MECHANISMS: list[dict] = [
    {
        "id": "cca_s1_repeal_part_iva_mergers",
        "clause_unit": "Schedule 1 — Repeal Part IVA Mandatory Suspensory Merger Control",
        "recipe": "compliance_burden",
        "theory_codes": ["M1", "M2", "M7", "M8", "D1", "D3"],
        "sections": ["45AV", "50", "50A", "51ABA", "51ABE", "51ABO", "51ABP", "51ABQ", "51ABX", "51ABZJ", "77D", "80AD", "81B", "88", "90", "100A"],
        "idea_ids": ["repeal_part_iva_mandatory_merger_control"],
        "additionality": {
            "booked_sources": ["budget_2026_27_bp2"],
            "search_terms": ["merger", "authorisation", "class exemption", "Competition and Consumer"],
            "overlap": "none",
            "reason": (
                "Budget Paper No. 2 line 3231 doubles maximum CCA/ACL penalties and line 3236 flags streamlining "
                "ACCC authorisation and class exemption powers under exceptional circumstances, while line 6236 "
                "funds general ACCC enforcement capacity. No Budget measure repeals Part IVA mandatory suspensory "
                "merger notifications or forgoes statutory filing fees, so Schedule 1 is wholly additional."
            ),
        },
        "fidelity_note": (
            "The unconstrained Stage -1 idea card ranged $2.5B-$18.0B including Cowen-Baumol second-order "
            "venture-exit liquidity, startup formation, and dynamic M&A productivity gains. Layer 2 models "
            "strictly the conservative 10-year static lower-bound floor: OIA RBM compliance-hour savings, "
            "direct deal-delay wedge relief, and net fiscal MEB minus an explicit Type II residual merger-harm offset."
        ),
        "losers": [
            {
                "group": "Specialist merger-clearance legal and economic advisory firms",
                "class": "rent",
                "mechanism": "Loss of mandatory Part IVA Phase 1 and Phase 2 notification filing and discovery fees",
            },
            {
                "group": "Customers in concentrated markets exposed to residual unchallenged mergers",
                "class": "can_adjust",
                "mechanism": "Residual Type II risk where an anticompetitive merger slips past ex post s 50 enforcement (explicitly bounded in GNI)",
            },
        ],
    },
    {
        "id": "cca_s2_repeal_part_iiia_access",
        "clause_unit": "Schedule 2 — Repeal Part IIIA National Access Regime",
        "recipe": "entry_barrier",
        "theory_codes": ["M1", "M2", "M3", "M8", "D1", "D2"],
        "sections": ["29O", "44AA", "44B", "44G", "44H"],
        "idea_ids": ["repeal_part_iiia_national_access_regime"],
        "additionality": {
            "booked_sources": ["budget_2026_27_bp2"],
            "search_terms": ["Part IIIA", "National Competition Council", "declared service", "access regime"],
            "overlap": "none",
            "reason": (
                "Zero measures in 2026-27 Budget Paper No. 2 repeal or wind down Part IIIA of the Competition "
                "and Consumer Act 2010 or reduce National Competition Council Part IIIA declaration resourcing. "
                "All Part IIIA administrative savings and infrastructure-efficiency gains are fully additional."
            ),
        },
        "fidelity_note": (
            "The unconstrained Stage -1 idea card ranged $3.0B-$22.0B including multi-decade greenfield rail, "
            "port, and logistics capital-magnetism compounding. Layer 2 models strictly the conservative 10-year "
            "static Harberger and Posner-Tullock lower-bound floor on exposed transport GVA net of an explicit "
            "Type II residual bottleneck-access harm offset."
        ),
        "losers": [
            {
                "group": "Third-party infrastructure access seekers relying on compulsory Part IIIA arbitration",
                "class": "can_adjust",
                "mechanism": "Loss of statutory option to seek forced below-commercial third-party access declarations; must negotiate commercially or rely on s 46",
            },
            {
                "group": "Regulatory access-litigation advisors and consultants",
                "class": "rent",
                "mechanism": "Elimination of protracted NCC, Ministerial, and Tribunal declaration litigation",
            },
        ],
    },
    {
        "id": "cca_s3_repeal_part_ivb_mandatory_codes",
        "clause_unit": "Schedule 3 — Repeal Part IVB Mandatory B2B Industry Codes",
        "recipe": "entry_barrier",
        "theory_codes": ["M1", "M2", "M3", "M7", "M8", "D1", "D3"],
        "sections": ["51ACA", "51ACB", "51AE"],
        "idea_ids": ["codes_repeal_part_ivb_b2b"],
        "additionality": {
            "booked_sources": ["budget_2026_27_bp2"],
            "search_terms": ["industry code", "ACCC", "enforcement capacity", "unfair trading"],
            "overlap": "partial",
            "netted_by": "unbooked_accc_code_admin_share",
            "reason": (
                "Budget Paper No. 2 lines 6236-6245 allocate $67.7m over four years for ACCC enforcement capacity "
                "and $9.0m for unfair trading practices and consumer guarantees. Because ACCC reprioritisation "
                "overlaps partly with code-supervision overhead, Schedule 3 nets out the booked share via "
                "unbooked_accc_code_admin_share so only unbooked mandatory-code savings are credited."
            ),
        },
        "fidelity_note": (
            "The unconstrained Stage -1 idea card ranged $4.0B-$25.0B including long-run franchise expansion "
            "and dynamic retail supply-chain innovation. Layer 2 models strictly the conservative 10-year static "
            "Harberger and Posner-Tullock wedge removal on exposed retail and agricultural GVA, excluding "
            "undissipated bargaining-rent transfers and compounding productivity upside."
        ),
        "losers": [
            {
                "group": "Franchisees and suppliers benefitting from mandatory code-prescribed contracting rents",
                "class": "can_adjust",
                "mechanism": "Transition from mandatory B2B statutory code terms to voluntary opt-in codes, contract law, s 46, and ACL unconscionable conduct remedies",
            },
            {
                "group": "Code compliance and mediation intermediaries",
                "class": "rent",
                "mechanism": "Reduced mandatory disclosure, audit, and statutory code-mediation demand",
            },
        ],
    },
]


def load_competition_inputs(*, root: Path = ROOT) -> dict:
    """Load all sourced, convention, structural, policy, and assumed inputs for `research/competition_cca/`."""
    # ------------------------------------------------------------------
    # 1. OFFICIAL CONVENTIONS (OIA Discounting Guidance PDF)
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

    # ------------------------------------------------------------------
    # 2. SOURCED MACRO, AGENCY, GVA & STATUTORY FEE ANCHORS (ALL via get())
    # ------------------------------------------------------------------
    existing_residents = get(
        "abs_erp_australia_q",
        {"type": "abs_csv_latest", "scale": 1.0},
        unit="persons",
        root=root,
    )
    oia_hourly_wage = get(
        "oia_rbm_framework_2026",
        {"type": "regex", "pattern": r"scaled up rate of \$(\d+\.\d+) per hour"},
        unit="AUD_per_hour",
        root=root,
    )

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

    wpi_whole = get(
        "budget_2026_27_bp1_bs2",
        {"type": "regex", "pattern": r"Wage price index\(f\)\s+3\.4\s+3 1/4\s+(\d+) 1/2", "scale": 0.01},
        unit="annual_rate",
        root=root,
    )
    wpi_half_num = get(
        "budget_2026_27_bp1_bs2",
        {"type": "regex", "pattern": r"Wage price index\(f\)\s+3\.4\s+3 1/4\s+3 (\d+)/2", "scale": 0.005},
        unit="annual_rate",
        root=root,
    )
    wpi_growth = derive("sum", [wpi_whole, wpi_half_num], unit="annual_rate")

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

    # Agency resourcing (2026-27 Budget Paper No. 4 Agency Resourcing Tables, $'000 -> $B)
    accc_total_resourcing_b = get(
        "budget_2026_27_bp4_tables",
        {"type": "regex", "pattern": r"Total 342,394 1,100 14,757 - - - - - 20 ([\d,]+)", "scale": 1e-6},
        unit="AUD_billions_per_year",
        root=root,
    )
    ncc_total_resourcing_b = get(
        "budget_2026_27_bp4_tables",
        {"type": "regex", "pattern": r"Competition Council[\s\S]{0,120}?Total ([\d,]+) - - - - - - - -", "scale": 1e-6},
        unit="AUD_billions_per_year",
        root=root,
    )

    # Statutory merger fees (F2025L00753 Explanatory Statement, AUD -> $B)
    merger_phase1_fee_b = get(
        "f2025l00753_es",
        {"type": "regex", "pattern": r"prescribes a fee of \$([\d,]+) to notify a proposed acquisition", "scale": 1e-9},
        unit="AUD_billions_per_event",
        root=root,
    )
    merger_phase2_fee_b = get(
        "f2025l00753_es",
        {"type": "regex", "pattern": r"prescribes an additional fee of \$([\d,]+) to be paid by the notifying party", "scale": 1e-9},
        unit="AUD_billions_per_event",
        root=root,
    )

    # ABS 5204.0 Table 5 Industry GVA (2025-26 Current prices, $M -> $B)
    gva_transport_b = get(
        "abs_5204_table5_gva_by_industry",
        {"type": "csv_cell", "row": 77, "col": 119, "row_contains": "2026-06-01", "scale": 0.001, "expected_classification": "ANZSIC"},
        unit="AUD_billions_per_year",
        root=root,
    )
    gva_retail_b = get(
        "abs_5204_table5_gva_by_industry",
        {"type": "csv_cell", "row": 77, "col": 117, "row_contains": "2026-06-01", "scale": 0.001, "expected_classification": "ANZSIC"},
        unit="AUD_billions_per_year",
        root=root,
    )
    gva_agriculture_b = get(
        "abs_5204_table5_gva_by_industry",
        {"type": "csv_cell", "row": 77, "col": 111, "row_contains": "2026-06-01", "scale": 0.001, "expected_classification": "ANZSIC"},
        unit="AUD_billions_per_year",
        root=root,
    )
    gva_retail_ag_b = derive("sum", [gva_retail_b, gva_agriculture_b], unit="AUD_billions_per_year")

    # ------------------------------------------------------------------
    # 3. STRUCTURAL EXACT 0/1 & ENACTED POLICY PARAMETERS
    # ------------------------------------------------------------------
    zero_exact = structural("zero_exact", value=0.0, reason="Exact zero for non-applicable cap/licence fields and zero population delta.")
    one_exact = structural("one_exact", value=1.0, reason="Exact unit frequency (one compliance cycle per notified acquisition).")

    pol = {
        "costing_date": policy_date(
            "costing_date",
            value="2026-12-24",
            enacted_by="Package costing reference date",
            rationale="Costing reference date for the Competition and Consumer Amendment (Dynamic Markets and Deregulation) Bill 2026.",
        ),
        "commencement_date": policy_date(
            "commencement_date",
            value="2027-07-01",
            enacted_by="Clause 2 Commencement Table (Schedules 1 to 4)",
            rationale="Commences 1 July 2027 (start of FY 2027-28) to provide six months transitional notice for in-flight merger notifications, Part IIIA access users, and Part IVB code participants.",
        ),
        "review_years": policy(
            "review_years",
            value=5.0,
            unit="years",
            enacted_by="Clause 4 Statutory Review",
            rationale="Statutory post-implementation review five years after commencement.",
        ),
        "transitional_sunset_years": policy(
            "transitional_sunset_years",
            value=3.0,
            unit="years",
            enacted_by="Schedule 4 Transitional & Savings",
            rationale="Existing Part IIIA declarations and access undertakings expire no later than three years after commencement unless earlier expiring.",
        ),
        "part_iva_original_commencement_date": policy_date(
            "part_iva_original_commencement_date",
            value="2026-01-01",
            enacted_by="Schedule 1 Item 3 (section 50A heading amendment)",
            rationale="Original 1 January 2026 date inserted into the heading of section 50A by C2024A00137, omitted on repeal of Part IVA.",
        ),
        "clearance_immunity_months": policy(
            "clearance_immunity_months",
            value=12.0,
            unit="months",
            enacted_by="Schedule 4 Item 1 (Part IVA clearance transitional immunity)",
            rationale="Saved Part IVA clearance determinations remain exempt from section 50 for twelve months after commencement subject to any conditions imposed.",
        ),
        "fiscal_closure_tax_cut_share": policy(
            "fiscal_closure_tax_cut_share",
            value=0.0,
            unit="share",
            enacted_by="Standard fiscal closure convention",
            rationale="Net fiscal savings are allocated 100% to Commonwealth net debt reduction.",
        ),
        "fiscal_closure_debt_repay_share": policy(
            "fiscal_closure_debt_repay_share",
            value=1.0,
            unit="share",
            enacted_by="Standard fiscal closure convention",
            rationale="Net fiscal savings reduce Commonwealth net debt (MEB via deferred future taxes + offshore interest saved).",
        ),
        "fiscal_closure_spending_share": policy(
            "fiscal_closure_spending_share",
            value=0.0,
            unit="share",
            enacted_by="Standard fiscal closure convention",
            rationale="Zero net fiscal savings recycled into new spending.",
        ),
        "mod1_megadeal_retained_share": policy(
            "mod1_megadeal_retained_share",
            value=0.25,
            unit="share",
            enacted_by="Optional Module 1 — Mega-Merger Safe Harbour (off by default)",
            rationale="If switched on, retains mandatory filing for the top 25% of mega-deals (>$500m), foregoing 25% of Schedule 1 compliance/efficiency gains.",
        ),
        "mod2_bottleneck_retained_share": policy(
            "mod2_bottleneck_retained_share",
            value=0.30,
            unit="share",
            enacted_by="Optional Module 2 — Formulaic Bottleneck Access (off by default)",
            rationale="If switched on, retains formulaic access pricing on 30% of exposed monopoly port/rail GVA, foregoing 30% of Schedule 2 efficiency gains.",
        ),
        "mod3_micro_code_retained_share": policy(
            "mod3_micro_code_retained_share",
            value=0.15,
            unit="share",
            enacted_by="Optional Module 3 — Micro-Enterprise Code Safe Harbour (off by default)",
            rationale="If switched on, retains a mandatory micro-enterprise (<$2m) dispute safe harbour covering 15% of Schedule 3 code compliance scope.",
        ),
    }

    # ------------------------------------------------------------------
    # 4. EXPLICIT BANDED ASSUMPTIONS (strict low < high, non-expired)
    # ------------------------------------------------------------------
    assump = {
        # Macro / Debt servicing parameters (shared Australian Treasury/AOFM bands)
        "real_borrowing_rate": assumption(
            "real_borrowing_rate",
            low=0.015,
            central=0.020,
            high=0.030,
            unit="annual_real_rate",
            expires="2028-12-31",
            rationale="Real 10-year Australian Government bond yield band for long-run debt servicing.",
            no_source_reason="Forward real CGS yields over 10 years are a macro parameter band rather than a single statutory figure.",
        ),
        "offshore_debt_share": assumption(
            "offshore_debt_share",
            low=0.45,
            central=0.52,
            high=0.60,
            unit="share",
            expires="2028-12-31",
            rationale="Non-resident share of Commonwealth Government Securities on issue (AOFM historical band).",
            no_source_reason="Future non-resident CGS holding share varies with global capital flows; banded around recent AOFM averages.",
        ),
        "debt_deferral_years": assumption(
            "debt_deferral_years",
            low=5.0,
            central=10.0,
            high=15.0,
            unit="years",
            expires="2028-12-31",
            rationale="Assumed horizon over which debt reduction avoids future distortionary taxation.",
            no_source_reason="Long-run fiscal consolidation timing is a standard public-finance modelling judgement.",
        ),
        # Schedule 1: Part IVA Mandatory Mergers
        "annual_notified_mergers": assumption(
            "annual_notified_mergers",
            low=300.0,
            central=400.0,
            high=550.0,
            unit="deals_per_year",
            expires="2028-12-31",
            rationale="Expected annual mandatory merger notifications under F2025L00753 ($200m/$50m, $250m transaction, $500m group, and supermarket thresholds).",
            no_source_reason="Mandatory regime commenced 1 January 2026; full-year realised notification volume is not yet published in an audited annual report.",
        ),
        "phase2_merger_count": assumption(
            "phase2_merger_count",
            low=6.0,
            central=12.0,
            high=20.0,
            unit="deals_per_year",
            expires="2028-12-31",
            rationale="Annual notified mergers escalated to Phase 2 in-depth review attracting the $952,000 fee.",
            no_source_reason="First full year of Phase 2 escalations under Part IVA is still underway; wide range reflects ~2-4% escalation rate.",
        ),
        "merger_hours_before": assumption(
            "merger_hours_before",
            low=450.0,
            central=750.0,
            high=1200.0,
            unit="hours_per_deal",
            expires="2028-12-31",
            rationale="Combined executive, internal legal, and external economic/legal compliance hours per mandatory Part IVA filing (including Division 3 document production).",
            no_source_reason="OIA RBM framework supplies the hourly wage ($91.54/hr) but does not publish firm-level hours under the 2026 mandatory merger forms.",
        ),
        "merger_hours_after": assumption(
            "merger_hours_after",
            low=40.0,
            central=80.0,
            high=150.0,
            unit="hours_per_deal",
            expires="2028-12-31",
            rationale="Residual self-assessment and voluntary informal/s 88 clearance hours per transaction after repealing Part IVA.",
            no_source_reason="Counterfactual voluntary self-assessment time varies widely between benign deals (near zero) and borderline deals.",
        ),
        "merger_touchpoints_before": assumption(
            "merger_touchpoints_before",
            low=2.5,
            central=3.5,
            high=5.0,
            unit="touchpoints_per_deal",
            expires="2028-12-31",
            rationale="Formal pre-notification, Phase 1 filing, information requests, and statutory stay clearances per deal under Part IVA (D3).",
            no_source_reason="Operational touchpoint counts per deal are not published as a single official series.",
        ),
        "merger_touchpoints_after": assumption(
            "merger_touchpoints_after",
            low=0.1,
            central=0.25,
            high=0.5,
            unit="touchpoints_per_deal",
            expires="2028-12-31",
            rationale="Average state touchpoints per deal post-repeal (zero for ~80-90% of benign deals; voluntary s 88 or ex post s 50 inquiry only for borderline deals).",
            no_source_reason="Post-repeal voluntary interaction rate depends on firm risk appetite under restored s 50.",
        ),
        "accc_merger_admin_share": assumption(
            "accc_merger_admin_share",
            low=0.08,
            central=0.12,
            high=0.16,
            unit="share_of_accc_budget",
            expires="2028-12-31",
            rationale="Share of ACCC total resourcing ($358.3m) dedicated to Part IVA mandatory merger assessment, register operation, and Phase 1/2 teams.",
            no_source_reason="Budget Paper No. 4 reports ACCC Outcome 1 total resourcing without disaggregating the Merger Investigations Branch line item.",
        ),
        "merger_delay_wedge_b": assumption(
            "merger_delay_wedge_b",
            low=0.08,
            central=0.18,
            high=0.35,
            unit="AUD_billions_per_year",
            expires="2028-12-31",
            rationale="Direct static economic cost of statutory suspensory deal delays (30-120 business days) and aborted benign small/mid-cap acquisitions.",
            no_source_reason="No official Treasury/ABS dataset directly measures realised deal-delay synergy loss under the 2026 regime; conservatively banded.",
        ),
        "type2_merger_harm_b": assumption(
            "type2_merger_harm_b",
            low=0.02,
            central=0.06,
            high=0.14,
            unit="AUD_billions_per_year",
            expires="2028-12-31",
            rationale="Bounded Type II residual competition-harm offset: deadweight loss from any anticompetitive mergers that slip past ex post s 50/50A enforcement.",
            no_source_reason="Counterfactual Type II enforcement leakage under restored s 50 is unobservable and must be explicitly bounded rather than assumed zero.",
        ),
        # Schedule 2: Part IIIA National Access Regime
        "part_iiia_exposed_gva_share": assumption(
            "part_iiia_exposed_gva_share",
            low=0.25,
            central=0.40,
            high=0.55,
            unit="share_of_transport_gva",
            expires="2028-12-31",
            rationale="Share of ABS Transport, postal and warehousing GVA ($134.59B) in capital-intensive rail, port, pipeline, and airport infrastructure exposed to Part IIIA declaration risk.",
            no_source_reason="ABS 5204 Table 5 aggregates road, air, rail, pipeline, and storage services; exact Part IIIA-contestable asset share is banded.",
        ),
        "part_iiia_price_wedge_pct": assumption(
            "part_iiia_price_wedge_pct",
            low=0.003,
            central=0.007,
            high=0.012,
            unit="share_of_price",
            expires="2028-12-31",
            rationale="Implicit cost-of-capital and declaration-litigation wedge imposed by Part IIIA asymmetric access risk on exposed infrastructure GVA.",
            no_source_reason="PC (2013) documents multi-hundred-million-dollar dispute costs and investment chilling qualitatively without a single economy-wide percentage wedge.",
        ),
        "part_iiia_elast_sr": assumption(
            "part_iiia_elast_sr",
            low=0.10,
            central=0.20,
            high=0.35,
            unit="elasticity",
            expires="2028-12-31",
            rationale="M2 short-run (Year 1) infrastructure output/utilisation elasticity to lower regulatory hurdle rates.",
            no_source_reason="Short-run infrastructure supply is capital-inelastic; banded conservatively.",
        ),
        "part_iiia_elast_lr": assumption(
            "part_iiia_elast_lr",
            low=0.35,
            central=0.55,
            high=0.85,
            unit="elasticity",
            expires="2028-12-31",
            rationale="M2 long-run infrastructure capacity and investment elasticity after Part IIIA repeal.",
            no_source_reason="Long-run infrastructure investment elasticity varies across rail, port, and logistics projects.",
        ),
        "part_iiia_rent_share": assumption(
            "part_iiia_rent_share",
            low=0.15,
            central=0.25,
            high=0.40,
            unit="share_of_wedge",
            expires="2028-12-31",
            rationale="Share of the Part IIIA wedge representing contestable access-rent transfers rather than pure real resource/capital-delay cost.",
            no_source_reason="Decomposition between pure resource cost and rent transfer is an industrial-organisation judgement.",
        ),
        "part_iiia_rent_dissipation": assumption(
            "part_iiia_rent_dissipation",
            low=0.35,
            central=0.55,
            high=0.72,
            unit="share_of_rent",
            expires="2028-12-31",
            rationale="M8 Posner-Tullock share of Part IIIA access rents dissipated in multi-year NCC, Tribunal, and Federal Court litigation.",
            no_source_reason="Rent dissipation shares cannot be observed directly; banded inside (0, 1) per theory_reference.md.",
        ),
        "part_iiia_pass_through": assumption(
            "part_iiia_pass_through",
            low=0.30,
            central=0.50,
            high=0.80,
            unit="share_passed_to_consumers",
            expires="2028-12-31",
            rationale="M3 central pass-through rate for infrastructure cost reductions (entry_barrier also reports 0/50/100%).",
            no_source_reason="Pass-through across bulk freight and logistics chains varies by contract structure.",
        ),
        "ncc_part_iiia_share": assumption(
            "ncc_part_iiia_share",
            low=0.55,
            central=0.75,
            high=0.90,
            unit="share_of_ncc_budget",
            expires="2028-12-31",
            rationale="Share of NCC resourcing ($3.25m/yr) attributable to Part IIIA declaration work (retaining residual NCP IGA functions).",
            no_source_reason="BP4 reports total NCC Outcome 1 resourcing without splitting Part IIIA vs NCP IGA spend.",
        ),
        "type2_access_harm_b": assumption(
            "type2_access_harm_b",
            low=0.03,
            central=0.08,
            high=0.18,
            unit="AUD_billions_per_year",
            expires="2028-12-31",
            rationale="Bounded Type II residual bottleneck-access harm offset: deadweight loss from any monopoly refusal-to-deal not addressed by s 46 or bilateral contracting.",
            no_source_reason="Counterfactual refusal-to-deal harm without Part IIIA is unobservable and must be explicitly bounded.",
        ),
        # Schedule 3: Part IVB Mandatory B2B Industry Codes
        "part_ivb_exposed_gva_share": assumption(
            "part_ivb_exposed_gva_share",
            low=0.25,
            central=0.35,
            high=0.50,
            unit="share_of_retail_ag_gva",
            expires="2028-12-31",
            rationale="Share of combined ABS Retail ($119.28B) and Agriculture ($65.10B) GVA governed by mandatory Part IVB codes (Franchising, Food & Grocery, Dairy, Horticulture, Fuel).",
            no_source_reason="ABS 5204 Table 5 reports ANZSIC division totals rather than code-specific turnover shares.",
        ),
        "part_ivb_price_wedge_pct": assumption(
            "part_ivb_price_wedge_pct",
            low=0.003,
            central=0.0065,
            high=0.011,
            unit="share_of_price",
            expires="2028-12-31",
            rationale="Implicit contracting rigidity, legal compliance, and $10m-penalty risk-aversion wedge imposed by mandatory Part IVB B2B codes.",
            no_source_reason="Treasury/OIA code statements assess individual codes qualitatively ('low impact'); combined economy-wide B2B rigidity wedge is banded conservatively.",
        ),
        "part_ivb_elast_sr": assumption(
            "part_ivb_elast_sr",
            low=0.15,
            central=0.25,
            high=0.40,
            unit="elasticity",
            expires="2028-12-31",
            rationale="M2 short-run retail/supply-chain elasticity to removal of mandatory B2B code rigidities.",
            no_source_reason="Short-run contract renegotiation is staggered across multi-year franchise and grocery supply agreements.",
        ),
        "part_ivb_elast_lr": assumption(
            "part_ivb_elast_lr",
            low=0.40,
            central=0.60,
            high=0.90,
            unit="elasticity",
            expires="2028-12-31",
            rationale="M2 long-run supply-chain and franchising expansion elasticity.",
            no_source_reason="Long-run B2B supply elasticity varies across grocery, franchising, and agricultural sub-sectors.",
        ),
        "part_ivb_rent_share": assumption(
            "part_ivb_rent_share",
            low=0.20,
            central=0.35,
            high=0.50,
            unit="share_of_wedge",
            expires="2028-12-31",
            rationale="Share of the Part IVB wedge that represents pure bargaining-rent transfer (excluded from GNI) vs real compliance/contracting deadweight cost.",
            no_source_reason="Split between contracting-efficiency loss and intra-chain rent transfer is a structural IO judgement.",
        ),
        "part_ivb_rent_dissipation": assumption(
            "part_ivb_rent_dissipation",
            low=0.25,
            central=0.45,
            high=0.65,
            unit="share_of_rent",
            expires="2028-12-31",
            rationale="M8 Posner-Tullock share of Part IVB code rents dissipated in lobbying, mandatory mediation, and compliance overhead.",
            no_source_reason="Rent dissipation shares are banded inside (0, 1) per theory_reference.md.",
        ),
        "part_ivb_pass_through": assumption(
            "part_ivb_pass_through",
            low=0.35,
            central=0.55,
            high=0.85,
            unit="share_passed_to_consumers",
            expires="2028-12-31",
            rationale="M3 central pass-through rate in competitive retail and grocery supply chains.",
            no_source_reason="Retail pass-through varies by category; entry_barrier also emits 0/50/100% sensitivities.",
        ),
        "accc_code_admin_share": assumption(
            "accc_code_admin_share",
            low=0.025,
            central=0.04,
            high=0.06,
            unit="share_of_accc_budget",
            expires="2028-12-31",
            rationale="Share of ACCC total resourcing ($358.3m) spent administering mandatory Part IVB B2B codes.",
            no_source_reason="BP4 reports ACCC Outcome 1 total without breaking out Part IVB code-administration staffing.",
        ),
        "unbooked_accc_code_admin_share": assumption(
            "unbooked_accc_code_admin_share",
            low=0.70,
            central=0.85,
            high=0.95,
            unit="share",
            expires="2028-12-31",
            rationale="Gate 12 additionality netting factor: share of ACCC Part IVB code savings not already offset by BP2 2026-27 ACCC reprioritisation (lines 6236-6259).",
            no_source_reason="BP2 does not publish an itemised breakdown of ACCC internal reprioritisation across statutory parts.",
        ),
        # Shared behavioural ramp & declared MC correlations
        "ramp_sr_share": assumption(
            "ramp_sr_share",
            low=0.35,
            central=0.50,
            high=0.65,
            unit="share",
            expires="2028-12-31",
            rationale="M2 Year-1 behavioural adjustment share after commencement (transitional contracts and deal pipelines adjust gradually).",
            no_source_reason="First-year adjustment pace across multi-year B2B contracts and M&A pipelines is a behavioural band.",
        ),
        "ramp_lr_share": assumption(
            "ramp_lr_share",
            low=0.85,
            central=0.95,
            high=1.00,
            unit="share",
            expires="2028-12-31",
            rationale="M2 steady-state long-run realisation share of static deregulation gains.",
            no_source_reason="Long-run realisation share is bounded below or equal to 1.0 to reflect residual friction.",
        ),
        "corr_wedges_iiia_ivb": assumption(
            "corr_wedges_iiia_ivb",
            low=0.15,
            central=0.35,
            high=0.55,
            unit="correlation",
            expires="2028-12-31",
            rationale="Positive correlation between Part IIIA and Part IVB regulatory-wedge magnitudes (shared economy-wide regulatory burden).",
            no_source_reason="Cross-regime regulatory-wedge correlation is a Monte Carlo modelling assumption.",
        ),
        "corr_type2_merger_access": assumption(
            "corr_type2_merger_access",
            low=0.20,
            central=0.40,
            high=0.60,
            unit="correlation",
            expires="2028-12-31",
            rationale="Positive correlation between Type II residual merger harm and Type II residual access harm (shared ex post enforcement effectiveness).",
            no_source_reason="Cross-regime enforcement effectiveness correlation is a Monte Carlo modelling assumption.",
        ),
    }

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
            "wpi_growth": wpi_growth,
            "meb_rate": meb_rate,
            "accc_total_resourcing_b": accc_total_resourcing_b,
            "ncc_total_resourcing_b": ncc_total_resourcing_b,
            "merger_phase1_fee_b": merger_phase1_fee_b,
            "merger_phase2_fee_b": merger_phase2_fee_b,
            "gva_transport_b": gva_transport_b,
            "gva_retail_b": gva_retail_b,
            "gva_agriculture_b": gva_agriculture_b,
            "gva_retail_ag_b": gva_retail_ag_b,
        },
        "structural": {
            "zero_exact": zero_exact,
            "one_exact": one_exact,
        },
        "policy": pol,
        "assumptions": assump,
    }
