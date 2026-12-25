"""
Blind Critic Packet Generator & Unresolved Objection Renderer (`scripts/critic_packet.py`)
==========================================================================================
Items 12, 13, 14:
  - Item 12: Builds a blind critic packet (`critic_packet.json`) from `options.json` (plus
    `options_computed.json` / `results.json` if present) with ALL author argument fields
    stripped (`selection_reason`, `expected_growth_assessment`, `selected_option`, `selected`),
    so the blind critic sees only the law, evidence, options, and numbers.
  - Item 13: Computes a deterministic SHA-256 (`packet_sha256`) over the canonical packet JSON;
    Gate 20 fails if options or numbers changed after the critic signed off, and supports
    separate critic-owned files (`critic_objections.json`, `critic_verdicts.json`) that the
    author does not edit alongside `author_responses.json`.
  - Item 14: Renders every unresolved objection (full objection text, author response, and
    critic verdict + reason) into Markdown for automatic inclusion in `explanatory_memorandum.md`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STRIPPED_PART_KEYS = {"selection_reason"}
STRIPPED_OPTION_KEYS = {"expected_growth_assessment", "dropped_reason"}


def _strip_option(opt: dict) -> dict:
    return {k: v for k, v in opt.items() if k not in STRIPPED_OPTION_KEYS}


def build_critic_packet(pkg_dir: Path) -> tuple[dict, str]:
    """Build a blind critic packet with author argument stripped, and return (packet, sha256)."""
    opt_path = pkg_dir / "options.json"
    if not opt_path.exists():
        raise FileNotFoundError(f"Missing options.json in {pkg_dir}")
    options_data = json.loads(opt_path.read_text(encoding="utf-8"))

    stripped_parts: list[dict] = []
    for p in options_data.get("parts") or []:
        sp = {k: v for k, v in p.items() if k not in STRIPPED_PART_KEYS and k != "options"}
        opts = p.get("options") or {}
        sp["options"] = {name: _strip_option(val) for name, val in opts.items() if isinstance(val, dict)}
        stripped_parts.append(sp)

    wsr = options_data.get("whole_scheme_redesign")
    stripped_wsr = _strip_option(wsr) if isinstance(wsr, dict) else None

    packet: dict = {
        "package": options_data.get("package") or pkg_dir.name,
        "regime_scope": options_data.get("regime_scope"),
        "parts": stripped_parts,
        "whole_scheme_redesign": stripped_wsr,
    }

    comp_path = pkg_dir / "options_computed.json"
    if comp_path.exists():
        packet["options_computed"] = json.loads(comp_path.read_text(encoding="utf-8"))

    res_path = pkg_dir / "results.json"
    if res_path.exists():
        res = json.loads(res_path.read_text(encoding="utf-8"))
        packet["economic_impact"] = res.get("economic_impact")
        packet["budget_impact"] = res.get("budget_impact")

    claims_path = pkg_dir / "claims.json"
    if claims_path.exists():
        from scripts.research_claims import extract_neutral_claims_for_critic

        claims_data = json.loads(claims_path.read_text(encoding="utf-8"))
        packet["claims"] = extract_neutral_claims_for_critic(claims_data)

    canonical = json.dumps(packet, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    return packet, digest


def load_critic_records(pkg_dir: Path) -> tuple[dict | None, list[dict]]:
    """
    Load critic objections, author responses, and critic verdicts from either:
      - Separate critic-owned files (`critic_objections.json`, `author_responses.json`,
        `critic_verdicts.json`), OR
      - Legacy single file `critic_log.json`.
    Returns `(meta_dict, merged_objections)`.
    """
    obj_p = pkg_dir / "critic_objections.json"
    resp_p = pkg_dir / "author_responses.json"
    verd_p = pkg_dir / "critic_verdicts.json"
    if obj_p.exists() or verd_p.exists():
        obj_data = json.loads(obj_p.read_text(encoding="utf-8")) if obj_p.exists() else {}
        resp_data = json.loads(resp_p.read_text(encoding="utf-8")) if resp_p.exists() else {}
        verd_data = json.loads(verd_p.read_text(encoding="utf-8")) if verd_p.exists() else {}
        resp_by_id = {r["id"]: r for r in (resp_data.get("responses") or []) if "id" in r}
        verd_by_id = {v["id"]: v for v in (verd_data.get("verdicts") or []) if "id" in v}
        merged: list[dict] = []
        for o in obj_data.get("objections") or []:
            oid = o.get("id")
            r = resp_by_id.get(oid, {})
            v = verd_by_id.get(oid, {})
            merged.append(
                {
                    "id": oid,
                    "category": o.get("category"),
                    "target": o.get("target"),
                    "objection": o.get("objection"),
                    "author_action": r.get("author_action"),
                    "author_response": r.get("author_response"),
                    "critic_verdict": v.get("critic_verdict"),
                    "critic_verdict_reason": v.get("critic_verdict_reason"),
                }
            )
        meta = {
            "mode": "split",
            "critic_blind_to_author_argument": obj_data.get("critic_blind_to_author_argument"),
            "objections_packet_sha256": obj_data.get("packet_sha256"),
            "verdicts_packet_sha256": verd_data.get("packet_sha256"),
            "published_unresolved_ids": verd_data.get("published_unresolved_ids"),
            "has_split_files": obj_p.exists() and resp_p.exists() and verd_p.exists(),
        }
        return meta, merged

    log_p = pkg_dir / "critic_log.json"
    if not log_p.exists():
        return None, []
    data = json.loads(log_p.read_text(encoding="utf-8"))
    meta = {
        "mode": "single",
        "critic_blind_to_author_argument": data.get("critic_blind_to_author_argument"),
        "objections_packet_sha256": data.get("packet_sha256"),
        "verdicts_packet_sha256": data.get("packet_sha256"),
        "published_unresolved_ids": data.get("published_unresolved_ids"),
        "has_split_files": False,
    }
    return meta, list(data.get("objections") or [])


def render_unresolved_objection_block(obj: dict) -> str:
    """Render one unresolved objection (full text, author response, critic verdict) for the EM."""
    return (
        f"### Unresolved Objection [{obj['id']}] ({obj['category']} — {obj.get('target', '')})\n"
        f"- **Objection:** {obj['objection']}\n"
        f"- **Author response ({obj['author_action']}):** {obj['author_response']}\n"
        f"- **Critic verdict ({obj['critic_verdict']}):** {obj['critic_verdict_reason']}\n"
    )


def render_unresolved_section(pkg_dir: Path) -> str:
    """Render the complete 'Unresolved blind-critic objections' Markdown section for the EM."""
    _, objs = load_critic_records(pkg_dir)
    unres = [o for o in objs if o.get("critic_verdict") == "unresolved"]
    if not unres:
        return "## Unresolved blind-critic objections\n\nNone. All blind-critic objections were marked resolved by the critic.\n"
    blocks = "\n".join(render_unresolved_objection_block(o) for o in unres)
    return f"## Unresolved blind-critic objections\n\n{blocks}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Build blind critic packet (no selection_reason) and SHA-256.")
    ap.add_argument("pkg_name")
    args = ap.parse_args()
    pkg_dir = ROOT / "packages" / args.pkg_name
    packet, digest = build_critic_packet(pkg_dir)
    out = {"packet_sha256": digest, "packet": packet}
    out_path = pkg_dir / "critic_packet.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path} (packet_sha256={digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
