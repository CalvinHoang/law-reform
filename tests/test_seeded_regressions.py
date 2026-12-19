"""
Phase 1.3 Seeded-Error Regression Suite
=======================================
Asserts that:
1. Every seeded failing fixture in tests/fixtures/seeded/ fails ON ITS OWN GATE ONLY.
2. The negative test fixture `current_old_compilation` (old compilation date with
   isCurrent=True) PASSES the currency check and all Phase 1 gates.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEEDED_DIR = ROOT / "tests" / "fixtures" / "seeded"
sys.path.insert(0, str(ROOT / "scripts"))

import policy_validator  # noqa: E402
import check_param_diff  # noqa: E402


EXPECTED_SEEDED_GATES = {
    "stale_baseline": "counterfactual",
    "double_count_booked": "overlap",
    "nonzero_s0": "zero_baseline",
    "meb_times_total": "harberger",
    "worker_vs_capita": "units",
    "saving_plus_gva": "double_counting",
    "externality_in_gdp": "sna_boundary",
    "flow_as_stock": "stock_flow",
    "typed_number": "provenance",
    "prose_contradicts_table": "claim_table",
    "unsourced_param_change": "param_diff",
    "uk_discount_schedule": "discounting",
    "benchmark_unhashed": "benchmarks",
    "nominal_only": "discounting",
}


class TestSeededRegressions(unittest.TestCase):
    def test_each_seeded_fixture_fails_its_own_gate_only(self) -> None:
        self.assertTrue(
            hasattr(policy_validator, "validate_raw_model_output"),
            "policy_validator.validate_raw_model_output not implemented yet",
        )
        for fixture_name, expected_gate in EXPECTED_SEEDED_GATES.items():
            with self.subTest(fixture=fixture_name, expected_gate=expected_gate):
                fpath = SEEDED_DIR / fixture_name / "model_output.json"
                self.assertTrue(fpath.exists(), f"Missing seeded fixture: {fpath}")
                result = policy_validator.validate_raw_model_output(fpath)
                failed_gates = set(result["failed_gates"])

                # Also run param_diff check when prev_model_output.json is present
                prev_path = SEEDED_DIR / fixture_name / "prev_model_output.json"
                if prev_path.exists():
                    prev_data = json.loads(prev_path.read_text(encoding="utf-8"))
                    cur_data = json.loads(fpath.read_text(encoding="utf-8"))
                    violations = check_param_diff.check_param_diff_dicts(
                        fixture_name, prev_data, cur_data
                    )
                    if violations:
                        failed_gates.add("param_diff")

                self.assertEqual(
                    failed_gates,
                    {expected_gate},
                    f"Fixture '{fixture_name}' expected to fail ONLY '{expected_gate}', "
                    f"but failed {sorted(failed_gates)} with errors: {result['errors']}",
                )

    def test_negative_current_old_compilation_passes(self) -> None:
        self.assertTrue(
            hasattr(policy_validator, "validate_raw_model_output"),
            "policy_validator.validate_raw_model_output not implemented yet",
        )
        fpath = SEEDED_DIR / "current_old_compilation" / "model_output.json"
        self.assertTrue(fpath.exists(), f"Missing negative test fixture: {fpath}")
        result = policy_validator.validate_raw_model_output(fpath)
        self.assertTrue(
            result["ok"],
            f"Negative test 'current_old_compilation' should pass, got errors: {result['errors']}",
        )


if __name__ == "__main__":
    unittest.main()
