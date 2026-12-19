"""
Phase 1.7b Structural Exploration & Commit-Coverage Tests
=========================================================
Tests:
1. `references/explorer.md` contains NO gate IDs (M1-M9, C1-C4, D1-D5) and NO
   checklist path (`gates_and_checklists.md`).
2. Seeded failing explorer prompt containing "M8" FAILS `validate_explorer_prompt`.
3. `SKILL.md` Stage -1 references `references/explorer.md` and explicitly forbids
   passing `SKILL.md` to explorer subagents.
4. Idea cards validate against `schemas/idea_card.schema.json` (valid passes,
   malformed fails), and `creativity_metrics.py` computes card_count,
   high_variance_share, and redesign_share from on-disk JSON/JSONL logs.
5. `check_commit_coverage.py` rejects a seeded false "Covered by:" claim.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / ".agents" / "skills" / "legislative-fiscal-reform" / "SKILL.md"
EXPLORER_PATH = ROOT / ".agents" / "skills" / "legislative-fiscal-reform" / "references" / "explorer.md"
IDEA_SCHEMA_PATH = ROOT / "schemas" / "idea_card.schema.json"
GRAVEYARD_PATH = ROOT / "graveyard.jsonl"

sys.path.insert(0, str(ROOT / "scripts"))
import check_commit_coverage  # noqa: E402
import creativity_metrics  # noqa: E402


class TestStructuralExploration(unittest.TestCase):
    def test_explorer_md_contains_no_gate_ids_or_checklist_path(self) -> None:
        self.assertTrue(EXPLORER_PATH.exists(), f"Missing {EXPLORER_PATH}")
        txt = EXPLORER_PATH.read_text(encoding="utf-8")
        violations = creativity_metrics.validate_explorer_prompt(txt)
        self.assertEqual(violations, [], f"explorer.md leaked gates/checklist: {violations}")

    def test_seeded_explorer_with_m8_fails(self) -> None:
        txt = EXPLORER_PATH.read_text(encoding="utf-8") + "\nCheck M8 rent dissipation before proposing.\n"
        violations = creativity_metrics.validate_explorer_prompt(txt)
        self.assertTrue(
            any("M8" in v for v in violations),
            f"Seeded explorer.md containing 'M8' was NOT caught: {violations}",
        )

    def test_skill_md_stage_minus_1_references_explorer_md_not_skill_md(self) -> None:
        txt = SKILL_PATH.read_text(encoding="utf-8")
        self.assertIn("Stage -1", txt, "SKILL.md missing Stage -1 EXPLORE")
        stage_m1_block = txt.split("Stage -1", 1)[1].split("Stage 0", 1)[0]
        self.assertIn("references/explorer.md", stage_m1_block)
        self.assertIn("never pass `SKILL.md`", stage_m1_block.lower().replace("skill.md", "SKILL.md"))

    def test_idea_card_schema_and_creativity_metrics(self) -> None:
        self.assertTrue(IDEA_SCHEMA_PATH.exists(), f"Missing {IDEA_SCHEMA_PATH}")
        self.assertTrue(GRAVEYARD_PATH.exists(), f"Missing {GRAVEYARD_PATH}")

        valid_card_1 = {
            "idea_id": "casemix_sil_5tier",
            "provision": "NDIS Act 2013 s 32K",
            "mechanism": "Replace negotiated SIL quotes with 5-tier prospective casemix benchmarks.",
            "rough_gni_sign": "positive",
            "gni_low_b": 4.0,
            "gni_high_b": 8.0,
            "biggest_uncertainty": "Provider upward tier drift in Tiers 1-4.",
        }
        valid_card_2 = {
            "idea_id": "direct_pay_open_rail",
            "provision": "NDIS Act 2013 s 43",
            "mechanism": "Replace plan-manager intermediaries with automatic real-time direct payment rails.",
            "rough_gni_sign": "positive",
            "gni_low_b": 2.0,
            "gni_high_b": 12.0,
            "biggest_uncertainty": "Fraud rate under automated post-facto auditing.",
        }
        valid_card_3 = {
            "idea_id": "state_handback_experiment",
            "provision": "NDIS Act 2013 s 25",
            "mechanism": "Return early-intervention supports to state universal health/school systems.",
            "rough_gni_sign": "uncertain",
            "gni_low_b": -3.0,
            "gni_high_b": 14.0,
            "biggest_uncertainty": "State delivery capacity and cost-shifting.",
        }
        self.assertEqual(creativity_metrics.validate_idea_card(valid_card_1), [])
        self.assertEqual(creativity_metrics.validate_idea_card(valid_card_2), [])
        self.assertEqual(creativity_metrics.validate_idea_card(valid_card_3), [])
        # Computed high_variance (never self-labelled):
        self.assertFalse(creativity_metrics.is_high_variance(valid_card_1))  # 8 < 5*4
        self.assertTrue(creativity_metrics.is_high_variance(valid_card_2))   # 12 >= 5*2
        self.assertTrue(creativity_metrics.is_high_variance(valid_card_3))   # crosses zero

        # Self-declared high_variance boolean must be rejected by schema
        self_labelled = dict(valid_card_1, high_variance=True)
        self.assertGreater(len(creativity_metrics.validate_idea_card(self_labelled)), 0)
        # Inverted range must be rejected
        inverted = dict(valid_card_1, gni_low_b=10.0, gni_high_b=5.0)
        self.assertGreater(len(creativity_metrics.validate_idea_card(inverted)), 0)

        bad_card = {"idea_id": "x", "provision": "s 1"}
        self.assertGreater(len(creativity_metrics.validate_idea_card(bad_card)), 0)

        with tempfile.TemporaryDirectory() as td:
            pkg = Path(td)
            (pkg / "ideas").mkdir()
            (pkg / "ideas" / "c1.json").write_text(json.dumps(valid_card_1), encoding="utf-8")
            (pkg / "ideas" / "c2.json").write_text(json.dumps(valid_card_2), encoding="utf-8")
            (pkg / "gate_log.jsonl").write_text(
                "\n".join(
                    [
                        json.dumps({"idea_id": "casemix_sil_5tier", "gate": "M5", "failed": True, "resolution": "redesigned"}),
                        json.dumps({"idea_id": "direct_pay_open_rail", "gate": "D1", "failed": True, "resolution": "dropped"}),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            metrics = creativity_metrics.compute_creativity_metrics(pkg)
            self.assertEqual(metrics["card_count"], 2)
            self.assertEqual(metrics["high_variance_share"], 0.5)
            self.assertEqual(metrics["redesign_share"], 0.5)
            self.assertEqual(metrics["card_errors"], [])
            self.assertEqual(metrics["log_errors"], [])

    def test_commit_coverage_guard_catches_false_coverage_claim(self) -> None:
        # False claim: explorer.md changed, but Covered by names test_wiring.py (which doesn't test explorer.md)
        false_violations = check_commit_coverage.validate_commit_coverage(
            "Fake commit\n\nCovered by: tests/test_wiring.py",
            [".agents/skills/legislative-fiscal-reform/references/explorer.md"],
            ROOT,
        )
        self.assertGreater(len(false_violations), 0, "False coverage claim was NOT caught!")

        # True claim: explorer.md changed, Covered by names test_exploration.py
        true_violations = check_commit_coverage.validate_commit_coverage(
            "Real commit\n\nCovered by: tests/test_exploration.py",
            [".agents/skills/legislative-fiscal-reform/references/explorer.md"],
            ROOT,
        )
        self.assertEqual(true_violations, [], f"Valid coverage claim failed: {true_violations}")


if __name__ == "__main__":
    unittest.main()
