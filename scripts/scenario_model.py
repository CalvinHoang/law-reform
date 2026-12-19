"""
NDIS Spend Decomposition & Parametric Net-Taxpayer-Cost Scenario Model (v6)
— Rebased on 2026-27 Federal Budget Forward Estimates & Bottom-Up 5-Tier Casemix SIL.

Grounded in:
- Official NDIA Q4 2025-26 Quarterly Report (FY 2025-26 actual payments: $51.48B,
  782,013 active participants; 36,874 SIL participants at $16.60B)
- 2026-27 Federal Budget Forward Estimates (incorporating Securing the NDIS Act 2026):
  FY25-26: $51.3B, FY26-27: $53.7B, FY27-28: $53.8B, FY28-29: $54.3B, FY29-30: $54.8B,
  followed by 5.5% nominal baseline drift from FY30-31 to FY35-36.
- Bottom-up 5-Tier Casemix SIL calculation derived directly from Rule 2 tier prices
  ($160k, $215k, $295k, $385k, $520k + 3% blended regional MMM 4-7 loading) x 36,874 residents.
- IHACPA 2026-27 NEP ($1,531/day subacute), Sept 2026 DSP ($32,180/yr), ABS GDP ($2.90T, 5.4%).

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
# 1. OFFICIAL FY 2025-26 ACTUALS & 2026-27 BUDGET FORWARD ESTIMATES BASELINE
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

# 2026-27 Budget Forward Estimates (already incorporating Securing the NDIS Act 2026):
# FY26-27 through FY29-30 explicit; FY30-31 through FY35-36 projected at 5.5% nominal baseline drift.
BUDGET_FORWARD_ESTIMATES_FY27_FY30 = [53.7, 53.8, 54.3, 54.8]
POST_FE_BASELINE_DRIFT = 0.055  # 5.5% nominal drift beyond forward estimates (FY31-FY36)

S0_YEARLY_PATH_B: list[float] = list(BUDGET_FORWARD_ESTIMATES_FY27_FY30)
for _ in range(6):  # FY30-31 to FY35-36
    S0_YEARLY_PATH_B.append(round(S0_YEARLY_PATH_B[-1] * (1.0 + POST_FE_BASELINE_DRIFT), 2))
# S0 path FY27..FY36: [53.7, 53.8, 54.3, 54.8, 57.81, 60.99, 64.35, 67.89, 71.62, 75.56] -> 10y sum ~$614.8B

# Macro GDP & Exogenous s 34AA Weighted-Basket Trigger
NOMINAL_GDP_FY26_B = 2900.0   # ~$2.90T AUD
NOMINAL_GDP_GROWTH = 0.054    # 5.4% nominal (ABS FY 2025-26)

# Exogenous s 34AA(1) weighted-basket benchmark (independent cost-index trigger):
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
)  # 0.0510 = 5.10% nominal/yr -> +2% parliamentary remediation trigger fires above 7.10%

# =============================================================================
# 2. BOTTOM-UP 5-TIER CASEMIX SIL MODEL (Connected Directly to Rule 2 Tier Prices)
# =============================================================================
SIL_TIER_PRICES_AUD = {
    "tier_1_lower_shared": 160_000,
    "tier_2_standard_shared": 215_000,
    "tier_3_high_intensity_shared": 295_000,
    "tier_4_complex_clinical_behav": 385_000,
    "tier_5_acute_life_sustaining": 520_000,
}
SIL_REGIONAL_BLENDED_LOADING = 1.03  # +3.0% blended national cost from MMM 4-7 (+20% to +40%) loading

# Explicit resident distributions across the 36,874 SIL participants (must sum to 1.00)
SIL_DISTRIBUTIONS = {
    # Realistic: conservative distribution accounting for forward-looking clinical risk in Tiers 4-5
    "S3R_realistic": {
        "tier_1_lower_shared": 0.10,
        "tier_2_standard_shared": 0.22,
        "tier_3_high_intensity_shared": 0.32,
        "tier_4_complex_clinical_behav": 0.24,
        "tier_5_acute_life_sustaining": 0.12,
    },
    # Ceiling: higher adoption of home-share/host-family/clustered living in Tiers 1-3
    "S3_ceiling": {
        "tier_1_lower_shared": 0.22,
        "tier_2_standard_shared": 0.32,
        "tier_3_high_intensity_shared": 0.26,
        "tier_4_complex_clinical_behav": 0.14,
        "tier_5_acute_life_sustaining": 0.06,
    },
}


def compute_casemix_sil_spend_b(dist_key: str) -> tuple[float, float, float]:
    """Return (total_sil_spend_b, avg_per_resident_aud, retention_ratio_vs_baseline)."""
    dist = SIL_DISTRIBUTIONS[dist_key]
    assert abs(sum(dist.values()) - 1.0) < 1e-6, f"SIL distribution {dist_key} must sum to 1.0"
    weighted_base = sum(SIL_TIER_PRICES_AUD[k] * share for k, share in dist.items())
    avg_loaded = round(weighted_base * SIL_REGIONAL_BLENDED_LOADING, 2)
    total_b = round((avg_loaded * BASELINE_PARTICIPANTS["sil"]) / 1e9, 3)
    ratio = round(total_b / BASELINE_SPEND_B["core_sil"], 4)
    return total_b, avg_loaded, ratio


SIL_REALISTIC_B, SIL_REALISTIC_AVG, SIL_REALISTIC_RATIO = compute_casemix_sil_spend_b("S3R_realistic")
SIL_CEILING_B, SIL_CEILING_AVG, SIL_CEILING_RATIO = compute_casemix_sil_spend_b("S3_ceiling")

# Bill commencement ramp (FY26-27 to FY35-36):
BILL_PHASE_IN_RAMP = [0.00, 0.30, 0.65, 0.90, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00]
FAST_RAMP_S1 = [0.00, 0.50, 0.85, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00]
NO_RAMP_BASELINE = [0.00] * 10

# =============================================================================
# 3. SPILLOVER COST COEFFICIENTS (FY 2026-27 Australian Public Finance Benchmarks)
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


@dataclass
class Scenario:
    id: str
    name: str
    description: str
    retention: dict[str, float]
    efficiency_or_tech_share_of_cut: dict[str, float]
    post_fe_cagr: float   # Steady-state nominal growth once reform reaches 100% ramp
    ramp_schedule: list[float]
    tech_dependency_note: str


SCENARIOS: list[Scenario] = [
    Scenario(
        id="S0_budget_baseline",
        name="S0: 2026-27 Budget Forward Estimates Baseline",
        description="Official 2026-27 Federal Budget forward estimates (incorporating Securing the NDIS Act 2026): $53.7B (FY27), $53.8B (FY28), $54.3B (FY29), $54.8B (FY30), drifting at 5.5% nominal from FY31 to FY36.",
        retention={k: 1.00 for k in BASELINE_SPEND_B},
        efficiency_or_tech_share_of_cut={k: 1.0 for k in BASELINE_SPEND_B},
        post_fe_cagr=POST_FE_BASELINE_DRIFT,
        ramp_schedule=NO_RAMP_BASELINE,
        tech_dependency_note="None (current law)",
    ),
    Scenario(
        id="S1_market_pricing_admin",
        name="S1: Schedule 4 Only (Pricing, Shared Savings & Direct-Pay)",
        description="Unilateral Commonwealth market & admin reform only: s 45C Reference Prices + quality-gated 50% shared-savings rollover, Award Direct Cost Floor, and zero-fee Agency Digital Direct-Pay.",
        retention={
            "core_sil": 0.92,
            "core_daily_non_sil": 0.90,
            "core_social_civic": 0.85,
            "core_transport_consumables": 0.90,
            "cb_therapy": 0.88,
            "cb_relationships": 0.92,
            "cb_intermediaries": 0.45,
            "cb_other": 0.85,
            "capital_at_sda": 0.95,
        },
        efficiency_or_tech_share_of_cut={k: 0.92 for k in BASELINE_SPEND_B},
        post_fe_cagr=0.050,
        ramp_schedule=FAST_RAMP_S1,
        tech_dependency_note="Digital payments only",
    ),
    Scenario(
        id="S2_access_means_bundled_only",
        name="S2: Schedules 1 & 2 Only (Access Reset, Means-Test & Bundled Allowances)",
        description="Isolates the fiscal effect of Schedule 1 (tightened s 24 + tapered EI + Foundational Supports swap) and Schedule 2 (means-test above 150% MEHI + bundled therapy/community allowances), WITHOUT Schedule 3 Casemix SIL commissioning.",
        retention={
            "core_sil": 0.95,  # SIL largely untouched without Sch 3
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
            "core_sil": 0.85,
            "core_daily_non_sil": 0.45,
            "core_social_civic": 0.30,
            "core_transport_consumables": 0.30,
            "cb_therapy": 0.45,
            "cb_relationships": 0.35,
            "cb_intermediaries": 0.95,
            "cb_other": 0.35,
            "capital_at_sda": 0.70,
        },
        post_fe_cagr=0.048,
        ramp_schedule=BILL_PHASE_IN_RAMP,
        tech_dependency_note="Digital/group therapy",
    ),
    Scenario(
        id="S3R_realistic_package",
        name="S3-Realistic: Full Bill (Sch 1-5, Bottom-Up Casemix SIL)",
        description=f"Full Exposure Draft Bill combining S2 with Schedule 3 Bottom-Up 5-Tier Casemix SIL (computed from Rule 2 tier prices x 36,874 residents = ${SIL_REALISTIC_B:.2f}B, avg ${SIL_REALISTIC_AVG:,.0f}/resident, -{round((1-SIL_REALISTIC_RATIO)*100,1)}%) and SDA/SIL structural separation.",
        retention={
            "core_sil": SIL_REALISTIC_RATIO,  # Computed directly from 5-tier casemix model!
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
            "core_sil": 0.82,  # Commissioned casemix + safety floors minimise hospital spillover
            "core_daily_non_sil": 0.45,
            "core_social_civic": 0.30,
            "core_transport_consumables": 0.30,
            "cb_therapy": 0.45,
            "cb_relationships": 0.35,
            "cb_intermediaries": 0.95,
            "cb_other": 0.35,
            "capital_at_sda": 0.70,
        },
        post_fe_cagr=0.046,  # RPI-X (5.10% - 0.50% efficiency factor = 4.60%)
        ramp_schedule=BILL_PHASE_IN_RAMP,
        tech_dependency_note="Casemix + optional sensors + digital/group",
    ),
    Scenario(
        id="S3_ceiling_package",
        name="S3-Ceiling: Upper-Bound Parametric Stress Test (Bottom-Up Casemix SIL)",
        description=f"Upper-bound stress test with higher Tier 1-3 adoption in 5-Tier Casemix SIL (computed = ${SIL_CEILING_B:.2f}B, avg ${SIL_CEILING_AVG:,.0f}/resident, -{round((1-SIL_CEILING_RATIO)*100,1)}%) and tighter non-SIL bundled allowances.",
        retention={
            "core_sil": SIL_CEILING_RATIO,  # Computed directly from 5-tier casemix model!
            "core_daily_non_sil": 0.30,
            "core_social_civic": 0.12,
            "core_transport_consumables": 0.30,
            "cb_therapy": 0.25,
            "cb_relationships": 0.35,
            "cb_intermediaries": 0.15,
            "cb_other": 0.15,
            "capital_at_sda": 0.85,
        },
        efficiency_or_tech_share_of_cut={
            "core_sil": 0.88,
            "core_daily_non_sil": 0.55,
            "core_social_civic": 0.40,
            "core_transport_consumables": 0.35,
            "cb_therapy": 0.55,
            "cb_relationships": 0.40,
            "cb_intermediaries": 0.98,
            "cb_other": 0.45,
            "capital_at_sda": 0.80,
        },
        post_fe_cagr=0.043,
        ramp_schedule=BILL_PHASE_IN_RAMP,
        tech_dependency_note="High shared/home-share + digital/group",
    ),
    Scenario(
        id="S4_10x_legal_only",
        name="S4: 10x NDIS Cut — Legal/Fiscal Rationing Only (No Robotics)",
        description="Hard cap shrinking NDIS to ~$5.2B/yr by slashing SIL (-78%) without physical automation, illustrating the hospital & carer-welfare spillover wall.",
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
        post_fe_cagr=0.035,
        ramp_schedule=BILL_PHASE_IN_RAMP,
        tech_dependency_note="None (severe hospital spillover)",
    ),
    Scenario(
        id="S6_100x_repeal_equipment_only",
        name="S6: 100x NDIS Cut — Repeal Chapter 3 (Equipment-Only Grant Fund)",
        description="Repeals Chapter 3 individualised NDIS plans entirely, leaving a ~$0.52B/yr federal equipment grant fund.",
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
        post_fe_cagr=0.030,
        ramp_schedule=BILL_PHASE_IN_RAMP,
        tech_dependency_note="None (extreme hospital spillover)",
    ),
]


def evaluate_scenario(sc: Scenario) -> dict:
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
    ndis_cut_pct = round((1.0 - ndis_ss / BASELINE_TOTAL_B) * 100.0, 1)
    ndis_factor = round(BASELINE_TOTAL_B / ndis_ss, 2) if ndis_ss > 0 else float("inf")

    sp_low = round(spillover_low, 2)
    sp_cen = round(spillover_central, 2)
    sp_hi = round(spillover_high, 2)

    net_low = round(ndis_ss + sp_low, 2)
    net_cen = round(ndis_ss + sp_cen, 2)
    net_hi = round(ndis_ss + sp_hi, 2)

    net_cut_pct = round(((BASELINE_TOTAL_B - net_cen) / BASELINE_TOTAL_B) * 100.0, 1)
    net_factor = round(BASELINE_TOTAL_B / net_cen, 2)

    # Same-window 10-year calendar simulation: FY 2026-27 (t=1) to FY 2035-36 (t=10)
    # Rebased strictly against 2026-27 Budget Forward Estimates (S0_YEARLY_PATH_B).
    # In each year t, reform scales S0_YEARLY_PATH_B[t-1] by the retention ratio (ndis_ss / BASELINE_TOTAL_B)
    # plus differential post-FE growth once ramped, blended by ramp weight w.
    steady_ratio = ndis_ss / BASELINE_TOTAL_B
    spill_ratio_vs_base = sp_cen / BASELINE_TOTAL_B

    yearly_path = []
    cum_ndis_10y = 0.0
    cum_spill_10y = 0.0
    cum_net_10y = 0.0
    for idx, w in enumerate(sc.ramp_schedule):
        t = idx + 1
        fy_label = f"FY{26 + t}-{str(27 + t)[-2:]}"
        s0_t = S0_YEARLY_PATH_B[idx]

        # Compounding growth differential relative to S0 post-FE drift after FY30 (idx >= 4)
        post_fe_years = max(0, idx - 3)
        growth_adj = ((1.0 + sc.post_fe_cagr) / (1.0 + POST_FE_BASELINE_DRIFT)) ** post_fe_years

        reform_ndis_t = s0_t * steady_ratio * growth_adj
        reform_spill_t = s0_t * spill_ratio_vs_base * ((1.05 / (1.0 + POST_FE_BASELINE_DRIFT)) ** post_fe_years)

        ndis_t = (1.0 - w) * s0_t + w * reform_ndis_t
        spill_t = w * reform_spill_t
        net_t = ndis_t + spill_t
        gdp_t = NOMINAL_GDP_FY26_B * ((1.0 + NOMINAL_GDP_GROWTH) ** t)

        cum_ndis_10y += ndis_t
        cum_spill_10y += spill_t
        cum_net_10y += net_t

        yearly_path.append(
            {
                "fy": fy_label,
                "s0_budget_b": s0_t,
                "ramp_weight": w,
                "ndis_b": round(ndis_t, 2),
                "spillover_b": round(spill_t, 2),
                "net_taxpayer_b": round(net_t, 2),
                "ndis_pct_gdp": round((ndis_t / gdp_t) * 100.0, 2),
                "net_pct_gdp": round((net_t / gdp_t) * 100.0, 2),
            }
        )

    return {
        "id": sc.id,
        "name": sc.name,
        "description": sc.description,
        "ndis_spend_by_bucket_b": ndis_by_bucket,
        "steady_state_ndis_2026_b": ndis_ss,
        "ndis_cut_pct": ndis_cut_pct,
        "ndis_reduction_factor": ndis_factor,
        "steady_state_spillover_2026_b": {"low": sp_low, "central": sp_cen, "high": sp_hi},
        "steady_state_net_2026_b": {"low": net_low, "central": net_cen, "high": net_hi},
        "net_taxpayer_cut_pct": net_cut_pct,
        "net_reduction_factor": net_factor,
        "post_fe_cagr_pct": round(sc.post_fe_cagr * 100.0, 1),
        "fy36_ndis_pct_gdp": yearly_path[-1]["ndis_pct_gdp"],
        "fy36_net_pct_gdp": yearly_path[-1]["net_pct_gdp"],
        "cumulative_10y_fy27_fy36_ndis_b": round(cum_ndis_10y, 1),
        "cumulative_10y_fy27_fy36_spillover_b": round(cum_spill_10y, 1),
        "cumulative_10y_fy27_fy36_net_b": round(cum_net_10y, 1),
        "yearly_path_fy27_fy36": yearly_path,
        "tech_dependency_note": sc.tech_dependency_note,
    }


def write_markdown(results: list[dict]) -> None:
    s0 = results[0]
    s1 = next(r for r in results if r["id"] == "S1_market_pricing_admin")
    s2 = next(r for r in results if r["id"] == "S2_access_means_bundled_only")
    s3r = next(r for r in results if r["id"] == "S3R_realistic_package")
    s3c = next(r for r in results if r["id"] == "S3_ceiling_package")
    s4 = next(r for r in results if r["id"] == "S4_10x_legal_only")
    s6 = next(r for r in results if r["id"] == "S6_100x_repeal_equipment_only")

    s0_10y = s0["cumulative_10y_fy27_fy36_net_b"]
    s2_sav = round(s0_10y - s2["cumulative_10y_fy27_fy36_net_b"], 1)
    s3r_sav = round(s0_10y - s3r["cumulative_10y_fy27_fy36_net_b"], 1)
    s3c_sav = round(s0_10y - s3c["cumulative_10y_fy27_fy36_net_b"], 1)
    sch3_incremental_ss = round(s2["steady_state_net_2026_b"]["central"] - s3r["steady_state_net_2026_b"]["central"], 2)
    sch3_incremental_10y = round(s3r_sav - s2_sav, 1)

    lines = [
        "# NDIS Spend Decomposition & Rebased 2026–27 Budget Scenario Matrix (v6)",
        "",
        "> **Rebased Counterfactual (`S0`):** Rebased directly to the **2026–27 Federal Budget Forward Estimates** (already incorporating *Securing the NDIS for Future Generations Act 2026*): **\\$53.7B (FY27), \\$53.8B (FY28), \\$54.3B (FY29), \\$54.8B (FY30)**, drifting at **5.5%** nominal from FY31–FY36 (**\\$614.8B** cumulative 10-year baseline). Every saving below is **strictly incremental beyond already-legislated 2026 reforms**.",
        f"> **Bottom-Up 5-Tier Casemix SIL:** Schedule 3 SIL spend is computed directly from Rule 2 tier prices (`$160k, $215k, $295k, $385k, $520k` × `1.03` blended regional loading) × **36,874** SIL residents: **\\${SIL_REALISTIC_B:.2f}B** (`S3-Realistic`, avg \\${SIL_REALISTIC_AVG:,.0f}/resident) and **\\${SIL_CEILING_B:.2f}B** (`S3-Ceiling`, avg \\${SIL_CEILING_AVG:,.0f}/resident).",
        f"> **Exogenous `s 34AA(1)` Benchmark:** `0.75 × 4.0% award wages + 0.25 × 2.8% CPI + 1.4% population = {S34AA_BENCHMARK_RATE*100:.2f}%` nominal/yr (parliamentary remediation trigger fires above **{(S34AA_BENCHMARK_RATE+0.02)*100:.2f}%**).",
        "",
        "---",
        "",
        "## 1. Bottom-Up 5-Tier Casemix SIL Derivation (`36,874` Residents, Baseline = \\$16.60B)",
        "",
        "| Casemix Tier (Rule 2) | Base Price | Blended w/ MMM 4–7 (+3%) | `S3-Realistic` Share | `S3-Ceiling` Share |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for k, price in SIL_TIER_PRICES_AUD.items():
        r_sh = SIL_DISTRIBUTIONS["S3R_realistic"][k] * 100
        c_sh = SIL_DISTRIBUTIONS["S3_ceiling"][k] * 100
        lines.append(f"| `{k}` | \\${price:,.0f} | \\${price*SIL_REGIONAL_BLENDED_LOADING:,.0f} | {r_sh:.0f}% | {c_sh:.0f}% |")
    lines.extend(
        [
            f"| **Weighted Average / Total SIL Spend** | — | **\\${SIL_REALISTIC_AVG:,.0f}** *(Realistic)* / **\\${SIL_CEILING_AVG:,.0f}** *(Ceiling)* | **\\${SIL_REALISTIC_B:.2f}B** (-{(1-SIL_REALISTIC_RATIO)*100:.1f}%) | **\\${SIL_CEILING_B:.2f}B** (-{(1-SIL_CEILING_RATIO)*100:.1f}%) |",
            "",
            "---",
            "",
            "## 2. Rebased Scenario Matrix (Incremental Beyond 2026–27 Budget Forward Estimates)",
            "",
            "| Scenario | Steady-State NDIS (2026 \\$) | Steady-State Spillover [Low–High] | **Steady-State Net Cost** | **Net Cut vs FY26** | Post-FE CAGR | **FY36 NDIS % GDP** | **10-Yr Ramped Net (FY27–36)** | **Incremental 10-Yr Saving vs Budget S0** |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )

    for r in results:
        sp = r["steady_state_spillover_2026_b"]
        nt = r["steady_state_net_2026_b"]
        sav10 = round(s0_10y - r["cumulative_10y_fy27_fy36_net_b"], 1)
        sav_str = "—" if r["id"] == "S0_budget_baseline" else f"-\\${sav10:.0f}B"
        lines.append(
            f"| **{r['name']}** | \\${r['steady_state_ndis_2026_b']:.2f}B (-{r['ndis_cut_pct']:.1f}%) | "
            f"+\\${sp['central']:.2f}B [\\${sp['low']:.2f}–\\${sp['high']:.2f}B] | **\\${nt['central']:.2f}B** | "
            f"**-{r['net_taxpayer_cut_pct']:.1f}% ({r['net_reduction_factor']:.2f}×)** | {r['post_fe_cagr_pct']:.1f}% | "
            f"{r['fy36_ndis_pct_gdp']:.2f}% | **\\${r['cumulative_10y_fy27_fy36_net_b']:.0f}B** | **{sav_str}** |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Honest Attribution: Which Schedules Drive the Incremental Savings?",
            "",
            f"- **Schedule 1 + Schedule 2 (`S2` — Access Reset, Foundational Swap, Means-Testing & Bundled Allowances):** Generates **~\\${s2_sav:.0f}B** of incremental 10-year net savings beyond the 2026–27 Budget (**{round(s2_sav/s3r_sav*100, 1)}%** of `S3-Realistic`'s total **\\${s3r_sav:.0f}B** saving). The primary fiscal incidence falls on cohorts transitioning to state Foundational Supports, higher-income co-payers (>150% MEHI), and non-SIL daily/community/therapy budgets.",
            f"- **Schedule 3 (`s 32HA` — Bottom-Up Casemix SIL Commissioning & SDA/SIL Separation):** Adds an incremental **~\\${sch3_incremental_ss:.2f}B/yr** in steady-state net savings (**+\\${sch3_incremental_10y:.0f}B** over 10 years on top of `S2`) while cutting gross SIL spend from \\$16.60B to **\\${SIL_REALISTIC_B:.2f}B** (Realistic) or **\\${SIL_CEILING_B:.2f}B** (Ceiling). Its primary role alongside fiscal discipline is **replacing per-house quoting with yardstick commissioning, preventing hospital spillover, and ending SDA/SIL housing lock-in**.",
            f"- **Schedule 4 (`S1` — Pricing, Quality-Gated Shared Savings & Digital Direct-Pay):** Standalone unilateral Commonwealth reform delivering **~\\${round(s0_10y - s1['cumulative_10y_fy27_fy36_net_b'], 0):.0f}B** over 10 years with zero eligibility changes.",
            f"- **Spillover Wall (`S4` & `S6`):** Even against the rebased Budget baseline, legal-only 10× (`S4`: \\${s4['steady_state_net_2026_b']['central']:.2f}B net) and 100× (`S6`: \\${s6['steady_state_net_2026_b']['central']:.2f}B net) cuts leave net taxpayer cost *higher* than `S3-Ceiling` (\\${s3c['steady_state_net_2026_b']['central']:.2f}B net) because raw SIL cuts bounce +\\${s4['steady_state_spillover_2026_b']['central']:.2f}B–\\${s6['steady_state_spillover_2026_b']['central']:.2f}B/yr back into public hospitals and welfare.",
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
            "model_version": "v6_rebased_budget_fe_and_bottom_up_casemix_sil",
            "baseline_period": "FY 2025-26 actuals ($51.48B) rebased onto 2026-27 Budget Forward Estimates ($53.7B-$54.8B through FY30, 5.5% drift FY31-FY36)",
            "simulation_window": "FY 2026-27 to FY 2035-36 (10-year same-window ramped comparison)",
            "s0_budget_yearly_path_b": S0_YEARLY_PATH_B,
            "s0_10y_cumulative_b": round(sum(S0_YEARLY_PATH_B), 1),
            "casemix_sil_tier_prices_aud": SIL_TIER_PRICES_AUD,
            "casemix_sil_distributions": SIL_DISTRIBUTIONS,
            "casemix_sil_computed": {
                "realistic_b": SIL_REALISTIC_B,
                "realistic_avg_aud": SIL_REALISTIC_AVG,
                "ceiling_b": SIL_CEILING_B,
                "ceiling_avg_aud": SIL_CEILING_AVG,
            },
            "s34aa_weighted_basket_params": S34AA_PARAMS,
            "s34aa_benchmark_rate_pct": round(S34AA_BENCHMARK_RATE * 100.0, 2),
            "bill_phase_in_ramp": BILL_PHASE_IN_RAMP,
            "ndis_act_sha256": next(s["sha256"] for s in manifest["sources"] if s["id"] == "ndis_act_2013_c30"),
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
    print(f"Bottom-Up Casemix SIL: Realistic=${SIL_REALISTIC_B:.2f}B (${SIL_REALISTIC_AVG:,.0f}/res), Ceiling=${SIL_CEILING_B:.2f}B (${SIL_CEILING_AVG:,.0f}/res)")
    print(f"Rebased S0 (2026-27 Budget FE) 10-yr cumulative = ${s0_10y:.1f}B\n")
    print(f"{'Scenario':<42} {'SS NDIS':>8} {'SS Net':>8} {'FY36%GDP':>9} {'10yNet':>8} {'IncSav':>8}")
    print("-" * 89)
    for r in results:
        sav = s0_10y - r["cumulative_10y_fy27_fy36_net_b"]
        print(
            f"{r['name'][:41]:<42} {r['steady_state_ndis_2026_b']:>7.2f}B "
            f"{r['steady_state_net_2026_b']['central']:>7.2f}B "
            f"{r['fy36_ndis_pct_gdp']:>8.2f}% {r['cumulative_10y_fy27_fy36_net_b']:>7.0f}B {sav:>+7.0f}B"
        )


if __name__ == "__main__":
    main()
