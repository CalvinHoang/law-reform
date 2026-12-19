"""
Anti-P-Hacking Parameter-Diff Guard (scripts/check_param_diff.py)
=================================================================
Compares `standards_compliance.gate_3_parameters_locked` in each registered
package JSON against `HEAD` (via `git show HEAD:<path>`).

Fails (exit 1) if any locked parameter's numeric `value` changed without a
corresponding update to its `empirical_source` (preventing silent narrative-
driven parameter tuning).

Usage:
    python scripts/check_param_diff.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from policy_validator import PACKAGE_REGISTRY  # noqa: E402


def _load_head_json(rel_posix: str) -> dict | None:
    proc = subprocess.run(
        ["git", "show", f"HEAD:{rel_posix}"],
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
    violations: list[str] = []
    checked = 0

    for name, json_path, _, _ in PACKAGE_REGISTRY:
        if not json_path.exists():
            continue
        rel_posix = json_path.relative_to(ROOT).as_posix()
        cur = json.loads(json_path.read_text(encoding="utf-8"))
        prev = _load_head_json(rel_posix)
        if not prev:
            continue

        cur_params = {
            p["name"]: p
            for p in cur.get("standards_compliance", {}).get("gate_3_parameters_locked", [])
            if isinstance(p, dict) and "name" in p
        }
        prev_params = {
            p["name"]: p
            for p in prev.get("standards_compliance", {}).get("gate_3_parameters_locked", [])
            if isinstance(p, dict) and "name" in p
        }

        for pname, pcur in cur_params.items():
            if pname not in prev_params:
                continue
            checked += 1
            pprev = prev_params[pname]
            if float(pcur.get("value", 0)) != float(pprev.get("value", 0)):
                if pcur.get("empirical_source", "").strip() == pprev.get("empirical_source", "").strip():
                    violations.append(
                        f"[FAIL] {name} | Parameter '{pname}' changed "
                        f"({pprev.get('value')} -> {pcur.get('value')}) WITHOUT updating empirical_source!"
                    )
                else:
                    print(
                        f"[INFO] {name} | Parameter '{pname}' changed "
                        f"({pprev.get('value')} -> {pcur.get('value')}) WITH updated empirical_source."
                    )

    if violations:
        for v in violations:
            print(v)
        print(f"\nPARAM DIFF GUARD FAILED: {len(violations)} unjustified parameter change(s).")
        return 1

    print(f"PARAM DIFF GUARD PASSED ({checked} locked parameter(s) compared against HEAD).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
