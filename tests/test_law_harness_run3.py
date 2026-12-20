"""
Step 3 Law Harness & Package Gate Tests (`tests/test_law_harness_run3.py`)
==========================================================================
Tests:
  1. `scripts/law_tools.py`:
     - Synthetic two-section Act fixture (known sections and cross-references).
     - Real Act already hashed in `sources/` (`migration_act_1958_vol1.txt`).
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
    act_path = ROOT / "sources" / "extracted" / "migration_act_1958_vol1.txt"
    assert act_path.exists(), "Expected hashed Migration Act extracted text in sources/extracted/"
    txt = act_path.read_text(encoding="utf-8")
    secs = split_act_sections(txt)
    assert "29" in secs and "31" in secs and "65" in secs
    xref = build_xref_map(txt, ["29", "31", "65"])
    assert xref["missing_target_sections"] == []
    assert "73" in xref["cross_references_summary"]["31"]["referenced_in_sections"]
    assert len(xref["cross_references_summary"]["65"]["referenced_in_sections"]) >= 2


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
    (tmp_path / "sources" / "manifest.json").write_text(
        json.dumps(
            {
                "sources": [
                    {
                        "id": "demo_act_2026",
                        "local_path": "sources/raw/demo_act.txt",
                        "extracted_path": "sources/raw/demo_act.txt",
                        "sha256": digest,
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
        '    {"id": "m1", "recipe": "compliance_burden", "theory_codes": ["M7", "D3"], "sections": ["20"]},\n'
        "]\n",
        encoding="utf-8",
    )
    (pkg_dir / "model.py").write_text(
        '"""Clean model."""\n'
        "from core.templates.compliance_burden import run_compliance_burden\n"
        "def run_demo(cfg: dict) -> dict:\n"
        "    return run_compliance_burden(cfg)\n",
        encoding="utf-8",
    )
    (pkg_dir / "results.json").write_text(
        json.dumps(
            {
                "budget_impact": {"central": {"ten_year_net_nom_b": 0.0}},
                "economic_impact": {
                    "central": {"npv_real_7pct_b": 1.2},
                    "gni_npv_7pct_mc": {"p10": 0.8, "p50": 1.2, "central": 1.2, "p90": 1.6},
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
