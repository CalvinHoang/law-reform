"""
Guardrail 4: Frozen Policy Text Integrity Test
==============================================
Asserts that no package's Bill, Rules, IGA, Explanatory Memorandum, or scenario
matrix markdown changes before Phase 4 (package migration).
"""

from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HASHES_PATH = ROOT / "tests" / "frozen_policy_hashes.json"


class TestFrozenPolicyText(unittest.TestCase):
    def test_all_frozen_policy_files_unchanged(self) -> None:
        self.assertTrue(HASHES_PATH.exists(), f"Missing {HASHES_PATH}")
        manifest = json.loads(HASHES_PATH.read_text(encoding="utf-8"))
        files = manifest.get("files", {})
        self.assertGreaterEqual(len(files), 20, "Expected at least 20 frozen policy files")

        changed = []
        for rel_path, expected_sha in files.items():
            target = ROOT / rel_path
            if not target.exists():
                changed.append(f"MISSING: {rel_path}")
                continue
            actual_sha = hashlib.sha256(target.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            if actual_sha != expected_sha:
                changed.append(f"MODIFIED: {rel_path} (expected {expected_sha[:12]}, got {actual_sha[:12]})")

        self.assertEqual(
            changed,
            [],
            "Frozen policy text modified before Phase 4:\n" + "\n".join(changed),
        )


if __name__ == "__main__":
    unittest.main()
