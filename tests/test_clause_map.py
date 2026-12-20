"""Item-Level Clause Map (Bill <-> Model bidirectional verification) tests (Run 1.9d)."""

from __future__ import annotations

import json
from pathlib import Path

from core.clause_map import parse_bill_clauses, verify_clause_map

ROOT = Path(__file__).resolve().parents[1]
BILL_PATH = ROOT / "reforms" / "02_s3_sustainability_amendment_bill.md"


def test_ndis_v7_bill_parses_item_level_commencements_and_iga_condition():
    parsed = parse_bill_clauses(BILL_PATH)
    units = parsed["clause_units"]
    assert set(units.keys()) == {
        "Schedule 1",
        "Schedule 2 (Items 11, 13-15)",
        "Schedule 2 (Items 7-10, 12)",
        "Schedule 3",
        "Schedule 4",
        "Schedule 5",
        "Schedule 6",
    }
    assert units["Schedule 1"]["commencement_date"] == "2028-07-01"
    assert units["Schedule 1"]["requires_iga_certification"] is True
    assert units["Schedule 2 (Items 11, 13-15)"]["commencement_date"] == "2027-07-01"
    assert units["Schedule 2 (Items 11, 13-15)"]["items"] == [11, 13, 14, 15]
    assert units["Schedule 2 (Items 7-10, 12)"]["commencement_date"] == "2028-01-01"
    assert units["Schedule 2 (Items 7-10, 12)"]["items"] == [7, 8, 9, 10, 12]
    assert units["Schedule 3"]["commencement_date"] == "2028-01-01"
    assert units["Schedule 4"]["commencement_date"] == "2027-07-01"
    assert parsed["enacts_tax_cut"] is False


def test_clause_map_passes_under_debt_default_and_flags_tax_cut():
    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    reg = payload["mechanism_register"]

    ok_res = verify_clause_map(BILL_PATH, reg, default_use_of_funds="debt_repayment")
    assert ok_res["ok"], ok_res["errors"]

    tc_res = verify_clause_map(BILL_PATH, reg, default_use_of_funds="tax_cut")
    assert not tc_res["ok"]
    assert any("enacts no tax-cut schedule" in e for e in tc_res["errors"])


def test_clause_map_catches_orphans_item_mismatch_and_missing_iga_delay():
    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    reg = list(payload["mechanism_register"])

    # Missing Schedule 2 (Items 7-10, 12) -> orphan Bill clause unit
    missing = [m for m in reg if m["clause_unit"] != "Schedule 2 (Items 7-10, 12)"]
    res_missing = verify_clause_map(BILL_PATH, missing)
    assert not res_missing["ok"]
    assert any("Orphan Bill clause unit 'Schedule 2 (Items 7-10, 12)'" in e for e in res_missing["errors"])

    # Giving Schedule 2 (Items 7-10, 12) the July 2027 date -> commencement mismatch
    bad_dt = [
        dict(m, commencement_date="2027-07-01") if m["clause_unit"] == "Schedule 2 (Items 7-10, 12)" else m
        for m in reg
    ]
    res_dt = verify_clause_map(BILL_PATH, bad_dt)
    assert not res_dt["ok"]
    assert any("Commencement mismatch" in e for e in res_dt["errors"])

    # Removing Schedule 1 IGA delay assumption -> fails
    no_iga = [
        {k: v for k, v in m.items() if k != "iga_delay_assumption"} if m["clause_unit"] == "Schedule 1" else m
        for m in reg
    ]
    res_iga = verify_clause_map(BILL_PATH, no_iga)
    assert not res_iga["ok"]
    assert any("Missing IGA delay assumption" in e for e in res_iga["errors"])
