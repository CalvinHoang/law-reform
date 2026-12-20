"""Workflow wiring & manifest governance checks (Run 1.9c Simplified Plan)."""

from __future__ import annotations

import json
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


