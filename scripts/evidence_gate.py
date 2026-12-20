"""
Evidence gate (`scripts/evidence_gate.py`)
==========================================
Gate 18  Material guesses are shown, not just labelled. Every unsourced `assumption` that
         carries more than MATERIAL_VARIANCE_PCT of the headline's one-at-a-time variance must
         either
           - declare `neutral` (the value that switches its effect off) AND appear in
             `economic_impact.neutral_cases` with the headline recomputed at that value
             (use `core/blocks/neutral_case.py`), or
           - declare `no_neutral_reason` (>= 20 chars) saying why no such value exists, e.g.
             the input is the scale of the effect itself rather than an add-on to it.
         A `why_not_derived` note alone no longer passes: it says why there is no source, but
         not how much of the result rests on the guess.

Run: python scripts/evidence_gate.py <package>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATERIAL_VARIANCE_PCT = 10.0
NEUTRAL_TOLERANCE = 1e-9
G18 = "[Gate 18: material guesses]"


def check_neutral_cases(results: dict) -> list[str]:
    """Return Gate 18 errors for a package's results payload."""
    errs: list[str] = []
    econ = results.get("economic_impact") or {}
    assumptions = (results.get("inputs") or {}).get("assumptions") or {}
    cases = {str(r.get("input")): r for r in econ.get("neutral_cases") or []}
    for row in econ.get("uncertainty_by_input") or []:
        if row.get("kind") != "assumption" or float(row.get("variance_share_pct", 0.0)) <= MATERIAL_VARIANCE_PCT:
            continue
        name = str(row.get("input"))
        prov = (assumptions.get(name) or {}).get("provenance") or {}
        share = row.get("variance_share_pct")
        if prov.get("no_neutral_reason"):
            if len(str(prov["no_neutral_reason"]).strip()) < 20:
                errs.append(f"{G18} '{name}' ({share}% of variance): no_neutral_reason is too short")
            continue
        if "neutral" not in prov:
            errs.append(
                f"{G18} '{name}' is an unsourced assumption carrying {share}% of headline variance: declare "
                "`neutral` and report the headline at it in economic_impact.neutral_cases, or give `no_neutral_reason`"
            )
            continue
        case = cases.get(name)
        if case is None:
            errs.append(f"{G18} '{name}' ({share}% of variance) declares neutral={prov['neutral']} but has no row in economic_impact.neutral_cases")
            continue
        if abs(float(case.get("neutral_value", float("nan"))) - float(prov["neutral"])) > NEUTRAL_TOLERANCE:
            errs.append(f"{G18} '{name}': neutral_cases row uses {case.get('neutral_value')}, assumption declares {prov['neutral']}")
        if not isinstance(case.get("neutral_npv_b"), (int, float)):
            errs.append(f"{G18} '{name}': neutral_cases row has no numeric neutral_npv_b")
    return errs


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("usage: python scripts/evidence_gate.py <package>")
        return 2
    res_path = ROOT / "packages" / args[0] / "results.json"
    errs = check_neutral_cases(json.loads(res_path.read_text(encoding="utf-8")))
    for e in errs:
        print(e)
    print("OK" if not errs else f"{len(errs)} error(s)")
    return 0 if not errs else 1


if __name__ == "__main__":
    raise SystemExit(main())
