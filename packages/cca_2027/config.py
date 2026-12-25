"""
Competition and Consumer Act 2010 (Cth) (`cca_2027`) — Sourced Inputs & Mechanisms
==================================================================================
Conditional legislative package (`package_mode: "conditional_legislative_package"`).
Every numeric input enters exclusively via `get()`, `convention()`, or `policy()`
with zero bare empirical literals and zero fabricated GNI/GDP/MC estimates.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core.band import Band
from core.data_entry import convention, get, policy, policy_date

PACKAGE_NAME = "cca_2027"
PACKAGE_MODE = "conditional_legislative_package"

MECHANISMS: list[dict[str, Any]] = [
    {
        "id": "part_iva_non_overlapping_calibration",
        "part_id": "part_iva_mergers",
        "idea_ids": ["repeal_part_iva_mandatory_merger_control"],
        "clause_unit": "Schedule 1 — Part IVA Merger Calibration",
        "title": "Part IVA Non-Overlapping Acquisition Safe Harbour, Zero-Fee Waiver & 15-Day Deemed Waiver",
        "recipe": "compliance_burden",
        "blocks": ["compliance_cost", "breakeven"],
        "sections": ["51ABRB", "51ABRC", "51ABU", "51ABV"],
        "theory_codes": ["M1", "M2", "M6", "M8", "D1", "D3"],
        "step": "accelerate",
        "lever": "red_tape",
        "losers": [
            {
                "group": "Commonwealth Consolidated Revenue Fund",
                "mechanism": "Forgone $8,300 waiver fee receipts on non-overlapping deals (fiscal transfer)",
            },
            {
                "group": "Competition law and economic advisory firms",
                "mechanism": "Reduced billable hours preparing mandatory waiver applications on zero-overlap transactions",
            },
            {
                "group": "ACCC fee-funded administrative processing",
                "mechanism": "Lower fee-recovered workload allocated to routine non-overlapping waivers",
            },
        ],
        "additionality": {
            "booked_sources": ["budget_2026_27_bp4_tables"],
            "search_terms": ["notification waiver", "merger threshold"],
            "overlap": "none",
            "reason": (
                "2026-27 Budget Paper No. 4 (line 4590) books baseline ACCC agency resourcing of $358.271 million "
                "under existing Part IVA settings and books zero savings from abolishing non-overlapping waiver fees "
                "or enacting a statutory safe harbour in proposed section 51ABRC."
            ),
        },
        "market_failure_test": (
            "Wollmann (2019) provides US causal DiD evidence indicating that raising mandatory pre-merger notification "
            "thresholds sharply reduced horizontal merger enforcement; however, Year-1 ACCC register data (~67% waiver "
            "share, manual_unverified) indicates broad monetary thresholds over-capture non-overlapping commercial "
            "transactions where no horizontal market-power failure exists (f2025l00753_es L652-L662; budget_2026_27_bp4_tables L4580-L4590)."
        ),
    },
    {
        "id": "repeal_part_ivba_and_part_v",
        "part_id": "part_ivba_and_part_v",
        "idea_ids": ["repeal_part_ivba_news_media_bargaining_code", "repeal_part_viia_prices_surveillance_and_part_v_legacy"],
        "clause_unit": "Schedule 2 — Repeal of Spent Part V Carbon Tax Provisions and Redundant Part IVBA",
        "title": "Repeal of Spent Carbon Tax Price Provisions (Part V ss 60AA, 60B, 60C-60K) and Superseded News Media Bargaining Code (Part IVBA)",
        "recipe": "entry_barrier",
        "blocks": ["compliance_cost"],
        "sections": ["2B", "5", "6", "60A", "75B", "76", "77A", "80", "80A", "82", "83", "84", "85", "86C", "87", "155", "155AAA"],
        "theory_codes": ["M1", "M2", "M6", "M8", "D1", "D2", "D3"],
        "step": "delete",
        "lever": "eligibility_boundary",
        "losers": [
            {
                "group": "Ministerial executive discretion",
                "mechanism": "Removes unused Part IVBA designation power alongside the enacted 2026 News Bargaining Charge Act",
            },
        ],
        "additionality": {
            "booked_sources": ["budget_2026_27_bp4_tables"],
            "search_terms": ["News Media", "Carbon tax"],
            "overlap": "none",
            "reason": (
                "2026-27 Budget Paper No. 4 books no fiscal saving from repealing spent Part V or redundant Part IVBA; "
                "Schedule 2 leaves the separate News Bargaining Charge Act 2026 completely untouched so there is zero "
                "overlap with any booked Commonwealth revenue measure."
            ),
        },
        "market_failure_test": (
            "Part V Divisions 2, 2A, 2B, 2C, 3 and 4 (ss 60C-60K) are wholly spent following the 2014 carbon tax repeal "
            "and address zero live market failure (cca_2010_vol2 L4657-L5140); Division 5 (ss 60L-60R) and Division 1 "
            "definitions are preserved because Part XICA s 153N incorporates Division 5 of Part V by reference for "
            "electricity market misconduct infringement notices (cca_2010_vol3). Part IVBA (ss 52A-52ZZS) recorded zero "
            "formal designations from 2021 to 2026 and has been superseded by the enacted 2026 News Bargaining Incentive / "
            "Charge Act; retaining unused designation discretion creates pure state-failure overhang (cca_2010_vol1 L6605-L7404)."
        ),
    },
    {
        "id": "repeal_part_ivbb_price_cap_power",
        "part_id": "part_ivbb_gas",
        "idea_ids": ["repeal_part_ivbb_gas_price_controls_and_reservation"],
        "clause_unit": "Schedule 3 — Repeal of Wholesale Gas Price-Cap Authority",
        "title": "Repeal of Wholesale Gas Price-Cap Authority (s 53T(2)) with Express Prohibition Overriding ss 53P and 53ZF While Preserving AER Reservation Baselines",
        "recipe": "entry_barrier",
        "blocks": ["harberger_dwl", "breakeven"],
        "sections": ["53T"],
        "theory_codes": ["M1", "M2", "M5", "M6", "M8", "D1", "D2", "D3"],
        "step": "delete",
        "lever": "pricing_and_tendering",
        "losers": [
            {
                "group": "Ministerial executive authority",
                "mechanism": "Removes statutory power to re-impose wholesale gas price caps under a gas market code",
            },
            {
                "group": "Short-run east-coast industrial gas buyers",
                "mechanism": "Exposed to any acute spot-price spike not mitigated by the 2026 Domestic Gas Reservation Act",
            },
        ],
        "additionality": {
            "booked_sources": ["budget_2026_27_bp4_tables"],
            "search_terms": ["gas market code", "price cap"],
            "overlap": "none",
            "reason": (
                "2026-27 Budget Paper No. 4 books no fiscal saving from repealing statutory wholesale gas price-cap "
                "authority in subsection 53T(2); Schedule 3 preserves sections 53WA and 53WB for the Domestic Gas "
                "Reservation Act 2026 so zero booked energy measures are double-counted."
            ),
        },
        "market_failure_test": (
            "The December 2025 Gas Market Review and enacted Domestic Gas Reservation (Consequential Amendments) Act 2026 "
            "(cca_amend_gas_2026) transition east-coast gas policy away from the $12/GJ Gas Market Code price cap because "
            "rigid wholesale price caps compressed contracting flexibility and chilled upstream CAPEX. Repealing s 53T(2) "
            "and substituting an express prohibition overriding ss 53P and 53ZF prevents re-imposition of distortionary "
            "code price caps while preserving AER gas baseline powers (ss 53WA-53WB)."
        ),
    },
]


def load_inputs(*, root: Path | None = None) -> dict[str, dict[str, Band]]:
    base = root or Path(__file__).resolve().parents[2]

    waiver_fee = get(
        "f2025l00753_es",
        {
            "type": "regex",
            "pattern": r"prescribes a fee of \$([0-9,]+) to apply for a notification waiver",
            "group": 1,
        },
        unit="AUD_per_event",
        root=base,
    )
    phase1_fee = get(
        "f2025l00753_es",
        {
            "type": "regex",
            "pattern": r"prescribes a fee of \$([0-9,]+) to notify a proposed acquisition",
            "group": 1,
        },
        unit="AUD_per_event",
        root=base,
    )
    public_benefit_fee = get(
        "f2025l00753_es",
        {
            "type": "regex",
            "pattern": r"prescribes a fee of \$([0-9,]+) to make a public benefit application",
            "group": 1,
        },
        unit="AUD_per_event",
        root=base,
    )
    phase2_fee = get(
        "f2025l00753_es",
        {
            "type": "regex",
            "pattern": r"prescribes an additional fee of \$([0-9,]+) to be paid by the notifying party",
            "group": 1,
        },
        unit="AUD_per_event",
        root=base,
    )
    accc_resourcing_b = get(
        "budget_2026_27_bp4_tables",
        {
            "type": "regex",
            "pattern": r"Total\s+342,394\s+1,100\s+14,757\s+-\s+-\s+-\s+-\s+-\s+20\s+([0-9,]+)",
            "group": 1,
            "scale": 1e-6,
        },
        unit="AUD_billions_per_year",
        root=base,
    )
    ncc_resourcing_b = get(
        "budget_2026_27_bp4_tables",
        {
            "type": "regex",
            "pattern": r"National\s+Competition Council\s+Outcome 1\s+([0-9,]+)",
            "group": 1,
            "scale": 1e-6,
        },
        unit="AUD_billions_per_year",
        root=base,
    )

    discount_rate = convention(
        "real_discount_rate",
        source_id="oia_cost_benefit_analysis_2023",
        location={
            "type": "regex",
            "pattern": r"annual real discount rate of (\d+) per cent",
            "group": 1,
            "scale": 0.01,
            "occurrence": 0,
        },
        unit="rate",
        rationale="OIA Cost-Benefit Analysis Guidance Note (2023) central real discount rate.",
        root=base,
    )

    commencement_date = policy_date(
        "commencement_date",
        value="2027-07-01",
        enacted_by="Section 2 (commencement table, item 2)",
        rationale="Aligns commencement with the 2027-28 financial year and Treasury's 2027 Merger Threshold Review.",
    )
    deemed_waiver_days = policy(
        "statutory_deemed_waiver_business_days",
        value=15.0,
        unit="business_days",
        enacted_by="Schedule 1, item 3 (proposed s 51ABV(7))",
        rationale="Automatic deemed waiver for non-overlapping acquisitions if ACCC does not object within 15 business days.",
    )
    stop_clock_days = policy(
        "statutory_stop_clock_business_days",
        value=5.0,
        unit="business_days",
        enacted_by="Schedule 1, item 3 (proposed s 51ABV(8))",
        rationale="Window for ACCC to issue a written incompleteness notice stopping the 15-business-day deemed waiver clock.",
    )
    vertical_screen_share = policy(
        "non_overlapping_vertical_share_screen",
        value=0.20,
        unit="share",
        enacted_by="Schedule 1, item 1 (proposed s 51ABRC)",
        rationale="20% upstream/downstream market share screen for automatic non-overlapping acquisition safe harbour.",
    )
    safe_harbour_value_cap_m = policy(
        "safe_harbour_transaction_value_cap_m",
        value=250.0,
        unit="AUD_millions",
        enacted_by="Schedule 1, item 1 (proposed s 51ABRC(1)(c))",
        rationale="Excludes acquisitions above $250 million transaction value from self-assessed safe harbour to deter killer acquisitions.",
    )

    return {
        "sourced": {
            "merger_waiver_fee_aud": waiver_fee,
            "merger_phase1_fee_aud": phase1_fee,
            "merger_public_benefit_fee_aud": public_benefit_fee,
            "merger_phase2_fee_aud": phase2_fee,
            "accc_total_resourcing_2026_27_b": accc_resourcing_b,
            "ncc_total_resourcing_2026_27_b": ncc_resourcing_b,
        },
        "conventions": {
            "real_discount_rate": discount_rate,
        },
        "policy": {
            "commencement_date": commencement_date,
            "statutory_deemed_waiver_business_days": deemed_waiver_days,
            "statutory_stop_clock_business_days": stop_clock_days,
            "non_overlapping_vertical_share_screen": vertical_screen_share,
            "safe_harbour_transaction_value_cap_m": safe_harbour_value_cap_m,
        },
        "structural": {},
        "assumptions": {},
    }
