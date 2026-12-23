"""
Unit tests and seeded failing fixtures for Commit 3:
  - Symmetric pre-drafting blind critic (`references/blind_critic.md`, `schemas/critic_log.schema.json`)
  - Gate 20 (`scripts/engine_gates.py::check_critic_log`)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.engine_gates import check_critic_log  # noqa: E402


def _obj(oid: str, cat: str, verdict: str = "resolved", action: str = "rebutted_with_evidence") -> dict:
    return {
        "id": oid,
        "category": cat,
        "target": "core_regime",
        "objection": f"Substantive blind-critic objection on {cat} citing primary statute and empirical evidence.",
        "author_action": action,
        "author_response": "Author updated the input/option or cited primary empirical evidence directly.",
        "critic_verdict": verdict,
        "critic_verdict_reason": "Critic verified whether the author's evidence or edit met the objection.",
    }


def _valid_log(*, unresolved_id: str | None = None) -> dict:
    objs = [
        _obj("CRIT-1", "leading_option", verdict="unresolved" if unresolved_id == "CRIT-1" else "resolved"),
        _obj("CRIT-2", "status_quo", verdict="resolved", action="rebutted_with_evidence"),
        _obj("CRIT-3", "source_fit", verdict="resolved", action="changed_input"),
        _obj("CRIT-4", "missed_bigger_reform", verdict="resolved", action="changed_option"),
    ]
    return {
        "package": "sample_pkg",
        "critic_blind_to_author_argument": True,
        "objections": objs,
        "published_unresolved_ids": [unresolved_id] if unresolved_id else [],
    }


def test_critic_log_passes_when_symmetric_and_unresolved_published(tmp_path: Path):
    pkg = tmp_path / "pkg_ok"
    pkg.mkdir()
    (pkg / "critic_log.json").write_text(json.dumps(_valid_log(unresolved_id="CRIT-1")), encoding="utf-8")
    (pkg / "explanatory_memorandum.md").write_text(
        "# EM\n\n## Unresolved blind-critic objections\n- CRIT-1: Residual harm uncertainty remains.\n",
        encoding="utf-8",
    )
    assert check_critic_log(pkg, require=True) == []


def test_critic_log_seeded_failures(tmp_path: Path):
    # 1. Missing status_quo attack (critic only attacked the reform)
    p1 = tmp_path / "no_sq"
    p1.mkdir()
    d1 = _valid_log()
    d1["objections"] = [o for o in d1["objections"] if o["category"] != "status_quo"]
    (p1 / "critic_log.json").write_text(json.dumps(d1), encoding="utf-8")
    assert any("status_quo" in e for e in check_critic_log(p1, require=True))

    # 2. Missing source_fit audit
    p2 = tmp_path / "no_sf"
    p2.mkdir()
    d2 = _valid_log()
    d2["objections"] = [o for o in d2["objections"] if o["category"] != "source_fit"]
    (p2 / "critic_log.json").write_text(json.dumps(d2), encoding="utf-8")
    assert any("source_fit" in e for e in check_critic_log(p2, require=True))

    # 3. Unresolved objection hidden from published_unresolved_ids and EM
    p3 = tmp_path / "hidden_unres"
    p3.mkdir()
    d3 = _valid_log(unresolved_id="CRIT-1")
    d3["published_unresolved_ids"] = []
    (p3 / "critic_log.json").write_text(json.dumps(d3), encoding="utf-8")
    (p3 / "explanatory_memorandum.md").write_text("# EM\nNo mention of objections.\n", encoding="utf-8")
    errs3 = check_critic_log(p3, require=True)
    assert any("published_unresolved_ids" in e for e in errs3)
    assert any("explanatory_memorandum.md" in e for e in errs3)

    # 4. Critic not blind to author's argument
    p4 = tmp_path / "not_blind"
    p4.mkdir()
    d4 = _valid_log()
    d4["critic_blind_to_author_argument"] = False
    (p4 / "critic_log.json").write_text(json.dumps(d4), encoding="utf-8")
    assert any("critic_blind_to_author_argument" in e for e in check_critic_log(p4, require=True))
