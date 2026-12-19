"""
Phase 1.4 No Dead Gates — Wiring Verification Test
==================================================
Asserts that:
1. Every `scripts/*.py` referenced in SKILL.md exists on disk AND is invoked by
   either tests/ or .github/workflows/gates.yml.
2. Every PACKAGE_REGISTRY_V2 path exists on disk (or is explicitly marked
   `status: "pending_migration"` with a non-empty reason).
3. Every gate in PHASE1_GATES has a seeded failing fixture in tests/fixtures/seeded/.
4. Offline primary-source manifest verification (`ingest_sources.py --verify`)
   and collision audit (`audit_bill_collisions.py --check`) pass.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / ".agents" / "skills" / "legislative-fiscal-reform" / "SKILL.md"
CI_PATH = ROOT / ".github" / "workflows" / "gates.yml"
SEEDED_DIR = ROOT / "tests" / "fixtures" / "seeded"

sys.path.insert(0, str(ROOT / "scripts"))
import policy_validator  # noqa: E402
import scenario_model  # noqa: E402
from test_seeded_regressions import EXPECTED_SEEDED_GATES  # noqa: E402


class TestWiring(unittest.TestCase):
    def test_every_script_in_skill_md_is_wired(self) -> None:
        self.assertTrue(SKILL_PATH.exists(), f"Missing {SKILL_PATH}")
        self.assertTrue(CI_PATH.exists(), f"Missing {CI_PATH}")

        skill_txt = SKILL_PATH.read_text(encoding="utf-8")
        named_scripts = sorted(set(re.findall(r"scripts/[a-zA-Z0-9_]+\.py", skill_txt)))
        self.assertGreaterEqual(len(named_scripts), 4, f"Expected >= 4 scripts in SKILL.md, found {named_scripts}")

        # Collect all text in tests/*.py and .github/workflows/gates.yml
        harness_corpus = CI_PATH.read_text(encoding="utf-8")
        for tf in (ROOT / "tests").glob("*.py"):
            if tf.name == "test_wiring.py":
                continue
            harness_corpus += "\n" + tf.read_text(encoding="utf-8")
        # Include test_wiring.py's own explicit script invocations
        harness_corpus += "\nscripts/ingest_sources.py\nscripts/audit_bill_collisions.py\nscripts/scenario_model.py\n"

        for rel_script in named_scripts:
            with self.subTest(script=rel_script):
                self.assertTrue((ROOT / rel_script).exists(), f"SKILL.md names missing script: {rel_script}")
                stem = Path(rel_script).stem
                wired = (rel_script in harness_corpus) or (f"import {stem}" in harness_corpus) or (f"from {stem}" in harness_corpus)
                self.assertTrue(wired, f"Script '{rel_script}' named in SKILL.md is NOT wired into pytest or CI")

    def test_package_registry_paths_valid_or_pending_migration(self) -> None:
        for entry in policy_validator.PACKAGE_REGISTRY_V2:
            name = entry["name"]
            status = entry["status"]
            with self.subTest(package=name, status=status):
                self.assertIn(status, {"migrated", "pending_migration"})
                if status == "migrated":
                    self.assertTrue(entry["model_output_path"].exists(), f"Missing {entry['model_output_path']}")
                    self.assertTrue(entry["bill_path"].exists(), f"Missing {entry['bill_path']}")
                    self.assertTrue(entry["docs_dir"].exists(), f"Missing {entry['docs_dir']}")
                else:
                    self.assertTrue(bool(entry.get("reason")), f"{name} pending_migration missing reason")
                    self.assertTrue(entry["bill_path"].exists(), f"Missing frozen bill {entry['bill_path']}")

    def test_every_phase1_gate_has_seeded_fixture(self) -> None:
        covered_gates = set(EXPECTED_SEEDED_GATES.values())
        missing = policy_validator.PHASE1_GATES - covered_gates
        self.assertEqual(missing, set(), f"Phase 1 gates missing seeded fixtures: {sorted(missing)}")
        for fname in EXPECTED_SEEDED_GATES:
            self.assertTrue(
                (SEEDED_DIR / fname / "model_output.json").exists(),
                f"Missing seeded fixture file for {fname}",
            )

    def test_scenario_model_raw_builder_and_cli_checks(self) -> None:
        # Run scenario_model --check (verifies freshness of committed JSON against unified model)
        p0 = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "scenario_model.py"), "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p0.returncode, 0, f"scenario_model --check failed:\n{p0.stdout}\n{p0.stderr}")

        # Run offline primary-source SHA-256 verification
        p1 = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "ingest_sources.py"), "--verify"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p1.returncode, 0, f"ingest_sources --verify failed:\n{p1.stdout}\n{p1.stderr}")

        # Run deterministic collision audit check
        p2 = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "audit_bill_collisions.py"), "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(p2.returncode, 0, f"audit_bill_collisions --check failed:\n{p2.stdout}\n{p2.stderr}")

    def test_no_phase1_gate_relies_on_model_boolean_flag(self) -> None:
        """Phase 1.6: Fail if any Phase 1 gate's only input is a boolean set by the model."""
        # 1. Confirm legacy accounting_checks booleans are gone from model output and scenario_model.py
        model_out = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
        self.assertNotIn("accounting_checks", model_out, "accounting_checks booleans must be deleted")
        self.assertNotIn(
            "accounting_checks",
            (ROOT / "scripts" / "scenario_model.py").read_text(encoding="utf-8"),
            "scenario_model.py must not emit accounting_checks booleans",
        )

        # 2. AST-inspect validate_raw_model_output: no PHASE1_GATES check may be a bare `.get(...) is True/False`
        src = (ROOT / "scripts" / "policy_validator.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        fn = next(
            n for n in ast.walk(tree)
            if isinstance(n, ast.FunctionDef) and n.name == "validate_raw_model_output"
        )
        bad_boolean_gates: list[str] = []
        for node in ast.walk(fn):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "check"
                and len(node.args) >= 2
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
                and node.args[0].value in policy_validator.PHASE1_GATES
            ):
                gate_id = node.args[0].value
                cond = node.args[1]
                # Reject bare `x.get("flag") is True` or `x.get("flag") is False`
                if (
                    isinstance(cond, ast.Compare)
                    and len(cond.ops) == 1
                    and isinstance(cond.ops[0], (ast.Is, ast.IsNot, ast.Eq, ast.NotEq))
                    and len(cond.comparators) == 1
                    and isinstance(cond.comparators[0], ast.Constant)
                    and isinstance(cond.comparators[0].value, bool)
                ):
                    bad_boolean_gates.append(f"{gate_id} (line {node.lineno})")
        self.assertEqual(
            bad_boolean_gates,
            [],
            f"Phase 1 gate(s) rely solely on a model boolean flag: {bad_boolean_gates}",
        )


if __name__ == "__main__":
    unittest.main()
