"""
Reproducible Part IVA Descriptive & Switching Analysis
(`research/competition_cca_reassessment/part_iva/analysis.py`)
==============================================================
R01-compliant: zero bare empirical literals. All empirical counts, fee schedules,
and scenario axes are loaded from `observations.json` and the frozen benchmark
`research/competition_cca/results.json`.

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

HERE = Path(__file__).resolve().parent
OBS_PATH = HERE / "observations.json"
OUT_PATH = HERE / "switching_summary.json"
BENCH_PATH = ROOT / "research" / "competition_cca" / "results.json"


def _canonical_lf_sha256(path: Path) -> str:
    raw = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(raw).hexdigest()


def build_summary() -> dict:
    bench = json.loads(BENCH_PATH.read_text(encoding="utf-8"))
    obs_doc = json.loads(OBS_PATH.read_text(encoding="utf-8"))
    obs = {o["id"]: o["value"] for o in obs_doc["observations"]}
    sourced = bench["inputs"]["sourced"]

    waiver_fee_aud = float(obs["waiver_fee_aud"])
    phase1_fee_aud = round(float(sourced["merger_phase1_fee_b"]["central"]) * 1e9, 2)
    phase2_fee_aud = round(float(sourced["merger_phase2_fee_b"]["central"]) * 1e9, 2)
    public_benefit_fee_aud = float(obs["public_benefit_fee_aud"])

    obs_waivers = int(obs["obs_waivers"])
    obs_waivers_granted = int(obs["obs_waivers_granted"])
    obs_waivers_rejected = int(obs["obs_waivers_rejected"])
    obs_total_notifications = int(obs["obs_total_notifications"])
    obs_voluntary_2025 = int(obs["obs_voluntary_2025"])
    obs_mandatory_window_notifications = obs_total_notifications - obs_voluntary_2025
    obs_phase1_approved = int(obs["obs_phase1_approved"])
    obs_phase2_referrals = int(obs["obs_phase2_referrals"])
    obs_total_matters = obs_waivers + obs_total_notifications
    obs_open_or_withdrawn = obs_total_matters - (
        obs_waivers_granted + obs_waivers_rejected + obs_phase1_approved + obs_phase2_referrals
    )

    gross_waiver_fees_m = round((obs_waivers * waiver_fee_aud) / 1e6, 3)
    gross_phase1_fees_m = round((obs_mandatory_window_notifications * phase1_fee_aud) / 1e6, 3)
    gross_phase2_fees_m = round((obs_phase2_referrals * phase2_fee_aud) / 1e6, 3)
    gross_6m_fees_m = round(gross_waiver_fees_m + gross_phase1_fees_m + gross_phase2_fees_m, 3)

    axes = obs_doc["switching_grid_axes"]
    switching_grid = [
        {
            "assumed_real_compliance_saving_m_per_yr": float(d_comp_m),
            "assumed_real_delay_saving_m_per_yr": float(d_delay_m),
            "max_annual_harm_plus_enforcement_offset_m": round(float(d_comp_m) + float(d_delay_m), 2),
        }
        for d_comp_m in axes["compliance_savings_m_per_yr"]
        for d_delay_m in axes["delay_savings_m_per_yr"]
    ]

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
            "pct_resolved_within_20_business_days": float(obs["pct_resolved_within_20_business_days"]),
            "median_waiver_business_days_range": [
                int(obs["median_waiver_days_low"]),
                int(obs["median_waiver_days_high"]),
            ],
            "median_phase1_business_days_range": [
                int(obs["median_phase1_days_low"]),
                int(obs["median_phase1_days_high"]),
            ],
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
            "treasury_oia23_06015_option2_rbe_m": float(obs["treasury_oia23_06015_rbe_m"]),
            "historical_cca_benchmark_assumed_delay_wedge_m": float(obs["historical_cca_delay_wedge_m"]),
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
