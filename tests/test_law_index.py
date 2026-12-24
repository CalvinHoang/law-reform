"""
Unit tests and seeded failing fixtures for full-law loading & indexing (`scripts/law_tools.py`).
================================================================================================
Tests every failure mode from Commit A (Items 1-5):
  1. `check_complete_volumes` fails on the actual old CCA manifest (commit 2a6ced0) with
     only Volumes 1 and 2 and no `total_volumes`, and fails whenever a Cth Act's total
     volume count is unknown.
  2. `build_law_index` keys every structural unit by full hierarchy path + start line
     (`vol:Part X/Division 1@L123`) so repeated `Division 1` headings never collide, skips
     the Table of Contents, calls unselected units `not_selected_units`, and reports
     `truncation` when hit caps cut results off.
  3. `discover_enabled_instruments` paginates with `$count`, `$orderby=id`, and `$skip`
     (no `nextLink`), includes `NotifiableInstrument`, and scans a cached full in-force
     list filtered by `authorisedBy` so >100 matches and differently-titled instruments
     are never missed.
  4. `extract_docx_text` preserves `w:noBreakHyphen` and `w:tab`, and section/Part
     parsers accept hyphenated numbers (`6-5`, `1-155`, `11-55`, `Part 3-2`).
  5. `discover_referencing_acts` searches FRL for other in-force Cth Acts citing this Act
     and explicitly states what the search cannot cover.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import law_tools  # noqa: E402


def _make_docx_bytes(lines: list[str], *, raw_xml_paragraphs: list[str] | None = None) -> bytes:
    buf = io.BytesIO()
    if raw_xml_paragraphs is not None:
        paras = "".join(raw_xml_paragraphs)
    else:
        paras = "".join(f"<w:p><w:r><w:t>{ln}</w:t></w:r></w:p>" for ln in lines)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{paras}</w:body></w:document>"
    )
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("word/document.xml", xml)
    return buf.getvalue()


class _FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_old_cca_manifest_2a6ced0_fails_completeness_gate():
    """Item 1: Exact old CCA manifest (Vol 1 & Vol 2, no total_volumes) MUST fail."""
    old_cca_manifest = [
        {
            "id": "cca_2010_vol1",
            "title": "Competition and Consumer Act 2010 (Cth) Vol 1 (Comp 168, C2026C00486)",
            "register_id": "C2026C00486",
            "jurisdiction": "cth",
            "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='C2026C00486',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=1,rectificationVersionNumber=0)",
        },
        {
            "id": "cca_2010_vol2",
            "title": "Competition and Consumer Act 2010 (Cth) Vol 2 (Comp 168, C2026C00486)",
            "register_id": "C2026C00486",
            "jurisdiction": "cth",
            "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='C2026C00486',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=2,rectificationVersionNumber=0)",
        },
    ]
    errs = law_tools.check_complete_volumes(old_cca_manifest, ["cca_2010_vol1", "cca_2010_vol2"])
    assert len(errs) == 1
    assert "missing Register-verified `total_volumes`" in errs[0]


def test_discover_cth_volumes_dynamic_never_hardcoded():
    def fake_get_json(url: str, *, timeout: int = 30) -> dict:
        if "/documents?" in url and "C2099C00004" in url:
            return {
                "value": [
                    {"type": "Primary", "format": "Word", "volumeNumber": v} for v in (3, 1, 4, 2)
                ]
            }
        if "/documents?" in url and "C2099C00001" in url:
            return {"value": [{"type": "Primary", "format": "Word", "volumeNumber": 0}]}
        return {"value": [{"titleId": "C2000A00001", "name": "Example Act 2000", "compilationNumber": "99", "status": "InForce"}]}

    with patch.object(law_tools, "_frl_get_json", side_effect=fake_get_json):
        meta4 = law_tools.discover_cth_volumes("C2099C00004")
        assert meta4["volumes"] == [1, 2, 3, 4] and meta4["total_volumes"] == 4
        meta1 = law_tools.discover_cth_volumes("C2099C00001")
        assert meta1["volumes"] == [0] and meta1["total_volumes"] == 1


def test_extract_docx_preserves_nobreak_hyphen_and_tab_for_itaa_sections():
    """Item 4: ITAA 1997 s 6-5, 1-155, 11-55 must never collapse into 65 or 1155."""
    raw_paras = [
        "<w:p><w:r><w:t>Part 3</w:t><w:noBreakHyphen/><w:t>2</w:t><w:t>\u2014Capital gains and losses</w:t></w:r></w:p>",
        "<w:p><w:r><w:t>6</w:t><w:noBreakHyphen/><w:t>5</w:t><w:tab/><w:t>Income according to ordinary concepts</w:t></w:r></w:p>",
        "<w:p><w:r><w:t>1</w:t><w:noBreakHyphen/><w:t>155</w:t><w:tab/><w:t>First rule</w:t></w:r></w:p>",
        "<w:p><w:r><w:t>11</w:t><w:noBreakHyphen/><w:t>55</w:t><w:tab/><w:t>Second rule citing section 6</w:t><w:noBreakHyphen/><w:t>5</w:t></w:r></w:p>",
    ]
    docx_bytes = _make_docx_bytes([], raw_xml_paragraphs=raw_paras)
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "itaa.docx"
        p.write_bytes(docx_bytes)
        txt = law_tools.extract_docx_text(p)

    assert "6-5\tIncome according to ordinary concepts" in txt
    assert "1-155\tFirst rule" in txt
    assert "11-55\tSecond rule citing section 6-5" in txt

    secs = law_tools.split_act_sections(txt)
    assert {"6-5", "1-155", "11-55"} == set(secs.keys())

    idx = law_tools.build_law_index([("vol1", txt)], act_name="Income Tax Assessment Act 1997", target_sections=["6-5"])
    assert any(u["kind"] == "Part" and u["id"] == "3-2" for u in idx["structure"])
    assert any(h["reason"] == "references_section:6-5" and h["section"] == "11-55" for h in idx["focus_hits"])


def test_instrument_pagination_notifiable_and_differently_titled(tmp_path: Path):
    """Item 3: Paginates >100 items without nextLink, includes NotifiableInstrument & different titles."""
    # Build 125 LegislativeInstruments (no nextLink!) + 2 NotifiableInstruments
    li_items = [
        {
            "id": f"F2025L{i:05d}",
            "name": f"Unrelated Title Code {i}" if i == 124 else f"Biosecurity Instrument {i}",
            "collection": "LegislativeInstrument",
            "subCollection": "LegislativeInstrument",
            "isInForce": True,
            "authorisedBy": [{"affectingTitleId": "C2015A00061", "affectingProvisions": "s 50"}],
        }
        for i in range(125)
    ]
    ni_items = [
        {
            "id": "F2025N00001",
            "name": "Biosecurity Notifiable Notice 2025",
            "collection": "NotifiableInstrument",
            "subCollection": "NotifiableInstrument",
            "isInForce": True,
            "authorisedBy": [{"affectingTitleId": "C2015A00061", "affectingProvisions": "s 50"}],
        },
        {
            "id": "F2025N00002",
            "name": "Other Act Notice 2025",
            "collection": "NotifiableInstrument",
            "subCollection": "NotifiableInstrument",
            "isInForce": True,
            "authorisedBy": [{"affectingTitleId": "C1999A99999", "affectingProvisions": "s 1"}],
        },
    ]

    def fake_get_json(url: str, *, timeout: int = 30) -> dict:
        if "/versions?" in url:
            return {"value": [{"titleId": "C2015A00061", "name": "Biosecurity Act 2015"}]}
        src = li_items if "LegislativeInstrument" in url else ni_items
        import re as _re
        top = int(_re.search(r"\$top=(\d+)", url).group(1))
        skip = int(_re.search(r"\$skip=(\d+)", url).group(1))
        # Explicitly NO @odata.nextLink, matching real FRL behaviour
        return {"@odata.count": len(src), "value": src[skip : skip + top]}

    with patch.object(law_tools, "_frl_get_json", side_effect=fake_get_json):
        # Force page_size=50 so 125 items require 3 pages
        law_tools.load_or_refresh_in_force_instruments_cache(root=tmp_path, refresh=True, page_size=50)
        res = law_tools.discover_enabled_instruments("C2026C00999", root=tmp_path, provision_filters=["50"])

    assert res["instrument_count"] == 126  # 125 LI + 1 matching NI
    ids = {i["id"] for i in res["instruments"]}
    assert "F2025L00124" in ids  # differently titled instrument on page 3
    assert "F2025N00001" in ids  # NotifiableInstrument included
    assert "F2025N00002" not in ids  # other Act excluded


def test_index_unique_division_keys_skips_toc_and_reports_truncation():
    """Item 2: Repeated Division 1 headings never collide; TOC skipped; truncation reported."""
    vol1 = "\n".join(
        [
            "Contents",
            "Part I—Preliminary\t1",
            "Division 1—Intro\t1",
            "Part IV—Competition\t10",
            "Division 1—Cartels\t10",
            "Part V—Unrelated\t20",
            "Division 1—Misc\t20",
            "An Act relating to competition",
            "Part I—Preliminary",
            "Division 1—Intro",
            "4\tDefinitions",
            "In this Act, terms mean X.",
            "Part IV—Competition",
            "Division 1—Cartels",
            "50\tProhibition of acquisitions",
            "A corporation must not merge.",
            "Part V—Unrelated",
            "Division 1—Misc",
            "90\tUnrelated rule",
            *[f"Intergovernmental agreement line {i} with State or Territory." for i in range(110)],
        ]
    )

    idx = law_tools.build_law_index([("vol1", vol1)], act_name="Example Act 2010", target_sections=["50"])

    # TOC was skipped: body_start_line is at "An Act relating to competition" (line 8)
    assert idx["volumes"][0]["body_start_line"] == 8

    # All 3 Division 1 units have distinct full-path+line keys
    div1_keys = [u["unit_key"] for u in idx["structure"] if u["kind"] == "Division" and u["id"] == "1"]
    assert len(div1_keys) == 3
    assert len(set(div1_keys)) == 3

    # Part V / Division 1 MUST appear in not_selected_units even though Part I / Division 1 and Part IV / Division 1 were selected!
    not_sel_paths = {u["path"] for u in idx["not_selected_units"]}
    assert "Part V/Division 1" in not_sel_paths
    assert "Part IV/Division 1" not in not_sel_paths

    # Truncation reported accurately when >100 State agreement hits occur
    st_trunc = idx["truncation"]["state_agreement_references"]
    assert st_trunc["capped"] is True
    assert st_trunc["kept"] == 100
    assert st_trunc["total"] == 110


def test_discover_referencing_acts_paginates_and_declares_gaps():
    """Item 5: Searches FRL for other Acts citing this Act and excludes self."""
    fake_acts = [
        {"id": "C2004A00109", "name": "Competition and Consumer Act 2010", "status": "InForce", "isPrincipal": True},
        {"id": "C2004A00818", "name": "Australian Securities and Investments Commission Act 2001", "status": "InForce", "isPrincipal": True},
        {"id": "C2004A05145", "name": "Telecommunications Act 1997", "status": "InForce", "isPrincipal": True},
    ]

    def fake_get_json(url: str, *, timeout: int = 30) -> dict:
        assert "nameandtext" in url
        return {"@odata.count": len(fake_acts), "value": fake_acts}

    with patch.object(law_tools, "_frl_get_json", side_effect=fake_get_json):
        res = law_tools.discover_referencing_acts("Competition and Consumer Act 2010", exclude_title_id="C2004A00109")

    assert res["referencing_act_count"] == 2
    assert {a["id"] for a in res["referencing_acts"]} == {"C2004A00818", "C2004A05145"}
    assert any("State/Territory Acts" in g for g in res["gaps"])


def test_frl_paginate_continues_after_499_of_500_page_and_fails_if_incomplete():
    """Item 2: Must NOT stop when a page returns 499 of 500; must fail if materially below $count."""
    all_rows = [{"id": f"F2025L{i:05d}"} for i in range(1200)]

    def fake_with_short_page(url: str, *, timeout: int = 30) -> dict:
        import re as _re
        skip = int(_re.search(r"\$skip=(\d+)", url).group(1))
        top = int(_re.search(r"\$top=(\d+)", url).group(1))
        batch = all_rows[skip : skip + top]
        # Simulate FRL returning 499 of 500 on page 2 ($skip=500)
        if skip == 500 and len(batch) == 500:
            batch = batch[:499]
        return {"@odata.count": 1200, "value": batch}

    with patch.object(law_tools, "_frl_get_json", side_effect=fake_with_short_page):
        rows, total = law_tools._frl_paginate("https://example.test/v1/titles", page_size=500)
    assert total == 1200
    assert len(rows) == 1199  # Did NOT stop at 999!

    # Materially incomplete response (<99% of $count) MUST raise RuntimeError
    def fake_truncated(url: str, *, timeout: int = 30) -> dict:
        import re as _re
        skip = int(_re.search(r"\$skip=(\d+)", url).group(1))
        return {"@odata.count": 2000, "value": all_rows[:100] if skip == 0 else []}

    with patch.object(law_tools, "_frl_get_json", side_effect=fake_truncated):
        with pytest.raises(RuntimeError, match="FRL pagination incomplete"):
            law_tools._frl_paginate("https://example.test/v1/titles", page_size=500)


def test_real_cca_docx_word_style_structure_matches_toc():
    """Item A & C: Real CCA Vol 1 .docx Word-style headings match TOC 1-to-1 and include 51ABZZU."""
    v1 = ROOT / "sources" / "raw" / "C2026C00486_cca_2010_vol1.docx"
    if not v1.exists():
        pytest.skip("Real CCA Vol 1 .docx not present locally")
    parsed = law_tools.extract_docx_structure(v1, volume_id="cca_2010_vol1")
    assert parsed["all_levels_match_toc"] is True
    sec_nums = {s["section"] for s in parsed["sections"]}
    assert "51ABZZU" in sec_nums and "51ABZZA" in sec_nums

