"""
Clause Map (Bill <-> Model Bidirectional Verification, Run 1.9c Section H)
========================================================================
Parses commencement dates and operative schedule definitions directly from the
Exposure Draft Bill markdown and verifies bidirectional parity with the model's
mechanism register:
  - Every model mechanism must map to an operative clause/schedule in the Bill
    and match its parsed commencement date.
  - Every operative fiscal schedule in the Bill (Schedules 1-4) must map to a
    model mechanism.
  - If the model's default use of funds is `tax_cut`, the Bill must enact a
    tax-cut schedule; otherwise an orphan mechanism is flagged.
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


def parse_bill_clauses(bill_path: Path) -> dict:
    """Parse Schedule headings, commencement dates, and tax-cut presence from a Bill."""
    text = bill_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    # 1. Parse operative Schedule headings (Schedules 1..4)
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

    # 2. Parse Commencement table (section 2)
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

    # Reconstruct logical rows of the commencement table
    logical_rows: list[str] = []
    for ln in comm_block_lines:
        if re.match(r"^\s*\d+\.\s+", ln):
            logical_rows.append(ln.strip())
        elif logical_rows and "|" in ln and not re.match(r"^\s*-+\+", ln):
            logical_rows[-1] += " " + ln.strip()

    for row in logical_rows:
        cleaned = re.sub(r"\s*\|\s*", " ", row)
        dt = _parse_au_date(cleaned)
        if not dt:
            continue
        for sch_num in re.findall(r"Schedule\s+(\d+)", row):
            sch_key = f"Schedule {sch_num}"
            if sch_key in schedules:
                # Keep earliest commencement date if split across rows (e.g. Schedule 2)
                existing = schedules[sch_key]["commencement_date"]
                if existing is None or dt < existing:
                    schedules[sch_key]["commencement_date"] = dt

    enacts_tax_cut = bool(
        re.search(r"Income Tax Rates Act|personal income tax.*reduction|tax[- ]cut schedule", text, re.I)
    )

    return {
        "bill_path": str(bill_path),
        "schedules": schedules,
        "enacts_tax_cut": enacts_tax_cut,
    }


def verify_clause_map(
    bill_path: Path,
    mechanism_register: list[dict],
    *,
    default_use_of_funds: str = "debt_repayment",
) -> dict:
    """
    Verify bidirectional Bill <-> Model clause map.
    Returns `{"ok": bool, "errors": [...], "parsed_schedules": ..., "mapped_count": int}`.
    """
    parsed = parse_bill_clauses(bill_path)
    bill_schedules = parsed["schedules"]
    errors: list[str] = []

    mapped_schedules: set[str] = set()
    for mech in mechanism_register:
        mid = mech.get("id", "unknown")
        sch = mech.get("schedule")
        if sch not in bill_schedules:
            errors.append(f"Orphan model mechanism '{mid}': schedule {sch!r} not found in Bill")
            continue
        mapped_schedules.add(sch)
        bill_dt = bill_schedules[sch]["commencement_date"]
        model_dt = mech.get("commencement_date")
        if bill_dt and model_dt != bill_dt:
            errors.append(
                f"Commencement mismatch for '{mid}' ({sch}): model={model_dt} != Bill={bill_dt}"
            )

    for sch_key in sorted(bill_schedules):
        if sch_key not in mapped_schedules:
            errors.append(f"Orphan Bill schedule '{sch_key}': not mapped to any model mechanism")

    if default_use_of_funds == "tax_cut" and not parsed["enacts_tax_cut"]:
        errors.append(
            "Orphan economic mechanism: default_use_of_funds='tax_cut' but Bill enacts no tax-cut schedule"
        )

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "parsed_schedules": bill_schedules,
        "enacts_tax_cut": parsed["enacts_tax_cut"],
        "mapped_count": len(mapped_schedules),
    }
