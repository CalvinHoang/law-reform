"""
Executable Test Suite for All 8 Policy & Economic Reform Gates
==============================================================
Compatible with BOTH standard-library unittest and pytest:
    python -m unittest tests/test_policy_gates.py -v
    pytest tests/test_policy_gates.py -v

Fails the build if ANY package violates Leverage Triage, Purpose Audit,
Fiscal, OIA NPV (7%/3%/10%), Parameter Lock, Distribution (Q1-Q5),
Macro/Dimensional Integrity, ACE Evaluation, or External Benchmark gates.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from policy_validator import PACKAGE_REGISTRY, validate_package  # noqa: E402


class TestAllPackagesPolicyGates(unittest.TestCase):
    def test_all_registered_packages_pass_8_gates(self) -> None:
        for name, json_path, bill_path, docs_dir in PACKAGE_REGISTRY:
            with self.subTest(package=name):
                ok, passed, errors = validate_package(json_path, bill_path, docs_dir)
                self.assertTrue(
                    ok,
                    f"{name} failed {len(errors)} gate(s):\n" + "\n".join(errors),
                )
                self.assertGreaterEqual(
                    len(passed),
                    25,
                    f"{name} unexpectedly ran too few assertions ({len(passed)})",
                )


if __name__ == "__main__":
    unittest.main()
