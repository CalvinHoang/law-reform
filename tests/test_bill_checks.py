"""
Unit tests and real-law tests for Item B (`scripts/bill_checks.py` + `amendments.json`).
Covers:
  - Deterministic Bill generation (`render_bill_from_amendments`)
  - Exact full-path target resolution (Chapter 4/Part 2 NEVER merges with Chapter 3/Part 2)
  - Provision-scoped `omit` / `substitute` verbatim checks
  - Exact Part/Division -> section expansion (including 5+ letter CCA sections 51ABZZA..51ABZZU)
  - Leftover-reference detection across volumes (only excused when exact path amended/repealed or reasoned exception)
  - Subordinate instrument derivation directly from `amendments.json` + general-power code flagging (s 172)
  - Zero loaded `.docx` volumes fails instead of skipping
  - Real CCA Vol 1 + Vol 2 `.docx` test (re-entering Part IVA repeal as structured `amendments.json`)
"""

from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.bill_checks import (  # noqa: E402
    check_amendments_against_act,
    check_bill_integrity,
    check_instrument_disclosures,
    expand_amendments,
    render_bill_from_amendments,
)
from scripts.law_tools import extract_docx_structure  # noqa: E402


def _make_styled_docx(tmp_path: Path, name: str, paras: list[tuple[str, str]]) -> Path:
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


def test_full_path_repeal_does_not_merge_duplicate_part_numbers(tmp_path: Path):
    """Repealing Chapter 4/Part 2 must NOT repeal Chapter 3/Part 2!"""
    docx = _make_styled_docx(
        tmp_path,
        "ndis_like.docx",
        [
            ("ActHead1", "Chapter 3\u2014Participants"),
            ("ActHead2", "Part 2\u2014Plans"),
            ("ActHead5", "33  Matters in participant plans"),
            ("", "Plan rules."),
            ("ActHead1", "Chapter 4\u2014Administration"),
            ("ActHead2", "Part 2\u2014Privacy"),
            ("ActHead5", "60  Protection of information"),
            ("", "Privacy rules."),
        ],
    )
    vs = extract_docx_structure(docx, volume_id="vol1")
    amend = {
        "short_title": "Test Bill 2026",
        "long_title": "A Bill to amend Test Act.",
        "principal_act": "Test Act",
        "schedules": [
            {
                "schedule_id": "1",
                "title": "Repeal Chapter 4 Part 2",
                "items": [
                    {
                        "item_num": "1",
                        "target_path": "vol1:Chapter 4/Part 2",
                        "target_label": "Part 2 of Chapter 4",
                        "action": "repeal",
                    }
                ],
            }
        ],
    }
    _, rep_sec_paths, _, _, errs = expand_amendments(amend, [vs])
    assert errs == []
    assert "vol1:Chapter 4/Part 2/s 60" in rep_sec_paths
    assert "vol1:Chapter 3/Part 2/s 33" not in rep_sec_paths  # Chapter 3 Part 2 untouched!


def test_provision_scoped_omit_and_cross_volume_leftover_references(tmp_path: Path):
    v1 = _make_styled_docx(
        tmp_path,
        "v1.docx",
        [
            ("ActHead2", "Part IVA\u2014Notifications"),
            ("ActHead5", "51ABZZU  Final notification rule"),
            ("", "Rule text."),
            ("ActHead2", "Part VI\u2014Enforcement"),
            ("ActHead5", "80  Injunctions"),
            ("", "Court may grant injunction for section 51ABZZU."),
            ("ActHead5", "50A  Offshore acquisitions"),
            ("", "No cutoff date here."),
        ],
    )
    s1 = extract_docx_structure(v1, volume_id="vol1")
    amend = {
        "short_title": "Test Bill 2026",
        "long_title": "A Bill to amend Test Act.",
        "principal_act": "Test Act",
        "schedules": [
            {
                "schedule_id": "1",
                "title": "Repeal Part IVA",
                "items": [
                    {"item_num": "1", "target_path": "vol1:Part IVA", "target_label": "Part IVA", "action": "repeal"},
                    {
                        "item_num": "2",
                        "target_path": "vol1:Part VI/s 50A",
                        "target_label": "Section 50A",
                        "action": "omit",
                        "old_text": "before 1 January 2026",
                    },
                ],
            }
        ],
    }
    errs = check_amendments_against_act(amend, [s1])
    # Catches missing omit text inside s 50A AND leftover reference to 51ABZZU in s 80!
    assert any("before 1 January 2026" in e and "vol1:Part VI/s 50A" in e for e in errs)
    assert any("51ABZZU" in e and "vol1:Part VI/s 80" in e for e in errs)

    # Render bill.md cleanly from amendments.json
    md = render_bill_from_amendments(amend)
    assert "1  Part IVA" in md and "Repeal Part IVA." in md


def test_instrument_disclosures_from_amendments_and_s172_general_codes(tmp_path: Path):
    v1 = _make_styled_docx(
        tmp_path,
        "v1.docx",
        [
            ("ActHead2", "Part IVA\u2014Notifications"),
            ("ActHead5", "51ABX  Requirements for notifications"),
            ("", "Text."),
        ],
    )
    s1 = extract_docx_structure(v1, volume_id="vol1")
    amend = {
        "short_title": "Test Bill",
        "long_title": "Long title",
        "principal_act": "Act",
        "schedules": [
            {
                "schedule_id": "1",
                "title": "Repeal Part IVA",
                "items": [{"item_num": "1", "target_path": "vol1:Part IVA", "target_label": "Part IVA", "action": "repeal"}],
            }
        ],
    }
    law_index = {
        "instruments": {
            "instruments": [
                {"id": "F2025L00753", "name": "Notification Determination 2025", "affecting_provisions": ["s 51ABP, 51ABX"]},
                {"id": "F2019L01610", "name": "Industry Codes—Dairy Regulations 2019", "affecting_provisions": ["s 172"]},
            ]
        }
    }
    errs = check_instrument_disclosures(
        law_index, "# EM", {}, amendments_data=amend, vol_structures=[s1], require_index=True
    )
    assert any("F2025L00753" in e for e in errs)
    assert any("F2019L01610" in e and "general power" in e for e in errs)


def test_zero_loaded_docx_fails(tmp_path: Path):
    pkg = tmp_path / "packages" / "empty_act"
    pkg.mkdir(parents=True)
    (pkg / "amendments.json").write_text(
        json.dumps({"short_title": "X", "long_title": "Y", "principal_act": "Z", "schedules": []}),
        encoding="utf-8",
    )
    (pkg / "clause_map.json").write_text(json.dumps({"sources": [], "provisions": []}), encoding="utf-8")
    (tmp_path / "sources").mkdir(parents=True)
    (tmp_path / "sources" / "manifest.json").write_text(json.dumps({"sources": []}), encoding="utf-8")
    errs = check_bill_integrity(pkg, root=tmp_path, require=True)
    assert len(errs) == 1 and "No .docx Act volumes loaded" in errs[0]


def test_real_cca_docx_part_iva_repeal_expands_51abzzu_and_finds_leftovers():
    """Item C: Real CCA Vol 1 + Vol 2 .docx test."""
    v1_path = ROOT / "sources" / "raw" / "C2026C00486_cca_2010_vol1.docx"
    v2_path = ROOT / "sources" / "raw" / "C2026C00486_cca_2010_vol2.docx"
    if not (v1_path.exists() and v2_path.exists()):
        pytest.skip("Real CCA .docx volumes not present locally")
    s1 = extract_docx_structure(v1_path, volume_id="cca_2010_vol1")
    s2 = extract_docx_structure(v2_path, volume_id="cca_2010_vol2")
    assert s1["all_levels_match_toc"] is True
    assert s2["all_levels_match_toc"] is True

    amend = {
        "short_title": "CCA Merger Repeal Test 2026",
        "long_title": "Test repeal of Part IVA on real CCA .docx",
        "principal_act": "Competition and Consumer Act 2010",
        "schedules": [
            {
                "schedule_id": "1",
                "title": "Repeal Part IVA",
                "items": [
                    {
                        "item_num": "1",
                        "target_path": "cca_2010_vol1:Chapter 3/Part IVA",
                        "target_label": "Part IVA",
                        "action": "repeal",
                    }
                ],
            }
        ],
    }
    _, rep_secs, _, _, expand_errs = expand_amendments(amend, [s1, s2])
    assert expand_errs == []
    # Verify 5+ letter merger sections (51ABZZA..51ABZZU) are expanded!
    assert any(p.endswith("/s 51ABZZU") for p in rep_secs)
    assert len(rep_secs) >= 60

    # Leftover-reference scan finds real surviving references to Part IVA / its sections in Vol 1 & Vol 2
    errs = check_amendments_against_act(amend, [s1, s2])
    assert len(errs) >= 10
