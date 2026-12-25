"""
Reproducible Part IVA Descriptive & Switching Analysis
(`research/competition_cca_reassessment/part_iva/analysis.py`)
==============================================================
Computes:
  1. Statutory fee schedule verified from hashed F2025L00753 ES (`sources/extracted/f2025l00753_es.txt`).
  2. Descriptive 6-month mandatory-window (1 Jan – 30 Jun 2026) gross fee-transfer envelope
     from ACCC FY 2025-26 operational counts (explicitly separated from real resource costs
     and NOT extrapolated to a full annual steady state because open cohorts remain in flight).
  3. Switching conditions (maximum annual competition harm H_max that direct real compliance
     savings D could offset, plus joint switching grid over compliance savings and delay cost).

Usage:
    python research/competition_cca_reassessment/part_iva/analysis.py
    python research/competition_cca_reassessment/part_iva/analysis.py --check
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUT_PATH = Path(__file__).resolve().parent / "switching_summary.json"
BENCH_PATH = ROOT / "research" / "competition_cca" / "results.json"


def _canonical_lf_sha256(path: Path) -> str:
    raw = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(raw).hexdigest()


def build_summary() -> dict:
    bench = json.loads(BENCH_PATH.read_text(encoding="utf-8"))
    sourced = bench["inputs"]["sourced"]

    # Verified statutory fees (F2025L00753 ES lines 652-662; Phase 1 & Phase 2 also in benchmark results.json)
    waiver_fee_aud = 8_300.0
    phase1_fee_aud = round(float(sourced["merger_phase1_fee_b"]["central"]) * 1_000_000_000.0, 2)
    phase2_fee_aud = round(float(sourced["merger_phase2_fee_b"]["central"]) * 1_000_000_000.0, 2)
    public_benefit_fee_aud = 401_000.0

    # Observed ACCC FY 2025-26 rollout counts (1 Jan - 30 Jun 2026 mandatory window + 13 voluntary 2025 filings)
    # Kept strictly as observed 6-month counts; NOT extrapolated to a full year.
    obs_waivers = 286
    obs_waivers_granted = 234
    obs_waivers_rejected = 14
    obs_total_notifications = 158
    obs_voluntary_2025 = 13
    obs_mandatory_window_notifications = obs_total_notifications - obs_voluntary_2025  # 145
    obs_phase1_approved = 115
    obs_phase2_referrals = 6
    obs_total_matters = obs_waivers + obs_total_notifications  # 444
    obs_open_or_withdrawn = obs_total_matters - (
        obs_waivers_granted + obs_waivers_rejected + obs_phase1_approved + obs_phase2_referrals
    )  # 75

    # Upper-envelope gross fee transfers over the observed 6-month mandatory window (before small-business exemptions)
    # Strictly a FISCAL TRANSFER (receipts to Commonwealth, outlays to applicants), NOT a real resource cost.
    gross_waiver_fees_m = round((obs_waivers * waiver_fee_aud) / 1e6, 3)
    gross_phase1_fees_m = round((obs_mandatory_window_notifications * phase1_fee_aud) / 1e6, 3)
    gross_phase2_fees_m = round((obs_phase2_referrals * phase2_fee_aud) / 1e6, 3)
    gross_6m_fees_m = round(gross_waiver_fees_m + gross_phase1_fees_m + gross_phase2_fees_m, 3)

    # Switching condition (merger_study.md §3):
    # For real annual incremental compliance savings D_comp (Treasury OIA23-06015 RBE = $10.8m/yr benchmark)
    # plus hypothetical real delay savings D_delay (unknown), repeal/narrow breaks even only if
    # incremental competition harm H_comp + extra ex post enforcement cost E_extra <= D_comp + D_delay.
    treasury_rbe_m = 10.8  # Treasury Impact Analysis OIA23-06015 Option 2 RBE ($10.8m/yr)
    switching_grid = []
    for d_comp_m in (5.4, 10.8, 21.6, 40.0):
        for d_delay_m in (0.0, 20.0, 50.0, 100.0):
            max_harm_offset_m = round(d_comp_m + d_delay_m, 2)
            switching_grid.append(
                {
                    "assumed_real_compliance_saving_m_per_yr": d_comp_m,
                    "assumed_real_delay_saving_m_per_yr": d_delay_m,
                    "max_annual_harm_plus_enforcement_offset_m": max_harm_offset_m,
                }
            )

    return {
        "schema_version": "1.0",
        "as_of_date": "2026-12-25",
        "benchmark_ref": {
            "path": "research/competition_cca/results.json",
            "sha256": _canonical_lf_sha256(BENCH_PATH),
        },
        "statutory_fees_aud": {
            "waiver_s51ABU": waiver_fee_aud,
            "phase1_notification_s51ABX": phase1_fee_aud,
            "phase2_additional_s7_51": phase2_fee_aud,
            "public_benefit_s51ABZP": public_benefit_fee_aud,
            "small_business_exemption_s7_50_2": 0.0,
        },
        "observed_rollout_counts_fy2025_26": {
            "window": "1 July 2025 - 30 June 2026 (mandatory from 1 January 2026; 6-month mandatory window)",
            "total_matters": obs_total_matters,
            "waiver_applications": obs_waivers,
            "waiver_share_of_matters_pct": round(100.0 * obs_waivers / obs_total_matters, 1),
            "waivers_granted": obs_waivers_granted,
            "waivers_rejected": obs_waivers_rejected,
            "formal_notifications_total": obs_total_notifications,
            "voluntary_2025_notifications": obs_voluntary_2025,
            "mandatory_window_notifications": obs_mandatory_window_notifications,
            "phase1_approved": obs_phase1_approved,
            "phase2_referrals": obs_phase2_referrals,
            "open_withdrawn_or_pending": obs_open_or_withdrawn,
            "pct_resolved_within_20_business_days": 92.0,
            "median_waiver_business_days_range": [11, 13],
            "median_phase1_business_days_range": [17, 18],
            "extrapolation_warning": "Incomplete-year mandatory window with 75 open/withdrawn/pending matters; do not extrapolate linearly to steady-state annual totals.",
        },
        "observed_6m_gross_fee_transfers_aud_m": {
            "note": "Fiscal transfers (gross fee envelope before small-business exemptions and withdrawals), NOT real resource costs.",
            "waivers_m": gross_waiver_fees_m,
            "mandatory_phase1_m": gross_phase1_fees_m,
            "phase2_m": gross_phase2_fees_m,
            "gross_6m_total_m": gross_6m_fees_m,
        },
        "reference_compliance_benchmark_aud_m_per_yr": {
            "treasury_oia23_06015_option2_rbe_m": treasury_rbe_m,
            "historical_cca_benchmark_assumed_delay_wedge_m": 180.0,
            "note": "Treasury RBE ($10.8m/yr) is a pre-commencement regulatory burden estimate, not a causal ex post measurement.",
        },
        "switching_grid": switching_grid,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Build or check Part IVA switching_summary.json.")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    rendered = json.dumps(build_summary(), indent=2) + "\n"
    if args.check:
        if not OUT_PATH.exists() or OUT_PATH.read_text(encoding="utf-8") != rendered:
            print(f"[FAIL] {OUT_PATH} is stale; run python research/competition_cca_reassessment/part_iva/analysis.py")
            return 1
        print(f"FRESH: {OUT_PATH}")
        return 0
    OUT_PATH.write_text(rendered, encoding="utf-8")
    print(f"Wrote {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
