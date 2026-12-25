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


SOURCED_INPUT_BUCKETS = ("sourced", "conventions", "structural", "policy")


def _check_option_inputs_used(
    inputs_used: object,
    label: str,
    results_inputs: dict | None,
    *,
    allow_empty: bool = False,
) -> list[str]:
    """Item 6: Enforce 0% unsourced rule on `inputs_used` for every option's floor."""
    g = "[Gate 19: calculated options]"
    if not isinstance(inputs_used, list) or (not inputs_used and not allow_empty):
        return [f"{g} computed {label} must derive non-empty inputs_used"]
    if not inputs_used or not results_inputs:
        return []
    allowed: set[str] = set()
    for b in SOURCED_INPUT_BUCKETS:
        allowed.update((results_inputs.get(b) or {}).keys())
    assumptions = results_inputs.get("assumptions") or {}
    errs: list[str] = []
    for name in inputs_used:
        if name in assumptions:
            errs.append(
                f"{g} {label}.inputs_used includes unsourced assumption '{name}'; "
                "option floors must be 0% unsourced"
            )
        elif name not in allowed:
            errs.append(
                f"{g} {label}.inputs_used references unknown input '{name}' "
                "(must exist in results.json inputs.sourced/conventions/structural/policy)"
            )
    if not errs:
        from scripts.research_claims import check_derived_provenance_lineage

        errs.extend(
            check_derived_provenance_lineage(
                results_inputs,
                declared_inputs_used=[str(x) for x in inputs_used],
                label=label,
                forbid_assumptions=True,
            )
        )
    return errs


def reconcile_options_against_computed(
    options_data: dict,
    computed: dict,
    *,
    results_inputs: dict | None = None,
    conditional: bool = False,
) -> list[str]:
    """Verify every option's identified_floor, scenario_or_breakeven, and 0%-unsourced inputs_used."""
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
            if conditional and calc is None and typed is None:
                pass
            elif not isinstance(calc, (int, float)):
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
            errs.extend(
                _check_option_inputs_used(
                    copt.get("inputs_used"),
                    f"part[{pid}].{opt_name}",
                    results_inputs,
                    allow_empty=conditional and calc is None,
                )
            )

    c_wsr = computed.get("whole_scheme_redesign")
    wsr = options_data.get("whole_scheme_redesign") or {}
    if not isinstance(c_wsr, dict):
        errs.append(f"{g} whole_scheme_redesign missing from options_computed.json")
    else:
        typed_w = wsr.get("identified_floor_npv_7pct_b")
        calc_w = c_wsr.get("identified_floor_npv_7pct_b")
        if conditional and calc_w is None and typed_w is None:
            pass
        elif not isinstance(calc_w, (int, float)):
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
        errs.extend(
            _check_option_inputs_used(
                c_wsr.get("inputs_used"),
                "whole_scheme_redesign",
                results_inputs,
                allow_empty=conditional and calc_w is None,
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
