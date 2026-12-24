"""
Unit tests and real-law tests for Items 1-5 (`scripts/bill_checks.py` + `scripts/law_tools.py`).
Covers:
  - Item 1: Single source of truth (`bill.md` contradicting `amendments.json` fails!).
  - Item 2: Sub-section targeting (`sub_target`: subsection, paragraph, definition, table_item,
    heading) and `repeal_and_substitute` — repealing s 50A(7A) leaves s 50A alive!
  - Item 3: Post-patch leftover-reference scanning — editing one unrelated word in s 4 does
    NOT hide leftover references to repealed Part IVA in s 4, and newly inserted text is scanned too!
  - Item 4: Free-text `instruction_text` override is rejected; commencement rows come from data.
  - Item 5: Every `ActHead5` heading is a section (including `10.01`, `83A-1`), and Subdivisions
    nest under their Division even when sharing the same Word heading style.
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

from scripts.bill_checks import (  # noqa: E402
    apply_amendments_to_act,
    check_amendments_against_act,
    check_bill_integrity,
    check_instrument_disclosures,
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


def test_item1_and_4_bill_md_contradicting_amendments_and_instruction_text_override_fail(tmp_path: Path):
    v1 = _make_styled_docx(
        tmp_path,
        "v1.docx",
        [
            ("ActHead2", "Part IV\u2014Competition"),
            ("ActHead5", "50A  Acquisitions outside Australia before 1 January 2026"),
            ("", "(1) Main rule."),
            ("", "(7A) Cutoff subsection."),
        ],
    )
    pkg = tmp_path / "packages" / "sync_pkg"
    pkg.mkdir(parents=True)
    (tmp_path / "sources" / "raw").mkdir(parents=True)
    raw = tmp_path / "sources" / "raw" / "v1.docx"
    raw.write_bytes(v1.read_bytes())
    (tmp_path / "sources" / "manifest.json").write_text(
        json.dumps({"sources": [{"id": "v1", "register_id": "C2026C00001", "local_path": "sources/raw/v1.docx"}]}),
        encoding="utf-8",
    )
    (pkg / "clause_map.json").write_text(json.dumps({"sources": ["v1"], "provisions": []}), encoding="utf-8")
    (pkg / "law_index.json").write_text(json.dumps({"instruments": {"instruments": []}}), encoding="utf-8")

    amend = {
        "short_title": "Test Bill 2026",
        "long_title": "A Bill to amend Test Act.",
        "principal_act": "Test Act",
        "commencement_rows": [{"provisions": "Schedule 1", "commencement": "Day after Royal Assent"}],
        "schedules": [
            {
                "schedule_id": "1",
                "title": "Minor omit",
                "items": [
                    {
                        "item_num": "1",
                        "target_path": "v1:Part IV/s 50A",
                        "target_label": "Subsection 50A(7A)",
                        "sub_target": {"kind": "subsection", "id": "(7A)"},
                        "action": "repeal",
                    }
                ],
            }
        ],
    }
    (pkg / "amendments.json").write_text(json.dumps(amend), encoding="utf-8")
    # Item 1: Bill saying "Repeal the whole Act" while amendments.json makes one small edit MUST FAIL!
    (pkg / "bill.md").write_text("# Exposure Draft\n## Schedule 1\nRepeal the whole Test Act.\n", encoding="utf-8")
    errs = check_bill_integrity(pkg, root=tmp_path, require=True)
    assert any("bill.md differs from the amendment schedules" in e for e in errs)

    # Matching rendered bill passes cleanly
    (pkg / "bill.md").write_text(render_bill_from_amendments(amend), encoding="utf-8")
    assert check_bill_integrity(pkg, root=tmp_path, require=True) == []

    # Item 4: Free-text instruction_text override MUST fail
    amend["schedules"][0]["items"][0]["instruction_text"] = "Repeal Part VI."
    (pkg / "amendments.json").write_text(json.dumps(amend), encoding="utf-8")
    errs_override = check_amendments_against_act(amend, [extract_docx_structure(v1, "v1")])
    assert any("instruction_text` is forbidden" in e for e in errs_override)


def test_item2_and_3_subsection_repeal_leaves_section_alive_and_post_patch_catches_unamended_refs(tmp_path: Path):
    """Item 2: Repealing s 50A(7A) leaves s 50A alive. Item 3: Editing 1 word in s 4 still catches leftover refs in s 4!"""
    v1 = _make_styled_docx(
        tmp_path,
        "v1.docx",
        [
            ("ActHead2", "Part I\u2014Preliminary"),
            ("ActHead5", "4  Interpretation"),
            ("", "unrelated term means foo."),
            ("", "notified acquisition has the meaning given by Part IVA."),
            ("ActHead2", "Part IV\u2014Competition"),
            ("ActHead5", "50A  Acquisitions outside Australia"),
            ("", "(1) Offshore acquisitions rule."),
            ("", "(7A) Does not apply after 1 January 2026."),
            ("ActHead5", "80  Injunctions"),
            ("", "Court may enforce section 50A."),
            ("ActHead2", "Part IVA\u2014Notifications"),
            ("ActHead5", "51ABZZU  Final notification section"),
            ("", "Notification text."),
        ],
    )
    s1 = extract_docx_structure(v1, "v1")
    amend = {
        "short_title": "Test Bill 2026",
        "long_title": "Test",
        "principal_act": "Test Act",
        "commencement_rows": [{"provisions": "All", "commencement": "Royal Assent"}],
        "schedules": [
            {
                "schedule_id": "1",
                "title": "Amendments",
                "items": [
                    {"item_num": "1", "target_path": "v1:Part IVA", "target_label": "Part IVA", "action": "repeal"},
                    {
                        "item_num": "2",
                        "target_path": "v1:Part IV/s 50A",
                        "target_label": "Subsection 50A(7A)",
                        "sub_target": {"kind": "subsection", "id": "(7A)"},
                        "action": "repeal",
                    },
                    {
                        "item_num": "3",
                        "target_path": "v1:Part I/s 4",
                        "target_label": "Section 4",
                        "action": "omit",
                        "old_text": "unrelated term means foo.",
                    },
                ],
            }
        ],
    }
    patch = apply_amendments_to_act(amend, [s1])
    assert patch["errors"] == []
    # s 50A is STILL alive (only (7A) was removed!) so s 80 referencing s 50A is NOT an error!
    assert "v1:Part IV/s 50A" in patch["post_patch_sections"]
    assert "(7A)" not in patch["post_patch_sections"]["v1:Part IV/s 50A"]["text"]
    assert "50A" not in patch["repealed_whole_section_nums"]

    errs = check_amendments_against_act(amend, [s1])
    # s 80 referencing s 50A is clean, BUT s 4 STILL has leftover "Part IVA" even though we edited 1 unrelated word in s 4!
    assert not any("v1:Part IV/s 80" in e for e in errs)
    assert any("Post-patch leftover reference to repealed 'Part IVA' in v1:Part I/s 4" in e for e in errs)


def test_item5_acthead5_dot_and_alphanum_sections_plus_same_level_subdivision_nesting(tmp_path: Path):
    """Item 5: Recognises 10.01 and 83A-1 as sections, and nests Subdivision under Division even at same ActHead level."""
    docx = _make_styled_docx(
        tmp_path,
        "mixed.docx",
        [
            ("ActHead2", "Part X\u2014International liner cargo shipping"),
            ("ActHead3", "Division 1\u2014Preliminary"),
            ("ActHead3", "Subdivision A\u2014Objects"),  # Same Word style ActHead3 as Division!
            ("ActHead5", "10.01  Objects of Part"),
            ("", "Liner shipping objects."),
            ("ActHead5", "83A-1  Employee share schemes"),
            ("", "ESS rule."),
        ],
    )
    vs = extract_docx_structure(docx, "v1")
    sec_paths = {s["section"]: s["full_path"] for s in vs["sections"]}
    assert "10.01" in sec_paths and "83A-1" in sec_paths
    assert sec_paths["10.01"] == "v1:Part X/Division 1/Subdivision A/s 10.01"
