"""
Unit tests and seeded failing fixtures for Commit C (Items 12, 13, 14):
  - Item 12: `build_critic_packet` strips `selection_reason` and `expected_growth_assessment`
    so the blind critic never sees the author's persuasive argument.
  - Item 13: `packet_sha256` detects post-review edits to options/numbers and supports
    separate critic-owned files (`critic_objections.json`, `critic_verdicts.json`) alongside
    `author_responses.json`.
  - Item 14: Exact ID boundary (`CRIT-10` does NOT satisfy `CRIT-1`) and full rendered
    objection/response/verdict required in `explanatory_memorandum.md`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.critic_packet import build_critic_packet, render_unresolved_section  # noqa: E402
from scripts.engine_gates import check_critic_log  # noqa: E402


def _write_options(pkg: Path, floor_b: float = 0.20) -> str:
    opt = {
        "package": pkg.name,
        "regime_scope": {"law_kind": "regulatory", "primary_base": {"label": "Base", "value_b": 10.0, "source_id": "s1"}, "booked_measures": []},
        "parts": [
            {
                "part_id": "core",
                "title": "Core Part",
                "sections": ["50"],
                "selection_reason": "SECRET AUTHOR PERSUASIVE ARGUMENT THAT CRITIC MUST NOT SEE",
                "selected_option": "repeal",
                "options": {
                    "keep": {"what_it_costs": "Costs X", "what_it_protects": "Protects Y", "dynamic_effects": "Dyn", "durability": {"likelihood_to_last": "High", "reversal_cost": "Low"}, "identified_floor_npv_7pct_b": 0.0, "scenario_or_breakeven": {"harm_b": 0.01}, "expected_growth_assessment": "SECRET AUTHOR PROSE"},
                    "narrow": {"what_it_costs": "Costs X", "what_it_protects": "Protects Y", "dynamic_effects": "Dyn", "durability": {"likelihood_to_last": "Med", "reversal_cost": "Low"}, "identified_floor_npv_7pct_b": 0.10, "scenario_or_breakeven": {"harm_b": 0.02}, "expected_growth_assessment": "SECRET AUTHOR PROSE"},
                    "repeal": {"what_it_costs": "Costs X", "what_it_protects": "Protects Y", "dynamic_effects": "Dyn", "durability": {"likelihood_to_last": "High", "reversal_cost": "Med"}, "identified_floor_npv_7pct_b": floor_b, "scenario_or_breakeven": {"harm_b": 0.05}, "expected_growth_assessment": "SECRET AUTHOR PROSE"},
                },
            }
        ],
        "whole_scheme_redesign": {"title": "Redesign", "selected": False, "what_it_costs": "Costs", "what_it_protects": "Protects", "dynamic_effects": "Dyn", "durability": {"likelihood_to_last": "High", "reversal_cost": "Med"}, "identified_floor_npv_7pct_b": 0.25, "scenario_or_breakeven": {"harm_b": 0.03}, "expected_growth_assessment": "SECRET AUTHOR PROSE"},
        "package_coherence": {"overlaps_checked": True, "conflicts_checked": True, "summary": "Checked all overlaps and conflicts cleanly."},
    }
    (pkg / "options.json").write_text(json.dumps(opt, indent=2), encoding="utf-8")
    _, sha = build_critic_packet(pkg)
    return sha


def _write_split_critic(pkg: Path, packet_sha: str, *, unresolved_id: str | None = "CRIT-1") -> None:
    objs = [
        {"id": "CRIT-1", "category": "leading_option", "target": "core", "objection": "Leading option understates residual concentration harm in regional markets."},
        {"id": "CRIT-2", "category": "status_quo", "target": "core", "objection": "Status quo imposes high fixed fees with zero empirical proof of net gain."},
        {"id": "CRIT-3", "category": "source_fit", "target": "core", "objection": "Hourly wage source fits, but overseas elasticity does not apply directly."},
        {"id": "CRIT-4", "category": "missed_bigger_reform", "target": "core", "objection": "Consider raising notification threshold alongside voluntary fast-track."},
    ]
    resps = [
        {"id": o["id"], "author_action": "rebutted_with_evidence", "author_response": f"Author response addressing {o['id']} with primary statutory and empirical citations."}
        for o in objs
    ]
    verds = [
        {
            "id": o["id"],
            "critic_verdict": "unresolved" if o["id"] == unresolved_id else "resolved",
            "critic_verdict_reason": f"Critic verdict explanation for {o['id']} after inspecting author evidence.",
        }
        for o in objs
    ]
    (pkg / "critic_objections.json").write_text(
        json.dumps(
            {
                "critic_blind_to_author_argument": True,
                "packet_sha256": packet_sha,
                "independent_ranking": {"core": ["narrow", "repeal", "keep"]},
                "objections": objs,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (pkg / "author_responses.json").write_text(json.dumps({"responses": resps}, indent=2), encoding="utf-8")
    (pkg / "critic_verdicts.json").write_text(
        json.dumps(
            {
                "packet_sha256": packet_sha,
                "published_unresolved_ids": [unresolved_id] if unresolved_id else [],
                "verdicts": verds,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def test_critic_packet_strips_author_argument_and_split_critic_passes(tmp_path: Path):
    pkg = tmp_path / "pkg_ok"
    pkg.mkdir()
    sha = _write_options(pkg)
    packet, _ = build_critic_packet(pkg)
    raw = json.dumps(packet)
    assert "SECRET AUTHOR PERSUASIVE ARGUMENT" not in raw
    assert "SECRET AUTHOR PROSE" not in raw
    assert "selection_reason" not in raw

    _write_split_critic(pkg, sha, unresolved_id="CRIT-1")
    (pkg / "explanatory_memorandum.md").write_text(
        "# EM\n\n" + render_unresolved_section(pkg),
        encoding="utf-8",
    )
    assert check_critic_log(pkg, require=True) == []


def test_critic_gate_catches_stale_hash_and_crit10_substring_trick(tmp_path: Path):
    # Item 13: Editing options.json after critic sign-off MUST fail stale packet_sha256
    pkg = tmp_path / "pkg_stale"
    pkg.mkdir()
    sha = _write_options(pkg, floor_b=0.20)
    _write_split_critic(pkg, sha, unresolved_id="CRIT-1")
    (pkg / "explanatory_memorandum.md").write_text("# EM\n\n" + render_unresolved_section(pkg), encoding="utf-8")
    assert check_critic_log(pkg, require=True) == []

    # Author silently bumps floor from 0.20 to 9.99 after review -> MUST fail
    _write_options(pkg, floor_b=9.99)
    errs_stale = check_critic_log(pkg, require=True)
    assert any("Stale critic sign-off" in e for e in errs_stale)

    # Item 14: "CRIT-10" in EM does NOT satisfy unresolved "CRIT-1"
    pkg2 = tmp_path / "pkg_sub"
    pkg2.mkdir()
    sha2 = _write_options(pkg2)
    _write_split_critic(pkg2, sha2, unresolved_id="CRIT-1")
    (pkg2 / "explanatory_memorandum.md").write_text("# EM\nSee CRIT-10 for details.\n", encoding="utf-8")
    errs_sub = check_critic_log(pkg2, require=True)
    assert any("not published as an exact ID" in e for e in errs_sub)

    # Item 14: Mentioning bare "CRIT-1" without full objection/response/verdict ALSO fails
    (pkg2 / "explanatory_memorandum.md").write_text("# EM\nSee CRIT-1.\n", encoding="utf-8")
    errs_partial = check_critic_log(pkg2, require=True)
    assert any("must publish full objection" in e for e in errs_partial)


def test_critic_packet_invariant_to_author_selection_and_requires_independent_ranking(tmp_path: Path):
    """Allowlist invariance: flipping author selection leaves blind packet & SHA-256 byte-for-byte identical."""
    pkg = tmp_path / "pkg_inv"
    pkg.mkdir()
    sha1 = _write_options(pkg, floor_b=0.20)
    pkt1, _ = build_critic_packet(pkg)
    raw1 = json.dumps(pkt1)
    assert "selected_option" not in raw1
    assert "selection_reason" not in raw1
    assert "expected_growth_assessment" not in raw1
    assert '"selected"' not in raw1

    # Mutate author selection and persuasive prose only (no evidence/number change)
    opt = json.loads((pkg / "options.json").read_text(encoding="utf-8"))
    opt["parts"][0]["selected_option"] = "keep"
    opt["parts"][0]["selection_reason"] = "COMPLETELY DIFFERENT AUTHOR REASON"
    opt["whole_scheme_redesign"]["selected"] = True
    (pkg / "options.json").write_text(json.dumps(opt, indent=2), encoding="utf-8")

    pkt2, sha2 = build_critic_packet(pkg)
    assert pkt2 == pkt1
    assert sha2 == sha1

    # Missing independent_ranking in split critic mode MUST fail Gate 20
    _write_split_critic(pkg, sha2, unresolved_id=None)
    co = json.loads((pkg / "critic_objections.json").read_text(encoding="utf-8"))
    del co["independent_ranking"]
    (pkg / "critic_objections.json").write_text(json.dumps(co, indent=2), encoding="utf-8")
    errs = check_critic_log(pkg, require=True)
    assert any("independent_ranking" in e for e in errs), errs
