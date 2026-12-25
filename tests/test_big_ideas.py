"""
Big-ideas gates (`scripts/ambition.py`, Gates 14-17)
===================================================
Seeded failures for a workflow that steers toward small ideas: no map of where the money goes, levers
never considered, ideas dropped for lack of a source, ideas modelled far below their own sizing
with no explanation, a package that is tiny against program spend with no stated reason, and no
sized shortlist for review before drafting.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.ambition import LEVERS, check_ambition, render_shortlist

SOURCE_TEXT = (
    "Program Budget Statement\n"
    "Total program expenses 50,000 million in 2027-28.\n"
    "Residential care payments 12,500 million.\n"
    "Allied health services 6,000 million.\n"
    "Recipient growth 8.4 per cent a year.\n"
    "Measure: claim growth moderated through new eligibility assessment.\n"
)


def fig(line: int, q: str, scale: float, value: float) -> dict:
    return {"source_id": "pbs", "line": line, "quoted_figure": q, "scale": scale, "value_b": value}


def base_map() -> dict:
    return {
        "annual_spend": fig(2, "50,000", 0.001, 50.0),
        "drivers": [
            {"driver": "Residential care cost per recipient", "figure": fig(3, "12,500", 0.001, 12.5)},
            {"driver": "Allied health price times volume", "figure": fig(4, "6,000", 0.001, 6.0)},
            {"driver": "Recipient number growth rate", "figure": fig(5, "8.4", 1.0, 8.4)},
        ],
        "booked_measures": [{"source_id": "pbs", "line": 6, "description": "Claim growth moderated through new eligibility assessment"}],
        "levers": {},
    }


def card(iid: str, lever: str, gni_low=1.0, gni_high=4.0, b_low=10.0, b_high=40.0, substantiated: bool = True) -> dict:
    out = {
        "idea_id": iid,
        "provision": "s 24",
        "mechanism": "A structural change to the program boundary.",
        "affected_population": "Affected program participants",
        "potential_scale": "large",
        "rough_gni_sign": "positive",
        "uncertainty_level": "medium",
        "biggest_uncertainty": "Take-up of the alternative",
        "evidence_needed": "Administrative take-up panel",
        "lever": lever,
    }
    if substantiated:
        out["estimate_basis"] = "substantiated"
        out["gni_low_b"] = gni_low
        out["gni_high_b"] = gni_high
        out["budget_low_b"] = b_low
        out["budget_high_b"] = b_high
    else:
        out["estimate_basis"] = "unquantified"
    return out


@pytest.fixture()
def pkg(tmp_path: Path) -> Path:
    (tmp_path / "sources" / "extracted").mkdir(parents=True)
    (tmp_path / "sources" / "extracted" / "pbs.txt").write_text(SOURCE_TEXT, encoding="utf-8")
    (tmp_path / "sources" / "manifest.json").write_text(
        json.dumps({"sources": [{"id": "pbs", "title": "Portfolio Budget Statements", "extracted_path": "sources/extracted/pbs.txt"}]}),
        encoding="utf-8",
    )
    p = tmp_path / "packages" / "demo"
    (p / "ideas").mkdir(parents=True)
    for i, lever in enumerate(LEVERS):
        (p / "ideas" / f"i{i}.json").write_text(json.dumps(card(f"i{i}", lever)), encoding="utf-8")
    (p / "gate_log.jsonl").write_text("", encoding="utf-8")
    (p / "cost_driver_map.json").write_text(json.dumps(base_map()), encoding="utf-8")
    (p / "shortlist.md").write_text(render_shortlist(p, root=tmp_path), encoding="utf-8")
    return p


MECHS = [{"id": "m0", "clause_unit": "Schedule 1", "idea_ids": ["i0"]}]
RESULTS = {
    "budget_impact": {"central": {"ten_year_net_nom_b": 60.0}},
    "per_clause": [{"clause_unit": "Schedule 1", "gni_npv_7pct_central_b": 2.0}],
}


def run(pkg: Path, mechs=MECHS, results=RESULTS):
    return check_ambition(pkg, mechs, results, root=pkg.parents[1])


def rewrite(pkg: Path, name: str, obj) -> None:
    (pkg / name).write_text(json.dumps(obj), encoding="utf-8")
    (pkg / "shortlist.md").write_text(render_shortlist(pkg, root=pkg.parents[1]), encoding="utf-8")


def test_complete_package_passes(pkg: Path):
    assert run(pkg) == ([], [])


def test_missing_cost_driver_map_fails(pkg: Path):
    (pkg / "cost_driver_map.json").unlink()
    errs, _ = run(pkg)
    assert any("cost_driver_map.json is missing" in e for e in errs)


def test_misquoted_spend_figure_fails(pkg: Path):
    m = base_map()
    m["annual_spend"] = fig(2, "50,000", 0.001, 80.0)
    rewrite(pkg, "cost_driver_map.json", m)
    assert any("value_b 80.0" in e for e in run(pkg)[0])
    m["annual_spend"] = fig(3, "50,000", 0.001, 50.0)
    rewrite(pkg, "cost_driver_map.json", m)
    assert any("is not on line 3" in e for e in run(pkg)[0])


def test_too_few_drivers_fails(pkg: Path):
    m = base_map()
    m["drivers"] = m["drivers"][:2]
    rewrite(pkg, "cost_driver_map.json", m)
    assert any("at least 3 cost drivers" in e for e in run(pkg)[0])


def test_uncovered_lever_fails_unless_reasoned(pkg: Path):
    (pkg / "ideas" / "i2.json").unlink()  # the growth_cap card
    rewrite(pkg, "cost_driver_map.json", base_map())
    assert any("covers 'growth_cap'" in e for e in run(pkg)[0])
    m = base_map()
    m["levers"] = {"growth_cap": {"not_applicable": "too hard"}}
    rewrite(pkg, "cost_driver_map.json", m)
    assert any("covers 'growth_cap'" in e for e in run(pkg)[0])
    m["levers"] = {
        "growth_cap": {
            "not_applicable": "The program is a fixed capped grant appropriated each year, so a statutory growth cap would "
            "add nothing to the cap that already binds through the annual appropriation."
        }
    }
    rewrite(pkg, "cost_driver_map.json", m)
    assert run(pkg)[0] == []


def test_card_without_lever_fails_and_unquantified_exploratory_card_passes(pkg: Path):
    # Retired requirement: speculative budget_low_b/gni_low_b are no longer required on unsourced exploration.
    # Preserved substantive protection: lever coverage is still required, and unquantified cards cannot smuggle numbers.
    c_no_lever = card("i0", "eligibility_boundary", substantiated=False)
    del c_no_lever["lever"]
    (pkg / "ideas" / "i0.json").write_text(json.dumps(c_no_lever), encoding="utf-8")
    rewrite(pkg, "cost_driver_map.json", base_map())
    errs = run(pkg)[0]
    assert any("'i0' has no lever" in e for e in errs)

    c_qual = card("i0", "eligibility_boundary", substantiated=False)
    (pkg / "ideas" / "i0.json").write_text(json.dumps(c_qual), encoding="utf-8")
    rewrite(pkg, "cost_driver_map.json", base_map())
    assert run(pkg)[0] == []

    # Speculative numbers on an unquantified card are rejected
    c_smuggled = dict(c_qual, gni_low_b=1.0, gni_high_b=5.0)
    (pkg / "ideas" / "i0.json").write_text(json.dumps(c_smuggled), encoding="utf-8")
    rewrite(pkg, "cost_driver_map.json", base_map())
    assert any("must not carry speculative numeric ranges" in e for e in run(pkg)[0])


def test_regulatory_law_uses_economic_constraints_not_agency_spend(tmp_path: Path):
    (tmp_path / "sources" / "extracted").mkdir(parents=True)
    (tmp_path / "sources" / "extracted" / "pbs.txt").write_text(SOURCE_TEXT, encoding="utf-8")
    (tmp_path / "sources" / "manifest.json").write_text(
        json.dumps({"sources": [{"id": "pbs", "title": "PBS", "extracted_path": "sources/extracted/pbs.txt"}]}),
        encoding="utf-8",
    )
    p = tmp_path / "packages" / "reg_demo"
    (p / "ideas").mkdir(parents=True)
    for i, lever in enumerate(LEVERS):
        (p / "ideas" / f"i{i}.json").write_text(json.dumps(card(f"i{i}", lever, substantiated=False)), encoding="utf-8")
    (p / "gate_log.jsonl").write_text("", encoding="utf-8")
    reg_map = {
        "law_kind": "regulatory",
        "economic_constraints": [
            {"constraint": "Mandatory pre-merger delay on zero-overlap deals", "affected_population_or_market": "Corporate acquirers", "mechanism": "Delays capital reallocation and consumes legal resources."},
            {"constraint": "Statutory wholesale price-cap overhang", "affected_population_or_market": "Upstream gas producers", "mechanism": "Increases sovereign risk premia and chills upstream CAPEX."},
            {"constraint": "State-authorised competition exemptions", "affected_population_or_market": "Regulated domestic markets", "mechanism": "Shields statutory monopolies from entry and price competition."},
        ],
        "booked_measures": [{"source_id": "pbs", "line": 6, "description": "Claim growth moderated through new eligibility assessment"}],
        "levers": {},
    }
    rewrite(p, "cost_driver_map.json", reg_map)
    mechs_structural = [{"id": "m0", "clause_unit": "Schedule 1", "idea_ids": ["i0"], "lever": "eligibility_boundary"}]
    assert check_ambition(p, mechs_structural, {"per_clause": [{"clause_unit": "Schedule 1", "gni_npv_7pct_central_b": None}]}, root=tmp_path)[0] == []

    # Setting annual_spend on a regulatory law is rejected (no agency-budget proxy)
    bad_map = dict(reg_map, annual_spend=fig(2, "50,000", 0.001, 50.0))
    rewrite(p, "cost_driver_map.json", bad_map)
    assert any("must not set annual_spend" in e for e in check_ambition(p, mechs_structural, {}, root=tmp_path)[0])

    # Red-tape-only mechanisms on a regulatory law require ambition_note
    rewrite(p, "cost_driver_map.json", reg_map)
    mechs_rt = [{"id": "m4", "clause_unit": "Schedule 1", "idea_ids": ["i4"], "lever": "red_tape"}]
    assert any("drafts only red_tape mechanisms" in e for e in check_ambition(p, mechs_rt, {}, root=tmp_path)[0])


def test_drop_for_lack_of_evidence_fails(pkg: Path):
    log = [
        {"idea_id": "i1", "resolution": "redesigned", "note": "Narrowed to new entrants only after the first sizing."},
        {"idea_id": "i1", "resolution": "dropped", "note": "No source quantifies the supply response, so dropped."},
    ]
    (pkg / "gate_log.jsonl").write_text("".join(json.dumps(e) + "\n" for e in log), encoding="utf-8")
    rewrite(pkg, "cost_driver_map.json", base_map())
    assert any("dropped for lack of evidence" in e for e in run(pkg)[0])


def test_mechanism_far_below_its_card_needs_fidelity_note(pkg: Path):
    res = {**RESULTS, "per_clause": [{"clause_unit": "Schedule 1", "gni_npv_7pct_central_b": 0.2}]}
    assert any("below its idea card's low end" in e for e in run(pkg, results=res)[0])
    note = (
        "The card sized the full boundary change, but the Budget already books the new eligibility assessment path, so only "
        "the part above that path is modelled here and the remainder is netted out as booked."
    )
    mechs = [{**MECHS[0], "fidelity_note": note}]
    assert run(pkg, mechs=mechs, results=res)[0] == []


def test_small_package_needs_ambition_note(pkg: Path):
    res = {**RESULTS, "budget_impact": {"central": {"ten_year_net_nom_b": 10.0}}}  # 2% of 500B
    assert any("2.0% of ten years of program spend" in e for e in run(pkg, results=res)[0])
    m = base_map()
    m["ambition_note"] = (
        "The larger boundary and pricing levers were sized and taken forward as separate schedules but each depends on "
        "a State agreement, so only the unconditional part is in the Budget line; the contingent part is shown separately."
    )
    rewrite(pkg, "cost_driver_map.json", m)
    assert run(pkg, results=res)[0] == []


def test_ambition_flag_uses_spend_not_the_objective(pkg: Path):
    # A big package passes without a note; the flag never caps or penalises it.
    res = {**RESULTS, "budget_impact": {"central": {"ten_year_net_nom_b": 200.0}}}
    assert run(pkg, results=res)[0] == []


def test_stale_shortlist_fails(pkg: Path):
    (pkg / "ideas" / "i0.json").write_text(json.dumps(card("i0", "eligibility_boundary", b_high=99.0)), encoding="utf-8")
    assert any("shortlist.md is missing or stale" in e for e in run(pkg)[0])


def test_shortlist_lists_every_lever_with_ranges(pkg: Path):
    text = render_shortlist(pkg, root=pkg.parents[1])
    for title in LEVERS.values():
        assert f"## {title}" in text
    assert "$10.0B to $40.0B" in text and "8.0%" in text  # 40B of a 500B ten-year spend


def test_package_without_explorer_run_is_skipped_visibly(tmp_path: Path):
    p = tmp_path / "packages" / "old"
    p.mkdir(parents=True)
    (p / "exploration_status.json").write_text(
        json.dumps({"status": "pending_migration", "reason": "Archived package rebuilt before the explorer stage existed."}),
        encoding="utf-8",
    )
    errs, warns = check_ambition(p, [], {}, root=tmp_path)
    assert errs == [] and warns and "skipped" in warns[0]


def test_real_packages_pass_ambition_gates():
    from scripts.check_package import ROOT, check_package, discover_non_legacy_packages

    for p in discover_non_legacy_packages(ROOT):
        errs = [e for e in check_package(p, root=ROOT) if any(f"Gate {g}" in e for g in (14, 15, 16, 17))]
        assert errs == [], (p, errs)
