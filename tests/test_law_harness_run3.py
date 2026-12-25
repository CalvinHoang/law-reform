"""
Step 3 Law Harness & Package Gate Tests (`tests/test_law_harness_run3.py`)
==========================================================================
Tests:
  1. `scripts/law_tools.py`:
     - Synthetic two-section Act fixture (known sections and cross-references).
     - Real Act already hashed in `sources/` (`ndis_act_2013_c30.txt`).
     - Seeded failures: missing section, dangling cross-reference, colliding amendment.
     - Local hash/ingest into `sources/manifest.json` and `create_package_skeleton`.
  2. `scripts/check_package.py`:
     - Clean synthetic package passes all 6 gates.
     - One seeded failure for EACH of the 6 gate conditions.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scripts.check_package import check_package
from scripts.law_tools import (
    audit_collisions,
    build_xref_map,
    create_package_skeleton,
    fetch_and_hash_source,
    split_act_sections,
)

ROOT = Path(__file__).resolve().parents[1]

SYNTHETIC_TWO_SECTION_ACT = (
    "Demo Reform Act 2026\n\n"
    "10  Definitions and eligibility\n"
    "In this Act, an eligible person means a resident aged 18 or over.\n\n"
    "20  Payment rate and review\n"
    "A person who satisfies section 10 receives the standard rate.\n"
)


# ============================================================================
# 1. LAW TOOLS TESTS (SYNTHETIC FIXTURE, REAL HASHED ACT, 3 SEEDED FAILURES)
# ============================================================================
def test_law_tools_synthetic_two_section_act():
    secs = split_act_sections(SYNTHETIC_TWO_SECTION_ACT)
    assert set(secs.keys()) == {"10", "20"}
    assert secs["10"]["heading"] == "Definitions and eligibility"
    assert secs["20"]["heading"] == "Payment rate and review"

    xref = build_xref_map(SYNTHETIC_TWO_SECTION_ACT, ["10", "20"])
    assert xref["missing_target_sections"] == []
    assert xref["dangling_references"] == []
    assert xref["cross_references_summary"]["10"]["referenced_in_sections"] == ["20"]
    assert xref["cross_references_summary"]["20"]["referenced_in_sections"] == []


def test_law_tools_on_real_hashed_act_in_sources():
    act_path = ROOT / "sources" / "extracted" / "ndis_act_2013_c30.txt"
    assert act_path.exists(), "Expected hashed NDIS Act extracted text in sources/extracted/"
    txt = act_path.read_text(encoding="utf-8")
    secs = split_act_sections(txt)
    assert "24" in secs and "34" in secs and "209" in secs
    xref = build_xref_map(txt, ["24", "34", "209"])
    assert xref["missing_target_sections"] == []
    assert "33" in xref["cross_references_summary"]["34"]["referenced_in_sections"]
    assert len(xref["cross_references_summary"]["209"]["referenced_in_sections"]) >= 2


def test_law_tools_seeded_failures_missing_dangling_and_collision():
    # Seeded failure 1: missing target section
    audit_missing = audit_collisions(SYNTHETIC_TWO_SECTION_ACT, ["10", "999"])
    assert audit_missing["has_missing_sections"] is True
    assert "999" in audit_missing["act_audit"]["missing_target_sections"]

    # Seeded failure 2: dangling cross-reference
    dangling_act = SYNTHETIC_TWO_SECTION_ACT + "See also subsection 888(2) for exemptions.\n"
    audit_dangling = audit_collisions(dangling_act, ["10", "20"])
    assert audit_dangling["has_dangling_references"] is True
    assert any(d["referenced_section"] == "888" for d in audit_dangling["act_audit"]["dangling_references"])

    # Seeded failure 3: uncommenced amendment that collides with target section 20
    colliding_amend = (
        "Schedule 1—Uncommenced amendments\n"
        "Part 1—Rate changes\n"
        "1  Subsection 20(1)\n"
        "Repeal subsection 20(1) and substitute a new rate.\n"
    )
    audit_coll = audit_collisions(SYNTHETIC_TWO_SECTION_ACT, ["10", "20"], [(colliding_amend, None)])
    assert audit_coll["has_collisions"] is True
    assert any(
        any(t["section"] == "20" for t in c["touched_sections"])
        for c in audit_coll["collisions"]
    )


CURRENCY = {
    "release_cadence": "as_amended",
    "reference_period": "2026-11-27",
    "next_expected_release": "2027-07-01",
    "max_age_months": 24,
}


def test_law_tools_fetch_local_hash_and_skeleton(tmp_path: Path):
    sample = tmp_path / "demo_act.txt"
    sample.write_text(SYNTHETIC_TWO_SECTION_ACT, encoding="utf-8")
    entry = fetch_and_hash_source(
        "demo_act_2026",
        title="Demo Reform Act 2026",
        register_id="C2026A99999",
        local_raw_path=sample,
        **CURRENCY,
        root=tmp_path,
    )
    assert entry["sha256"] == hashlib.sha256(sample.read_bytes()).hexdigest()
    assert (tmp_path / "sources" / "manifest.json").exists()

    skel = create_package_skeleton("demo_law", root=tmp_path)
    assert (skel / "clause_map.json").exists()
    assert (skel / "diagnosis.md").exists()
    assert (skel / "config.py").exists()
    assert (skel / "model.py").exists()


# ============================================================================
# 2. PACKAGE GATE TESTS (VALID SYNTHETIC PACKAGE + 6 SEEDED GATE FAILURES)
# ============================================================================
def _make_valid_synthetic_package(tmp_path: Path, pkg_name: str = "demo_pkg") -> Path:
    raw_file = tmp_path / "sources" / "raw" / "demo_act.txt"
    raw_file.parent.mkdir(parents=True, exist_ok=True)
    raw_file.write_text(SYNTHETIC_TWO_SECTION_ACT, encoding="utf-8")
    digest = hashlib.sha256(raw_file.read_bytes()).hexdigest()
    import io as _io
    import zipfile as _zf
    from scripts.critic_packet import build_critic_packet

    buf = _io.BytesIO()
    docx_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
        '<w:p><w:pPr><w:pStyle w:val="ActHead2"/></w:pPr><w:r><w:t>Part 1\u2014Core Regime</w:t></w:r></w:p>'
        '<w:p><w:pPr><w:pStyle w:val="ActHead5"/></w:pPr><w:r><w:t>10  Definitions</w:t></w:r></w:p>'
        '<w:p><w:r><w:t>Annual base is 10.0 billion dollars.</w:t></w:r></w:p>'
        '<w:p><w:pPr><w:pStyle w:val="ActHead5"/></w:pPr><w:r><w:t>20  Payment rate</w:t></w:r></w:p>'
        '<w:p><w:r><w:t>Sets the statutory rate.</w:t></w:r></w:p>'
        "</w:body></w:document>"
    )
    with _zf.ZipFile(buf, "w") as zf:
        zf.writestr("word/document.xml", docx_xml)
    raw_docx = tmp_path / "sources" / "raw" / "demo_act.docx"
    raw_docx.write_bytes(buf.getvalue())
    docx_digest = hashlib.sha256(raw_docx.read_bytes()).hexdigest()
    (tmp_path / "sources" / "raw" / "demo_act.txt").write_text(
        "Part 1\u2014Core Regime\n10  Definitions\nAnnual base is 10.0 billion dollars.\n20  Payment rate\nSets the statutory rate.\n",
        encoding="utf-8",
    )

    (tmp_path / "sources" / "manifest.json").write_text(
        json.dumps(
            {
                "sources": [
                    {
                        "id": "demo_act_2026",
                        "register_id": "C2026C99999",
                        "jurisdiction": "cth",
                        "volume_number": 0,
                        "total_volumes": 1,
                        "local_path": "sources/raw/demo_act.docx",
                        "extracted_path": "sources/raw/demo_act.txt",
                        "sha256": docx_digest,
                    }
                ]
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    pkg_dir = tmp_path / "packages" / pkg_name
    pkg_dir.mkdir(parents=True, exist_ok=True)
    (pkg_dir / "__init__.py").write_text("", encoding="utf-8")
    (pkg_dir / "clause_map.json").write_text(
        json.dumps(
            {
                "package": pkg_name,
                "sources": ["demo_act_2026"],
                "provisions": [
                    {"section": "10", "heading": "Definitions", "effect": "Defines eligibility"},
                    {"section": "20", "heading": "Payment rate", "effect": "Sets rate"},
                ],
                "external_dependency_audit": {
                    "coverage_status": "no_dependencies_found_within_coverage",
                    "searched_corpora": ["sources/manifest.json (synthetic test corpus)"],
                    "dependencies": [],
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (pkg_dir / "law_index.json").write_text(
        json.dumps(
            {
                "source_mode": "docx_word_styles",
                "act_name": "Demo Act 2026",
                "volume_count": 1,
                "structure": [{"kind": "Part", "id": "1", "path": "demo_act_2026:Part 1"}],
                "instruments": {"instruments": []},
                "not_selected_units": [],
                "gaps": [],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (pkg_dir / "diagnosis.md").write_text(
        "# Diagnosis — demo_pkg\n\n"
        "## Price theory\nM1/M2 wedge analysis.\n\n"
        "## Public finance\nM7 MEB and two-ledger separation.\n\n"
        "## Public choice\nD1 rent-seeking assessment.\n\n"
        "## Law & economics\nD3 touchpoints and Kaplow-Shavell check.\n",
        encoding="utf-8",
    )
    (pkg_dir / "config.py").write_text(
        '"""Clean config."""\n'
        "MECHANISMS = [\n"
        '    {"id": "m1", "part_id": "core_part", "recipe": "compliance_burden", "theory_codes": ["M7", "D3"], "sections": ["20"]},\n'
        "]\n",
        encoding="utf-8",
    )
    (pkg_dir / "model.py").write_text(
        '"""Clean model."""\n'
        "from core.templates.compliance_burden import run_compliance_burden\n"
        "from core.data_entry import policy\n"
        "def run_demo(cfg: dict) -> dict:\n"
        "    return run_compliance_burden(cfg)\n"
        "def evaluate_options(*, root=None) -> dict:\n"
        '    p_zero = policy("p_zero", value=0.0, unit="b", enacted_by="Schedule 1 Item 1", rationale="Status quo keep baseline zero").central\n'
        '    p_narrow = policy("p_narrow", value=0.6, unit="b", enacted_by="Schedule 1 Item 1", rationale="Narrowed compliance regime floor").central\n'
        '    p_repeal = policy("p_repeal", value=1.2, unit="b", enacted_by="Schedule 1 Item 1", rationale="Full repeal compliance floor").central\n'
        '    p_harm = policy("p_harm", value=0.05, unit="b", enacted_by="Schedule 1 Item 1", rationale="Bounded residual competition harm").central\n'
        "    return {\n"
        '        "parts": {\n'
        '            "core_part": {\n'
        '                "keep": {"identified_floor_npv_7pct_b": p_zero, "inputs_used": ["demo_rate"], "scenario_or_breakeven": {"harm_b": p_zero}},\n'
        '                "narrow": {"identified_floor_npv_7pct_b": p_narrow, "inputs_used": ["demo_rate"], "scenario_or_breakeven": {"harm_b": p_harm}},\n'
        '                "repeal": {"identified_floor_npv_7pct_b": p_repeal, "inputs_used": ["demo_rate"], "scenario_or_breakeven": {"harm_b": p_harm}},\n'
        "            }\n"
        "        },\n"
        '        "whole_scheme_redesign": {"identified_floor_npv_7pct_b": p_repeal, "inputs_used": ["demo_rate"], "scenario_or_breakeven": {"harm_b": p_harm}},\n'
        "    }\n",
        encoding="utf-8",
    )

    def _opt(floor_b: float, harm_b: float) -> dict:
        return {
            "what_it_costs": "Direct compliance hours and agency administration outlays.",
            "what_it_protects": "Core market integrity and baseline consumer protections.",
            "dynamic_effects": "Improves investment, entry, competition, and innovation incentives.",
            "durability": {
                "likelihood_to_last": "High because anchored in primary legislation.",
                "reversal_cost": "Moderate transition cost if reversed later.",
            },
            "identified_floor_npv_7pct_b": floor_b,
            "scenario_or_breakeven": {"harm_b": harm_b},
            "expected_growth_assessment": "Positive expected GNI per existing resident; GDP and productivity improve.",
        }

    (pkg_dir / "options.json").write_text(
        json.dumps(
            {
                "package": pkg_name,
                "regime_scope": {
                    "law_kind": "regulatory",
                    "primary_base": {
                        "label": "Annual base",
                        "source_id": "demo_act_2026",
                        "line": 3,
                        "quoted_figure": "10.0",
                        "scale": 1.0,
                        "value_b": 10.0,
                    },
                    "booked_measures": [],
                },
                "parts": [
                    {
                        "part_id": "core_part",
                        "index_parts": ["demo_act_2026:Part 1"],
                        "title": "Core Regime",
                        "sections": ["20"],
                        "options": {
                            "keep": _opt(0.0, 0.0),
                            "narrow": _opt(0.6, 0.05),
                            "repeal": _opt(1.2, 0.05),
                        },
                        "selected_option": "repeal",
                        "selection_reason": "Repeal delivers highest expected GNI per existing resident net of bounded harm.",
                    }
                ],
                "whole_scheme_redesign": {"title": "Clean-sheet redesign", "selected": False, **_opt(1.2, 0.05)},
                "package_coherence": {
                    "overlaps_checked": True,
                    "conflicts_checked": True,
                    "summary": "Checked all selected parts for overlaps and statutory conflicts.",
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (pkg_dir / "options_computed.json").write_text(
        json.dumps(
            {
                "parts": {
                    "core_part": {
                        "keep": {"identified_floor_npv_7pct_b": 0.0, "inputs_used": ["demo_rate"], "scenario_or_breakeven": {"harm_b": 0.0}},
                        "narrow": {"identified_floor_npv_7pct_b": 0.6, "inputs_used": ["demo_rate"], "scenario_or_breakeven": {"harm_b": 0.05}},
                        "repeal": {"identified_floor_npv_7pct_b": 1.2, "inputs_used": ["demo_rate"], "scenario_or_breakeven": {"harm_b": 0.05}},
                    }
                },
                "whole_scheme_redesign": {"identified_floor_npv_7pct_b": 1.2, "inputs_used": ["demo_rate"], "scenario_or_breakeven": {"harm_b": 0.05}},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (pkg_dir / "results.json").write_text(
        json.dumps(
            {
                "inputs": {
                    "sourced": {"demo_rate": {"central": 1.0, "provenance": {"kind": "sourced", "source_id": "demo_act_2026"}}},
                    "conventions": {},
                    "structural": {},
                    "policy": {},
                    "assumptions": {},
                },
                "budget_impact": {"central": {"ten_year_net_nom_b": 0.0}},
                "economic_impact": {
                    "central": {"npv_real_7pct_b": 1.2},
                    "gni_npv_7pct_mc": {"p10": 0.8, "p50": 1.2, "central": 1.2, "p90": 1.6},
                    "identified_floor": {
                        "npv_real_7pct_b": 1.2,
                        "unsourced_share_pct": 0.0,
                        "inputs_used": ["demo_rate"],
                    },
                    "scenario_or_breakeven": [{"part_id": "core_part", "harm_b": 0.05, "breakeven_wedge_pct": 0.0}],
                },
                "per_clause": [
                    {
                        "clause_unit": "Clause 1",
                        "sections": ["20"],
                        "gni_npv_7pct_central_b": 1.2,
                        "losers": [{"group": "Incumbent intermediaries", "class": "rent"}],
                    }
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    _, pkt_sha = build_critic_packet(pkg_dir)
    c_objs = [
        {"id": "C-1", "category": "leading_option", "target": "core_part", "objection": "Leading option must account for residual transition harm."},
        {"id": "C-2", "category": "status_quo", "target": "core_part", "objection": "Status quo lacks empirical evidence of net productivity gain."},
        {"id": "C-3", "category": "source_fit", "target": "core_part", "objection": "Verify demo_rate source matches the statutory scope."},
        {"id": "C-4", "category": "missed_bigger_reform", "target": "core_part", "objection": "Confirm whether whole-scheme redesign yields larger dynamic gains."},
    ]
    (pkg_dir / "critic_objections.json").write_text(
        json.dumps(
            {
                "critic_blind_to_author_argument": True,
                "packet_sha256": pkt_sha,
                "independent_ranking": {"core_part": ["narrow", "repeal", "keep"]},
                "objections": c_objs,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (pkg_dir / "author_responses.json").write_text(
        json.dumps(
            {
                "responses": [
                    {"id": o["id"], "author_action": "rebutted_with_evidence", "author_response": f"Answered {o['id']} with primary statutory and empirical evidence."}
                    for o in c_objs
                ]
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (pkg_dir / "critic_verdicts.json").write_text(
        json.dumps(
            {
                "packet_sha256": pkt_sha,
                "published_unresolved_ids": [],
                "verdicts": [
                    {"id": o["id"], "critic_verdict": "resolved", "critic_verdict_reason": f"Critic verified evidence for {o['id']}."}
                    for o in c_objs
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (pkg_dir / "amendments.json").write_text(
        json.dumps(
            {
                "short_title": "Demo Amendment Bill 2026",
                "long_title": "A Bill to amend the Demo Act 2026.",
                "principal_act": "Demo Act 2026",
                "schedules": [
                    {
                        "schedule_id": "1",
                        "title": "Repeal of section 20",
                        "part_id": "core_part",
                        "items": [
                            {
                                "item_num": "1",
                                "target_path": "demo_act_2026:Part 1/s 20",
                                "target_label": "Section 20",
                                "action": "repeal",
                            }
                        ],
                    }
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return pkg_dir


def test_check_package_valid_synthetic_package_passes(tmp_path: Path):
    _make_valid_synthetic_package(tmp_path)
    errs = check_package("demo_pkg", root=tmp_path)
    # This fixture stops before drafting (Gates 1-6 and 9 pass). Gate 10 (tests/test_bill_parts.py,
    # which covers a fully drafted package) must report that the Bill and EM are missing: an
    # undrafted package is not complete.
    # Gates 11-13 (tests/test_engine_fixes.py) likewise report what an undrafted, uncosted package
    # lacks: a commencement timeline, additionality declarations and an explorer record.
    later = ("Gate 10", "Gate 11", "Gate 12", "Gate 13", "Gate 14")
    assert [e for e in errs if not any(g in e for g in later)] == [], f"Valid synthetic package failed check_package: {errs}"
    assert any("Gate 10" in e and "bill.template.md" in e for e in errs), errs
    assert any("Gate 11" in e for e in errs) and any("Gate 12" in e for e in errs) and any("Gate 13" in e for e in errs), errs
    # Gates 14-17 (tests/test_big_ideas.py): no cost-driver map yet, so Gate 14 reports it.
    assert any("Gate 14" in e and "cost_driver_map.json" in e for e in errs), errs


def test_check_package_seeded_failure_1_unwrapped_literal(tmp_path: Path):
    pkg = _make_valid_synthetic_package(tmp_path)
    (pkg / "config.py").write_text(
        "MAGIC_RATE = 42.5\n"
        'MECHANISMS = [{"id": "m1", "recipe": "compliance_burden", "theory_codes": ["M7"], "sections": ["20"]}]\n',
        encoding="utf-8",
    )
    errs = check_package("demo_pkg", root=tmp_path)
    assert any("Gate 1" in e for e in errs), f"Gate 1 missed unwrapped literal: {errs}"


def test_check_package_seeded_failure_2_missing_or_invalid_theory_code(tmp_path: Path):
    pkg = _make_valid_synthetic_package(tmp_path)
    # 2a: missing theory code
    (pkg / "config.py").write_text(
        'MECHANISMS = [{"id": "m1", "recipe": "compliance_burden", "sections": ["20"]}]\n',
        encoding="utf-8",
    )
    errs_missing = check_package("demo_pkg", root=tmp_path)
    assert any("Gate 2" in e and "no theory code" in e for e in errs_missing)

    # 2b: unknown theory code not in theory_reference.md
    (pkg / "config.py").write_text(
        'MECHANISMS = [{"id": "m1", "recipe": "compliance_burden", "theory_codes": ["Z99"], "sections": ["20"]}]\n',
        encoding="utf-8",
    )
    errs_bad = check_package("demo_pkg", root=tmp_path)
    assert any("Gate 2" in e and "Z99" in e for e in errs_bad)


def test_check_package_seeded_failure_3_missing_diagnosis_lens(tmp_path: Path):
    pkg = _make_valid_synthetic_package(tmp_path)
    (pkg / "diagnosis.md").write_text(
        "# Diagnosis\n\n## Price theory\nOk.\n\n## Public finance\nOk.\n\n## Law & economics\nOk.\n",
        encoding="utf-8",
    )
    errs = check_package("demo_pkg", root=tmp_path)
    assert any("Gate 3" in e and "public_choice" in e for e in errs)


def test_check_package_seeded_failure_4_recipe_rule_violation(tmp_path: Path):
    pkg = _make_valid_synthetic_package(tmp_path)
    (pkg / "model.py").write_text(
        "def run_demo(x, y):\n    return x * y\n",
        encoding="utf-8",
    )
    errs = check_package("demo_pkg", root=tmp_path)
    assert any("Gate 4" in e for e in errs)


def test_check_package_seeded_failure_5_incomplete_results_file(tmp_path: Path):
    pkg = _make_valid_synthetic_package(tmp_path)
    res_path = pkg / "results.json"

    # Missing losers + missing ranges
    res_path.write_text(
        json.dumps(
            {
                "budget_impact": {"central": {"ten_year_net_nom_b": 0.0}},
                "economic_impact": {"central": {"npv_real_7pct_b": 1.2}},
                "per_clause": [{"clause_unit": "Clause 1", "sections": ["20"]}],
            }
        ),
        encoding="utf-8",
    )
    errs = check_package("demo_pkg", root=tmp_path)
    assert any("Gate 5" in e and "ranges" in e for e in errs)
    assert any("Gate 5" in e and "losers" in e for e in errs)


def test_check_package_seeded_failure_6_unhashed_source_and_uncited_section(tmp_path: Path):
    pkg = _make_valid_synthetic_package(tmp_path)
    # 6a: unhashed source
    cmap = json.loads((pkg / "clause_map.json").read_text(encoding="utf-8"))
    cmap["sources"].append("unhashed_secret_source")
    (pkg / "clause_map.json").write_text(json.dumps(cmap), encoding="utf-8")
    # 6b: section 999 cited in config but missing from clause_map.json
    (pkg / "config.py").write_text(
        'MECHANISMS = [{"id": "m1", "recipe": "compliance_burden", "theory_codes": ["M7"], "sections": ["999"]}]\n',
        encoding="utf-8",
    )
    errs = check_package("demo_pkg", root=tmp_path)
    assert any("Gate 6" in e and "unhashed_secret_source" in e for e in errs)
    assert any("Gate 6" in e and "999" in e for e in errs)


def test_law_tools_fetch_requires_update_mode_review_by_and_currency(tmp_path: Path):
    """Seeded failures: an ingested source cannot reach the manifest without a valid
    update_mode, a one_off source without a review_by date, or any source without the
    currency metadata that ingest_sources.py --check-currency requires."""
    sample = tmp_path / "demo_act.txt"
    sample.write_text(SYNTHETIC_TWO_SECTION_ACT, encoding="utf-8")
    with pytest.raises(ValueError):
        fetch_and_hash_source("demo_bad_mode", title="Demo", local_raw_path=sample, update_mode="sometimes", **CURRENCY, root=tmp_path)
    with pytest.raises(ValueError):
        fetch_and_hash_source("demo_one_off", title="Demo", local_raw_path=sample, update_mode="one_off", **CURRENCY, root=tmp_path)
    for missing in CURRENCY:
        partial = {k: v for k, v in CURRENCY.items() if k != missing}
        with pytest.raises(ValueError, match=missing):
            fetch_and_hash_source("demo_no_currency", title="Demo", local_raw_path=sample, **partial, root=tmp_path)
    entry = fetch_and_hash_source(
        "demo_one_off", title="Demo", local_raw_path=sample, update_mode="one_off", review_by="2028-01-01", **CURRENCY, root=tmp_path
    )
    assert entry["update_mode"] == "one_off" and entry["review_by"] == "2028-01-01"
    assert entry["max_age_months"] == 24 and entry["reference_period"] == "2026-11-27"
