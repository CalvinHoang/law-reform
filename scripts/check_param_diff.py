"""
Anti-P-Hacking Parameter-Diff Guard (scripts/check_param_diff.py)
=================================================================
Compares locked parameters in each migrated package JSON against a base git ref
(default `HEAD`; pass `--base origin/main` in CI).

Fails (exit 1) if any locked parameter's numeric `value` changed without a
corresponding update to its `source_sha256` or `empirical_source`.

Usage:
    python scripts/check_param_diff.py [--base origin/main]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from policy_validator import PACKAGE_REGISTRY_V2  # noqa: E402


def _extract_locked_params(payload: dict) -> dict[str, dict]:
    """Support both Phase 1.1 raw `locked_parameters` and legacy `standards_compliance`."""
    raw = payload.get("locked_parameters")
    if not isinstance(raw, list):
        raw = payload.get("standards_compliance", {}).get("gate_3_parameters_locked", [])
    return {
        p["name"]: p
        for p in raw
        if isinstance(p, dict) and "name" in p
    }


def check_param_diff_dicts(pkg_name: str, prev: dict, cur: dict) -> list[str]:
    """Return list of unjustified parameter change violations between prev and cur payloads."""
    violations: list[str] = []
    cur_params = _extract_locked_params(cur)
    prev_params = _extract_locked_params(prev)

    for pname, pcur in cur_params.items():
        if pname not in prev_params:
            continue
        pprev = prev_params[pname]
        if float(pcur.get("value", 0)) != float(pprev.get("value", 0)):
            sha_changed = (
                bool(str(pcur.get("source_sha256", "")).strip())
                and str(pcur.get("source_sha256", "")).strip() != str(pprev.get("source_sha256", "")).strip()
            )
            legacy_src_changed = (
                not pcur.get("source_sha256")
                and str(pcur.get("empirical_source", "")).strip() != str(pprev.get("empirical_source", "")).strip()
            )
            if not (sha_changed or legacy_src_changed):
                violations.append(
                    f"[FAIL] {pkg_name} | Parameter '{pname}' changed "
                    f"({pprev.get('value')} -> {pcur.get('value')}) WITHOUT updating source_sha256!"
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
    parser.add_argument("--base", default="HEAD", help="Git ref to compare against (e.g. origin/main)")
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
