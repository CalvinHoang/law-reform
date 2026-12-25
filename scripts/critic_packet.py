"""
Blind Critic Packet Generator & Unresolved Objection Renderer (`scripts/critic_packet.py`)
==========================================================================================
Items 12, 13, 14 + Run 7.1 Allowlist Hardening:
  - Builds a blind critic packet (`critic_packet.json`) using an EXPLICIT NEUTRAL-FIELD
    ALLOWLIST (never a denylist), preventing both direct and indirect disclosure of author
    selection (`selected_option`, `selected`, `selection_reason`, `preferred_option`,
    `expected_growth_assessment`, `dropped_reason`, and single-option `results.json` prose).
  - Selection-only changes in `options.json` or `claims.json` leave the blind packet and its
    `packet_sha256` byte-for-byte identical; material evidence, input, or option-calculation
    changes invalidate prior sign-off.
  - Supports separate critic-owned files (`critic_objections.json` including
    `independent_ranking`, `critic_verdicts.json`) alongside `author_responses.json`.
  - Renders every unresolved objection (full objection text, author response, and critic
    verdict + reason) into Markdown for automatic inclusion in `explanatory_memorandum.md`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Explicit neutral-field allowlists — NEVER include author selection or persuasive prose.
ALLOWED_PART_KEYS = ("part_id", "title", "sections")
ALLOWED_OPTION_KEYS = (
    "what_it_costs",
    "what_it_protects",
    "dynamic_effects",
    "durability",
    "identified_floor_npv_7pct_b",
    "scope_label",
    "claim_ids",
    "scenario_or_breakeven",
    "evidence_exhaustion",
    "switching_analysis",
)
ALLOWED_WSR_KEYS = ("title",) + ALLOWED_OPTION_KEYS


def _allowlist_dict(src: dict, allowed_keys: tuple[str, ...]) -> dict:
    return {k: src[k] for k in allowed_keys if k in src}


def build_critic_packet(pkg_dir: Path) -> tuple[dict, str]:
    """Build a blind critic packet from an explicit neutral-field allowlist, returning (packet, sha256)."""
    opt_path = pkg_dir / "options.json"
    if not opt_path.exists():
        raise FileNotFoundError(f"Missing options.json in {pkg_dir}")
    options_data = json.loads(opt_path.read_text(encoding="utf-8"))

    neutral_parts: list[dict] = []
    for p in options_data.get("parts") or []:
        if not isinstance(p, dict):
            continue
        sp = _allowlist_dict(p, ALLOWED_PART_KEYS)
        opts = p.get("options") or {}
        sp["options"] = {
            name: _allowlist_dict(val, ALLOWED_OPTION_KEYS)
            for name, val in sorted(opts.items())
            if isinstance(val, dict)
        }
        neutral_parts.append(sp)

    wsr = options_data.get("whole_scheme_redesign")
    neutral_wsr = _allowlist_dict(wsr, ALLOWED_WSR_KEYS) if isinstance(wsr, dict) else None

    packet: dict = {
        "package": options_data.get("package") or pkg_dir.name,
        "regime_scope": options_data.get("regime_scope"),
        "parts": neutral_parts,
        "whole_scheme_redesign": neutral_wsr,
    }

    comp_path = pkg_dir / "options_computed.json"
    if comp_path.exists():
        packet["options_computed"] = json.loads(comp_path.read_text(encoding="utf-8"))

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
            "independent_ranking": obj_data.get("independent_ranking"),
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
        "independent_ranking": data.get("independent_ranking"),
        "objections_packet_sha256": data.get("packet_sha256"),
        "verdicts_packet_sha256": data.get("packet_sha256"),
        "published_unresolved_ids": data.get("published_unresolved_ids"),
        "has_split_files": False,
    }
    return meta, list(data.get("objections") or [])


def render_unresolved_objection_block(obj: dict) -> str:
    """Render one unresolved blind-critic objection in full for explanatory_memorandum.md."""
    oid = obj.get("id", "UNKNOWN")
    cat = obj.get("category", "")
    target = obj.get("target", "")
    header = f"### Unresolved Objection [{oid}] ({cat}" + (f" — {target}" if target else "") + ")"
    return "\n".join(
        [
            header,
            f"- **Blind critic objection:** {str(obj.get('objection', '')).strip()}",
            f"- **Author response ({obj.get('author_action', '')}):** {str(obj.get('author_response', '')).strip()}",
            f"- **Critic verdict ({obj.get('critic_verdict', '')}):** {str(obj.get('critic_verdict_reason', '')).strip()}",
        ]
    )


def render_unresolved_section(pkg_dir: Path) -> str:
    """Render the full '## Unresolved blind-critic objections' Markdown section."""
    _, objs = load_critic_records(pkg_dir)
    unresolved = [o for o in objs if o.get("critic_verdict") == "unresolved"]
    if not unresolved:
        return "## Unresolved blind-critic objections\n\nNone. All pre-drafting blind-critic objections were marked `resolved` by the critic.\n"
    blocks = [render_unresolved_objection_block(o) for o in unresolved]
    return "## Unresolved blind-critic objections\n\n" + "\n\n".join(blocks) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate blind critic packet or render unresolved objections.")
    ap.add_argument("package", help="Package name under packages/")
    ap.add_argument("--render-unresolved", action="store_true", help="Print Markdown section for unresolved objections")
    args = ap.parse_args()
    pkg_dir = ROOT / "packages" / args.package
    if args.render_unresolved:
        print(render_unresolved_section(pkg_dir))
        return 0
    packet, digest = build_critic_packet(pkg_dir)
    out_path = pkg_dir / "critic_packet.json"
    out_path.write_text(
        json.dumps({"packet_sha256": digest, "packet": packet}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {out_path} (packet_sha256={digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
