"""
NDIS Spend Decomposition & Parametric Net-Taxpayer-Cost Scenario Model
(FY 2027 - FY 2036 Same-Window Calendar Simulation with Staged Commencement Ramp).

Grounded in:
- Official NDIA Q4 2025-26 Quarterly Report (FY 2025-26 actual payments: $51.48B,
  782,013 active participants; 36,874 SIL participants at $16.60B)
- Verified NDIA DSW Cost Model 2026-27 (sources/extracted/ndis_dsw_cost_model_2026_27.txt)
- Verified NDIS Act 2013 Comp 30 (C2026C00517, sources/extracted/ndis_act_2013_c30.txt)
- IHACPA 2026-27 National Efficient Price ($7,418/NWAU; ~$1,531/day subacute bed-day)
- Services Australia 20 Sept 2026 DSP / Carer Payment rate ($32,180/yr single)
- ABS FY 2025-26 Nominal GDP (~$2.90T, 5.4% nominal growth)

Outputs:
- data/ndis_scenario_model.json
- reforms/scenario_matrix.md
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "sources" / "manifest.json"
JSON_OUT = ROOT / "data" / "ndis_scenario_model.json"
MD_OUT = ROOT / "reforms" / "scenario_matrix.md"

# =============================================================================
# 1. OFFICIAL FY 2025-26 BASELINE & MACRO PARAMETERS
# =============================================================================
BASELINE_PARTICIPANTS = {
    "total_active": 782_013,
    "sil": 36_874,          # 4.7% of participants -> $16.60B ($450,182/person/yr)
    "non_sil": 745_139,     # 95.3% of participants -> $34.88B ($46,805/person/yr)
}

BASELINE_SPEND_B = {
    "core_sil": 16.600,                   # Supported Independent Living
    "core_daily_non_sil": 10.222,         # Core Daily Activities excl. SIL ($26.822B - $16.600B)
    "core_social_civic": 12.209,          # Core Social, Economic & Community Participation
    "core_transport_consumables": 1.502,  # Transport ($0.875B) + Consumables ($0.627B)
    "cb_therapy": 5.964,                  # Capacity Building - Daily Activities (Allied Health/Therapy)
    "cb_relationships": 1.068,            # Capacity Building - Relationships (Behaviour Support)
    "cb_intermediaries": 1.884,           # Support Coordination ($1.238B) + Plan Management ($0.646B)
    "cb_other": 0.509,                    # Social/Civic ($0.261B) + Employment ($0.196B) + Other ($0.052B)
    "capital_at_sda": 1.517,              # Assistive Tech ($0.820B) + Home Mods/SDA ($0.697B)
}
BASELINE_TOTAL_B = round(sum(BASELINE_SPEND_B.values()), 3)  # $51.475B

# Macro GDP & s 34AA Weighted-Basket Benchmark Parameters (FY 2025-26 baseline)
NOMINAL_GDP_FY26_B = 2900.0   # ~$2.90T AUD
NOMINAL_GDP_GROWTH = 0.054    # 5.4% nominal (ABS FY 2025-26)

# Statutory s 34AA(1) weighted-basket benchmark (no inflation double-counting):
# (labour_share * award_wage_index) + ((1 - labour_share) * cpi) + population_growth
S34AA_PARAMS = {
    "labour_share": 0.75,
    "award_wage_growth": 0.040,   # 4.0% annual SCHADS wage indexation
    "cpi": 0.028,                 # 2.8% CPI
    "population_growth": 0.014,   # 1.4% Australian population growth
}
S34AA_BENCHMARK_RATE = round(
    (S34AA_PARAMS["labour_share"] * S34AA_PARAMS["award_wage_growth"])
    + ((1.0 - S34AA_PARAMS["labour_share"]) * S34AA_PARAMS["cpi"])
    + S34AA_PARAMS["population_growth"],
    4,
)  # 0.0510 = 5.10% nominal/yr -> +2% trigger fires at 7.10%

# Same-window 10-year calendar simulation: FY 2026-27 (Year 1) through FY 2035-36 (Year 10)
# Phase-in ramp aligned with Bill Clause 2 Commencement Table & Sch 6 18-month transitions:
#   FY27 (t=1): 0.00 (Bill enacted mid-2027)
#   FY28 (t=2): 0.30 (Sch 4 & Sch 2 Pt 1 start Jul 2027; Sch 2 Pt 2 & Sch 3 start Jan 2028)
#   FY29 (t=3): 0.65 (Sch 1 starts Jul 2028; 18-month plan transitions underway)
#   FY30 (t=4): 0.90 (18-month transition window completes Dec 2029)
#   FY31+ (t=5..10): 1.00 (full-effect steady state)
BILL_PHASE_IN_RAMP = [0.00, 0.30, 0.65, 0.90, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00]
FAST_RAMP_S1 = [0.00, 0.50, 0.85, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00]
NO_RAMP_BASELINE = [0.00] * 10

# =============================================================================
# 2. SPILLOVER COST COEFFICIENTS (FY 2026-27 Australian Public Finance Benchmarks)
# =============================================================================
SPILLOVER_PER_DOLLAR_CUT = {
    "core_sil": {"low": 0.65, "central": 0.90, "high": 1.25},
    "core_daily_non_sil": {"low": 0.25, "central": 0.42, "high": 0.60},
    "core_social_civic": {"low": 0.05, "central": 0.10, "high": 0.18},
    "core_transport_consumables": {"low": 0.10, "central": 0.18, "high": 0.28},
    "cb_therapy": {"low": 0.10, "central": 0.18, "high": 0.28},
    "cb_relationships": {"low": 0.25, "central": 0.40, "high": 0.60},
    "cb_intermediaries": {"low": 0.00, "central": 0.02, "high": 0.05},
    "cb_other": {"low": 0.05, "central": 0.12, "high": 0.20},
    "capital_at_sda": {"low": 0.30, "central": 0.50, "high": 0.75},
}

STATUTORY_LEVERS = {
    "s24_25": "NDIS Act 2013 ss 24-25 (Access & Early Intervention, lines 1047-1095)",
    "s32e": "NDIS Act 2013 s 32E (New Framework Reasonable & Necessary Budgets, line 1362)",
    "s33_34": "NDIS Act 2013 ss 33-34 (Plan Contents & Reasonable/Necessary Entitlement, lines 1545-1660)",
    "s43_45": "NDIS Act 2013 ss 43-45 (Plan Management & Self-Management, lines 1814-2009)",
    "s45c": "NDIS Act 2013 s 45C (Ministerial Pricing Determinations, lines 2010-2054)",
    "s209": "NDIS Act 2013 s 209 (Intergovernmental State-Consent Rules, line 6051)",
}


@dataclass
class Scenario:
    id: str
    name: str
    target_band: str
    description: str
    retention: dict[str, float]
    efficiency_or_tech_share_of_cut: dict[str, float]
    nominal_cagr: float
    ramp_schedule: list[float]
    statutory_clauses: list[str]
    requires_state_consent_s209: bool
    tech_dependency_note: str


SCENARIOS: list[Scenario] = [
    Scenario(
        id="S0_baseline",
        name="S0: Status Quo Baseline",
        target_band="1.0x (Baseline)",
        description="Current NDIS trajectory (FY 2025-26 actuals: $51.48B, 782k participants) projecting ~9.5% nominal annual growth (above National Cabinet 8% target).",
        retention={k: 1.00 for k in BASELINE_SPEND_B},
        efficiency_or_tech_share_of_cut={k: 1.0 for k in BASELINE_SPEND_B},
        nominal_cagr=0.095,
        ramp_schedule=NO_RAMP_BASELINE,
        statutory_clauses=[],
        requires_state_consent_s209=False,
        tech_dependency_note="None",
    ),
    Scenario(
        id="S1_market_pricing_admin",
        name="S1: Market, Pricing & Intermediary Reform Only",
        target_band="~1.2x cut (-18%)",
        description="Keeps current eligibility & care levels intact. Breaks s 45C price-cap-as-floor via reference pricing & competition (-10-15% unit prices), automates Plan Management/Support Coordination via digital direct-pay (-55%), and closes self-managed arbitrage.",
        retention={
            "core_sil": 0.88,
            "core_daily_non_sil": 0.85,
            "core_social_civic": 0.75,
            "core_transport_consumables": 0.85,
            "cb_therapy": 0.82,
            "cb_relationships": 0.88,
            "cb_intermediaries": 0.45,
            "cb_other": 0.75,
            "capital_at_sda": 0.92,
        },
        efficiency_or_tech_share_of_cut={k: 0.90 for k in BASELINE_SPEND_B},
        nominal_cagr=0.068,
        ramp_schedule=FAST_RAMP_S1,
        statutory_clauses=[STATUTORY_LEVERS["s45c"], STATUTORY_LEVERS["s43_45"]],
        requires_state_consent_s209=False,
        tech_dependency_note="Digital payments only",
    ),
    Scenario(
        id="S2_statutory_entitlement_reset",
        name="S2: Statutory Eligibility, Means-Testing & Basic-Care Reset",
        target_band="~2.1x cut (-53%)",
        description="Amends ss 24-25 & s 34: shifts mild/moderate Autism L1-2, developmental delay & non-acute psychosocial to block-funded Foundational Supports; introduces means/asset testing above 150% MEHI; caps plans at basic daily care + outcome-gated therapy; keeps full SIL for profound/severe cohort.",
        retention={
            "core_sil": 0.82,
            "core_daily_non_sil": 0.45,
            "core_social_civic": 0.18,
            "core_transport_consumables": 0.35,
            "cb_therapy": 0.35,
            "cb_relationships": 0.45,
            "cb_intermediaries": 0.25,
            "cb_other": 0.20,
            "capital_at_sda": 0.75,
        },
        efficiency_or_tech_share_of_cut={
            "core_sil": 0.85,
            "core_daily_non_sil": 0.35,
            "core_social_civic": 0.30,
            "core_transport_consumables": 0.30,
            "cb_therapy": 0.35,
            "cb_relationships": 0.30,
            "cb_intermediaries": 0.95,
            "cb_other": 0.30,
            "capital_at_sda": 0.50,
        },
        nominal_cagr=0.052,
        ramp_schedule=BILL_PHASE_IN_RAMP,
        statutory_clauses=[
            STATUTORY_LEVERS["s24_25"],
            STATUTORY_LEVERS["s32e"],
            STATUTORY_LEVERS["s33_34"],
            STATUTORY_LEVERS["s45c"],
            STATUTORY_LEVERS["s209"],
        ],
        requires_state_consent_s209=True,
        tech_dependency_note="None (statutory only)",
    ),
    Scenario(
        id="S3R_realistic_frontier",
        name="S3-Realistic: Stress-Tested S3 (ART Creep + State Bargaining)",
        target_band="~2.1x NDIS / ~1.8x Net",
        description="Stress-tests the Exposure Draft Bill for real-world friction: ART 1:1 SIL exception creep (SIL cut 32% instead of 58%), conservative therapy reduction (-60% via 6-month outcome gates & group/digital delivery), partial dilution of means-testing, and state Foundational Supports offset. Steady-state CAGR (5.0%) aligns with s 34AA weighted benchmark (5.1%).",
        retention={
            "core_sil": 0.68,
            "core_daily_non_sil": 0.50,
            "core_social_civic": 0.25,
            "core_transport_consumables": 0.40,
            "cb_therapy": 0.40,
            "cb_relationships": 0.50,
            "cb_intermediaries": 0.25,
            "cb_other": 0.25,
            "capital_at_sda": 0.85,
        },
        efficiency_or_tech_share_of_cut={
            "core_sil": 0.72,
            "core_daily_non_sil": 0.45,
            "core_social_civic": 0.30,
            "core_transport_consumables": 0.30,
            "cb_therapy": 0.45,
            "cb_relationships": 0.35,
            "cb_intermediaries": 0.95,
            "cb_other": 0.35,
            "capital_at_sda": 0.70,
        },
        nominal_cagr=0.050,
        ramp_schedule=BILL_PHASE_IN_RAMP,
        statutory_clauses=[
            STATUTORY_LEVERS["s24_25"],
            STATUTORY_LEVERS["s32e"],
            STATUTORY_LEVERS["s33_34"],
            STATUTORY_LEVERS["s43_45"],
            STATUTORY_LEVERS["s45c"],
            STATUTORY_LEVERS["s209"],
        ],
        requires_state_consent_s209=True,
        tech_dependency_note="Ambient sensors + digital/group therapy",
    ),
    Scenario(
        id="S3_optimal_net_frontier",
        name="S3-Ceiling: Upper-Bound Parametric Stress Test (Full Reset + 1:N Shared)",
        target_band="~3.6x NDIS / ~2.8x Net",
        description="Un-diluted parametric upper bound combining S2 reset with 1:3/1:4 shared living + non-visual ambient overnight monitoring (-58% SIL hours), 6-month clinical outcome gates + digital/group therapy (-75% CB therapy), and Agency Digital Direct-Pay (-88% intermediaries).",
        retention={
            "core_sil": 0.42,
            "core_daily_non_sil": 0.25,
            "core_social_civic": 0.08,
            "core_transport_consumables": 0.25,
            "cb_therapy": 0.25,
            "cb_relationships": 0.30,
            "cb_intermediaries": 0.12,
            "cb_other": 0.10,
            "capital_at_sda": 0.85,
        },
        efficiency_or_tech_share_of_cut={
            "core_sil": 0.88,
            "core_daily_non_sil": 0.60,
            "core_social_civic": 0.45,
            "core_transport_consumables": 0.40,
            "cb_therapy": 0.60,
            "cb_relationships": 0.45,
            "cb_intermediaries": 0.98,
            "cb_other": 0.50,
            "capital_at_sda": 0.80,
        },
        nominal_cagr=0.045,
        ramp_schedule=BILL_PHASE_IN_RAMP,
        statutory_clauses=[
            STATUTORY_LEVERS["s24_25"],
            STATUTORY_LEVERS["s32e"],
            STATUTORY_LEVERS["s33_34"],
            STATUTORY_LEVERS["s43_45"],
            STATUTORY_LEVERS["s45c"],
            STATUTORY_LEVERS["s209"],
        ],
        requires_state_consent_s209=True,
        tech_dependency_note="Ambient sensors + high digital/group adoption",
    ),
    Scenario(
        id="S4_10x_legal_only",
        name="S4: 10x NDIS Cut — Legal/Fiscal Rationing Only (No Robotics)",
        target_band="9.8x NDIS cut (-90%)",
        description="Hard statutory cap shrinking NDIS to ~$5.2B/yr by cutting even profound SIL (-78%) and non-SIL daily care (-92%) without physical automation. Illustrates hospital & carer-welfare spillover bounce-back.",
        retention={
            "core_sil": 0.22,
            "core_daily_non_sil": 0.08,
            "core_social_civic": 0.00,
            "core_transport_consumables": 0.05,
            "cb_therapy": 0.02,
            "cb_relationships": 0.05,
            "cb_intermediaries": 0.03,
            "cb_other": 0.00,
            "capital_at_sda": 0.30,
        },
        efficiency_or_tech_share_of_cut={
            "core_sil": 0.20,
            "core_daily_non_sil": 0.15,
            "core_social_civic": 0.20,
            "core_transport_consumables": 0.15,
            "cb_therapy": 0.20,
            "cb_relationships": 0.15,
            "cb_intermediaries": 0.95,
            "cb_other": 0.20,
            "capital_at_sda": 0.15,
        },
        nominal_cagr=0.035,
        ramp_schedule=BILL_PHASE_IN_RAMP,
        statutory_clauses=[
            STATUTORY_LEVERS["s24_25"],
            STATUTORY_LEVERS["s33_34"],
            "Hard statutory appropriation cap repealing uncapped s 34 entitlement",
        ],
        requires_state_consent_s209=True,
        tech_dependency_note="None (severe spillover)",
    ),
    Scenario(
        id="S5_10x_robotics_ai",
        name="S5: 10x NDIS Cut — Future Autonomous Physical Care Robotics",
        target_band="9.3x NDIS cut (-89%)",
        description="Same ~$5.5B NDIS spend as S4, assuming future commercial autonomous physical care robotics + ambient systems substitute 85% of 1:1 human daily & SIL care hours.",
        retention={
            "core_sil": 0.15,
            "core_daily_non_sil": 0.10,
            "core_social_civic": 0.04,
            "core_transport_consumables": 0.15,
            "cb_therapy": 0.05,
            "cb_relationships": 0.12,
            "cb_intermediaries": 0.05,
            "cb_other": 0.05,
            "capital_at_sda": 0.50,
        },
        efficiency_or_tech_share_of_cut={k: 0.92 for k in BASELINE_SPEND_B},
        nominal_cagr=0.025,
        ramp_schedule=BILL_PHASE_IN_RAMP,
        statutory_clauses=[
            STATUTORY_LEVERS["s32e"],
            STATUTORY_LEVERS["s33_34"],
            STATUTORY_LEVERS["s45c"],
            "Capital/Robotics Leasing Framework replacing hourly DSW billing",
        ],
        requires_state_consent_s209=True,
        tech_dependency_note="**Unproven (Physical Robotics)**",
    ),
    Scenario(
        id="S6_100x_repeal_equipment_only",
        name="S6: 100x NDIS Cut — Repeal Chapter 3 (Equipment-Only Grant Fund)",
        target_band="99x NDIS cut (-99%)",
        description="Repeals Chapter 3 individualised NDIS plans entirely, leaving a ~$0.52B/yr federal Assistive Technology & Home Modification grant fund. All personal care shifts back onto hospitals, aged care, DSP, and unpaid families.",
        retention={
            "core_sil": 0.00,
            "core_daily_non_sil": 0.00,
            "core_social_civic": 0.00,
            "core_transport_consumables": 0.00,
            "cb_therapy": 0.00,
            "cb_relationships": 0.00,
            "cb_intermediaries": 0.01,
            "cb_other": 0.00,
            "capital_at_sda": 0.327,
        },
        efficiency_or_tech_share_of_cut={
            "core_sil": 0.08,
            "core_daily_non_sil": 0.10,
            "core_social_civic": 0.15,
            "core_transport_consumables": 0.10,
            "cb_therapy": 0.15,
            "cb_relationships": 0.10,
            "cb_intermediaries": 0.95,
            "cb_other": 0.15,
            "capital_at_sda": 0.10,
        },
        nominal_cagr=0.030,
        ramp_schedule=BILL_PHASE_IN_RAMP,
        statutory_clauses=[
            "Repeal Chapter 3 (ss 18-73) of NDIS Act 2013",
            "Replace with narrow Federal Assistive Equipment & Home Modification Grants Act",
        ],
        requires_state_consent_s209=True,
        tech_dependency_note="None (extreme spillover)",
    ),
]


def evaluate_scenario(sc: Scenario, baseline_cagr: float = 0.095) -> dict:
    ndis_by_bucket = {}
    spillover_low = 0.0
    spillover_central = 0.0
    spillover_high = 0.0

    for k, base_val in BASELINE_SPEND_B.items():
        kept = base_val * sc.retention[k]
        cut = base_val - kept
        eff_share = sc.efficiency_or_tech_share_of_cut[k]
        raw_care_cut = cut * (1.0 - eff_share)

        ndis_by_bucket[k] = round(kept, 3)
        spillover_low += raw_care_cut * SPILLOVER_PER_DOLLAR_CUT[k]["low"]
        spillover_central += raw_care_cut * SPILLOVER_PER_DOLLAR_CUT[k]["central"]
        spillover_high += raw_care_cut * SPILLOVER_PER_DOLLAR_CUT[k]["high"]

    ndis_ss = round(sum(ndis_by_bucket.values()), 2)
    ndis_reduction_factor = round(BASELINE_TOTAL_B / ndis_ss, 2) if ndis_ss > 0 else float("inf")
    ndis_cut_pct = round((1.0 - ndis_ss / BASELINE_TOTAL_B) * 100.0, 1)

    sp_low = round(spillover_low, 2)
    sp_cen = round(spillover_central, 2)
    sp_hi = round(spillover_high, 2)

    net_low = round(ndis_ss + sp_low, 2)
    net_cen = round(ndis_ss + sp_cen, 2)
    net_hi = round(ndis_ss + sp_hi, 2)

    net_savings_cen = round(BASELINE_TOTAL_B - net_cen, 2)
    net_cut_pct = round((net_savings_cen / BASELINE_TOTAL_B) * 100.0, 1)
    net_reduction_factor = round(BASELINE_TOTAL_B / net_cen, 2)

    # Same-window 10-year calendar simulation: FY 2026-27 (t=1) to FY 2035-36 (t=10)
    # In each year t (1..10), ramp w in [0, 1] blends between the baseline trajectory
    # (growing at baseline_cagr) and the steady-state reform trajectory (growing at sc.nominal_cagr).
    yearly_path = []
    cum_ndis_10y = 0.0
    cum_spill_10y = 0.0
    cum_net_10y = 0.0
    for idx, w in enumerate(sc.ramp_schedule):
        t = idx + 1  # FY 2026-27 is t=1, FY 2035-36 is t=10
        fy_label = f"FY{26 + t}-{str(27 + t)[-2:]}"
        base_ndis_t = BASELINE_TOTAL_B * ((1.0 + baseline_cagr) ** t)
        # Steady-state reform path indexed from FY26 baseline at sc.nominal_cagr
        reform_ndis_t = ndis_ss * ((1.0 + sc.nominal_cagr) ** t)
        reform_spill_t = sp_cen * (1.05 ** t)  # health/pension spillover grows ~5% nominal

        ndis_t = (1.0 - w) * base_ndis_t + w * reform_ndis_t
        spill_t = w * reform_spill_t
        net_t = ndis_t + spill_t
        gdp_t = NOMINAL_GDP_FY26_B * ((1.0 + NOMINAL_GDP_GROWTH) ** t)

        cum_ndis_10y += ndis_t
        cum_spill_10y += spill_t
        cum_net_10y += net_t

        yearly_path.append(
            {
                "fy": fy_label,
                "ramp_weight": w,
                "ndis_b": round(ndis_t, 2),
                "spillover_b": round(spill_t, 2),
                "net_taxpayer_b": round(net_t, 2),
                "ndis_pct_gdp": round((ndis_t / gdp_t) * 100.0, 2),
                "net_pct_gdp": round((net_t / gdp_t) * 100.0, 2),
            }
        )

    fy36_ndis_pct_gdp = yearly_path[-1]["ndis_pct_gdp"]
    fy36_net_pct_gdp = yearly_path[-1]["net_pct_gdp"]
    fy26_ndis_pct_gdp = round((ndis_ss / NOMINAL_GDP_FY26_B) * 100.0, 2)

    return {
        "id": sc.id,
        "name": sc.name,
        "target_band": sc.target_band,
        "description": sc.description,
        "ndis_spend_by_bucket_b": ndis_by_bucket,
        "steady_state_ndis_2026_b": ndis_ss,
        "ndis_cut_pct": ndis_cut_pct,
        "ndis_reduction_factor": ndis_reduction_factor,
        "steady_state_spillover_2026_b": {"low": sp_low, "central": sp_cen, "high": sp_hi},
        "steady_state_net_2026_b": {"low": net_low, "central": net_cen, "high": net_hi},
        "steady_state_net_savings_2026_b": net_savings_cen,
        "net_taxpayer_cut_pct": net_cut_pct,
        "net_reduction_factor": net_reduction_factor,
        "steady_state_ndis_pct_gdp_2026": fy26_ndis_pct_gdp,
        "fy36_ndis_pct_gdp": fy36_ndis_pct_gdp,
        "fy36_net_pct_gdp": fy36_net_pct_gdp,
        "nominal_cagr_pct": round(sc.nominal_cagr * 100.0, 1),
        "cumulative_10y_fy27_fy36_ndis_b": round(cum_ndis_10y, 1),
        "cumulative_10y_fy27_fy36_spillover_b": round(cum_spill_10y, 1),
        "cumulative_10y_fy27_fy36_net_b": round(cum_net_10y, 1),
        "yearly_path_fy27_fy36": yearly_path,
        "statutory_clauses": sc.statutory_clauses,
        "requires_state_consent_s209": sc.requires_state_consent_s209,
        "tech_dependency_note": sc.tech_dependency_note,
    }


def write_markdown(results: list[dict]) -> None:
    s0 = results[0]
    s3r = next(r for r in results if r["id"] == "S3R_realistic_frontier")
    s3c = next(r for r in results if r["id"] == "S3_optimal_net_frontier")
    s4 = next(r for r in results if r["id"] == "S4_10x_legal_only")
    s5 = next(r for r in results if r["id"] == "S5_10x_robotics_ai")
    s6 = next(r for r in results if r["id"] == "S6_100x_repeal_equipment_only")

    lines = [
        "# NDIS Spend Decomposition & 1.2×–100× Parametric Net Taxpayer Cost Scenario Matrix",
        "",
        "> **Methodology:** All dollar figures below are **illustrative parametric scenario estimates** computed directly by [`scripts/scenario_model.py`](../scripts/scenario_model.py) from FY 2025–26 NDIA aggregate spend buckets (**\\$51.48B**, **782,013** active participants, **36,874 SIL** at **\\$16.60B**) and explicit retention/spillover parameters. Formal Budget costing requires PBO/Scheme Actuary participant microdata.",
        f"> **Same-Window 10-Year Calendar Simulation:** Every scenario runs on the exact same **FY 2026–27 to FY 2035–36** window, incorporating the Bill's staged commencement ramp (`0%` FY27 → `30%` FY28 → `65%` FY29 → `90%` FY30 → `100%` FY31–36). The statutory `s 34AA(1)` weighted-basket benchmark computes to **{S34AA_BENCHMARK_RATE*100:.2f}%** nominal/yr (`0.75 × 4.0% award wages + 0.25 × 2.8% CPI + 1.4% population`), aligning directly with `S3-Realistic` (5.0% CAGR).",
        "> **Machine-Readable Data:** [`data/ndis_scenario_model.json`](../data/ndis_scenario_model.json)",
        "",
        "---",
        "",
        "## 1. Where the \\$51.48B Goes (FY 2025–26 Actuals Decomposition)",
        "",
        "| Spend Bucket | FY 2025–26 (\\$B) | Share of Total | Primary Economic Driver | Spillover Risk if Cut Without Sharing/Tech |",
        "| :--- | :---: | :---: | :--- | :--- |",
        f"| **Core — SIL (36,874 people, 4.7%)** | **\\${BASELINE_SPEND_B['core_sil']:.2f}B** | **{BASELINE_SPEND_B['core_sil']/BASELINE_TOTAL_B*100:.1f}%** | 24/7 human rostering (\\$450k/person/yr) | **Extreme (0.65–1.25×):** IHACPA subacute hospital bed-day ~\\$1,531/day (\\$559k/yr) |",
        f"| Core — Social, Economic & Community | \\${BASELINE_SPEND_B['core_social_civic']:.2f}B | {BASELINE_SPEND_B['core_social_civic']/BASELINE_TOTAL_B*100:.1f}% | 1:1 DSW hours at \\$73.58/hr | **Low (0.05–0.18×):** Community block grants |",
        f"| Core — Daily Activities (Non-SIL) | \\${BASELINE_SPEND_B['core_daily_non_sil']:.2f}B | {BASELINE_SPEND_B['core_daily_non_sil']/BASELINE_TOTAL_B*100:.1f}% | In-home personal care (1:1 SCHADS) | **Mod-High (0.25–0.60×):** Carer exit (\\$50.2k/yr) + hospital |",
        f"| Capacity Building — Therapy / Allied Health | \\${BASELINE_SPEND_B['cb_therapy']:.2f}B | {BASELINE_SPEND_B['cb_therapy']/BASELINE_TOTAL_B*100:.1f}% | Open-ended weekly OT/Speech/Psych | **Low-Mod (0.10–0.28×):** Medicare MBS + schools |",
        f"| Capacity Building — Intermediaries (SC + PM) | \\${BASELINE_SPEND_B['cb_intermediaries']:.2f}B | {BASELINE_SPEND_B['cb_intermediaries']/BASELINE_TOTAL_B*100:.1f}% | Plan Management (\\$0.65B) + Support Coord (\\$1.24B) | **Near-Zero (0.00–0.05×):** Pure admin drag |",
        f"| Capital — Assistive Tech & Home Mods / SDA | \\${BASELINE_SPEND_B['capital_at_sda']:.2f}B | {BASELINE_SPEND_B['capital_at_sda']/BASELINE_TOTAL_B*100:.1f}% | Equipment & accessible housing | **Moderate (0.30–0.75×):** Falls / institutionalisation |",
        f"| Core — Transport & Consumables | \\${BASELINE_SPEND_B['core_transport_consumables']:.2f}B | {BASELINE_SPEND_B['core_transport_consumables']/BASELINE_TOTAL_B*100:.1f}% | Mobility allowances & supplies | **Low (0.10–0.28×):** State subsidies |",
        f"| Capacity Building — Relationships (Behaviour) | \\${BASELINE_SPEND_B['cb_relationships']:.2f}B | {BASELINE_SPEND_B['cb_relationships']/BASELINE_TOTAL_B*100:.1f}% | Positive behaviour support | **Moderate (0.25–0.60×):** State mental health / crisis |",
        f"| Capacity Building — Other (Employment/etc.) | \\${BASELINE_SPEND_B['cb_other']:.2f}B | {BASELINE_SPEND_B['cb_other']/BASELINE_TOTAL_B*100:.1f}% | Employment & life transition | **Low (0.05–0.20×):** Mainstream DES/TAFE |",
        f"| **TOTAL NDIS PARTICIPANT PAYMENTS** | **\\${BASELINE_TOTAL_B:.2f}B** | **100.0%** | **782,013 active participants (~1.78% GDP)** | — |",
        "",
        "---",
        "",
        "## 2. Unified Scenario Matrix (Steady-State Run-Rate & Same-Window FY27–FY36 Ramped 10-Yr Net)",
        "",
        "| Scenario | Steady-State NDIS (2026 \\$) | Steady-State Spillover [Low–High] | **Steady-State Net Cost** | **Steady-State Net Cut** | NDIS CAGR | **FY36 NDIS % GDP** | **10-Yr Ramped Net (FY27–36)** | **10-Yr Net Saving vs S0** | Tech Dependency |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]

    for r in results:
        sp = r["steady_state_spillover_2026_b"]
        nt = r["steady_state_net_2026_b"]
        sav10 = round(s0["cumulative_10y_fy27_fy36_net_b"] - r["cumulative_10y_fy27_fy36_net_b"], 1)
        sav_str = "—" if r["id"] == "S0_baseline" else f"-\\${sav10:.0f}B"
        lines.append(
            f"| **{r['name']}** | \\${r['steady_state_ndis_2026_b']:.2f}B (-{r['ndis_cut_pct']:.1f}%) | "
            f"+\\${sp['central']:.2f}B [\\${sp['low']:.2f}–\\${sp['high']:.2f}B] | **\\${nt['central']:.2f}B** | "
            f"**-{r['net_taxpayer_cut_pct']:.1f}% ({r['net_reduction_factor']:.2f}×)** | {r['nominal_cagr_pct']:.1f}% | "
            f"{r['fy36_ndis_pct_gdp']:.2f}% | **\\${r['cumulative_10y_fy27_fy36_net_b']:.0f}B** | **{sav_str}** | {r['tech_dependency_note']} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Parametric Spillover Inflection Point (Model Findings)",
            "",
            f"1. **Stress-Tested Realistic Reform (`S3-Realistic`):** Reaches **\\${s3r['steady_state_ndis_2026_b']:.2f}B** NDIS / **\\${s3r['steady_state_net_2026_b']['central']:.2f}B** Net Taxpayer Cost in steady state (**-{s3r['net_taxpayer_cut_pct']:.1f}% / {s3r['net_reduction_factor']:.2f}× net**), bringing NDIS to **{s3r['fy36_ndis_pct_gdp']:.2f}% of GDP** by FY36 (vs. **{s0['fy36_ndis_pct_gdp']:.2f}%** under `S0`). Including the full 3-year commencement ramp across **FY 2027–FY 2036**, cumulative 10-year net spend falls from **\\${s0['cumulative_10y_fy27_fy36_net_b']:.0f}B → \\${s3r['cumulative_10y_fy27_fy36_net_b']:.0f}B** (saving **~\\${s0['cumulative_10y_fy27_fy36_net_b'] - s3r['cumulative_10y_fy27_fy36_net_b']:.0f}B**).",
            f"2. **Upper-Bound Parametric Stress Test (`S3-Ceiling`):** Reaches **\\${s3c['steady_state_ndis_2026_b']:.2f}B** NDIS / **\\${s3c['steady_state_net_2026_b']['central']:.2f}B** Net (**-{s3c['net_taxpayer_cut_pct']:.1f}% / {s3c['net_reduction_factor']:.2f}× net**; **{s3c['fy36_ndis_pct_gdp']:.2f}% of GDP** by FY36), cutting ramped FY27–FY36 net spend to **\\${s3c['cumulative_10y_fy27_fy36_net_b']:.0f}B** (saving **~\\${s0['cumulative_10y_fy27_fy36_net_b'] - s3c['cumulative_10y_fy27_fy36_net_b']:.0f}B**).",
            f"3. **Why Legal-Only 10× (`S4`) and 100× (`S6`) Cuts Hit the SIL Spillover Wall:** Slashing the 36,874 profound SIL participants (\\$16.60B) without physical automation bounces **+\\${s4['steady_state_spillover_2026_b']['central']:.2f}B/yr** (`S4`) to **+\\${s6['steady_state_spillover_2026_b']['central']:.2f}B/yr** (`S6`) back into public hospitals, aged care, and carer welfare—leaving steady-state Net Taxpayer Cost at **\\${s4['steady_state_net_2026_b']['central']:.2f}B** (`S4`) and **\\${s6['steady_state_net_2026_b']['central']:.2f}B** (`S6`), both *higher* than `S3-Ceiling` (\\${s3c['steady_state_net_2026_b']['central']:.2f}B).",
            f"4. **Path Beyond `S3` (`S5` — Future Care Robotics):** Only autonomous physical care robotics substituting 85% of 1:1 human daily/SIL labour drives steady-state Net Taxpayer Cost down to **\\${s5['steady_state_net_2026_b']['central']:.2f}B** (**{s5['net_reduction_factor']:.1f}× net reduction**).",
            "",
        ]
    )

    MD_OUT.parent.mkdir(parents=True, exist_ok=True)
    MD_OUT.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    results = [evaluate_scenario(sc) for sc in SCENARIOS]

    payload = {
        "metadata": {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "as_of_date": "2026-12-20",
            "baseline_period": "FY 2025-26 (NDIA Q4 2025-26 Quarterly Report, year ending 30 June 2026)",
            "simulation_window": "FY 2026-27 to FY 2035-36 (10-year same-window ramped comparison)",
            "baseline_total_spend_b": BASELINE_TOTAL_B,
            "baseline_participants": BASELINE_PARTICIPANTS,
            "nominal_gdp_fy26_b": NOMINAL_GDP_FY26_B,
            "nominal_gdp_growth": NOMINAL_GDP_GROWTH,
            "s34aa_weighted_basket_params": S34AA_PARAMS,
            "s34aa_benchmark_rate_pct": round(S34AA_BENCHMARK_RATE * 100.0, 2),
            "bill_phase_in_ramp": BILL_PHASE_IN_RAMP,
            "ndis_act_sha256": next(s["sha256"] for s in manifest["sources"] if s["id"] == "ndis_act_2013_c30"),
            "dsw_cost_model_sha256": next(s["sha256"] for s in manifest["sources"] if s["id"] == "ndis_dsw_cost_model_2026_27"),
        },
        "baseline_spend_b": BASELINE_SPEND_B,
        "spillover_coefficients": SPILLOVER_PER_DOLLAR_CUT,
        "scenarios": results,
    }

    JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    write_markdown(results)

    s0_10y = results[0]["cumulative_10y_fy27_fy36_net_b"]
    print(f"Wrote {JSON_OUT} and {MD_OUT}")
    print(f"s 34AA(1) weighted-basket benchmark = {S34AA_BENCHMARK_RATE*100:.2f}% (+2% trigger = {(S34AA_BENCHMARK_RATE+0.02)*100:.2f}%)\n")
    print(f"{'Scenario':<38} {'SS NDIS':>8} {'SS Net':>8} {'NetCut':>7} {'FY36%GDP':>9} {'10yNet':>8} {'10ySav':>8}")
    print("-" * 92)
    for r in results:
        sav = s0_10y - r["cumulative_10y_fy27_fy36_net_b"]
        print(
            f"{r['name'][:37]:<38} {r['steady_state_ndis_2026_b']:>7.2f}B "
            f"{r['steady_state_net_2026_b']['central']:>7.2f}B {r['net_taxpayer_cut_pct']:>6.1f}% "
            f"{r['fy36_ndis_pct_gdp']:>8.2f}% {r['cumulative_10y_fy27_fy36_net_b']:>7.0f}B {sav:>+7.0f}B"
        )


if __name__ == "__main__":
    main()
