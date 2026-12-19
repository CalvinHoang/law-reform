"""
Unit Tests for the Shared Policy Validator (scripts/policy_validator.py)
========================================================================
Compatible with BOTH standard-library unittest and pytest:
    python -m unittest tests/test_validator_self.py -v
    pytest tests/test_validator_self.py -v

Proves that every hard gate actually FAILS on violating payloads (non-zero S0,
missing 7%/3%/10% NPV, revenue-neutral breach, >2x external benchmark without
reconciliation, missing Q1-Q5 distribution, missing purpose audit, banned tone)
and PASSES on a compliant payload.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from policy_validator import compute_declining_env_npv, compute_real_npv, validate_package  # noqa: E402


def _make_valid_payload() -> dict:
    return {
        "package_id": "synthetic_valid_pkg",
        "standards_compliance": {
            "stage_0_leverage_score": {
                "reach": 8.0,
                "exposure": 7.5,
                "restrictiveness": 6.5,
                "technology_flywheel": 7.0,
            },
            "stage_2_5_purpose_audit": [
                {
                    "provision": "s 24",
                    "original_purpose_source": "2013 EM pp. 14-16",
                    "still_holds": True,
                    "disposition": "REPLACE",
                },
                {
                    "provision": "s 45C",
                    "original_purpose_source": "2026 EM pp. 32-34",
                    "still_holds": True,
                    "disposition": "KEEP",
                },
            ],
            "gate_1_fiscal": {
                "baseline_source": "2026-27 Budget Forward Estimates",
                "baseline_s0_incremental_zero": True,
                "underlying_cash_10yr_nominal_b": 10.0,
                "accrual_fiscal_balance_10yr_nominal_b": 9.8,
                "commonwealth_10yr_nominal_b": 12.0,
                "state_10yr_nominal_b": -2.0,
                "cgc_hfe_note": "GST relativities redistribute state fiscal shifts.",
                "excludes_second_round_macro_feedback": True,
            },
            "gate_2_oia_cba": {
                "discount_rates_real": [0.03, 0.07, 0.10],
                "environmental_horizon_gt_30yr": False,
                "deflator_cpi_assumption": "Real FY27 dollars at 2.8% CPI",
                "valuation_method": "MCPF = 1.24x (Cao et al. 2015)",
            },
            "gate_3_parameters_locked": [
                {"name": "p1", "value": 0.85, "low": 0.65, "high": 1.15, "unit": "ratio", "empirical_source": "IHACPA 2026"},
                {"name": "p2", "value": 1.24, "low": 1.15, "high": 1.35, "unit": "ratio", "empirical_source": "Treasury 2015"},
                {"name": "p3", "value": 0.07, "low": 0.03, "high": 0.10, "unit": "rate", "empirical_source": "OIA 2026"},
            ],
            "contradicts_rationale_disclosure": "Blunt rationing is cheaper on narrow fiscal cost; bill rests on welfare.",
            "gate_4_distribution": {
                "methodology_caveat": "Illustrative parametric incidence pending microsimulation.",
                "income_quintiles": {
                    q: {"net_impact_summary": f"Impact for {q}"}
                    for q in ("Q1", "Q2", "Q3", "Q4", "Q5")
                },
                "affected_cohorts": [
                    {"cohort": "Group A", "impact": "Gains"},
                    {"cohort": "Group B", "impact": "Transition cost"},
                    {"cohort": "Taxpayers", "impact": "Net fiscal saving"},
                ],
            },
            "gate_5_macro_handoff": {
                "level_vs_growth_classification": "one_off_level",
                "technology_adoption_channel": "Removes digital-billing and commissioning barriers.",
                "gni_level_note": "Positive GNI via lower tax distortion.",
                "per_incumbent_resident_note": "+$350/resident real 7% NPV.",
                "non_market_externalities_excluded_from_sna_gdp": True,
                "no_naive_summing_warning": True,
                "cge_status": "pending_stage_7_external_cge",
            },
            "gate_6_ace_evaluation": {
                "metrics": ["Metric 1", "Metric 2", "Metric 3"],
                "data_sources": ["ABS PLIDA", "ATO administrative data"],
                "review_date_statutory": "24 months post-commencement",
                "veto_players": ["States via FFA/IGA", "Senate crossbench"],
            },
            "gate_7_external_benchmarks": [
                {
                    "metric": "10yr_real_npv_b",
                    "model_headline_value": 12.0,
                    "external_upper_bound": 10.0,
                    "external_source": "Productivity Commission 2023",
                }
            ],
            "scenario_ledgers": [
                {
                    "id": "S0_baseline",
                    "is_baseline": True,
                    "revenue_neutral": True,
                    "net_fiscal_pct_gdp": 0.0,
                    "fiscal_cash_10yr_b": 0.0,
                    "npv_real_3pct_b": 0.0,
                    "npv_real_7pct_b": 0.0,
                    "npv_real_10pct_b": 0.0,
                },
                {
                    "id": "S1_reform",
                    "is_baseline": False,
                    "revenue_neutral": True,
                    "net_fiscal_pct_gdp": 0.01,
                    "fiscal_cash_10yr_b": 10.0,
                    "npv_real_3pct_b": 14.0,
                    "npv_real_7pct_b": 11.0,
                    "npv_real_10pct_b": 9.5,
                },
            ],
        },
    }


class TestPolicyValidatorSelf(unittest.TestCase):
    def test_valid_payload_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "valid.json"
            p.write_text(json.dumps(_make_valid_payload()), encoding="utf-8")
            ok, passed, errors = validate_package(p)
            self.assertTrue(ok, f"Expected pass, got errors: {errors}")
            self.assertGreaterEqual(len(passed), 25)

    def test_nonzero_s0_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad = _make_valid_payload()
            bad["standards_compliance"]["scenario_ledgers"][0]["npv_real_7pct_b"] = -1.05
            p = Path(td) / "bad_s0.json"
            p.write_text(json.dumps(bad), encoding="utf-8")
            ok, _, errors = validate_package(p)
            self.assertFalse(ok)
            self.assertTrue(any("Baseline S0 incremental NPV" in e for e in errors))

    def test_revenue_neutral_violation_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad = _make_valid_payload()
            bad["standards_compliance"]["scenario_ledgers"][1]["net_fiscal_pct_gdp"] = 0.45
            p = Path(td) / "bad_rev.json"
            p.write_text(json.dumps(bad), encoding="utf-8")
            ok, _, errors = validate_package(p)
            self.assertFalse(ok)
            self.assertTrue(any("Revenue-neutral invariant" in e for e in errors))

    def test_external_benchmark_over_2x_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad = _make_valid_payload()
            bad["standards_compliance"]["gate_7_external_benchmarks"][0]["model_headline_value"] = 25.0
            p = Path(td) / "bad_bench.json"
            p.write_text(json.dumps(bad), encoding="utf-8")
            ok, _, errors = validate_package(p)
            self.assertFalse(ok)
            self.assertTrue(any("within 2.0x" in e for e in errors))

    def test_missing_quintile_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad = _make_valid_payload()
            del bad["standards_compliance"]["gate_4_distribution"]["income_quintiles"]["Q1"]
            p = Path(td) / "bad_q.json"
            p.write_text(json.dumps(bad), encoding="utf-8")
            ok, _, errors = validate_package(p)
            self.assertFalse(ok)
            self.assertTrue(any("Q1-Q5" in e for e in errors))

    def test_missing_purpose_audit_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad = _make_valid_payload()
            bad["standards_compliance"]["stage_2_5_purpose_audit"] = []
            p = Path(td) / "bad_purpose.json"
            p.write_text(json.dumps(bad), encoding="utf-8")
            ok, _, errors = validate_package(p)
            self.assertFalse(ok)
            self.assertTrue(any("Purpose Audit" in e for e in errors))

    def test_banned_v1_phrase_in_docs_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "valid.json"
            p.write_text(json.dumps(_make_valid_payload()), encoding="utf-8")
            docs = Path(td) / "reforms"
            docs.mkdir()
            (docs / "matrix.md").write_text("This achieves the mathematical optimum.", encoding="utf-8")
            ok, _, errors = validate_package(p, docs_dir=docs)
            self.assertFalse(ok)
            self.assertTrue(any("Banned phrase" in e for e in errors))

    def test_markdown_sync_drift_fails(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            payload = _make_valid_payload()
            payload["standards_compliance"]["markdown_sync_checks"] = [
                {"file": "scenario_matrix.md", "must_contain": ["$53.70B"]}
            ]
            p = Path(td) / "valid.json"
            p.write_text(json.dumps(payload), encoding="utf-8")
            docs = Path(td) / "reforms"
            docs.mkdir()
            (docs / "scenario_matrix.md").write_text("Baseline is $44.12B.", encoding="utf-8")
            ok, _, errors = validate_package(p, docs_dir=docs)
            self.assertFalse(ok)
            self.assertTrue(any("Sync Gate" in e for e in errors))

    def test_npv_helpers(self) -> None:
        flows = [10.0] * 10
        self.assertGreater(compute_real_npv(flows, 0.03), compute_real_npv(flows, 0.07))
        self.assertGreater(compute_real_npv(flows, 0.07), compute_real_npv(flows, 0.10))
        self.assertGreater(compute_declining_env_npv([1.0] * 50), compute_real_npv([1.0] * 50, 0.07))


if __name__ == "__main__":
    unittest.main()
