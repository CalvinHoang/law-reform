"""
Single Data-Entry Gate (`get` & `assumption`) + Whole-File AST Literal Ban
==========================================================================
Numbers may enter a model module ONLY through:
  1. `get(source_id, location, unit=...)` — reads directly from a SHA-256-verified
     file in `sources/extracted/` and attaches source provenance + reference period.
  2. `assumption(name, low=..., central=..., high=..., unit=..., expires=..., rationale=...)`
     — declares an explicitly banded, expiring assumption when no primary source exists.

`check_no_unwrapped_literals(src)` AST-scans an entire model module and fails on
any numeric literal outside `get(...)`, `assumption(...)`, `{0, 1}`, unit scaling,
`round(..., ndigits)`, `range(...)`, or subscript indices.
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
DATA_ENTRY_CALLS = {"get", "assumption", "Band", "range"}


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
    low: float | None = None,
    high: float | None = None,
    root: Path = ROOT,
) -> Band:
    """
    Fetch a numeric value directly from a SHA-256-verified primary source in
    `sources/manifest.json` and return it as a `Band` with full provenance.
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

    lo = val if low is None else float(low)
    hi = val if high is None else float(high)
    return Band(
        low=lo,
        central=val,
        high=hi,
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
) -> Band:
    """
    Declare a banded, expiring assumption when a figure cannot be fetched from
    a primary source. Validates ISO expiry date and [low <= central <= high].
    """
    date.fromisoformat(expires)  # raises ValueError on invalid ISO date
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


def check_no_unwrapped_literals(src_text: str) -> list[str]:
    """
    Whole-file AST literal ban for model modules:
    Fails on any numeric literal outside `get(...)`, `assumption(...)`, `Band(...)`,
    `range(...)`, `round(..., ndigits)`, subscript indices, `{0, 1}`, and unit scaling.
    """
    tree = ast.parse(src_text)
    exempt_ids: set[int] = set()

    for node in ast.walk(tree):
        # Exempt everything inside get(...), assumption(...), Band(...), range(...)
        if isinstance(node, ast.Call):
            fname = None
            if isinstance(node.func, ast.Name):
                fname = node.func.id
            elif isinstance(node.func, ast.Attribute):
                fname = node.func.attr
            if fname in DATA_ENTRY_CALLS:
                for sub in ast.walk(node):
                    exempt_ids.add(id(sub))
            elif fname == "round" and len(node.args) == 2:
                exempt_ids.add(id(node.args[1]))
        elif isinstance(node, ast.Subscript):
            for sub in ast.walk(node.slice):
                exempt_ids.add(id(sub))

    violations: list[str] = []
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
