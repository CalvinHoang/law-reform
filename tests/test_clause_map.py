"""Clause Map (Bill <-> Model bidirectional verification) tests (Run 1.9c Section H)."""

from __future__ import annotations

import json
from pathlib import Path

from core.clause_map import parse_bill_clauses, verify_clause_map

ROOT = Path(__file__).resolve().parents[1]
BILL_PATH = ROOT / "reforms" / "02_s3_sustainability_amendment_bill.md"


def test_ndis_v7_bill_parses_all_six_schedules_and_commencements():
    parsed = parse_bill_clauses(BILL_PATH)
    sch = parsed["schedules"]
    assert set(sch.keys()) == {"Schedule 1", "Schedule 2", "Schedule 3", "Schedule 4", "Schedule 5", "Schedule 6"}
    assert sch["Schedule 1"]["commencement_date"] == "2028-07-01"
    assert sch["Schedule 2"]["commencement_date"] == "2027-07-01"
    assert sch["Schedule 3"]["commencement_date"] == "2028-01-01"
    assert sch["Schedule 4"]["commencement_date"] == "2027-07-01"
    assert parsed["enacts_tax_cut"] is False


def test_clause_map_passes_under_debt_default_and_flags_tax_cut():
    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    reg = payload["mechanism_register"]

    ok_res = verify_clause_map(BILL_PATH, reg, default_use_of_funds="debt_repayment")
    assert ok_res["ok"], ok_res["errors"]

    # Tax-cut default must flag orphan tax-cut mechanism on frozen Bill
    tc_res = verify_clause_map(BILL_PATH, reg, default_use_of_funds="tax_cut")
    assert not tc_res["ok"]
    assert any("enacts no tax-cut schedule" in e for e in tc_res["errors"])


def test_clause_map_catches_orphans_and_commencement_mismatch():
    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    reg = list(payload["mechanism_register"])

    # Missing Schedule 1 -> orphan Bill schedule
    missing = [m for m in reg if m["schedule"] != "Schedule 1"]
    res_missing = verify_clause_map(BILL_PATH, missing)
    assert not res_missing["ok"]
    assert any("Orphan Bill schedule 'Schedule 1'" in e for e in res_missing["errors"])

    # Extra unknown Schedule 9 -> orphan model mechanism
    extra = reg + [{"id": "phantom", "schedule": "Schedule 9", "commencement_date": "2027-07-01"}]
    res_extra = verify_clause_map(BILL_PATH, extra)
    assert not res_extra["ok"]
    assert any("Orphan model mechanism 'phantom'" in e for e in res_extra["errors"])

    # Wrong commencement date -> mismatch
    bad_dt = [dict(m, commencement_date="2026-07-01") if m["schedule"] == "Schedule 4" else m for m in reg]
    res_dt = verify_clause_map(BILL_PATH, bad_dt)
    assert not res_dt["ok"]
    assert any("Commencement mismatch" in e for e in res_dt["errors"])
