"""
Calculated Options Runner (`scripts/evaluate_options.py`)
=========================================================
Item 7: Prevents typed-in figures in `options.json` (`$999B` floor, `-$500B` unexplained
winner) by computing each option's `identified_floor_npv_7pct_b`, `inputs_used`, and
`scenario_or_breakeven` directly from `packages/<x>/model.py` (`evaluate_options(root=...)`),
and writing `packages/<x>/options_computed.json` for Gate 19 reconciliation.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TOL = 1e-4


def run_package_options(pkg_name: str, *, root: Path = ROOT) -> dict:
    """Import `packages/<pkg_name>/model.py` and execute `evaluate_options(root=root)`."""
    model_path = root / "packages" / pkg_name / "model.py"
    if not model_path.exists():
        raise FileNotFoundError(f"Missing model.py for package '{pkg_name}': {model_path}")
    spec = importlib.util.spec_from_file_location(f"_pkg_opt_{pkg_name}_{abs(hash(str(root)))}", model_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not import {model_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn = getattr(mod, "evaluate_options", None)
    if not callable(fn):
        raise AttributeError(
            f"packages/{pkg_name}/model.py must expose `evaluate_options(*, root)` "
            "computing each option's identified_floor_npv_7pct_b, inputs_used, and scenario_or_breakeven"
        )
    return json.loads(json.dumps(fn(root=root)))


def _compare_numeric_dicts(typed_d: dict, calc_d: dict, prefix: str) -> list[str]:
    g = "[Gate 19: calculated options]"
    errs: list[str] = []
    for k, calc_v in calc_d.items():
        if isinstance(calc_v, (int, float)) and not isinstance(calc_v, bool):
            typed_v = typed_d.get(k)
            if not isinstance(typed_v, (int, float)) or abs(float(typed_v) - float(calc_v)) > TOL:
                errs.append(f"{g} {prefix}.{k} is {typed_v!r}, but live calculated value is {calc_v!r}")
        elif isinstance(calc_v, dict) and isinstance(typed_d.get(k), dict):
            errs.extend(_compare_numeric_dicts(typed_d[k], calc_v, f"{prefix}.{k}"))
    return errs


def reconcile_options_against_computed(options_data: dict, computed: dict) -> list[str]:
    """Verify every option's identified_floor AND scenario_or_breakeven figures match computed output."""
    g = "[Gate 19: calculated options]"
    errs: list[str] = []
    comp_parts = computed.get("parts") or {}
    if not comp_parts:
        return [f"{g} options_computed.json has no calculated parts"]
    for p in options_data.get("parts") or []:
        pid = p.get("part_id", "<unnamed>")
        if pid not in comp_parts:
            errs.append(f"{g} part '{pid}' missing from options_computed.json")
            continue
        for opt_name in ("keep", "narrow", "repeal"):
            opt = (p.get("options") or {}).get(opt_name) or {}
            copt = (comp_parts[pid] or {}).get(opt_name)
            if not isinstance(copt, dict):
                errs.append(f"{g} part '{pid}' option '{opt_name}' missing from options_computed.json")
                continue
            typed = opt.get("identified_floor_npv_7pct_b")
            calc = copt.get("identified_floor_npv_7pct_b")
            if not isinstance(calc, (int, float)):
                errs.append(f"{g} computed part[{pid}].{opt_name}.identified_floor_npv_7pct_b is missing or non-numeric")
            elif not isinstance(typed, (int, float)) or abs(float(typed) - float(calc)) > TOL:
                errs.append(
                    f"{g} part[{pid}].{opt_name}.identified_floor_npv_7pct_b is {typed}, "
                    f"but calculated value from model.py is {calc} (figures must be calculated, not typed)"
                )
            if isinstance(copt.get("scenario_or_breakeven"), dict):
                errs.extend(
                    _compare_numeric_dicts(
                        opt.get("scenario_or_breakeven") or {},
                        copt["scenario_or_breakeven"],
                        f"part[{pid}].{opt_name}.scenario_or_breakeven",
                    )
                )
            if not isinstance(copt.get("inputs_used"), list) or not copt["inputs_used"]:
                errs.append(f"{g} computed part[{pid}].{opt_name} must derive non-empty inputs_used")

    c_wsr = computed.get("whole_scheme_redesign")
    wsr = options_data.get("whole_scheme_redesign") or {}
    if not isinstance(c_wsr, dict):
        errs.append(f"{g} whole_scheme_redesign missing from options_computed.json")
    else:
        typed_w = wsr.get("identified_floor_npv_7pct_b")
        calc_w = c_wsr.get("identified_floor_npv_7pct_b")
        if not isinstance(calc_w, (int, float)):
            errs.append(f"{g} computed whole_scheme_redesign.identified_floor_npv_7pct_b is missing or non-numeric")
        elif not isinstance(typed_w, (int, float)) or abs(float(typed_w) - float(calc_w)) > TOL:
            errs.append(
                f"{g} whole_scheme_redesign.identified_floor_npv_7pct_b is {typed_w}, "
                f"but calculated value is {calc_w}"
            )
        if isinstance(c_wsr.get("scenario_or_breakeven"), dict):
            errs.extend(
                _compare_numeric_dicts(
                    wsr.get("scenario_or_breakeven") or {},
                    c_wsr["scenario_or_breakeven"],
                    "whole_scheme_redesign.scenario_or_breakeven",
                )
            )
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description="Compute options_computed.json from packages/<x>/model.py.")
    ap.add_argument("pkg_name")
    args = ap.parse_args()
    out = run_package_options(args.pkg_name, root=ROOT)
    out_path = ROOT / "packages" / args.pkg_name / "options_computed.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
