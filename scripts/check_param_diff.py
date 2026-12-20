"""
Assumption-Only Parameter Diff Guard (Run 1.9d — Mandatory `changed_because`)
=============================================================================
Compares `inputs.assumptions` in `data/ndis_model_output.json` against the
base git ref (`HEAD~1` or `--base`).
- Sourced `get()` and `convention()` parameters update from hashed sources.
- Any modification to an existing assumption's `low`, `central`, or `high`
  value MUST carry a substantive `changed_because` note (>= 10 chars);
  otherwise CI FAILS.
- Every added, modified, or removed assumption is printed for the run report.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_JSON_REL = "data/ndis_model_output.json"


def _load_git_json(ref: str, rel_path: str) -> dict | None:
    try:
        out = subprocess.check_output(
            ["git", "show", f"{ref}:{rel_path}"],
            cwd=str(ROOT),
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return json.loads(out)
    except Exception:
        return None


def diff_assumptions(old_payload: dict | None, new_payload: dict) -> dict:
    """Compare `inputs.assumptions` between old and new payloads."""
    old_a = (old_payload or {}).get("inputs", {}).get("assumptions", {})
    new_a = new_payload.get("inputs", {}).get("assumptions", {})
    changed: list[dict] = []
    errors: list[str] = []

    for name, rec in new_a.items():
        prov = rec.get("provenance", {})
        if float(rec["low"]) >= float(rec["high"]):
            errors.append(f"Assumption '{name}' has zero-width band (low >= high)")
        if not prov.get("no_source_reason"):
            errors.append(f"Assumption '{name}' missing no_source_reason")

        prev = old_a.get(name)
        if prev is None:
            changed.append(
                {
                    "name": name,
                    "change": "added",
                    "new": [rec["low"], rec["central"], rec["high"]],
                    "reason": prov.get("changed_because") or prov.get("rationale", ""),
                }
            )
        elif (
            prev.get("low") != rec.get("low")
            or prev.get("central") != rec.get("central")
            or prev.get("high") != rec.get("high")
        ):
            cb = str(prov.get("changed_because") or "").strip()
            if len(cb) < 10:
                errors.append(
                    f"Assumption '{name}' changed {[prev.get('low'), prev.get('central'), prev.get('high')]} -> "
                    f"{[rec['low'], rec['central'], rec['high']]} without substantive `changed_because` (>= 10 chars)"
                )
            changed.append(
                {
                    "name": name,
                    "change": "modified",
                    "old": [prev.get("low"), prev.get("central"), prev.get("high")],
                    "new": [rec["low"], rec["central"], rec["high"]],
                    "changed_because": cb,
                }
            )

    for name in old_a:
        if name not in new_a:
            changed.append(
                {
                    "name": name,
                    "change": "removed_or_derived",
                    "old": [old_a[name].get("low"), old_a[name].get("central"), old_a[name].get("high")],
                }
            )

    return {"ok": len(errors) == 0, "changed": changed, "errors": errors}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="HEAD~1")
    args = ap.parse_args()

    new_payload = json.loads((ROOT / MODEL_JSON_REL).read_text(encoding="utf-8"))
    old_payload = _load_git_json(args.base, MODEL_JSON_REL)
    res = diff_assumptions(old_payload, new_payload)
    for c in res["changed"]:
        print(f"  [{c['change'].upper()}] {c['name']}: {c}")
    if res["ok"]:
        print(f"ASSUMPTION DIFF OK ({len(res['changed'])} assumption change(s) vs {args.base}).")
        return 0
    for e in res["errors"]:
        print(f"[FAIL] {e}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
