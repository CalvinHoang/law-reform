"""Item-Level Clause Map (Bill <-> Model bidirectional verification) tests on a synthetic Bill."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.clause_map import parse_bill_clauses, verify_clause_map

SYNTHETIC_BILL = """# Example Amendment Bill 2030

## 2 Commencement

Commencement information

Column 1 | Column 2
1. Schedule 1 | 1 July 2031, but only if the Minister gives certification
               | that an intergovernmental agreement is in force
2. Schedule 2 (Items 1-3, 5) | 1 January 2031
3. Schedule 2 (Items 4, 6) | 1 July 2031
4. Schedule 3 | 1 January 2031

Note: this table relates only to the provisions of this Act as originally enacted.

## Schedule 1—Shared funding

## Schedule 2—Eligibility amendments

## Schedule 3—Administration
"""

REGISTER = [
    {"id": "m_sch1", "clause_unit": "Schedule 1", "commencement_date": "2031-07-01", "iga_delay_assumption": "12 months"},
    {"id": "m_sch2a", "clause_unit": "Schedule 2 (Items 1-3, 5)", "commencement_date": "2031-01-01"},
    {"id": "m_sch2b", "clause_unit": "Schedule 2 (Items 4, 6)", "commencement_date": "2031-07-01"},
    {"id": "m_sch3", "clause_unit": "Schedule 3", "commencement_date": "2031-01-01"},
]


@pytest.fixture()
def bill_path(tmp_path: Path) -> Path:
    p = tmp_path / "bill.md"
    p.write_text(SYNTHETIC_BILL, encoding="utf-8")
    return p


def test_bill_parses_item_level_commencements_and_iga_condition(bill_path):
    parsed = parse_bill_clauses(bill_path)
    units = parsed["clause_units"]
    assert set(units) == {"Schedule 1", "Schedule 2 (Items 1-3, 5)", "Schedule 2 (Items 4, 6)", "Schedule 3"}
    assert units["Schedule 1"]["commencement_date"] == "2031-07-01"
    assert units["Schedule 1"]["requires_iga_certification"] is True
    assert units["Schedule 2 (Items 1-3, 5)"]["items"] == [1, 2, 3, 5]
    assert units["Schedule 2 (Items 4, 6)"]["items"] == [4, 6]
    assert units["Schedule 2 (Items 4, 6)"]["commencement_date"] == "2031-07-01"
    assert units["Schedule 3"]["requires_iga_certification"] is False
    assert parsed["schedules"]["Schedule 2"]["commencement_date"] == "2031-01-01"
    assert parsed["enacts_tax_cut"] is False


def test_clause_map_passes_under_debt_default_and_flags_tax_cut(bill_path):
    ok_res = verify_clause_map(bill_path, REGISTER, default_use_of_funds="debt_repayment")
    assert ok_res["ok"], ok_res["errors"]
    tc_res = verify_clause_map(bill_path, REGISTER, default_use_of_funds="tax_cut")
    assert not tc_res["ok"]
    assert any("enacts no tax-cut schedule" in e for e in tc_res["errors"])


def test_clause_map_catches_orphans_item_mismatch_and_missing_iga_delay(bill_path):
    missing = [m for m in REGISTER if m["clause_unit"] != "Schedule 2 (Items 4, 6)"]
    res_missing = verify_clause_map(bill_path, missing)
    assert not res_missing["ok"]
    assert any("Orphan Bill clause unit 'Schedule 2 (Items 4, 6)'" in e for e in res_missing["errors"])

    bad_dt = [dict(m, commencement_date="2031-01-01") if m["id"] == "m_sch2b" else m for m in REGISTER]
    res_dt = verify_clause_map(bill_path, bad_dt)
    assert not res_dt["ok"]
    assert any("Commencement mismatch" in e for e in res_dt["errors"])

    no_iga = [{k: v for k, v in m.items() if k != "iga_delay_assumption"} for m in REGISTER]
    res_iga = verify_clause_map(bill_path, no_iga)
    assert not res_iga["ok"]
    assert any("Missing IGA delay assumption" in e for e in res_iga["errors"])

    orphan_mech = REGISTER + [{"id": "m_ghost", "clause_unit": "Schedule 9", "commencement_date": "2031-01-01"}]
    res_orphan = verify_clause_map(bill_path, orphan_mech)
    assert any("Orphan model mechanism 'm_ghost'" in e for e in res_orphan["errors"])
