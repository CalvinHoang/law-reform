"""Workflow wiring & manifest governance checks (Run 1.9c Simplified Plan)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_has_extractor_versions_and_update_modes():
    manifest = json.loads((ROOT / "sources" / "manifest.json").read_text(encoding="utf-8"))
    assert "pypdf" in manifest.get("extractor_versions", {})
    valid_modes = {"auto", "semi", "manual", "one_off"}
    for s in manifest["sources"]:
        assert s.get("update_mode") in valid_modes, f"{s['id']} missing/invalid update_mode"
        if s["update_mode"] == "one_off":
            assert s.get("review_by"), f"{s['id']} one_off missing review_by"


def test_model_output_freshness():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "scenario_model.py"), "--check"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"Model output stale:\n{proc.stdout}\n{proc.stderr}"


def test_policy_validator_cli_passes():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "policy_validator.py")],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"Validator CLI failed:\n{proc.stdout}\n{proc.stderr}"
