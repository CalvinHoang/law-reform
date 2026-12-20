"""
Single Data-Entry Gate (`get`, `convention`, `assumption`, `derive`, `band_from_bounds`)
+ Whole-File AST Literal Ban & Refresh Guards (Run 1.9c)
========================================================================================
Numbers may enter a model module ONLY through four enforced categories
(plus `derive` from them):
  1. `get(source_id, location, unit=...)` — reads a value directly from a SHA-256-verified
     primary source in `sources/manifest.json`. Enforces exact single-match locators and
     classification-standard checks. Cannot accept typed low/high bounds.
  2. `convention(name, source_id=..., location=..., unit=..., rationale=...)` — official
     methodological rules (e.g. OIA 3%/7%/10% and declining discount rates), sourced from
     hashed guidance documents.
  3. `assumption(name, low=..., central=..., high=..., unit=..., expires=..., rationale=...,
     no_source_reason=...)` — genuine judgements ONLY. Enforces:
       - strict `low < high` (no zero-width `low == high` bypass)
       - non-expired `expires >= as_of`
       - explicit `no_source_reason` explaining why no primary source exists
       - rejects "pending" / "pending source" placeholders unless naming a specific
         unpublished document.

  4. `policy(name, value=..., unit=..., enacted_by=..., rationale=...)` — a value the
     reform itself sets (threshold, rate, amount, fiscal rule). No band: the Bill fixes it.

`Band(...)` may ONLY be constructed inside `core/`. `check_no_unwrapped_literals`
scans every `scripts/*model*.py` and `packages/**/*.py` module and fails on any
direct `Band(...)` call or unwrapped numeric literal.
"""

from __future__ import annotations

import ast
import csv
import hashlib
import json
import re
from datetime import date
from pathlib import Path

from .band import Band, divide_bands, midpoint, multiply_bands, relative_drift, scale_raw

ROOT = Path(__file__).resolve().parents[1]
# Bare literals tolerated ONLY in legacy files, which the package gate names one by one
# (scripts/check_package.py LEGACY_LITERAL_FILES). Every other model module gets no blanket exemption (Run 4 item 4): 0 and 1 are allowed
# only in non-economic syntax (indexes, range(), round() digits, json indent, list.insert
# position, main()'s exit status), and unit scaling must use named constants such as
# core.blocks.AUD_PER_BILLION.
ALLOWED_BARE_LITERALS = {0, 1, 0.0, 1.0, 1e9, 1000, 1000.0, 100, 100.0}
# Band(...) is intentionally EXCLUDED here — Band may only be constructed inside core/!
DATA_ENTRY_CALLS = {"get", "convention", "assumption", "policy", "policy_date", "structural", "range"}
STRUCTURAL_VALUES = (0.0, 1.0)
PENDING_RE = re.compile(r"\b(pending|to be sourced|tbd|placeholder|unsourced)\b", re.I)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_refresh_drift(old_val: float, new_val: float, label: str, max_rel_change: float = 0.50) -> None:
    """Section G refresh guard: fail if a refreshed sourced value moves by > ±50%."""
    if old_val == 0:
        if new_val != 0:
            raise ValueError(f"Refresh drift alert for '{label}': 0 -> {new_val} (stop and ask)")
        return
    rel = relative_drift(old_val, new_val)
    if rel > max_rel_change:
        rel_pct = scale_raw(rel, 100.0)
        max_pct = scale_raw(max_rel_change, 100.0)
        raise ValueError(
            f"Refresh drift alert for '{label}': {old_val} -> {new_val} ({rel_pct:.1f}% > {max_pct:.0f}%; stop and ask)"
        )


def get(
    source_id: str,
    location: dict,
    *,
    unit: str,
    root: Path = ROOT,
) -> Band:
    """
    Fetch a numeric value directly from a SHA-256-verified primary source in
    `sources/manifest.json`. Enforces:
      - SHA-256 match on raw file
      - exact single-match locator for regex (unless `occurrence` index is explicit)
      - classification-standard match if `expected_classification` is specified
      - no typed low/high bounds (use `band_from_bounds` or `derive`).
    """
    manifest_path = root.joinpath("sources", "manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    src = next((s for s in manifest.get("sources", []) if s.get("id") == source_id), None)
    if src is None:
        raise KeyError(f"Unknown source_id '{source_id}' in {manifest_path}")

    expected_cls = location.get("expected_classification")
    if expected_cls is not None:
        actual_cls = src.get("classification_standard")
        if actual_cls != expected_cls:
            raise ValueError(
                f"Classification standard changed for '{source_id}': expected {expected_cls!r}, got {actual_cls!r} (stop and review concordance)"
            )

    raw_path = root.joinpath(src["local_path"])
    if not raw_path.exists():
        raise FileNotFoundError(f"Missing raw source file: {raw_path}")
    actual_sha = _sha256_file(raw_path)
    if actual_sha != src["sha256"]:
        raise ValueError(f"SHA-256 mismatch for '{source_id}': {actual_sha} != {src['sha256']}")

    ext_path = root.joinpath(src["extracted_path"])
    if not ext_path.exists():
        raise FileNotFoundError(f"Missing extracted source file: {ext_path}")

    loc_type = location.get("type")
    quoted_text = ""
    if loc_type == "abs_csv_latest":
        rows = list(csv.DictReader(ext_path.read_text(encoding="utf-8").splitlines()))
        latest = sorted(rows, key=lambda r: r["TIME_PERIOD"])[-1]
        scale = float(location.get("scale", 1.0))
        val = scale_raw(float(latest["OBS_VALUE"]), scale)
        quoted_text = f"{latest['TIME_PERIOD']}:{latest['OBS_VALUE']}"
    elif loc_type == "csv_cell":
        rows = list(csv.reader(ext_path.read_text(encoding="utf-8").splitlines()))
        row_idx = int(location["row"]) - 1  # 1-based row index in extracted CSV
        col_idx = int(location["col"]) - 1  # 1-based column index
        expected_label = location.get("row_contains")
        if row_idx < 0 or row_idx >= len(rows):
            raise ValueError(f"csv_cell row {row_idx+1} out of bounds in {ext_path}")
        row = rows[row_idx]
        if expected_label and expected_label not in " ".join(row):
            raise ValueError(
                f"csv_cell row {row_idx+1} in {ext_path} does not contain {expected_label!r}: {row[:4]!r}"
            )
        raw_cell = row[col_idx].strip()
        scale = float(location.get("scale", 1.0))
        val = scale_raw(float(raw_cell.replace(",", "")), scale)
        quoted_text = f"R{row_idx+1}C{col_idx+1}:{row[0].strip()}={raw_cell}"
    elif loc_type == "regex":
        txt = ext_path.read_text(encoding="utf-8", errors="ignore")
        matches = list(re.finditer(location["pattern"], txt))
        if not matches:
            raise ValueError(f"Pattern {location['pattern']!r} not found in {ext_path}")
        if "occurrence" in location:
            occ = int(location["occurrence"])
            if occ < 0 or occ >= len(matches):
                raise ValueError(f"Pattern occurrence {occ} out of range (found {len(matches)}) in {ext_path}")
            m = matches[occ]
        else:
            if len(matches) != 1:
                raise ValueError(
                    f"Ambiguous locator in '{source_id}': pattern matched {len(matches)} times (must match exactly once): {location['pattern']!r}"
                )
            m = matches[0]
        grp = int(location.get("group", 1))
        scale = float(location.get("scale", 1.0))
        val = scale_raw(float(m.group(grp).replace(",", "")), scale)
        quoted_text = m.group(0)
    else:
        raise ValueError(f"Unsupported location type: {loc_type!r}")

    return Band(
        low=val,
        central=val,
        high=val,
        unit=unit,
        provenance={
            "kind": "sourced",
            "source_id": source_id,
            "source_sha256": src["sha256"],
            "reference_period": src.get("reference_period", src.get("effective_date")),
            "location": location,
            "quoted_figure": quoted_text,
        },
    )


def convention(
    name: str,
    *,
    source_id: str,
    location: dict,
    unit: str,
    rationale: str,
    root: Path = ROOT,
) -> Band:
    """
    Declare an official methodological convention (e.g. OIA 3%/7%/10% real
    discount rates or declining long-run rates), verified from hashed guidance.
    """
    if not rationale or len(rationale.strip()) < 5:
        raise ValueError(f"Convention '{name}' requires a non-empty rationale")
    base = get(source_id, location, unit=unit, root=root)
    prov = dict(base.provenance)
    prov["kind"] = "convention"
    prov["name"] = name
    prov["rationale"] = rationale.strip()
    return Band(
        low=base.low,
        central=base.central,
        high=base.high,
        unit=unit,
        provenance=prov,
    )


def assumption(
    name: str,
    *,
    low: float,
    central: float,
    high: float,
    unit: str,
    expires: str,
    rationale: str,
    no_source_reason: str,
    source_class: str = "generic_prior",
    unpublished_document: str | None = None,
    changed_because: str | None = None,
    why_not_derived: str | None = None,
    as_of: date | None = None,
    neutral: float | None = None,
    no_neutral_reason: str | None = None,
) -> Band:
    """
    Declare a genuine banded judgement when no public primary source exists.
    `neutral` is the value that switches the assumed effect off (e.g. 0 for a cost-shift
    rate); a package reports its headline at that value when the assumption is material
    (Gate 18). Where no such value exists (the input is the scale of the effect itself,
    not an add-on), give `no_neutral_reason` instead.
    Enforces:
      - `low < high` strictly (no zero-width `low == high` bypass)
      - non-expired `expires >= as_of`
      - non-empty `rationale` AND `no_source_reason`
      - rejects 'pending' / 'placeholder' / 'unsourced' unless naming an
        explicit `unpublished_document`.
    """
    exp_date = date.fromisoformat(expires)
    today = as_of or date.today()
    if exp_date < today:
        raise ValueError(f"Expired assumption '{name}': expires={expires} < as_of={today.isoformat()}")
    if float(low) >= float(high):
        raise ValueError(
            f"Assumption '{name}' must have a non-zero uncertainty band (low < high), got low={low}, high={high}"
        )
    if not rationale or len(rationale.strip()) < 5:
        raise ValueError(f"Assumption '{name}' requires a non-empty rationale")
    if not no_source_reason or len(no_source_reason.strip()) < 10:
        raise ValueError(f"Assumption '{name}' requires a substantive no_source_reason (>= 10 chars)")
    combined = f"{rationale} {no_source_reason}"
    if PENDING_RE.search(combined) and not unpublished_document:
        raise ValueError(
            f"Assumption '{name}' contains a pending-source placeholder without an unpublished_document: {combined!r}"
        )
    prov = {
        "kind": "assumption",
        "name": name,
        "source_class": source_class,
        "expires": expires,
        "rationale": rationale.strip(),
        "no_source_reason": no_source_reason.strip(),
    }
    if unpublished_document:
        prov["unpublished_document"] = unpublished_document.strip()
    if changed_because:
        prov["changed_because"] = changed_because.strip()
    if why_not_derived:
        prov["why_not_derived"] = why_not_derived.strip()
    if neutral is not None and no_neutral_reason:
        raise ValueError(f"Assumption '{name}': give either `neutral` or `no_neutral_reason`, not both")
    if neutral is not None:
        prov["neutral"] = float(neutral)
    if no_neutral_reason:
        if len(no_neutral_reason.strip()) < 20:
            raise ValueError(f"Assumption '{name}' requires a substantive no_neutral_reason (>= 20 chars)")
        prov["no_neutral_reason"] = no_neutral_reason.strip()
    return Band(
        low=float(low),
        central=float(central),
        high=float(high),
        unit=unit,
        provenance=prov,
    )


def policy(
    name: str,
    *,
    value: float,
    unit: str,
    enacted_by: str,
    rationale: str,
) -> Band:
    """
    Declare a policy parameter: a value the reform itself sets (a threshold, rate, amount,
    date or fiscal rule), not an estimate of the world. It has no uncertainty band, because
    the Bill fixes it. `enacted_by` names where the package sets it (a Bill item, or the
    EM's fiscal rule), so the Bill text and the model read the same figure from config.
    """
    if not rationale or len(rationale.strip()) < 5:
        raise ValueError(f"Policy parameter '{name}' requires a non-empty rationale")
    if not enacted_by or len(enacted_by.strip()) < 5:
        raise ValueError(f"Policy parameter '{name}' must say where the package enacts it (enacted_by)")
    v = float(value)
    return Band(
        low=v,
        central=v,
        high=v,
        unit=unit,
        provenance={
            "kind": "policy",
            "name": name,
            "enacted_by": enacted_by.strip(),
            "rationale": rationale.strip(),
        },
    )


def policy_date(
    name: str,
    *,
    value: str,
    enacted_by: str,
    rationale: str,
) -> Band:
    """
    A date the reform itself sets or the package is costed at (commencement, costing date).
    `value` is an ISO date string; the Band carries its ordinal so it can sit in `inputs.policy`
    beside the numeric policy values, and the renderer's `date` format prints it back as a date.
    """
    d = date.fromisoformat(value)
    b = policy(name, value=d.toordinal(), unit="date_ordinal", enacted_by=enacted_by, rationale=rationale)
    b.provenance["iso_date"] = d.isoformat()
    return b


def structural(name: str, *, value: float, reason: str) -> Band:
    """
    An exact structural 0 or 1 (an identity element, an on/off switch, a full share), entered with
    a stated reason instead of being manufactured as `x - x` or `x / x`. Any other value must come
    through `get`, `convention`, `assumption` or `policy`.
    """
    v = float(value)
    if v not in STRUCTURAL_VALUES:
        raise ValueError(f"structural('{name}') accepts only 0 or 1, got {value!r}; enter other values with get/assumption/policy")
    if not reason or len(reason.strip()) < 20:
        raise ValueError(f"structural('{name}') needs a reason of at least 20 characters saying why the value is exactly {v:g}")
    return Band(low=v, central=v, high=v, unit="structural", provenance={"kind": "structural", "name": name, "reason": reason.strip()})


def band_from_bounds(
    low_band: Band,
    high_band: Band,
    *,
    unit: str,
    central_band: Band | None = None,
    cross_check_band: Band | None = None,
    formula: str = "midpoint_of_sourced_bounds",
) -> Band:
    """
    Combine sourced Bands into a range Band with full provenance.
    If `cross_check_band` is supplied, asserts `central_band.central == cross_check_band.central`.
    """
    lo = float(low_band.low)
    hi = float(high_band.high)
    if central_band is not None:
        cen = float(central_band.central)
        if cross_check_band is not None:
            if abs(cen - float(cross_check_band.central)) > 1e-6:
                raise ValueError(
                    f"Cross-check failed in band_from_bounds: central={cen} != cross_check={cross_check_band.central}"
                )
    else:
        cen = midpoint(lo, hi)
    prov: dict = {
        "kind": "derived",
        "formula": formula,
        "low_provenance": low_band.provenance,
        "high_provenance": high_band.provenance,
    }
    if central_band is not None:
        prov["central_provenance"] = central_band.provenance
    if cross_check_band is not None:
        prov["cross_check_provenance"] = cross_check_band.provenance
    return Band(low=lo, central=cen, high=hi, unit=unit, provenance=prov)


def derive(formula: str, inputs: list[Band], *, unit: str) -> Band:
    """Derive a new Band from existing Bands with recorded formula & provenance."""
    if not inputs:
        raise ValueError("derive() requires at least one Band input")
    if formula == "multiply":
        lo, cen, hi = multiply_bands(inputs)
    elif formula == "sum":
        lo = sum(b.low for b in inputs)
        cen = sum(b.central for b in inputs)
        hi = sum(b.high for b in inputs)
    elif formula == "subtract":
        if len(inputs) != 2:
            raise ValueError("subtract requires exactly 2 Band inputs")
        a, b = inputs
        lo = a.low - b.high
        cen = a.central - b.central
        hi = a.high - b.low
    elif formula == "divide":
        if len(inputs) != 2 or inputs[1].low <= 0:
            raise ValueError("divide requires 2 positive-denominator Bands")
        a, b = inputs
        lo, cen, hi = divide_bands(a, b)
    else:
        raise ValueError(f"Unsupported derive formula: {formula!r}")
    return Band(
        low=round(lo, 6),
        central=round(cen, 6),
        high=round(hi, 6),
        unit=unit,
        provenance={
            "kind": "derived",
            "formula": formula,
            "inputs": [b.provenance for b in inputs],
        },
    )


def check_no_unwrapped_literals(src_text: str, *, legacy: bool = False) -> list[str]:
    """
    Whole-file AST literal & Band-bypass ban for model modules:
    1. Rejects any direct `Band(...)` call outside `core/`.
    2. Rejects any numeric literal outside `get(...)`, `convention(...)`,
       `assumption(...)` and non-economic syntax: `range(...)`, `round(..., ndigits)`,
       `json.dumps(indent=...)`, `enumerate(start=...)`, subscript indices,
       `list.insert(position, ...)`, and a literal exit status returned by `main()`.
    3. Only when `legacy=True` (legacy files named by the package gate): additionally tolerates
       bare `{0, 1}` and unit scaling `{100, 1000, 1e9}` anywhere.
    """
    tree = ast.parse(src_text)
    exempt_ids: set[int] = set()
    violations: list[str] = []
    allowed_bare = ALLOWED_BARE_LITERALS if legacy else set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fname = None
            if isinstance(node.func, ast.Name):
                fname = node.func.id
            elif isinstance(node.func, ast.Attribute):
                fname = node.func.attr
            if fname == "Band":
                violations.append(
                    f"Line {node.lineno}: direct Band(...) construction forbidden outside core/ (use get/convention/assumption/derive)"
                )
            elif fname in DATA_ENTRY_CALLS:
                for sub in ast.walk(node):
                    exempt_ids.add(id(sub))
            elif fname == "round" and len(node.args) == 2:
                exempt_ids.add(id(node.args[1]))
            elif fname == "dumps":
                for kw in node.keywords:
                    if kw.arg == "indent":
                        exempt_ids.add(id(kw.value))
            elif fname == "enumerate":
                for kw in node.keywords:
                    if kw.arg == "start":
                        exempt_ids.add(id(kw.value))
            elif fname == "insert" and isinstance(node.func, ast.Attribute) and node.args:
                exempt_ids.add(id(node.args[0]))
        elif isinstance(node, ast.Subscript):
            for sub in ast.walk(node.slice):
                exempt_ids.add(id(sub))
        elif isinstance(node, ast.FunctionDef) and node.name == "main":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return) and isinstance(sub.value, ast.Constant) and isinstance(sub.value.value, int):
                    exempt_ids.add(id(sub.value))

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool)
        ):
            if id(node) in exempt_ids:
                continue
            if node.value not in allowed_bare:
                violations.append(f"Line {node.lineno}: unwrapped numeric literal {node.value!r}")
    return violations


def check_template_hygiene(src_text: str) -> list[str]:
    """
    AST hygiene guard for mechanism templates (`core/templates/*.py`):
    1. Bans hardcoded `True`/`False` literals for closure keys (`fiscal_closure_ok`,
       `resource_closure_ok`, `output_closure_ok`) and hardcoded `0.0` literals for
       residual keys (`residual_b`, `interaction_residual_gni_b`).
    2. Bans `max(0, ...)` / `max(0.0, ...)` clamps on saving/cost flows.
    3. Bans bare numeric literals in model logic outside allowed constants
       (`0, 1, 2, 0.5, 1e-6, 1e-12, 100, 1000, 1e9`), `DATA_ENTRY_CALLS`,
       `OIA_DECLINING_SCHEDULE`, `CORE_DISCOUNT_RATES`, `CORE_HORIZON_YEARS`,
       `round(..., ndigits)`, `range(...)`, and subscript indices.
    """
    tree = ast.parse(src_text)
    violations: list[str] = []
    closure_keys = {"fiscal_closure_ok", "resource_closure_ok", "output_closure_ok"}
    residual_keys = {"residual_b", "interaction_residual_gni_b"}
    allowed_template_literals = ALLOWED_BARE_LITERALS | {2, 2.0, 0.5, 1e-6, 1e-12, 10}
    exempt_ids: set[int] = set()

    for node in ast.walk(tree):
        # 1. Check hardcoded closure booleans & residual 0.0 in dict literals
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    if k.value in closure_keys and isinstance(v, ast.Constant) and isinstance(v.value, bool):
                        violations.append(
                            f"Line {v.lineno}: hardcoded boolean {v.value!r} for closure key '{k.value}' (must be computed)"
                        )
                    if k.value in residual_keys and isinstance(v, ast.Constant) and v.value in (0, 0.0):
                        violations.append(
                            f"Line {v.lineno}: hardcoded zero for residual key '{k.value}' (must be computed)"
                        )
        # 2. Check max(0, ...) / max(0.0, ...) clamps
        if isinstance(node, ast.Call):
            fname = node.func.id if isinstance(node.func, ast.Name) else (
                node.func.attr if isinstance(node.func, ast.Attribute) else None
            )
            if fname == "max" and len(node.args) >= 2:
                if any(
                    isinstance(a, ast.Constant) and isinstance(a.value, (int, float)) and not isinstance(a.value, bool) and a.value == 0
                    for a in node.args
                ):
                    violations.append(
                        f"Line {node.lineno}: undeclared max(0, ...) clamp forbidden in template code"
                    )
            if fname in DATA_ENTRY_CALLS:
                for sub in ast.walk(node):
                    exempt_ids.add(id(sub))
            elif fname == "round" and len(node.args) == 2:
                exempt_ids.add(id(node.args[1]))
            elif fname == "Random" and len(node.args) == 1:
                exempt_ids.add(id(node.args[0]))
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id in {"OIA_DECLINING_SCHEDULE", "CORE_DISCOUNT_RATES", "CORE_HORIZON_YEARS"}:
                    for sub in ast.walk(node.value):
                        exempt_ids.add(id(sub))
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name) and node.target.id in {"OIA_DECLINING_SCHEDULE", "CORE_DISCOUNT_RATES", "CORE_HORIZON_YEARS"}:
                if node.value is not None:
                    for sub in ast.walk(node.value):
                        exempt_ids.add(id(sub))
        elif isinstance(node, ast.Subscript):
            for sub in ast.walk(node.slice):
                exempt_ids.add(id(sub))

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool)
        ):
            if id(node) in exempt_ids:
                continue
            if node.value not in allowed_template_literals:
                violations.append(f"Line {node.lineno}: bare numeric literal {node.value!r} in template code")

    return violations
