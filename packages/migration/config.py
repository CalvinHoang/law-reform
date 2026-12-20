"""
Sourced Inputs, Conventions, Assumptions & Mechanism Config for `packages/migration/`
=====================================================================================
Follows Run 3 Step 3 & Step 5 rules:
  - Every primary figure enters via `get()` from SHA-256-verified sources in `sources/manifest.json`.
  - Official discounting conventions enter via `convention()`.
  - Every parametric judgement enters via `assumption()` with strict `low < high`, expiry,
    rationale, and `no_source_reason`.
  - Every number in `projects/migration/scripts/scenario_model.py` is either re-entered here
    with a reason or explicitly listed in `DROPPED_LEGACY_PARAMETERS` with a reason.
"""

from __future__ import annotations

from pathlib import Path

from core.data_entry import assumption, band_from_bounds, convention, derive, get, policy, policy_date, structural

ROOT = Path(__file__).resolve().parents[2]

MECHANISMS: list[dict] = [
    {
        "id": "mig_c1_lmt_compliance",
        "clause_unit": "Schedule 1 — Tier-1 LMT Exemption & STP Verification",
        "recipe": "compliance_burden",
        "theory_codes": ["M1", "M7", "D3"],
        "sections": ["140E", "140GB", "140GBA"],
        "additionality": {
            "booked_sources": ["budget_2026_27_bp2"],
            "search_terms": ["labour market testing", "Single Touch Payroll", "employer sponsored", "Skills in Demand"],
            "overlap": "none",
            "reason": (
                "No Budget measure removes labour market testing or changes employer nomination evidence. The only hit, "
                "Budget Paper No. 2 line 5993, extends Single Touch Payroll data sharing for child support assessments; "
                "it is a different use of the same payroll data and books no migration saving, so nothing is netted."
            ),
        },
        "losers": [
            {
                "group": "Migration agents and LMT recruitment intermediaries",
                "class": "rent",
                "mechanism": "Loss of mandatory Labour Market Testing compliance fees on Tier-1 nominations",
            }
        ],
    },
    {
        "id": "mig_c2_skilled_rebalance_fiscal",
        "clause_unit": "Schedule 2 — Wage-Tier Skilled Rebalance & Parent Fiscal Contribution",
        "block": "flows_to_gni",
        "theory_codes": ["M2", "M6", "M7", "C1"],
        "sections": ["31", "45", "140ZM"],
        "additionality": {
            "booked_sources": ["budget_2026_27_bp2"],
            "search_terms": ["Skill stream", "points test", "parent visa", "Contributory Parent"],
            "overlap": "partial",
            "netted_by": "unbooked_skill_shift_share",
            "reason": (
                "Budget Paper No. 2 lines 636-650 set the 2026-27 permanent program with most places in the Skill stream "
                "and reform the points test toward higher-skilled migrants. That books part of the shift Schedule 2 makes, "
                "so only the unbooked share of the skilled rebalance is counted. No measure prices parent visas."
            ),
        },
        "losers": [
            {
                "group": "Prospective parent-visa applicants facing actuarial fiscal contribution",
                "class": "vulnerable_or_capped",
                "mechanism": "Upfront actuarial health/aged-care contribution prices lifetime fiscal cost",
            },
        ],
    },
    {
        "id": "mig_c3_housing_congestion_trigger",
        "clause_unit": "Schedule 3 — Formulaic Housing-Capacity Trigger (s 85A)",
        "block": "flows_to_gni",
        "theory_codes": ["M1", "M6", "M8", "D1"],
        "sections": ["85"],
        "additionality": {
            "booked_sources": ["budget_2026_27_bp2", "budget_2026_27_bp1_bs2"],
            "search_terms": ["net overseas migration", "Working Holiday Maker", "student visa"],
            "overlap": "partial",
            "netted_by": "nom_budget_forecast",
            "reason": (
                "The Budget already forecasts net overseas migration falling to 225,000 a year (Statement 2 lines 580 and 594), "
                "through the planning level, Working Holiday Maker ballots and student-visa scrutiny in Budget Paper No. 2 "
                "lines 636-652. The trigger is costed against that forecast path, so it only removes migration above it."
            ),
        },
        "losers": [
            {
                "group": "Urban landowners and rent-seeking congestion beneficiaries",
                "class": "rent",
                "mechanism": "Lower excess metro housing demand reduces scarcity rent premiums",
            },
            {
                "group": "Universities, hospitality and farm employers reliant on non-skilled temporary visa holders",
                "class": "can_adjust",
                "mechanism": "s 85A throttles non-skilled temporary grants while migration exceeds dwelling capacity; adjust via wages, automation or purpose-built housing",
            },
            {
                "group": "Offshore non-skilled temporary applicants deferred when NOM exceeds dwelling capacity",
                "class": "can_adjust",
                "mechanism": "Queue deferral until net dwelling completions expand capacity",
            },
        ],
    },
]

# Explicit audit trail of legacy parameters in projects/migration/scripts/scenario_model.py
# that were intentionally DROPPED rather than copied in.
DROPPED_LEGACY_PARAMETERS: dict[str, str] = {
    "nonskilled_temp_reduction_persons (85,000 a year) and corr_housing_temp_reduction": (
        "Dropped: an assumed cut in non-skilled temporary arrivals has no legal mechanism in Schedule 2, "
        "which sets wage tiers and the parent contribution. The only provision that cuts those arrivals is "
        "the s 85A trigger, so the cut is now computed by core/blocks/capacity_cap.py as the excess of "
        "migration over dwelling capacity. Keeping the assumption as well would count the same arrivals twice."
    ),
    "AUS_GDP_PER_CAPITA_BASE (102_000) & labour_share (0.58) -> migrant_va_per_head": (
        "Dropped: counted incoming migrants' own wages/value-added as a per-capita GDP gain to "
        "existing residents. Replaced by general core/blocks/flows_to_gni.py which excludes newcomer "
        "own income from existing-resident GNI and divides strictly by existing residents."
    ),
    "RAMP_REALISTIC 15% hardcoded friction haircut ([0.30..0.85])": (
        "Dropped: arbitrary hardcoded haircut without behavioural basis. Replaced by M2 "
        "core/blocks/behavioural_ramp.py SR->LR ramp."
    ),
    "regional_net_m * 0.25 fiscal feedback inside Ledger A": (
        "Dropped: violates Ledger A / Charter of Budget Honesty rule excluding second-round macro "
        "feedback from budget cash balances."
    ),
    "housing_congestion_cost_m & welfare_ndis_tail_m subtracted from Ledger A fiscal balance": (
        "Dropped from Ledger A: housing congestion is a real Ledger B economic externality, not a "
        "Commonwealth cash outlay. Moved cleanly to Ledger B in Schedule 3."
    ),
    "hardcoded S0 NOM plateau (265_000) & S0 earnings (148k/88k/62k/22k/48k/38k)": (
        "Dropped: replaced by SHA-256-hashed ABS 34070DO004 Table 4.1 (2025-26 Australia NOM = 286,410) "
        "and ABS MSODC01 Table 3b (2023-24 Australia median personal income) via get()."
    ),
}


def load_migration_inputs(*, root: Path = ROOT) -> dict:
    """Load all sourced, convention, derived, and assumed inputs for `packages/migration/`."""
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

    # ------------------------------------------------------------------
    # 2. SOURCED MACRO & MIGRATION ANCHORS (ALL via get() from hashed sources)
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
    # Nominal growth of per-person fiscal amounts: Wage Price Index forecast for 2026-27 (3 1/2 per
    # cent), Budget 2026-27 Statement 2 Table 2.1. Taxes paid and the cost of public services both
    # move with nominal wages, so per-person amounts grow at this rate instead of staying flat.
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
    # Budget baseline for net overseas migration once the package is in force: 225,000 a year
    # from 2027-28 (Statement 2 Table 2.1 and note (i), "forecast to be 225,000 in 2028-29 and
    # 2029-30"). The Budget's planning levels, WHM ballots and student-visa scrutiny (Budget Paper
    # No. 2) already bring migration down to this path, so the package is costed against it, not
    # against the higher ABS outcome.
    nom_budget_forecast = get(
        "budget_2026_27_bp1_bs2",
        {"type": "regex", "pattern": r"Net overseas migration is forecast to be ([\d,]+) in 2028"},
        unit="persons_per_year",
        root=root,
    )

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

    # ABS 34070DO004 Table 4.1 (2025-26 Australia Arrivals & Departures, col 25)
    arr_total = get("abs_34070do004_t4_1", {"type": "csv_cell", "row": 32, "col": 25, "row_contains": "Total(i)"}, unit="persons_per_year", root=root)
    dep_total = get("abs_34070do004_t4_1", {"type": "csv_cell", "row": 49, "col": 25, "row_contains": "Total(i)"}, unit="persons_per_year", root=root)
    nom_total_base = derive("subtract", [arr_total, dep_total], unit="persons_per_year")

    arr_perm_skilled = get("abs_34070do004_t4_1", {"type": "csv_cell", "row": 17, "col": 25, "row_contains": "Skilled (permanent)"}, unit="persons_per_year", root=root)
    dep_perm_skilled = get("abs_34070do004_t4_1", {"type": "csv_cell", "row": 34, "col": 25, "row_contains": "Skilled (permanent)"}, unit="persons_per_year", root=root)
    nom_perm_skilled = derive("subtract", [arr_perm_skilled, dep_perm_skilled], unit="persons_per_year")

    arr_temp_skilled = get("abs_34070do004_t4_1", {"type": "csv_cell", "row": 25, "col": 25, "row_contains": "Skilled (temporary)"}, unit="persons_per_year", root=root)
    dep_temp_skilled = get("abs_34070do004_t4_1", {"type": "csv_cell", "row": 42, "col": 25, "row_contains": "Skilled (temporary)"}, unit="persons_per_year", root=root)
    nom_temp_skilled = derive("subtract", [arr_temp_skilled, dep_temp_skilled], unit="persons_per_year")
    nom_skilled_base = derive("sum", [nom_perm_skilled, nom_temp_skilled], unit="persons_per_year")

    arr_family = get("abs_34070do004_t4_1", {"type": "csv_cell", "row": 16, "col": 25, "row_contains": "Family"}, unit="persons_per_year", root=root)
    dep_family = get("abs_34070do004_t4_1", {"type": "csv_cell", "row": 33, "col": 25, "row_contains": "Family"}, unit="persons_per_year", root=root)
    nom_family_base = derive("subtract", [arr_family, dep_family], unit="persons_per_year")

    arr_humanitarian = get("abs_34070do004_t4_1", {"type": "csv_cell", "row": 18, "col": 25, "row_contains": "Humanitarian"}, unit="persons_per_year", root=root)
    dep_humanitarian = get("abs_34070do004_t4_1", {"type": "csv_cell", "row": 35, "col": 25, "row_contains": "Humanitarian"}, unit="persons_per_year", root=root)
    nom_humanitarian_base = derive("subtract", [arr_humanitarian, dep_humanitarian], unit="persons_per_year")

    # ABS MSODC01 Table 3b (2023-24 Australia median personal income, col 7)
    inc_skilled = get("abs_msodc01_t3b", {"type": "csv_cell", "row": 60, "col": 7, "row_contains": "Permanent Skilled"}, unit="AUD_per_year", root=root)
    inc_family = get("abs_msodc01_t3b", {"type": "csv_cell", "row": 69, "col": 7, "row_contains": "Permanent Family"}, unit="AUD_per_year", root=root)
    inc_humanitarian = get("abs_msodc01_t3b", {"type": "csv_cell", "row": 78, "col": 7, "row_contains": "Permanent Humanitarian"}, unit="AUD_per_year", root=root)
    inc_total_pop = get("abs_msodc01_t3b", {"type": "csv_cell", "row": 96, "col": 7, "row_contains": "Total population"}, unit="AUD_per_year", root=root)

    # ------------------------------------------------------------------
    # 3. EXPLICIT ASSUMPTIONS (low < high, expiry, rationale, no_source_reason)
    # ------------------------------------------------------------------
    tier1_lmt_exempt_share = assumption(
        "tier1_lmt_exempt_share",
        low=0.35,
        central=0.50,
        high=0.65,
        unit="share_of_temp_skilled",
        expires="2027-12-31",
        rationale="Share of employer-sponsored temporary skilled nominations qualifying above 1.25x AWOTE Tier-1 threshold.",
        no_source_reason="No published Home Affairs salary distribution breakdown above 1.25x AWOTE is hashed in sources/.",
    )
    lmt_hours_before = assumption(
        "lmt_hours_before",
        low=24.0,
        central=40.0,
        high=60.0,
        unit="hours_per_nomination",
        expires="2027-12-31",
        rationale="Employer HR and intermediary hours spent on mandatory LMT job advertising, documentation, and occupation-list verification.",
        no_source_reason="No official OIA RBM time-use survey of s 140GBA Labour Market Testing exists.",
    )
    lmt_hours_after = assumption(
        "lmt_hours_after",
        low=4.0,
        central=6.0,
        high=10.0,
        unit="hours_per_nomination",
        expires="2027-12-31",
        rationale="Employer hours for automated ATO STP wage verification under Tier-1 notify-over-permit pathway.",
        no_source_reason="Prospective regulatory design; no historical STP-linked nomination data exists.",
    )
    lmt_touchpoints_before = assumption(
        "lmt_touchpoints_before",
        low=4.0,
        central=5.0,
        high=6.0,
        unit="touchpoints_per_year",
        expires="2027-12-31",
        rationale="State interactions per nomination before reform (sponsorship, LMT evidence, occupation check, nomination, audit).",
        no_source_reason="Administrative touchpoint count is a design classification of current Home Affairs steps.",
    )
    lmt_touchpoints_after = assumption(
        "lmt_touchpoints_after",
        low=1.0,
        central=1.5,
        high=2.0,
        unit="touchpoints_per_year",
        expires="2027-12-31",
        rationale="State interactions after reform (single automated STP wage-threshold verification).",
        no_source_reason="Prospective administrative workflow count.",
    )
    lmt_agency_it_cost_b = assumption(
        "lmt_agency_it_cost_b",
        low=0.015,
        central=0.025,
        high=0.045,
        unit="AUD_billions_per_year",
        expires="2027-12-31",
        rationale="Annualised Home Affairs / ATO STP interface build and maintenance cost ($15M-$45M/yr).",
        no_source_reason="No published PBO costing of an ATO-Home Affairs STP nomination verification link.",
    )

    # Additionality (Gate 12): the 2026-27 Budget sets the permanent program at a Skill-stream
    # majority and reforms the points test toward higher-skilled migrants (Budget Paper No. 2
    # lines 636-650). Part of Schedule 2's shift toward high-wage entrants is therefore booked.
    booked_skill_shift_share = assumption(
        "booked_skill_shift_share",
        low=0.1,
        central=0.3,
        high=0.5,
        unit="share_of_schedule2_rebalance",
        expires="2027-12-31",
        rationale=(
            "Share of Schedule 2's skilled rebalance that the Budget's Skill-stream allocation and points-test reform "
            "already deliver. The Budget measure sets one year's planning level and selects within the points-tested "
            "stream; Schedule 2 changes selection across all employer and temporary streams for ten years, so most "
            "of the shift is additional."
        ),
        no_source_reason="Budget Paper No. 2 does not publish the expected change in the wage mix of entrants from the measure.",
    )
    no_overlap_full = structural(
        "full_share",
        value=1,
        reason="A share of a whole is measured against one: the unbooked part of the rebalance is one minus the booked share.",
    )
    unbooked_skill_shift_share = derive("subtract", [no_overlap_full, booked_skill_shift_share], unit="share_of_schedule2_rebalance")

    # Clause 2: Skilled rebalance & actuarial parent contribution
    skilled_rebalance_delta_persons = assumption(
        "skilled_rebalance_delta_persons",
        low=25000.0,
        central=40000.0,
        high=55000.0,
        unit="persons_per_year",
        expires="2027-12-31",
        rationale="Steady-state annual increase in high-wage skilled intake replacing lower-earning temporary non-skilled intake.",
        no_source_reason="Policy design parameter for Schedule 2 wage-tier reallocation.",
    )
    net_fiscal_gain_per_rebalanced_skilled_aud = assumption(
        "net_fiscal_gain_per_rebalanced_skilled_aud",
        low=18000.0,
        central=26000.0,
        high=34000.0,
        unit="AUD_per_person_per_year",
        expires="2027-12-31",
        rationale="Annual direct net fiscal surplus (tax minus recurrent services) per high-wage skilled entrant above 1.25x AWOTE.",
        no_source_reason="Treasury 2021 FIONA microdata returned HTTP 404; bounded range anchored to ABS MSODC01 skilled median income ($83,256) and progressive tax scales.",
    )
    net_fiscal_cost_saved_per_reduced_temp_aud = assumption(
        "net_fiscal_cost_saved_per_reduced_temp_aud",
        low=2000.0,
        central=4500.0,
        high=7000.0,
        unit="AUD_per_person_per_year",
        expires="2027-12-31",
        rationale="Annual direct net fiscal cost avoided per reduced low-wage temporary entrant (recurrent infrastructure/public services minus modest tax).",
        no_source_reason="No published ABS/Treasury net recurrent fiscal balance by temporary visa subclass.",
    )
    parent_visa_count = assumption(
        "parent_visa_count",
        low=2500.0,
        central=3500.0,
        high=4500.0,
        unit="persons_per_year",
        expires="2027-12-31",
        rationale="Annual parent-visa grants subject to the upfront actuarial fiscal contribution.",
        no_source_reason="Prospective statutory cap on parent-visa subclass grants.",
    )
    existing_resident_complementarity_per_skilled_aud = assumption(
        "existing_resident_complementarity_per_skilled_aud",
        low=2000.0,
        central=5000.0,
        high=9000.0,
        unit="AUD_per_person_per_year",
        expires="2027-12-31",
        rationale="Bounded annual existing-resident wage complementarity and regional bottleneck relief per high-wage skilled entrant (strictly excludes newcomer own wages).",
        no_source_reason="Empirical spillover elasticity varies across literature; bounded conservatively to avoid conflating with newcomer wages.",
    )
    newcomer_avg_earnings_skilled_aud = assumption(
        "newcomer_avg_earnings_skilled_aud",
        low=115000.0,
        central=135000.0,
        high=155000.0,
        unit="AUD_per_person_per_year",
        expires="2027-12-31",
        rationale="Average earnings of Tier-1/Core skilled entrants (tracked in diagnostic newcomer_own_income_b ONLY; excluded from existing-resident GNI).",
        no_source_reason="Prospective earnings above ABS MSODC01 median ($83,256) under 1.0x-1.25x AWOTE wage floors.",
    )

    # Clause 3: Housing-capacity trigger (s 85A)
    dwelling_capacity_nom = assumption(
        "dwelling_capacity_nom",
        low=200000.0,
        central=225000.0,
        high=250000.0,
        unit="persons_per_year",
        expires="2027-12-31",
        rationale="Sustainable annual NOM consistent with net dwelling completions minus natural population increase.",
        no_source_reason="Net dwelling completion capacity fluctuates with construction cycles; bounded +/-25k/yr.",
        no_neutral_reason=(
            "A capacity threshold, not an add-on effect: there is no value that switches congestion off, "
            "and the OAT table already reports the headline at both ends of the band."
        ),
    )
    housing_congestion_cost_per_excess_aud = assumption(
        "housing_congestion_cost_per_excess_aud",
        low=14000.0,
        central=22000.0,
        high=32000.0,
        unit="AUD_per_excess_person_per_year",
        expires="2027-12-31",
        rationale="Annual real urban housing/infrastructure congestion and capital-shallowing cost borne by existing residents per migrant above dwelling capacity.",
        no_source_reason="No official Australian Treasury marginal urban congestion parameter; bounded conservatively around archived $28k estimate.",
    )

    # M2 ramp shares (SR -> LR) & declared MC correlations
    ramp_sr_share = assumption(
        "ramp_sr_share",
        low=0.30,
        central=0.45,
        high=0.60,
        unit="share_of_steady_state",
        expires="2027-12-31",
        rationale="Year-1 implementation and behavioural adjustment share under M2 ramp (<= LR).",
        no_source_reason="Prospective legislative commencement and visa-processing lag.",
    )
    ramp_lr_share = assumption(
        "ramp_lr_share",
        low=0.80,
        central=0.95,
        high=1.0,
        unit="share_of_steady_state",
        expires="2027-12-31",
        rationale="Steady-state realisation share from year 3 onward under M2 ramp.",
        no_source_reason="Prospective steady-state compliance and enforcement realisation.",
    )
    corr_skilled_fiscal_complementarity = assumption(
        "corr_skilled_fiscal_complementarity",
        low=0.20,
        central=0.50,
        high=0.75,
        unit="correlation",
        expires="2027-12-31",
        rationale="Positive correlation between skilled entrant fiscal surplus and existing-resident productivity complementarity (both rise with entrant skill).",
        no_source_reason="Declared structural correlation pair for joint Monte Carlo.",
    )

    # ------------------------------------------------------------------
    # Run 4 item 4: figures that were previously typed in model.py or left to silent
    # defaults inside core/blocks/flows_to_gni.py now enter here, each with a reason.
    # ------------------------------------------------------------------
    lmt_rounds_per_nomination = assumption(
        "lmt_rounds_per_nomination",
        low=1.0,
        central=1.0,
        high=1.5,
        unit="lmt_rounds_per_nomination",
        expires="2027-12-31",
        rationale=(
            "Labour market testing is required for each nomination (Migration Act s 140GBA), so one "
            "round per nomination is the floor and the central case; the high bound allows for "
            "employers re-advertising when a first round lapses before lodgement."
        ),
        no_source_reason="No published count of LMT advertising rounds per nomination exists; re-advertising frequency is a judgement.",
    )
    real_borrowing_rate = assumption(
        "real_borrowing_rate",
        low=0.01,
        central=0.02,
        high=0.03,
        unit="annual_real_rate",
        expires="2027-12-31",
        rationale=(
            "Real Commonwealth borrowing rate used to value debt repaid from net savings (theory "
            "reference: Fiscal closure and debt). Central equals the value flows_to_gni previously "
            "applied as a silent default, so results are unchanged."
        ),
        no_source_reason="Not yet tied to a hashed AOFM yield series; band is a judgement around the former default.",
    )
    offshore_debt_share = assumption(
        "offshore_debt_share",
        low=0.25,
        central=0.35,
        high=0.50,
        unit="share_of_cgs_held_offshore",
        expires="2027-12-31",
        rationale=(
            "Share of Commonwealth debt held by non-residents, so that interest saved on it is a GNI "
            "gain to residents. Central equals the former silent default in flows_to_gni."
        ),
        no_source_reason="Not yet tied to a hashed AOFM non-resident holdings series; band is a judgement around the former default.",
    )
    debt_deferral_years = assumption(
        "debt_deferral_years",
        low=5.0,
        central=10.0,
        high=15.0,
        unit="years",
        expires="2027-12-31",
        rationale=(
            "Years until the taxes avoided by repaying debt would otherwise have been levied, which sets "
            "how the MEB on debt repayment is timed. Central equals the former silent default in flows_to_gni."
        ),
        no_source_reason="No official convention for the deferral horizon; band is a judgement around the former default.",
    )
    # Dates (Gate 11): figures are as at the costing date; the Bill commences at the start of the
    # first full financial year after it could pass, so nothing is booked for 2026-27.
    costing_date = policy_date(
        "costing_date",
        value="2026-12-20",
        enacted_by="Explanatory Memorandum financial impact statement (costing date)",
        rationale="Date the package's sources were ingested and the figures are as at.",
    )
    commencement_date = policy_date(
        "commencement_date",
        value="2027-07-01",
        enacted_by="Bill section 2 (Commencement)",
        rationale=(
            "Start of the 2027-28 financial year: a Bill introduced in 2027 cannot pass and be administered "
            "earlier, and Home Affairs grant caps and payroll matching run by financial year."
        ),
    )
    # Policy parameters the Bill enacts (Run 4 item 5). bill.md / explanatory_memorandum.md
    # render these through results.json (inputs.policy), so the Bill and the model read
    # one value each.
    parent_fiscal_contribution_aud = policy(
        "parent_fiscal_contribution_aud",
        value=85000.0,
        unit="AUD_per_parent_visa_grant",
        enacted_by="Bill Schedule 2 item 2 (Migration Act s 45)",
        rationale=(
            "Upfront actuarial health and aged-care contribution per contributory parent visa grant. "
            "Previously entered as a banded assumption (60,000-110,000) although it is a charge the "
            "Bill sets, so the model sampled a range the Bill cannot enact."
        ),
    )
    tier1_wage_threshold_awote_multiple = policy(
        "tier1_wage_threshold_awote_multiple",
        value=1.25,
        unit="multiple_of_AWOTE",
        enacted_by="Bill Schedule 1 item 1 (s 140GBA(1A)) and Schedule 2 item 1 (s 31)",
        rationale="Guaranteed annual earnings at or above this multiple of AWOTE exempt a nomination from labour market testing and define the top wage tier.",
    )
    core_wage_threshold_awote_multiple = policy(
        "core_wage_threshold_awote_multiple",
        value=1.0,
        unit="multiple_of_AWOTE",
        enacted_by="Bill Schedule 2 item 1 (s 31)",
        rationale="Lower bound of the core skilled wage tier.",
    )
    wage_threshold_rounding_aud = policy(
        "wage_threshold_rounding_aud",
        value=100.0,
        unit="AUD",
        enacted_by="Bill Schedule 1 item 1 (s 140GBA(1A) indexation)",
        rationale="The indexed dollar threshold is rounded to this amount each year.",
    )
    capacity_trigger_window_quarters = policy(
        "capacity_trigger_window_quarters",
        value=4.0,
        unit="quarters",
        enacted_by="Bill Schedule 3 item 1 (new s 85A)",
        rationale="Net overseas migration is compared with dwelling capacity over this rolling window.",
    )
    capacity_trigger_excess_removed_share = policy(
        "capacity_trigger_excess_removed_share",
        value=1.0,
        unit="share_of_excess_over_capacity",
        enacted_by="Bill Schedule 3 item 1 (new s 85A)",
        rationale="The s 85A formula throttles non-humanitarian temporary grants to remove the whole excess of net overseas migration over dwelling capacity.",
    )
    closure_tax_cut_share = policy(
        "fiscal_closure_tax_cut_share",
        value=0.0,
        unit="share_of_net_saving",
        enacted_by="Explanatory Memorandum fiscal rule: net savings retire Commonwealth debt",
        rationale="The package directs net savings to debt repayment, so none is returned as a tax cut.",
    )
    closure_debt_repay_share = policy(
        "fiscal_closure_debt_repay_share",
        value=1.0,
        unit="share_of_net_saving",
        enacted_by="Explanatory Memorandum fiscal rule: net savings retire Commonwealth debt",
        rationale="All net savings retire debt (theory reference: Fiscal closure and debt; shares sum to one).",
    )
    closure_spending_share = policy(
        "fiscal_closure_spending_share",
        value=0.0,
        unit="share_of_net_saving",
        enacted_by="Explanatory Memorandum fiscal rule: net savings retire Commonwealth debt",
        rationale="The package directs net savings to debt repayment, so none funds other spending.",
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
            "arr_total": arr_total,
            "dep_total": dep_total,
            "nom_total_base": nom_total_base,
            "arr_perm_skilled": arr_perm_skilled,
            "dep_perm_skilled": dep_perm_skilled,
            "nom_perm_skilled": nom_perm_skilled,
            "arr_temp_skilled": arr_temp_skilled,
            "dep_temp_skilled": dep_temp_skilled,
            "nom_temp_skilled": nom_temp_skilled,
            "nom_skilled_base": nom_skilled_base,
            "nom_family_base": nom_family_base,
            "nom_humanitarian_base": nom_humanitarian_base,
            "inc_skilled": inc_skilled,
            "inc_family": inc_family,
            "inc_humanitarian": inc_humanitarian,
            "inc_total_pop": inc_total_pop,
            "wpi_growth": wpi_growth,
            "nom_budget_forecast": nom_budget_forecast,
        },
        "assumptions": {
            "tier1_lmt_exempt_share": tier1_lmt_exempt_share,
            "lmt_hours_before": lmt_hours_before,
            "lmt_hours_after": lmt_hours_after,
            "lmt_touchpoints_before": lmt_touchpoints_before,
            "lmt_touchpoints_after": lmt_touchpoints_after,
            "lmt_agency_it_cost_b": lmt_agency_it_cost_b,
            "skilled_rebalance_delta_persons": skilled_rebalance_delta_persons,
            "net_fiscal_gain_per_rebalanced_skilled_aud": net_fiscal_gain_per_rebalanced_skilled_aud,
            "net_fiscal_cost_saved_per_reduced_temp_aud": net_fiscal_cost_saved_per_reduced_temp_aud,
            "parent_visa_count": parent_visa_count,
            "existing_resident_complementarity_per_skilled_aud": existing_resident_complementarity_per_skilled_aud,
            "newcomer_avg_earnings_skilled_aud": newcomer_avg_earnings_skilled_aud,
            "dwelling_capacity_nom": dwelling_capacity_nom,
            "housing_congestion_cost_per_excess_aud": housing_congestion_cost_per_excess_aud,
            "ramp_sr_share": ramp_sr_share,
            "ramp_lr_share": ramp_lr_share,
            "corr_skilled_fiscal_complementarity": corr_skilled_fiscal_complementarity,
            "lmt_rounds_per_nomination": lmt_rounds_per_nomination,
            "real_borrowing_rate": real_borrowing_rate,
            "offshore_debt_share": offshore_debt_share,
            "debt_deferral_years": debt_deferral_years,
            "booked_skill_shift_share": booked_skill_shift_share,
            "unbooked_skill_shift_share": unbooked_skill_shift_share,
        },
        "policy": {
            "parent_fiscal_contribution_aud": parent_fiscal_contribution_aud,
            "tier1_wage_threshold_awote_multiple": tier1_wage_threshold_awote_multiple,
            "core_wage_threshold_awote_multiple": core_wage_threshold_awote_multiple,
            "wage_threshold_rounding_aud": wage_threshold_rounding_aud,
            "capacity_trigger_window_quarters": capacity_trigger_window_quarters,
            "capacity_trigger_excess_removed_share": capacity_trigger_excess_removed_share,
            "fiscal_closure_tax_cut_share": closure_tax_cut_share,
            "fiscal_closure_debt_repay_share": closure_debt_repay_share,
            "fiscal_closure_spending_share": closure_spending_share,
            "costing_date": costing_date,
            "commencement_date": commencement_date,
        },
    }
