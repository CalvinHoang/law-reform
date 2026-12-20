"""
Engine fixes from the blind NDIS review (`scripts/engine_gates.py`, `core.data_entry`)
=====================================================================================
Seeded failures for each loophole or missing check the review found:
  - x - x and x / x zeros and ones (Gate 1b) and the structural() entry that replaces them;
  - registered clause functions carrying a whole model (Gate 4b);
  - savings booked before commencement or in elapsed days (Gate 11);
  - opt-in additionality against booked Budget measures (Gate 12);
  - ideas that disappear without a recorded reason, and drops without a redesign (Gate 13).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from core.blocks.timeline import compute_in_force_path
from core.data_entry import check_no_unwrapped_literals, policy_date, structural
from scripts.engine_gates import (
    check_additionality,
    check_clause_funcs,
    check_idea_attrition,
    check_timeline,
    find_self_cancelling_derives,
)


# --- Gate 1b and structural() ---------------------------------------------------------
def test_self_cancelling_derives_are_found_through_aliases():
    src = (
        "zero_b = derive('subtract', [x, x], unit='b')\n"
        "y = x\n"
        "one = derive('divide', [x, y], unit='n')\n"
        "ok = derive('subtract', [a, b], unit='b')\n"
    )
    hits = find_self_cancelling_derives(src)
    assert len(hits) == 2 and "line 1" in hits[0] and "line 3" in hits[1]


def test_structural_accepts_only_zero_or_one_with_reason():
    b = structural("no_offset", value=0, reason="The schedule has no offsetting measure, so the offset is exactly zero.")
    assert b.central == 0.0 and b.provenance["kind"] == "structural"
    with pytest.raises(ValueError):
        structural("half", value=0.5, reason="A judgement that should be an assumption with a band.")
    with pytest.raises(ValueError):
        structural("no_offset", value=0, reason="zero")
    # The literal inside structural() is allowed by the literal ban, as for policy().
    assert check_no_unwrapped_literals("x = structural('n', value=0, reason='r' * 30)\n") == []


def test_policy_date_round_trips():
    b = policy_date("commencement_date", value="2027-07-01", enacted_by="Bill section 2", rationale="Start of a financial year")
    assert date.fromordinal(int(b.central)) == date(2027, 7, 1)
    assert b.provenance["iso_date"] == "2027-07-01"


# --- Gate 4b --------------------------------------------------------------------------
def test_registered_clause_function_limited_to_one_operation():
    ok = "def count(n, share):\n    return n * share\n"
    model = "def cash_model(n, share, price, meb):\n    return n * share * price * (1 + meb)\n"
    caller = "def helper(n, share):\n    return compute(n) * share\n"
    assert check_clause_funcs(ok, {"count"}) == []
    assert any("arithmetic operations" in e for e in check_clause_funcs(model, {"cash_model"}))
    assert any("calls other functions" in e for e in check_clause_funcs(caller, {"helper"}))


# --- Gate 11 --------------------------------------------------------------------------
def _results(series, commencement="2027-07-01", as_of="2026-12-20", timeline=True):
    def pol(iso):
        return {"central": float(date.fromisoformat(iso).toordinal()), "provenance": {"iso_date": iso}}

    r = {
        "inputs": {"policy": {"commencement_date": pol(commencement), "costing_date": pol(as_of)}},
        "budget_impact": {"central": {"net_fiscal_nom_saving_b": series}},
    }
    if timeline:
        r["timeline"] = compute_in_force_path(
            as_of=date.fromisoformat(as_of), commencement=date.fromisoformat(commencement), horizon_years=len(series)
        )
    return r


def test_timeline_gate_passes_when_nothing_booked_before_commencement():
    assert check_timeline(_results([0.0, 1.0, 1.2])) == []


def test_timeline_gate_fails_on_saving_before_commencement():
    errs = check_timeline(_results([0.5, 1.0, 1.2]))
    assert any("2026-27, before commencement" in e for e in errs)


def test_timeline_gate_fails_on_commencement_in_the_past():
    errs = check_timeline(_results([0.5, 1.0], commencement="2026-07-01", timeline=False))
    assert any("before the costing date" in e for e in errs)


def test_timeline_gate_fails_when_timeline_missing():
    errs = check_timeline(_results([0.0, 1.0], timeline=False))
    assert any("timeline is missing" in e for e in errs)


# --- Gate 12 --------------------------------------------------------------------------
BUDGET_TEXT = "Budget Paper No. 2\nSecuring the scheme: plan growth moderated through new framework planning.\nOther measure.\n"


@pytest.fixture()
def budget_root(tmp_path: Path) -> Path:
    (tmp_path / "sources" / "extracted").mkdir(parents=True)
    (tmp_path / "sources" / "extracted" / "bp2.txt").write_text(BUDGET_TEXT, encoding="utf-8")
    (tmp_path / "sources" / "manifest.json").write_text(
        json.dumps(
            {
                "sources": [
                    {"id": "bp2", "title": "Budget 2099-00 Budget Paper No. 2", "extracted_path": "sources/extracted/bp2.txt"},
                    {"id": "abs", "title": "ABS Labour Force", "extracted_path": "sources/extracted/bp2.txt"},
                ]
            }
        ),
        encoding="utf-8",
    )
    return tmp_path


def _mech(**a):
    base = {
        "booked_sources": ["bp2"],
        "search_terms": ["framework planning", "plan growth"],
        "overlap": "partial",
        "netted_by": "booked_planning_saving_share",
        "reason": "Budget Paper No. 2 line 2 books slower plan growth from new framework planning; this schedule's saving is counted only above that path, netted by the booked share input.",
    }
    base.update(a)
    return {"id": "m1", "additionality": base}


RESULTS_WITH_INPUT = {"inputs": {"assumptions": {"booked_planning_saving_share": {}}}}


def test_additionality_partial_overlap_netted_passes(budget_root: Path):
    assert check_additionality([_mech()], RESULTS_WITH_INPUT, budget_root) == []


def test_additionality_missing_declaration_fails(budget_root: Path):
    assert any("no additionality declaration" in e for e in check_additionality([{"id": "m1"}], {}, budget_root))


def test_additionality_none_while_terms_hit_budget_fails(budget_root: Path):
    m = _mech(
        overlap="none",
        reason="Nothing in the Budget books a saving like this one, because the schedule works through a different channel from any measure announced so far.",
    )
    errs = check_additionality([m], RESULTS_WITH_INPUT, budget_root)
    assert any("says no overlap, but its terms appear in bp2 line 2" in e for e in errs)


def test_additionality_full_overlap_fails(budget_root: Path):
    assert any("fully booked" in e for e in check_additionality([_mech(overlap="full")], RESULTS_WITH_INPUT, budget_root))


def test_additionality_partial_without_netting_input_fails(budget_root: Path):
    errs = check_additionality([_mech(netted_by="nothing_here")], RESULTS_WITH_INPUT, budget_root)
    assert any("netted_by" in e for e in errs)


def test_additionality_non_budget_source_fails(budget_root: Path):
    errs = check_additionality([_mech(booked_sources=["abs"])], RESULTS_WITH_INPUT, budget_root)
    assert any("not a Budget" in e for e in errs)


# --- Gate 13 --------------------------------------------------------------------------
def _pkg(tmp_path: Path, cards: list[str], log: list[dict]) -> Path:
    pkg = tmp_path / "packages" / "demo"
    (pkg / "ideas").mkdir(parents=True)
    for c in cards:
        (pkg / "ideas" / f"{c}.json").write_text(json.dumps({"idea_id": c}), encoding="utf-8")
    (pkg / "gate_log.jsonl").write_text("".join(json.dumps(e) + "\n" for e in log), encoding="utf-8")
    return pkg


NOTE = "Failed additionality against the booked measure; tried a narrower cohort first."


def test_idea_attrition_complete_record_passes(tmp_path: Path):
    pkg = _pkg(
        tmp_path,
        ["a", "b"],
        [
            {"idea_id": "b", "resolution": "redesigned", "note": NOTE},
            {"idea_id": "b", "resolution": "dropped", "note": "Redesigned version still fully booked by the Budget measure, so dropped."},
        ],
    )
    errs, _ = check_idea_attrition(pkg, [{"id": "m1", "idea_ids": ["a"]}])
    assert errs == []


def test_idea_that_vanishes_fails(tmp_path: Path):
    pkg = _pkg(tmp_path, ["a", "b"], [])
    errs, _ = check_idea_attrition(pkg, [{"id": "m1", "idea_ids": ["a"]}])
    assert any("'b' vanished" in e for e in errs)


def test_drop_without_redesign_fails(tmp_path: Path):
    pkg = _pkg(tmp_path, ["a", "b"], [{"idea_id": "b", "resolution": "dropped", "note": NOTE}])
    errs, _ = check_idea_attrition(pkg, [{"id": "m1", "idea_ids": ["a"]}])
    assert any("without a logged redesign" in e for e in errs)


def test_no_explorer_run_needs_visible_reason(tmp_path: Path):
    pkg = tmp_path / "packages" / "demo"
    pkg.mkdir(parents=True)
    errs, warns = check_idea_attrition(pkg, [])
    assert errs and not warns
    (pkg / "exploration_status.json").write_text(
        json.dumps({"status": "pending_migration", "reason": "Rebuilt from an archived package that predates the explorer stage."}),
        encoding="utf-8",
    )
    errs, warns = check_idea_attrition(pkg, [])
    assert errs == [] and warns


# --- the real packages ----------------------------------------------------------------
def test_real_packages_pass_engine_gates():
    from scripts.check_package import ROOT, check_package, discover_non_legacy_packages

    for pkg in discover_non_legacy_packages(ROOT):
        errs = [e for e in check_package(pkg, root=ROOT) if any(g in e for g in ("Gate 1b", "Gate 4b", "Gate 11", "Gate 12", "Gate 13"))]
        assert errs == [], (pkg, errs)
