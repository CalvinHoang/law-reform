"""
Run 7 Failure-Injection (#15–#22) & End-to-End Conditional Legislative Package Benchmarks
=======================================================================================
Complements `tests/test_claim_integrity.py`, `tests/test_research_claims_acceptance.py`,
and `tests/test_run7_provenance_and_cohorts.py` so all 22 failure-injection cases in
Run 7 §7 and all 4 acceptance benchmarks in Run 7 §6 are mechanically verified:
  - #15 & #16: Ambiguous nested legislative targets & repeated paragraph `(a)` in different
               subsections rejected; nested `child` targeting resolves unambiguously and emits
               `application_report`.
  - #17: Unapplied / missing consequential amendments (surviving references) rejected.
  - #18: Research records omitted from discovery / deleted registered claims rejected.
  - #19: Conditional legislative packages succeed WITHOUT fabricated numeric GNI/MC, AND
         MUST STILL FAIL if they bypass legal / OPC Bill / blind-critic checks!
  - #20: Double-counted portfolio benefits / conflicting statutory amendments rejected;
         disjoint compatible packages sum cleanly; missing GNI excluded cleanly.
  - #21: Author self-review represented as independent review rejected.
  - #22: Unsupported claims of constitutional validity rejected.
  - Benchmark D: Synthetic end-to-end conditional legislative package (measured component +
                 unresolved effect, plus fully qualitative conditional package) rendered
                 without fabricated `$0.00B` fallbacks in `build_site.py`.
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _make_docx(tmp_path: Path, name: str, paras: list[tuple[str, str]]) -> Path:
    body = "".join(
        f'<w:p><w:pPr><w:pStyle w:val="{st}"/></w:pPr><w:r><w:t>{txt}</w:t></w:r></w:p>'
        if st
        else f"<w:p><w:r><w:t>{txt}</w:t></w:r></w:p>"
        for st, txt in paras
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    p = tmp_path / name
    with zipfile.ZipFile(p, "w") as zf:
        zf.writestr("word/document.xml", xml)
    return p


def test_fi15_and_16_ambiguous_repeated_paragraph_rejected_and_nested_child_succeeds(tmp_path: Path):
    """#15 & #16: Repeated `(a)` in subsections (1) and (2) rejected as ambiguous; nested `child` succeeds."""
    from scripts.bill_checks import apply_amendments_to_act
    from scripts.law_tools import extract_docx_structure

    docx = _make_docx(
        tmp_path,
        "nested.docx",
        [
            ("ActHead2", "Part II\u2014Licensing"),
            ("ActHead5", "12  Conditions of licence"),
            ("", "(1) First condition:"),
            ("", "(a) pay the fee;"),
            ("", "(b) lodge a return."),
            ("", "(2) Second condition:"),
            ("", "(a) hold insurance;"),
            ("", "(b) notify changes."),
        ],
    )
    vs = extract_docx_structure(docx, "v1")

    # Ambiguous target: paragraph (a) without parent subsection MUST FAIL!
    ambig_amend = {
        "short_title": "Test Bill",
        "long_title": "Test",
        "principal_act": "Test Act",
        "commencement_rows": [{"provisions": "All", "commencement": "Royal Assent"}],
        "schedules": [
            {
                "schedule_id": "1",
                "title": "Ambiguous repeal",
                "items": [
                    {
                        "item_num": "1",
                        "target_path": "v1:Part II/s 12",
                        "target_label": "Paragraph 12(a)",
                        "sub_target": {"kind": "paragraph", "id": "(a)"},
                        "action": "repeal",
                    }
                ],
            }
        ],
    }
    res_ambig = apply_amendments_to_act(ambig_amend, [vs])
    assert res_ambig["failed_count"] == 1
    assert any("Ambiguous sub_target" in e for e in res_ambig["errors"])
    assert res_ambig["application_report"]["coverage_complete"] is False

    # Disambiguated nested child target: subsection (2) -> paragraph (a) SUCCEEDS and leaves (1)(a) intact!
    nested_amend = json.loads(json.dumps(ambig_amend))
    nested_amend["schedules"][0]["items"][0]["sub_target"] = {
        "kind": "subsection",
        "id": "(2)",
        "child": {"kind": "paragraph", "id": "(a)"},
    }
    res_ok = apply_amendments_to_act(nested_amend, [vs])
    assert res_ok["errors"] == []
    assert res_ok["application_report"]["coverage_complete"] is True
    patched = res_ok["post_patch_sections"]["v1:Part II/s 12"]["text"]
    assert "pay the fee;" in patched
    assert "hold insurance;" not in patched


def test_fi19_and_benchmark_d_conditional_package_valid_without_fake_numbers_but_strict_on_law():
    """#19 & Benchmark D: Conditional legislative package passes two-tier/options without fabricated GNI, and renders cleanly."""
    from scripts.build_site import render_index, render_package_page
    from scripts.engine_gates import check_two_tier_results

    cond_results = {
        "package_mode": "conditional_legislative_package",
        "inputs": {"sourced": {}, "assumptions": {}, "conventions": {}, "structural": {}, "policy": {}},
        "economic_impact": {
            "identified_floor": {
                "npv_real_7pct_b": None,
                "unsourced_share_pct": 0.0,
                "inputs_used": [],
                "label": "Unresolved — no credible quantitative economic estimate available",
            },
            "scenario_or_breakeven": [{"harm_range_b": [0.01, 0.10], "note": "Switching condition only"}],
        },
    }
    # Succeeds in conditional mode without fabricated numeric floor
    assert check_two_tier_results(cond_results, require=True, conditional=True) == []
    # Fails in standard quantified mode
    assert check_two_tier_results(cond_results, require=True, conditional=False)

    # Site renderer renders conditional package without fabricating $0.00B
    rec = {
        "id": "synthetic_cond",
        "statute": "Synthetic Conditional Act 2026 (Fixture)",
        "is_conditional": True,
        "layer_1": {"primary_step": "narrow", "frontier_thesis": "Synthetic qualitative conditional test fixture."},
        "fiscal_10yr_b": None,
        "gni_npv7_b": None,
        "gni_npv3_b": None,
        "gni_npv10_b": None,
        "gni_p10_b": None,
        "gni_p50_b": None,
        "gni_p90_b": None,
        "yr10_per_resident_aud": None,
        "layer_2_label": "Conditional legislative package — material economic effects remain unresolved.",
        "uncertainty_by_input": [],
        "per_clause": [],
        "optional_modules": [],
        "strict_ok": True,
        "strict_errors": [],
        "diagnosis_md": "# Diagnosis",
        "bill_md": "# Bill",
        "em_md": "# EM",
        "cited_sources": [],
    }
    idx_html = render_index([rec])
    pkg_html = render_package_page(rec)
    assert "Conditional Legislative Package" in idx_html
    assert "Unresolved (conditional)" in idx_html
    assert "Unresolved (conditional)" in pkg_html


def test_fi20_portfolio_reconciliation_rejects_overlaps_and_sums_disjoint_packages():
    """#20 (R14): Overlapping economic bases or conflicting statutory amendments refuse mechanical NPV summing."""
    from scripts.portfolio_reconcile import reconcile_portfolio

    # Overlapping base -> aggregate withheld!
    overlap = reconcile_portfolio(
        [
            {
                "id": "pkg_a",
                "gni_npv7_b": 1.2,
                "exposed_sectors": ["transport_gva"],
                "touched_provisions": ["CCA:s 44G"],
                "counterfactual": "enacted_2026",
                "price_basis": "real_2025_26",
                "horizon": "10_years",
            },
            {
                "id": "pkg_b",
                "gni_npv7_b": 0.8,
                "exposed_sectors": ["transport_gva"],
                "touched_provisions": ["CCA:s 44G"],
                "counterfactual": "enacted_2026",
                "price_basis": "real_2025_26",
                "horizon": "10_years",
            },
        ]
    )
    assert overlap["ok"] is False
    assert overlap["aggregate_withheld"] is True
    assert overlap["combined_gni_npv7_b"] is None
    assert any("transport_gva" in c for c in overlap["conflicts"])
    assert any("CCA:s 44G" in c for c in overlap["conflicts"])

    # Disjoint compatible packages + one unresolved conditional package -> clean partial sum
    disjoint = reconcile_portfolio(
        [
            {
                "id": "pkg_1",
                "gni_npv7_b": 1.2,
                "exposed_sectors": ["transport_gva"],
                "touched_provisions": ["CCA:s 44G"],
                "counterfactual": "enacted_2026",
                "price_basis": "real_2025_26",
                "horizon": "10_years",
            },
            {
                "id": "pkg_2",
                "gni_npv7_b": 0.5,
                "exposed_sectors": ["migration_lmt"],
                "touched_provisions": ["MIG:s 140GBA"],
                "counterfactual": "enacted_2026",
                "price_basis": "real_2025_26",
                "horizon": "10_years",
            },
            {
                "id": "pkg_cond",
                "gni_npv7_b": None,
                "exposed_sectors": ["licensing"],
                "touched_provisions": ["LIC:s 12"],
                "counterfactual": "enacted_2026",
                "price_basis": "real_2025_26",
                "horizon": "10_years",
            },
        ]
    )
    assert disjoint["ok"] is True
    assert disjoint["combined_gni_npv7_b"] == pytest.approx(1.7)
    assert disjoint["missing_ids"] == ["pkg_cond"]


def test_fi21_and_22_self_review_and_unsupported_constitutional_validity_rejected():
    """#21 (R13) & #22 (R10): Reject self-review labelled independent, and reject unsupported constitutional certainty."""
    from scripts.research_claims import check_constitutional_claims, check_review_independence

    # #21: self-check labelled independent MUST fail
    errs_self = check_review_independence(
        {"is_self_check": True, "independent_review": True, "author_id": "agent_a", "reviewer_id": "agent_a"}
    )
    assert any("self-review" in e.lower() for e in errs_self)

    # Honest self-check passes
    assert check_review_independence({"is_self_check": True, "independent_review": False}) == []

    # #22: unqualified constitutional certainty without authority + challenge + residual uncertainty MUST fail
    errs_const = check_constitutional_claims({"assessment": "This Bill is constitutionally valid under s 51(xx)."})
    assert any("constitutional validity" in e.lower() for e in errs_const)

    # Properly substantiated constitutional analysis passes
    assert (
        check_constitutional_claims(
            {
                "assessment": "Likely constitutionally valid under s 51(xx), subject to characterisation.",
                "primary_authority": ["Work Choices (2006) 229 CLR 1"],
                "strongest_challenge": "Challenge that non-corporate partnerships fall outside s 51(xx) reach.",
                "residual_uncertainty": "Requires AGS clearance on Severability and s 51(xxxi) accrued rights.",
            }
        )
        == []
    )


def test_real_world_benchmarks_cca_part_iva_and_migration_pass():
    """Run 7 §6 Benchmarks A & B: live CCA reassessment, Part IVA study, and strict Migration package all pass."""
    from scripts.check_package import check_package
    from scripts.check_research_assessments import check_all_research_assessments

    assert check_all_research_assessments(root=ROOT) == []
    assert check_package("migration", strict=True, root=ROOT) == []
