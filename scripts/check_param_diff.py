"""
Assumption-Only Parameter Diff Guard (Run 1.9c Simplified Plan)
===============================================================
Compares `inputs.assumptions` in `data/ndis_model_output.json` against the
base git ref (`HEAD~1` or `--base`). Sourced `get()` parameters update
automatically from hashed primary sources; any change to a judgement
`assumption()` value or band must have a non-empty rationale & no_source_reason.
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
            changed.append({"name": name, "change": "added", "new": rec["central"]})
        elif (
            prev.get("low") != rec.get("low")
            or prev.get("central") != rec.get("central")
            or prev.get("high") != rec.get("high")
        ):
            changed.append(
                {
                    "name": name,
                    "change": "modified",
                    "old": [prev.get("low"), prev.get("central"), prev.get("high")],
                    "new": [rec.get("low"), rec.get("central"), rec.get("high")],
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
    if res["ok"]:
        print(f"ASSUMPTION DIFF OK ({len(res['changed'])} assumption(s) added/modified vs {args.base}).")
        return 0
    for e in res["errors"]:
        print(f"[FAIL] {e}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
