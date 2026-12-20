"""
Single Data-Entry Gate (`get`, `convention`, `assumption`, `derive`, `band_from_bounds`)
+ Whole-File AST Literal Ban & Refresh Guards (Run 1.9c)
========================================================================================
Numbers may enter a model module ONLY through three enforced categories:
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

from .band import Band

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_BARE_LITERALS = {0, 1, 0.0, 1.0, 1e9, 1000, 1000.0, 100, 100.0}
# Band(...) is intentionally EXCLUDED here — Band may only be constructed inside core/!
DATA_ENTRY_CALLS = {"get", "convention", "assumption", "range"}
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
    rel = abs(new_val - old_val) / abs(old_val)
    if rel > max_rel_change:
        raise ValueError(
            f"Refresh drift alert for '{label}': {old_val} -> {new_val} ({rel*100:.1f}% > {max_rel_change*100:.0f}%; stop and ask)"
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
    manifest_path = root / "sources" / "manifest.json"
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

    raw_path = root / src["local_path"]
    if not raw_path.exists():
        raise FileNotFoundError(f"Missing raw source file: {raw_path}")
    actual_sha = _sha256_file(raw_path)
    if actual_sha != src["sha256"]:
        raise ValueError(f"SHA-256 mismatch for '{source_id}': {actual_sha} != {src['sha256']}")

    ext_path = root / src["extracted_path"]
    if not ext_path.exists():
        raise FileNotFoundError(f"Missing extracted source file: {ext_path}")

    loc_type = location.get("type")
    quoted_text = ""
    if loc_type == "abs_csv_latest":
        rows = list(csv.DictReader(ext_path.read_text(encoding="utf-8").splitlines()))
        latest = sorted(rows, key=lambda r: r["TIME_PERIOD"])[-1]
        scale = float(location.get("scale", 1.0))
        val = float(latest["OBS_VALUE"]) * scale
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
        val = float(raw_cell.replace(",", "")) * scale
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
        val = float(m.group(grp).replace(",", "")) * scale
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
) -> Band:
    """
    Declare a genuine banded judgement when no public primary source exists.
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
    return Band(
        low=float(low),
        central=float(central),
        high=float(high),
        unit=unit,
        provenance=prov,
    )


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
        cen = round((lo + hi) / 2.0, 6)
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
        lo = cen = hi = 1.0
        for b in inputs:
            lo *= b.low
            cen *= b.central
            hi *= b.high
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
        lo = a.low / b.high
        cen = a.central / b.central
        hi = a.high / b.low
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


def check_no_unwrapped_literals(src_text: str) -> list[str]:
    """
    Whole-file AST literal & Band-bypass ban for model modules:
    1. Rejects any direct `Band(...)` call outside `core/`.
    2. Rejects any numeric literal outside `get(...)`, `convention(...)`,
       `assumption(...)`, `range(...)`, `round(..., ndigits)`, subscript indices,
       `{0, 1}`, and unit scaling `{100, 1000, 1e9}`.
    """
    tree = ast.parse(src_text)
    exempt_ids: set[int] = set()
    violations: list[str] = []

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
            if node.value not in ALLOWED_BARE_LITERALS:
                violations.append(f"Line {node.lineno}: unwrapped numeric literal {node.value!r}")
    return violations
