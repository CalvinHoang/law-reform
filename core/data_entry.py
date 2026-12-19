"""
Single Data-Entry Gate (`get`, `assumption`, `derive`, `band_from_bounds`)
+ Whole-File AST Literal Ban (No Bypasses)
==========================================================================
Numbers may enter a model module ONLY through:
  1. `get(source_id, location, unit=...)` — reads a single value directly from
     a SHA-256-verified primary source. Cannot accept typed low/high bounds.
  2. `assumption(name, low=..., central=..., high=..., unit=..., expires=..., rationale=...)`
     — declares an explicitly banded, non-expired assumption. Raises ValueError
     if `expires < as_of`.
  3. `derive(formula, inputs, unit=...)` / `band_from_bounds(low_band, high_band, ...)`
     — constructs derived `Band` quantities strictly from existing `Band` inputs.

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
DATA_ENTRY_CALLS = {"get", "assumption", "range"}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def get(
    source_id: str,
    location: dict,
    *,
    unit: str,
    root: Path = ROOT,
) -> Band:
    """
    Fetch a numeric value directly from a SHA-256-verified primary source in
    `sources/manifest.json`. Cannot accept typed `low`/`high` bounds: a band
    around a sourced value must come from a second `get()` via `band_from_bounds`
    or from a named `assumption()` via `derive()`.
    """
    manifest_path = root / "sources" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    src = next((s for s in manifest.get("sources", []) if s.get("id") == source_id), None)
    if src is None:
        raise KeyError(f"Unknown source_id '{source_id}' in {manifest_path}")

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
    elif loc_type == "regex":
        txt = ext_path.read_text(encoding="utf-8", errors="ignore")
        m = re.search(location["pattern"], txt)
        if not m:
            raise ValueError(f"Pattern {location['pattern']!r} not found in {ext_path}")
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


def assumption(
    name: str,
    *,
    low: float,
    central: float,
    high: float,
    unit: str,
    expires: str,
    rationale: str,
    source_class: str = "generic_prior",
    as_of: date | None = None,
) -> Band:
    """
    Declare a banded, expiring assumption when a figure cannot be fetched from
    a primary source. Raises ValueError if expired (`expires < as_of`) or invalid.
    """
    exp_date = date.fromisoformat(expires)
    today = as_of or date.today()
    if exp_date < today:
        raise ValueError(f"Expired assumption '{name}': expires={expires} < as_of={today.isoformat()}")
    if not rationale or len(rationale.strip()) < 5:
        raise ValueError(f"Assumption '{name}' requires a non-empty rationale")
    return Band(
        low=float(low),
        central=float(central),
        high=float(high),
        unit=unit,
        provenance={
            "kind": "assumption",
            "name": name,
            "source_class": source_class,
            "expires": expires,
            "rationale": rationale.strip(),
        },
    )


def band_from_bounds(
    low_band: Band,
    high_band: Band,
    *,
    unit: str,
    central_band: Band | None = None,
    formula: str = "midpoint_of_sourced_bounds",
) -> Band:
    """Combine two sourced Bands into a range Band with full dual-source provenance."""
    lo = float(low_band.low)
    hi = float(high_band.high)
    cen = float(central_band.central) if central_band is not None else round((lo + hi) / 2.0, 6)
    return Band(
        low=lo,
        central=cen,
        high=hi,
        unit=unit,
        provenance={
            "kind": "derived",
            "formula": formula,
            "low_provenance": low_band.provenance,
            "high_provenance": high_band.provenance,
            **({"central_provenance": central_band.provenance} if central_band is not None else {}),
        },
    )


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
    2. Rejects any numeric literal outside `get(...)`, `assumption(...)`,
       `range(...)`, `round(..., ndigits)`, subscript indices, `{0, 1}`, and
       unit scaling `{100, 1000, 1e9}`.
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
                    f"Line {node.lineno}: direct Band(...) construction forbidden outside core/ (use get/assumption/derive)"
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
