"""
Sourced inputs, conventions, assumptions, policy parameters and mechanisms for `packages/ndis_blind/`
=====================================================================================================
Reform of the National Disability Insurance Scheme Act 2013 (Cth) (Compilation No. 30, C2026C00517)
to maximise real GNI per existing resident.

Every number enters through `get()` (hashed primary source in sources/manifest.json),
`convention()`, `assumption()` (banded judgement with a reason no source exists), `policy()`
(a value the Bill sets) or `derive()`.
"""

from __future__ import annotations

from pathlib import Path

from core.data_entry import assumption, band_from_bounds, convention, derive, get, policy

ROOT = Path(__file__).resolve().parents[2]

ROGS = "rogs_2026_s15_disability"
QR = "ndia_quarterly_report_q1_2026_27"
EEH = "abs_eeh_may2025_cube4_occ"
DSW = "ndis_dsw_cost_model_2026_27"

MECHANISMS: list[dict] = [
    {
        "id": "ndis_s1_notify_not_register",
        "clause_unit": "Schedule 1 — Notify, don't register: provider registration only for restrictive practices",
        "recipe": "compliance_burden",
        "theory_codes": ["M1", "M7", "M8", "D1", "D3"],
        "sections": ["33", "73B", "73E", "73T", "73U"],
        "idea_id": "remove_private_gatekeeper_registration",
        "losers": [
            {
                "group": "Approved quality auditors (s 73U)",
                "class": "rent",
                "mechanism": "Mandatory third-party audits for registration end except for providers using regulated restrictive practices",
            },
            {
                "group": "Registered incumbents who market registration status",
                "class": "rent",
                "mechanism": "Agency-managed participants may use any provider, so registration stops being a barrier to entry",
            },
            {
                "group": "Participants who relied on registration as a quality signal",
                "class": "vulnerable_or_capped",
                "mechanism": "Quality is enforced after the fact (banning orders, Code of Conduct, worker screening) rather than by prior audit; severable Module A keeps registration for shared living",
            },
        ],
    },
    {
        "id": "ndis_s2_automated_formula_decisions",
        "clause_unit": "Schedule 2 — Automated formula decisions: budgets and renewals by rule, one replacement assessment",
        "block": "service_reallocation",
        "theory_codes": ["M1", "M7", "D2", "D3"],
        "sections": ["59C", "32L", "100"],
        "idea_id": "formula_budgets_replace_planning",
        "losers": [
            {
                "group": "NDIA planning and review staff and early childhood and local area partners",
                "class": "can_adjust",
                "mechanism": "Fewer discretionary planning, replacement-assessment and internal-review tasks; normal turnover absorbs most of the change",
            },
            {
                "group": "Participants whose needs fall outside the formula's assessed levels",
                "class": "vulnerable_or_capped",
                "mechanism": "One replacement assessment per plan on request; further disputes go to the Administrative Review Tribunal on the formula's application",
            },
        ],
    },
    {
        "id": "ndis_s3_sil_formula_funding",
        "clause_unit": "Schedule 3 — Supported independent living funded by statutory formula at shared-support levels",
        "block": "service_reallocation",
        "theory_codes": ["M1", "M4", "M5", "C2", "C3"],
        "sections": ["32K", "34"],
        "idea_id": "sil_cost_reform_housing_choice",
        "losers": [
            {
                "group": "Participants in supported independent living",
                "class": "vulnerable_or_capped",
                "mechanism": "Support hours funded at the formula's shared-support level for their assessed need; less one-to-one rostering (non-market loss reported, not offset); severable Module B phases the change in",
            },
            {
                "group": "SIL providers",
                "class": "can_adjust",
                "mechanism": "Revenue per resident falls to the formula amount; rosters are redesigned around shared supports",
            },
            {
                "group": "Disability support workers in shared living",
                "class": "can_adjust",
                "mechanism": "Fewer rostered hours; most released workers move to other care or service jobs, with displacement only above normal turnover",
            },
            {
                "group": "State hospitals, justice and aged-care systems",
                "class": "can_adjust",
                "mechanism": "A share of the saving shifts to state services (spillover), reported as a state fiscal cost",
            },
        ],
    },
]

# Severable, default-off module: central GNI effect is negative, so it is not in the default package.
MODULE_C_SPEC: dict = {
    "id": "ndis_module_c_cash_budget_option",
    "clause_unit": "Module C — Cash budget option: unacquitted direct payment of part of flexible funding",
    "block": "population_flows",
    "theory_codes": ["M1", "M5", "M6", "C1", "D3"],
    "sections": ["42", "43", "45", "46"],
    "idea_id": "utilisation_rollover_cash_cashout",
    "losers": [
        {
            "group": "Registered plan management providers",
            "class": "rent",
            "mechanism": "Participants who elect the cash budget need no plan manager, so monthly plan management fees stop",
        },
        {
            "group": "Participants who elect the cash budget",
            "class": "can_adjust",
            "mechanism": "Receive a set share of flexible funding with no acquittal; the election is voluntary and can be revoked at each funding period",
        },
        {
            "group": "Providers paid from flexible funding",
            "class": "can_adjust",
            "mechanism": "Electors buy fewer measured services and use more family or informal support",
        },
    ],
}

DROPPED_IDEAS: dict[str, str] = {
    "early_intervention_gate_children": (
        "Dropped at VERIFY: the 2026-27 Budget's Thriving Kids measure (budget_2026_27_bp2, lines 5062-5100) and the "
        "uncommenced s 25B alternative-support requirements (ndis_amendment_2026, Sch 1 Part 9) already move children "
        "aged eight and under with low to moderate needs out of individual plans. A separate saving would double count "
        "already-booked savings."
    ),
}


def load_ndis_inputs(*, root: Path = ROOT) -> dict:
    """Load every sourced, convention, derived, assumed and policy input for `packages/ndis_blind/`."""
    # ---------------------------------------------------------------- conventions
    oia_r_low = convention(
        "oia_real_discount_low",
        source_id="oia_cost_benefit_analysis_2023",
        location={"type": "regex", "pattern": r"The discount rates are (\d+) per\s+cent, 7 per\s+cent and 10 per\s+cent", "scale": 0.01},
        unit="annual_real_rate",
        rationale="OIA CBA Guidance Note lower sensitivity real discount rate.",
        root=root,
    )
    oia_r_central = convention(
        "oia_real_discount_central",
        source_id="oia_cost_benefit_analysis_2023",
        location={"type": "regex", "pattern": r"The discount rates are 3 per\s+cent, (\d+) per\s+cent and 10 per\s+cent", "scale": 0.01},
        unit="annual_real_rate",
        rationale="OIA CBA Guidance Note central real discount rate.",
        root=root,
    )
    oia_r_high = convention(
        "oia_real_discount_high",
        source_id="oia_cost_benefit_analysis_2023",
        location={"type": "regex", "pattern": r"The discount rates are 3 per\s+cent, 7 per\s+cent and (\d+) per\s+cent", "scale": 0.01},
        unit="annual_real_rate",
        rationale="OIA CBA Guidance Note upper sensitivity real discount rate.",
        root=root,
    )

    # ---------------------------------------------------------------- macro anchors
    existing_residents = get("abs_erp_australia_q", {"type": "abs_csv_latest", "scale": 1.0}, unit="persons", root=root)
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
    cpi_half = get(
        "budget_2026_27_bp1_bs2",
        {"type": "regex", "pattern": r"Consumer price index\(e\)\s+2\.1\s+5\s+2\s+(\d+)/2", "scale": 0.005},
        unit="annual_rate",
        root=root,
    )
    cpi = derive("sum", [cpi_whole, cpi_half], unit="annual_rate")

    meb_low = get(
        "twp2015_01_cao_et_al_2015",
        {"type": "regex", "pattern": r"\(that is, personal income\) is (\d+) cents", "scale": 0.01},
        unit="dollars_dwl_per_dollar_revenue",
        root=root,
    )
    meb_central = get(
        "tran_wende_2017_wp652",
        {"type": "regex", "pattern": r"compared to (\d+) cents and 24 cents for the personal income", "occurrence": 0, "scale": 0.01},
        unit="dollars_dwl_per_dollar_revenue",
        root=root,
    )
    meb_xcheck = get(
        "murphy_2025_ttpi_wp10",
        {"type": "regex", "pattern": r"income levy, which has an MEB of (\d+) per cent", "scale": 0.01},
        unit="dollars_dwl_per_dollar_revenue",
        root=root,
    )
    meb_high = get(
        "murphy_2025_ttpi_wp10",
        {"type": "regex", "pattern": r"tax surcharge, which has an MEB of (\d+) per cent", "scale": 0.01},
        unit="dollars_dwl_per_dollar_revenue",
        root=root,
    )
    meb_rate = band_from_bounds(
        meb_low,
        meb_high,
        central_band=meb_central,
        cross_check_band=meb_xcheck,
        unit="dollars_dwl_per_dollar_revenue",
        formula="cao2015_low_tw2017_murphy2025_central_murphy2025_high",
    )

    # ---------------------------------------------------------------- scheme anchors
    ndis_expenses_2026_27_b = get(
        "budget_2026_27_bp1_bs6",
        {"type": "regex", "pattern": r"National Disability Insurance Scheme\(b\)\s+53,778\s+(\d+,\d+)", "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    participants_total = get(
        QR,
        {"type": "regex", "pattern": r"there were (\d+,\d+) participants with approved NDIS plans"},
        unit="persons",
        root=root,
    )
    sil_participants = get(
        QR,
        {"type": "regex", "pattern": r"there were (\d+,\d+) participants in SIL"},
        unit="persons",
        root=root,
    )
    non_sil_participants = derive("subtract", [participants_total, sil_participants], unit="persons")
    ndia_opex_b = get(
        QR,
        {"type": "regex", "pattern": r"NDIA operating expenses for the year ending 30 June 2026 were \$(\d+\.\d+) billion"},
        unit="AUD_billions_per_year",
        root=root,
    )
    avg_payment_sil_aud = get(
        ROGS,
        {"type": "csv_cell", "row": 5386, "col": 31, "row_contains": "Participants with SIL", "scale": 1000.0},
        unit="AUD_per_participant_per_year",
        root=root,
    )
    avg_payment_non_sil_aud = get(
        ROGS,
        {"type": "csv_cell", "row": 5376, "col": 31, "row_contains": "Participants without SIL", "scale": 1000.0},
        unit="AUD_per_participant_per_year",
        root=root,
    )
    registered_providers = get(
        ROGS,
        {"type": "csv_cell", "row": 1491, "col": 31, "row_contains": "Registered NDIS providers"},
        unit="providers",
        root=root,
    )
    registered_shared_living_providers = get(
        ROGS,
        {"type": "csv_cell", "row": 1457, "col": 31, "row_contains": "group/shared living"},
        unit="providers",
        root=root,
    )
    mandatory_registration_cost_b = get(
        "budget_2026_27_bp2",
        {"type": "regex", "pattern": r"\(and \$(\d+\.\d) million per year ongoing\) to \nintroduce mandatory registration", "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    mandatory_registration_receipts_b = get(
        "budget_2026_27_bp2",
        {"type": "regex", "pattern": r"\(and \$(\d+\.\d) million per year ongoing\) \nin receipts from expanded cost", "scale": 0.001},
        unit="AUD_billions_per_year",
        root=root,
    )
    registration_net_cost_b = derive(
        "subtract", [mandatory_registration_cost_b, mandatory_registration_receipts_b], unit="AUD_billions_per_year"
    )
    plan_management_fee_month_aud = get(
        "ndis_pricing_schedule_dec2026",
        {"type": "regex", "pattern": r"Plan Management - Monthly Fee \| Month \| \$(\d+\.\d+) \|"},
        unit="AUD_per_month",
        root=root,
    )

    # Labour share of a support hour (Disability Support Worker Cost Model, Level 2)
    dsw_direct_l2 = get(DSW, {"type": "regex", "pattern": r"after Direct On-costs \| \$52\.94 \| \$(\d+\.\d+)"}, unit="AUD_per_hour", root=root)
    dsw_overheads_l2 = get(DSW, {"type": "regex", "pattern": r"after Operational Overheads \| \$64\.41 \| \$(\d+\.\d+)"}, unit="AUD_per_hour", root=root)
    dsw_price_l2 = get(DSW, {"type": "regex", "pattern": r"after Margin \| \$73\.58 \| \$(\d+\.\d+)"}, unit="AUD_per_hour", root=root)
    care_labour_share = band_from_bounds(
        derive("divide", [dsw_direct_l2, dsw_price_l2], unit="share"),
        derive("divide", [dsw_overheads_l2, dsw_price_l2], unit="share"),
        unit="share_of_service_cost",
        formula="low=worker_cost_after_on_costs/price; high=cost_after_operational_overheads/price; central=midpoint",
    )

    # Wages and destination output ratios (ABS Employee Earnings and Hours, May 2025, Table 5)
    hourly_cpsw = get(EEH, {"type": "csv_cell", "row": 40, "col": 6, "row_contains": "Community and personal service workers"}, unit="AUD_per_hour", root=root)
    hourly_clerical = get(EEH, {"type": "csv_cell", "row": 41, "col": 6, "row_contains": "Clerical and administrative workers"}, unit="AUD_per_hour", root=root)
    hourly_sales = get(EEH, {"type": "csv_cell", "row": 42, "col": 6, "row_contains": "Sales workers"}, unit="AUD_per_hour", root=root)
    hourly_all = get(EEH, {"type": "csv_cell", "row": 45, "col": 6, "row_contains": "All occupations"}, unit="AUD_per_hour", root=root)
    weekly_cpsw = get(EEH, {"type": "csv_cell", "row": 20, "col": 6, "row_contains": "Community and personal service workers"}, unit="AUD_per_week", root=root)
    weekly_clerical = get(EEH, {"type": "csv_cell", "row": 21, "col": 6, "row_contains": "Clerical and administrative workers"}, unit="AUD_per_week", root=root)
    care_destination_ratio = band_from_bounds(
        derive("divide", [hourly_sales, hourly_cpsw], unit="ratio"),
        derive("divide", [hourly_all, hourly_cpsw], unit="ratio"),
        unit="ratio",
        formula="low=sales_workers/community_and_personal_service_workers; high=all_occupations/CPSW (JSA: carers leave mostly for other care, sales and cleaning roles)",
    )
    admin_destination_ratio = band_from_bounds(
        derive("divide", [hourly_sales, hourly_clerical], unit="ratio"),
        derive("divide", [hourly_all, hourly_clerical], unit="ratio"),
        unit="ratio",
        formula="low=sales_workers/clerical_and_administrative; high=all_occupations/clerical_and_administrative",
    )

    weeks_paid_per_year = assumption(
        "weeks_paid_per_year",
        low=51.0,
        central=52.0,
        high=52.2,
        unit="weeks_per_year",
        expires="2027-12-31",
        rationale="Converts ABS weekly total cash earnings to an annual wage per employee (paid leave is included in weekly earnings).",
        no_source_reason="Calendar conversion; no hashed source states the number of paid weeks in a year.",
    )
    care_annual_wage = derive("multiply", [weekly_cpsw, weeks_paid_per_year], unit="AUD_per_worker_per_year")
    admin_annual_wage = derive("multiply", [weekly_clerical, weeks_paid_per_year], unit="AUD_per_worker_per_year")

    # ---------------------------------------------------------------- labour-market assumptions
    care_turnover_rate = assumption(
        "care_turnover_rate",
        low=0.17,
        central=0.21,
        high=0.25,
        unit="annual_rate",
        expires="2027-12-31",
        rationale="Annual turnover of the NDIS workforce; range is the 17-25% stated in the title of the hashed BETA/DSS retention study.",
        no_source_reason="beta_ndis_workforce_retention is a raster PDF with no extractable text, so get() cannot quote it.",
    )
    admin_turnover_rate = assumption(
        "admin_turnover_rate",
        low=0.08,
        central=0.12,
        high=0.18,
        unit="annual_rate",
        expires="2027-12-31",
        rationale="Annual separation rate of Commonwealth agency and partner staff doing planning and review work.",
        no_source_reason="No hashed APS or NDIA separation-rate series is in sources/.",
    )
    non_participation_share = assumption(
        "non_participation_share",
        low=0.05,
        central=0.10,
        high=0.20,
        unit="share_of_released_workers",
        expires="2027-12-31",
        rationale="Share of released care and agency workers who leave the labour force rather than take another job.",
        no_source_reason="No hashed displaced-worker study for care or agency workers is in sources/.",
        why_not_derived="Checked abs_eeh_may2025_cube4_occ (earnings only, no flows), jsa_occupation_mobility_2024 (occupation transitions, not exits from the labour force) and the BETA and NDS workforce reports (raster PDFs with no text extraction). None gives exits to non-participation after a demand fall.",
    )
    transition_years_lost = assumption(
        "transition_years_lost",
        low=0.10,
        central=0.25,
        high=0.50,
        unit="years",
        expires="2027-12-31",
        rationale="Output lost per displaced worker while between jobs; care roles have high job mobility (JSA occupation mobility case study).",
        no_source_reason="JSA reports flows, not durations; no hashed unemployment-duration figure for displaced carers.",
    )
    admin_labour_share = assumption(
        "admin_labour_share",
        low=0.45,
        central=0.60,
        high=0.75,
        unit="share_of_service_cost",
        expires="2027-12-31",
        rationale="Share of NDIA operating expenses paid as wages to staff and partner staff (the rest is IT, property and contracts).",
        no_source_reason="The hashed NDIA annual report gives total operating expenses but no wage share that get() can isolate.",
    )

    admin_informal_substitution = assumption(
        "admin_informal_substitution",
        low=0.0,
        central=0.0,
        high=0.01,
        unit="AUD_market_output_per_AUD_cut",
        expires="2027-12-31",
        rationale="Agency planning and review work removed by formula decisions is not replaced by family members giving up paid work; the high bound allows for families preparing evidence a formula still needs.",
        no_source_reason="No hashed time-use study of participants' and families' dealings with the NDIA.",
    )

    # ---------------------------------------------------------------- Schedule 1 assumptions
    reg_hours_before = assumption(
        "reg_hours_before",
        low=40.0,
        central=80.0,
        high=160.0,
        unit="hours_per_provider_per_year",
        expires="2027-12-31",
        rationale="Annual staff time per registered provider on practice-standards documentation, audit preparation and audit days (amortised over the registration cycle).",
        no_source_reason="No hashed OIA regulatory burden measurement of NDIS registration exists.",
    )
    reg_hours_after = assumption(
        "reg_hours_after",
        low=2.0,
        central=4.0,
        high=8.0,
        unit="hours_per_provider_per_year",
        expires="2027-12-31",
        rationale="Annual time to keep a provider notification current and meet Code of Conduct and incident reporting.",
        no_source_reason="Prospective design; no historical notification scheme exists.",
    )
    reg_touchpoints_before = assumption(
        "reg_touchpoints_before",
        low=2.0,
        central=3.0,
        high=4.0,
        unit="touchpoints_per_provider_per_year",
        expires="2027-12-31",
        rationale="Application or renewal, audit and Commission assessment interactions per registered provider per year.",
        no_source_reason="Touchpoint count is a design classification of current Commission steps.",
    )
    reg_touchpoints_after = assumption(
        "reg_touchpoints_after",
        low=0.5,
        central=1.0,
        high=1.5,
        unit="touchpoints_per_provider_per_year",
        expires="2027-12-31",
        rationale="One notification update per provider per year.",
        no_source_reason="Prospective workflow count.",
    )
    notification_system_cost_b = assumption(
        "notification_system_cost_b",
        low=0.002,
        central=0.005,
        high=0.010,
        unit="AUD_billions_per_year",
        expires="2027-12-31",
        rationale="Annual Commission cost of running the provider notification register.",
        no_source_reason="No published costing of a notification register.",
    )

    # ---------------------------------------------------------------- Schedule 2 assumptions
    automation_opex_saving_share = assumption(
        "automation_opex_saving_share",
        low=0.05,
        central=0.12,
        high=0.20,
        unit="share_of_ndia_operating_expenses",
        expires="2027-12-31",
        rationale="Share of NDIA operating expenses spent on discretionary planning, replacement assessments, variations and internal reviews that formula decisions remove.",
        no_source_reason="The NDIA does not publish operating expenses by function in a hashed source.",
    )
    participant_touchpoints_before = assumption(
        "participant_touchpoints_before",
        low=3.0,
        central=4.0,
        high=6.0,
        unit="touchpoints_per_participant_per_year",
        expires="2027-12-31",
        rationale="Planning meeting, needs assessment, check-ins, variation or review requests per participant per year.",
        no_source_reason="Design classification of current NDIA steps.",
    )
    participant_touchpoints_after = assumption(
        "participant_touchpoints_after",
        low=1.0,
        central=1.5,
        high=2.0,
        unit="touchpoints_per_participant_per_year",
        expires="2027-12-31",
        rationale="Needs assessment at plan start and an automated renewal notice.",
        no_source_reason="Prospective workflow count.",
    )

    # ---------------------------------------------------------------- Schedule 3 assumptions
    sil_saving_share = assumption(
        "sil_saving_share",
        low=0.04,
        central=0.10,
        high=0.18,
        unit="share_of_sil_payments",
        expires="2027-12-31",
        rationale="Reduction in SIL payments when support hours are funded at the formula's shared-support level for each assessed need level instead of negotiated rosters.",
        no_source_reason="The NDIA has not published SIL roster ratios by need level; the Budget measure only commits to consult on commissioning home and living supports.",
        why_not_derived="Checked rogs_2026_s15_disability (average payment with and without SIL, no roster ratios), ndia_quarterly_report_q1_2026_27 (SIL participants and payments only) and ndis_pricing_schedule_dec2026 (hourly price limits, no shared-support ratios). Deriving the saving needs current one-to-one versus shared hours by need level, which is not published in any hashed source.",
    )
    sil_spillover_share = assumption(
        "sil_spillover_share",
        low=0.0,
        central=0.05,
        high=0.15,
        unit="share_of_sil_saving",
        expires="2027-12-31",
        rationale="Share of the SIL saving that shifts to state hospitals, justice and aged-care services (cost shifting).",
        no_source_reason="No hashed study of cost shifting from NDIS SIL to state services.",
    )
    sil_informal_substitution = assumption(
        "sil_informal_substitution",
        low=0.0,
        central=0.02,
        high=0.08,
        unit="AUD_market_output_per_AUD_cut",
        expires="2027-12-31",
        rationale="Family members of adults in shared living who give up paid work to fill rostering gaps; small because residents live away from family.",
        no_source_reason="No hashed carer-response study for shared living.",
    )

    # ---------------------------------------------------------------- Schedule 4 assumptions
    cash_takeup_share = assumption(
        "cash_takeup_share",
        low=0.04,
        central=0.12,
        high=0.25,
        unit="share_of_non_sil_participants",
        expires="2027-12-31",
        rationale="Share of participants outside SIL who elect a cash budget at the discount; bounded above by the 25% who already self-manage some or all funding (NDIA Quarterly Report Q1 2026-27, s 4.2).",
        no_source_reason="No Australian take-up data for an unacquitted cash option exist.",
    )
    cash_nonmeasured_share = assumption(
        "cash_nonmeasured_share",
        low=0.10,
        central=0.25,
        high=0.40,
        unit="share_of_cash_paid",
        expires="2027-12-31",
        rationale="Share of the cash budget spent on family or informal support, equipment or household needs that is not purchased as measured services.",
        no_source_reason="No hashed evaluation of cash-for-care spending patterns in Australia.",
    )
    cash_informal_substitution = assumption(
        "cash_informal_substitution",
        low=0.0,
        central=0.10,
        high=0.25,
        unit="AUD_market_output_per_AUD_cut",
        expires="2027-12-31",
        rationale="Market output family carers give up per dollar of measured services the elector no longer buys (paid from the cash budget instead of working elsewhere).",
        no_source_reason="No hashed carer labour-supply response to cash-for-care in Australia.",
    )
    pm_fee_months_avoided = assumption(
        "pm_fee_months_avoided",
        low=6.0,
        central=8.4,
        high=12.0,
        unit="months_per_elector_per_year",
        expires="2027-12-31",
        rationale="Plan management fee-months avoided per elector a year: twelve months for plan-managed electors, none for those already self-managing; central reflects 70% plan-managed (NDIA Quarterly Report Q1 2026-27, s 4.2).",
        no_source_reason="Electors' prior management type is unknown before the option exists.",
    )

    # ---------------------------------------------------------------- phasing, debt, correlations
    ramp_sr_share = assumption(
        "ramp_sr_share",
        low=0.30,
        central=0.50,
        high=0.70,
        unit="share_of_steady_state",
        expires="2027-12-31",
        rationale="Year-1 share of steady-state effect: schedules apply as plans renew and rules are made.",
        no_source_reason="Prospective commencement and plan-renewal lag.",
    )
    ramp_lr_share = assumption(
        "ramp_lr_share",
        low=0.85,
        central=0.95,
        high=1.0,
        unit="share_of_steady_state",
        expires="2027-12-31",
        rationale="Steady-state realisation from year 3 (residual non-compliance, disputes and phasing).",
        no_source_reason="Prospective implementation realisation.",
    )
    real_borrowing_rate = assumption(
        "real_borrowing_rate",
        low=0.01,
        central=0.02,
        high=0.03,
        unit="annual_real_rate",
        expires="2027-12-31",
        rationale="Real Commonwealth borrowing rate used to value debt repaid from net savings.",
        no_source_reason="No hashed AOFM yield series is in sources/.",
    )
    offshore_debt_share = assumption(
        "offshore_debt_share",
        low=0.25,
        central=0.35,
        high=0.50,
        unit="share_of_cgs_held_offshore",
        expires="2027-12-31",
        rationale="Share of Commonwealth debt held by non-residents, so interest saved on it is a GNI gain to residents.",
        no_source_reason="No hashed AOFM non-resident holdings series is in sources/.",
    )
    debt_deferral_years = assumption(
        "debt_deferral_years",
        low=5.0,
        central=10.0,
        high=15.0,
        unit="years",
        expires="2027-12-31",
        rationale="Years until taxes avoided by repaying debt would otherwise have been levied.",
        no_source_reason="No official convention for the deferral horizon.",
    )
    corr_cash_takeup_nonmeasured = assumption(
        "corr_cash_takeup_nonmeasured",
        low=0.10,
        central=0.30,
        high=0.50,
        unit="correlation",
        expires="2027-12-31",
        rationale="Participants with family able to provide support are both likelier to elect cash and likelier to spend it outside measured services.",
        no_source_reason="Declared structural correlation for the joint Monte Carlo.",
    )
    corr_sil_saving_spillover = assumption(
        "corr_sil_saving_spillover",
        low=0.20,
        central=0.40,
        high=0.60,
        unit="correlation",
        expires="2027-12-31",
        rationale="Deeper SIL funding reductions are likelier to push residents into hospital, justice or aged-care services.",
        no_source_reason="Declared structural correlation for the joint Monte Carlo.",
    )

    # ---------------------------------------------------------------- policy parameters the Bill sets
    cash_option_share_paid = policy(
        "cash_option_share_paid",
        value=0.80,
        unit="share_of_flexible_funding",
        enacted_by="Module C (severable Schedule 6 item 1, new s 45D)",
        rationale="An elector receives this share of each funding period's flexible funding as an unacquitted payment; the remainder is the price of dropping acquittal and plan management.",
    )
    replacement_assessments_per_plan = policy(
        "replacement_assessments_per_plan",
        value=1.0,
        unit="assessments_per_plan",
        enacted_by="Bill Schedule 2 item 2 (new s 32L(7B))",
        rationale="A participant may request this many replacement needs assessments per plan; the CEO has no own-motion replacement power.",
    )
    review_after_years = policy(
        "review_after_years",
        value=3.0,
        unit="years",
        enacted_by="Bill clause 4 (statutory review)",
        rationale="Independent review of the amendments, with repeal of the registration carve-outs as the default if harm rates rise.",
    )
    sil_glide_path_annual_share = policy(
        "sil_glide_path_annual_share",
        value=0.04,
        unit="share_of_sil_funding_per_year",
        enacted_by="Module B (severable Schedule 5 item 1)",
        rationale="If Module B is enacted, no resident's SIL funding falls by more than this share of their prior funding in any year.",
    )
    closure_tax_cut_share = policy(
        "fiscal_closure_tax_cut_share",
        value=0.0,
        unit="share_of_net_saving",
        enacted_by="Explanatory Memorandum fiscal rule: net savings retire Commonwealth debt",
        rationale="An NDIS Bill cannot cut tax (Constitution s 55), so none of the saving is modelled as a tax cut.",
    )
    closure_debt_repay_share = policy(
        "fiscal_closure_debt_repay_share",
        value=1.0,
        unit="share_of_net_saving",
        enacted_by="Explanatory Memorandum fiscal rule: net savings retire Commonwealth debt",
        rationale="All net savings retire debt; shares sum to one.",
    )
    closure_spending_share = policy(
        "fiscal_closure_spending_share",
        value=0.0,
        unit="share_of_net_saving",
        enacted_by="Explanatory Memorandum fiscal rule: net savings retire Commonwealth debt",
        rationale="None of the saving funds other spending.",
    )

    return {
        "conventions": {"oia_r_low": oia_r_low, "oia_r_central": oia_r_central, "oia_r_high": oia_r_high},
        "sourced": {
            "existing_residents": existing_residents,
            "oia_hourly_wage": oia_hourly_wage,
            "cpi": cpi,
            "meb_rate": meb_rate,
            "ndis_expenses_2026_27_b": ndis_expenses_2026_27_b,
            "participants_total": participants_total,
            "sil_participants": sil_participants,
            "non_sil_participants": non_sil_participants,
            "ndia_opex_b": ndia_opex_b,
            "avg_payment_sil_aud": avg_payment_sil_aud,
            "avg_payment_non_sil_aud": avg_payment_non_sil_aud,
            "registered_providers": registered_providers,
            "registered_shared_living_providers": registered_shared_living_providers,
            "mandatory_registration_cost_b": mandatory_registration_cost_b,
            "mandatory_registration_receipts_b": mandatory_registration_receipts_b,
            "registration_net_cost_b": registration_net_cost_b,
            "plan_management_fee_month_aud": plan_management_fee_month_aud,
            "care_labour_share": care_labour_share,
            "care_destination_ratio": care_destination_ratio,
            "admin_destination_ratio": admin_destination_ratio,
            "care_annual_wage": care_annual_wage,
            "admin_annual_wage": admin_annual_wage,
        },
        "assumptions": {
            "weeks_paid_per_year": weeks_paid_per_year,
            "care_turnover_rate": care_turnover_rate,
            "admin_turnover_rate": admin_turnover_rate,
            "non_participation_share": non_participation_share,
            "transition_years_lost": transition_years_lost,
            "admin_labour_share": admin_labour_share,
            "admin_informal_substitution": admin_informal_substitution,
            "reg_hours_before": reg_hours_before,
            "reg_hours_after": reg_hours_after,
            "reg_touchpoints_before": reg_touchpoints_before,
            "reg_touchpoints_after": reg_touchpoints_after,
            "notification_system_cost_b": notification_system_cost_b,
            "automation_opex_saving_share": automation_opex_saving_share,
            "participant_touchpoints_before": participant_touchpoints_before,
            "participant_touchpoints_after": participant_touchpoints_after,
            "sil_saving_share": sil_saving_share,
            "sil_spillover_share": sil_spillover_share,
            "sil_informal_substitution": sil_informal_substitution,
            "cash_takeup_share": cash_takeup_share,
            "cash_nonmeasured_share": cash_nonmeasured_share,
            "cash_informal_substitution": cash_informal_substitution,
            "pm_fee_months_avoided": pm_fee_months_avoided,
            "ramp_sr_share": ramp_sr_share,
            "ramp_lr_share": ramp_lr_share,
            "real_borrowing_rate": real_borrowing_rate,
            "offshore_debt_share": offshore_debt_share,
            "debt_deferral_years": debt_deferral_years,
            "corr_cash_takeup_nonmeasured": corr_cash_takeup_nonmeasured,
            "corr_sil_saving_spillover": corr_sil_saving_spillover,
        },
        "policy": {
            "cash_option_share_paid": cash_option_share_paid,
            "replacement_assessments_per_plan": replacement_assessments_per_plan,
            "review_after_years": review_after_years,
            "sil_glide_path_annual_share": sil_glide_path_annual_share,
            "fiscal_closure_tax_cut_share": closure_tax_cut_share,
            "fiscal_closure_debt_repay_share": closure_debt_repay_share,
            "fiscal_closure_spending_share": closure_spending_share,
        },
    }
