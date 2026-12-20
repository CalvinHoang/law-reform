"""
Item-Level Clause Map (Bill <-> Model Bidirectional Verification, Run 1.9d)
=========================================================================
Parses the Bill's section 2 Commencement Table at the ITEM level (splitting
schedules whose items commence on different dates, e.g., Schedule 2 Items
11, 13-15 on 1 July 2027 vs. Schedule 2 Items 7-10, 12 on 1 January 2028)
and detects statutory preconditions such as IGA certification (Schedule 1).

Verifies bidirectional parity with the model's `mechanism_register`:
  - Every model mechanism must map to a parsed Bill clause_unit (schedule or
    schedule+items) and match its exact commencement date.
  - Every parsed Bill clause_unit must be mapped to at least one mechanism.
  - Any clause_unit with `requires_iga_certification=True` must declare an
    `iga_delay_assumption` in its mechanism entry.
  - If `default_use_of_funds == "tax_cut"`, the Bill must enact a tax-cut
    schedule; otherwise an orphan economic mechanism is flagged.
"""

from __future__ import annotations

import re
from pathlib import Path

MONTH_MAP = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}


def _parse_au_date(text: str) -> str | None:
    m = re.search(
        r"(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+(20\d{2})",
        text,
        re.I,
    )
    if not m:
        return None
    day = int(m.group(1))
    month = MONTH_MAP[m.group(2).lower()]
    year = int(m.group(3))
    return f"{year:04d}-{month:02d}-{day:02d}"


def _expand_item_list(spec: str) -> list[int]:
    """Expand '7-10, 12' or '11, 13-15' into sorted ints."""
    out: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = part.split("-", 1)
            out.extend(range(int(lo.strip()), int(hi.strip()) + 1))
        elif part.isdigit():
            out.append(int(part))
    return sorted(set(out))


def parse_bill_clauses(bill_path: Path) -> dict:
    """Parse Schedule headings and item-level commencement units from a Bill."""
    text = bill_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    schedules: dict[str, dict] = {}
    for idx, ln in enumerate(lines, 1):
        m = re.match(r"^##\s+(Schedule\s+(\d+))[—\-–]\s*(.+)$", ln.strip())
        if m:
            sch_key = f"Schedule {m.group(2)}"
            schedules[sch_key] = {
                "schedule": sch_key,
                "title": m.group(3).strip(),
                "heading_line": idx,
                "commencement_date": None,
            }

    # Parse section 2 Commencement table
    comm_block_lines: list[str] = []
    in_comm = False
    for ln in lines:
        if "Commencement information" in ln:
            in_comm = True
            continue
        if in_comm:
            if ln.strip().startswith("Note:") or ln.strip().startswith("(2)"):
                break
            comm_block_lines.append(ln)

    # Reconstruct logical rows preserving column 1 vs column 2
    logical_rows: list[tuple[str, str]] = []
    for ln in comm_block_lines:
        if "|" not in ln or re.match(r"^\s*-+\+", ln) or "Column 1" in ln:
            continue
        parts = [p.strip() for p in ln.split("|")]
        c1 = parts[0] if len(parts) > 0 else ""
        c2 = parts[1] if len(parts) > 1 else ""
        if re.match(r"^\d+\.\s+", c1):
            logical_rows.append((c1, c2))
        elif logical_rows:
            prev_c1, prev_c2 = logical_rows[-1]
            logical_rows[-1] = (f"{prev_c1} {c1}".strip(), f"{prev_c2} {c2}".strip())

    clause_units: dict[str, dict] = {}
    for c1, c2 in logical_rows:
        dt = _parse_au_date(c2)
        req_iga = bool(re.search(r"intergovernmental agreement|certification", c2, re.I))
        # Match either `Schedule N (Items X-Y, Z)` or `Schedule N`
        for m in re.finditer(r"Schedule\s+(\d+)(?:\s*\(Items?\s+([\d,\-\s]+)\))?", c1, re.I):
            sch_key = f"Schedule {m.group(1)}"
            if sch_key not in schedules:
                continue
            item_spec = m.group(2)
            if item_spec:
                items = _expand_item_list(item_spec)
                unit_key = f"{sch_key} (Items {item_spec.strip()})"
            else:
                items = None
                unit_key = sch_key
            clause_units[unit_key] = {
                "clause_unit": unit_key,
                "schedule": sch_key,
                "items": items,
                "commencement_date": dt,
                "requires_iga_certification": req_iga,
            }
            existing = schedules[sch_key]["commencement_date"]
            if dt and (existing is None or dt < existing):
                schedules[sch_key]["commencement_date"] = dt

    enacts_tax_cut = bool(
        re.search(r"Income Tax Rates Act|personal income tax.*reduction|tax[- ]cut schedule", text, re.I)
    )

    return {
        "bill_path": str(bill_path),
        "schedules": schedules,
        "clause_units": clause_units,
        "enacts_tax_cut": enacts_tax_cut,
    }


def verify_clause_map(
    bill_path: Path,
    mechanism_register: list[dict],
    *,
    default_use_of_funds: str = "debt_repayment",
) -> dict:
    """
    Verify bidirectional item-level Bill <-> Model clause map.
    """
    parsed = parse_bill_clauses(bill_path)
    bill_units = parsed["clause_units"]
    errors: list[str] = []

    mapped_units: set[str] = set()
    for mech in mechanism_register:
        mid = mech.get("id", "unknown")
        unit_key = mech.get("clause_unit") or mech.get("schedule")
        if unit_key not in bill_units:
            errors.append(f"Orphan model mechanism '{mid}': clause_unit {unit_key!r} not found in Bill")
            continue
        mapped_units.add(unit_key)
        bill_info = bill_units[unit_key]
        bill_dt = bill_info["commencement_date"]
        model_dt = mech.get("commencement_date")
        if bill_dt and model_dt != bill_dt:
            errors.append(
                f"Commencement mismatch for '{mid}' ({unit_key}): model={model_dt} != Bill={bill_dt}"
            )
        if bill_info["requires_iga_certification"] and not mech.get("iga_delay_assumption"):
            errors.append(
                f"Missing IGA delay assumption for '{mid}' ({unit_key}): Bill requires IGA certification"
            )

    for unit_key in sorted(bill_units):
        if unit_key not in mapped_units:
            errors.append(f"Orphan Bill clause unit '{unit_key}': not mapped to any model mechanism")

    if default_use_of_funds == "tax_cut" and not parsed["enacts_tax_cut"]:
        errors.append(
            "Orphan economic mechanism: default_use_of_funds='tax_cut' but Bill enacts no tax-cut schedule"
        )

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "parsed_clause_units": bill_units,
        "enacts_tax_cut": parsed["enacts_tax_cut"],
        "mapped_count": len(mapped_units),
    }
