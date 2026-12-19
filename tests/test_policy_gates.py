"""
Executable Test Suite for Policy & Economic Reform Gates
========================================================
Compatible with BOTH standard-library unittest and pytest:
    python -m unittest tests/test_policy_gates.py -v
    pytest tests/test_policy_gates.py -v

Validates every migrated package via `validate_raw_model_output` (single source
of truth) and visibly reports any `pending_migration` package (Standing Rule 4:
no silent passes).
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from policy_validator import PACKAGE_REGISTRY_V2, validate_raw_model_output  # noqa: E402


class TestAllPackagesPolicyGates(unittest.TestCase):
    def test_migrated_packages_pass_phase1_gates(self) -> None:
        migrated_count = 0
        for entry in PACKAGE_REGISTRY_V2:
            name = entry["name"]
            if entry["status"] == "pending_migration":
                # Visible, explicit pending_migration status (never a silent pass)
                self.assertTrue(
                    bool(entry.get("reason")),
                    f"{name} marked pending_migration without an explicit reason",
                )
                continue

            migrated_count += 1
            with self.subTest(package=name):
                res = validate_raw_model_output(
                    entry["model_output_path"],
                    entry["bill_path"],
                    entry["docs_dir"],
                )
                self.assertTrue(
                    res["ok"],
                    f"{name} failed {len(res['errors'])} gate(s):\n" + "\n".join(res["errors"]),
                )
                self.assertGreaterEqual(
                    len(res["passed"]),
                    15,
                    f"{name} unexpectedly ran too few assertions ({len(res['passed'])})",
                )
                # Confirm recomputed derived outputs exist
                self.assertIn("S3R_realistic_package", res["computed"]["scenarios"])
                self.assertEqual(set(res["computed"]["quintiles"].keys()), {"Q1", "Q2", "Q3", "Q4", "Q5"})
                self.assertGreaterEqual(len(res["computed"]["module_ledger"]), 1)

        self.assertGreaterEqual(migrated_count, 1, "At least one migrated reference package must be tested")


if __name__ == "__main__":
    unittest.main()
