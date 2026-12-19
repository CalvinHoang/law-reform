"""
Anti-P-Hacking Parameter-Diff Guard (scripts/check_param_diff.py)
=================================================================
Compares locked parameters in each migrated package JSON against a base git ref:
- On push in CI: `HEAD~1` (previous commit)
- On pull_request in CI: `git merge-base origin/main HEAD`

Fails (exit 1) if any locked parameter's numeric `value` changed without:
1. Updating `source_sha256` to a valid entry in `sources/manifest.json`, AND
2. The new source's extracted file containing the parameter's name or new value.

Usage:
    python scripts/check_param_diff.py [--base HEAD~1]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from policy_validator import PACKAGE_REGISTRY_V2, _load_source_manifest_index  # noqa: E402


def _extract_locked_params(payload: dict) -> dict[str, dict]:
    """Support both Phase 1 raw `locked_parameters` and legacy `standards_compliance`."""
    raw = payload.get("locked_parameters")
    if not isinstance(raw, list):
        raw = payload.get("standards_compliance", {}).get("gate_3_parameters_locked", [])
    return {
        p["name"]: p
        for p in raw
        if isinstance(p, dict) and "name" in p
    }


def _source_mentions_param_or_value(sha: str, pname: str, val: float, src_index: dict[str, dict]) -> bool:
    entry = src_index.get(sha)
    if not entry:
        return False
    ext_rel = entry.get("extracted_path")
    if not ext_rel:
        return False
    ext_path = ROOT / ext_rel
    if not ext_path.exists():
        return False
    txt = ext_path.read_text(encoding="utf-8", errors="ignore").lower()
    if pname.lower() in txt:
        return True
    val_tokens = {f"{val:g}", f"{val:.2f}", f"{val:.1f}"}
    if val == int(val):
        val_tokens.add(str(int(val)))
    return any(tok.lower() in txt for tok in val_tokens)


def check_param_diff_dicts(pkg_name: str, prev: dict, cur: dict) -> list[str]:
    """Return list of unjustified parameter change violations between prev and cur payloads."""
    violations: list[str] = []
    cur_params = _extract_locked_params(cur)
    prev_params = _extract_locked_params(prev)
    src_index = _load_source_manifest_index(ROOT)

    for pname, pcur in cur_params.items():
        if pname not in prev_params:
            continue
        pprev = prev_params[pname]
        old_val = float(pprev.get("value", 0))
        new_val = float(pcur.get("value", 0))
        if new_val != old_val:
            new_sha = str(pcur.get("source_sha256", "")).strip()
            old_sha = str(pprev.get("source_sha256", "")).strip()
            if not new_sha or new_sha == old_sha:
                violations.append(
                    f"[FAIL] {pkg_name} | Parameter '{pname}' changed ({old_val} -> {new_val}) "
                    f"WITHOUT updating source_sha256!"
                )
            elif not _source_mentions_param_or_value(new_sha, pname, new_val, src_index):
                violations.append(
                    f"[FAIL] {pkg_name} | Parameter '{pname}' changed ({old_val} -> {new_val}) "
                    f"but new source {new_sha[:12]} does not contain parameter name or value!"
                )
    return violations


def _load_git_json(base_ref: str, rel_posix: str) -> dict | None:
    proc = subprocess.run(
        ["git", "show", f"{base_ref}:{rel_posix}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    if proc.returncode != 0:
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Anti-P-Hacking Parameter-Diff Guard")
    parser.add_argument("--base", default="HEAD~1", help="Git ref to compare against (e.g. HEAD~1 or merge-base)")
    args = parser.parse_args()

    violations: list[str] = []
    checked = 0

    for entry in PACKAGE_REGISTRY_V2:
        if entry["status"] == "pending_migration":
            continue
        name = entry["name"]
        json_path = entry["model_output_path"]
        if not json_path.exists():
            continue
        rel_posix = json_path.relative_to(ROOT).as_posix()
        cur = json.loads(json_path.read_text(encoding="utf-8"))
        prev = _load_git_json(args.base, rel_posix)
        if not prev:
            print(f"[SKIP] {name} | {rel_posix} not yet present in {args.base} (new file; no baseline diff)")
            continue
        checked += len(_extract_locked_params(cur))
        violations.extend(check_param_diff_dicts(name, prev, cur))

    if violations:
        for v in violations:
            print(v)
        print(f"\nPARAM DIFF GUARD FAILED: {len(violations)} unjustified parameter change(s).")
        return 1

    print(f"PARAM DIFF GUARD PASSED ({checked} locked parameter(s) compared against {args.base}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
