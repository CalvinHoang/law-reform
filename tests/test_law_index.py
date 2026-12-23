"""
Unit tests and seeded failing fixtures for full-law loading & indexing (`scripts/law_tools.py`).
================================================================================================
Covers Commit 1 of the engine upgrade:
  1. Dynamic multi-volume discovery from FRL (1-volume, 2-volume, and 4-volume Acts; never hardcoded).
  2. `fetch_act_volumes`: fetches and SHA-256 hashes every volume and records `volume_number`,
     `total_volumes`, and `title_id` in `sources/manifest.json`.
  3. `check_complete_volumes` seeded failing fixture: fails when a package loads only 2 of 4 volumes
     of a multi-volume Act; passes when all 4 volumes are cited.
  4. `discover_enabled_instruments`: filters strictly by `authorisedBy/affectingTitleId`, flags
     instruments matching target provisions, and states Register search gaps explicitly.
  5. `build_law_index`: always includes Definitions, Application/Objects, and Transitional provisions
     even with zero search hits; detects duplicate sections across volumes/Schedules; extracts
     external Act and State-agreement references; and lists every unread structural unit.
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


def _make_docx_bytes(lines: list[str]) -> bytes:
    buf = io.BytesIO()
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


def test_discover_cth_volumes_dynamic_never_hardcoded():
    """Supports 1-volume and 4-volume Acts purely from FRL API metadata."""
    def fake_get_json(url: str, *, timeout: int = 30) -> dict:
        if "/documents?" in url and "C2099C00004" in url:
            return {
                "value": [
                    {"type": "Primary", "format": "Word", "volumeNumber": 3},
                    {"type": "Primary", "format": "Word", "volumeNumber": 1},
                    {"type": "Primary", "format": "Word", "volumeNumber": 4},
                    {"type": "Primary", "format": "Word", "volumeNumber": 2},
                    {"type": "Primary", "format": "PDF", "volumeNumber": 1},
                ]
            }
        if "/documents?" in url and "C2099C00001" in url:
            return {"value": [{"type": "Primary", "format": "Word", "volumeNumber": 0}]}
        if "/versions?" in url:
            return {
                "value": [
                    {
                        "titleId": "C2000A00001",
                        "name": "Example Multi-Volume Act 2000",
                        "compilationNumber": "99",
                        "status": "InForce",
                    }
                ]
            }
        raise AssertionError(f"Unexpected URL: {url}")

    with patch.object(law_tools, "_frl_get_json", side_effect=fake_get_json):
        meta4 = law_tools.discover_cth_volumes("C2099C00004")
        assert meta4["volumes"] == [1, 2, 3, 4]
        assert meta4["total_volumes"] == 4
        assert meta4["title_id"] == "C2000A00001"

        meta1 = law_tools.discover_cth_volumes("C2099C00001")
        assert meta1["volumes"] == [0]
        assert meta1["total_volumes"] == 1


def test_fetch_act_volumes_and_seeded_incomplete_volume_failure():
    """Fetches all 4 volumes into manifest; seeded failure catches citing only 2 of 4."""
    vol_docs = {
        1: _make_docx_bytes(["1  Short title", "4  Definitions"]),
        2: _make_docx_bytes(["50  Prohibition of acquisitions"]),
        3: _make_docx_bytes(["152  Telecommunications access"]),
        4: _make_docx_bytes(["Schedule 1—Mirror Code", "50  Prohibition of acquisitions"]),
    }

    def fake_get_json(url: str, *, timeout: int = 30) -> dict:
        if "/documents?" in url:
            return {"value": [{"type": "Primary", "format": "Word", "volumeNumber": v} for v in (1, 2, 3, 4)]}
        return {"value": [{"titleId": "C2000A00099", "name": "Example Act 2000", "compilationNumber": "12", "status": "InForce"}]}

    def fake_urlopen(req, timeout=60):
        u = req.full_url if hasattr(req, "full_url") else str(req)
        for v, data in vol_docs.items():
            if f"volumeNumber={v}" in u:
                return _FakeResp(data)
        raise AssertionError(f"Unexpected download URL: {u}")

    with tempfile.TemporaryDirectory() as td:
        tmp_root = Path(td)
        with patch.object(law_tools, "_frl_get_json", side_effect=fake_get_json), patch(
            "urllib.request.urlopen", side_effect=fake_urlopen
        ):
            summary = law_tools.fetch_act_volumes(
                "example_act",
                register_id="C2099C00012",
                reference_period="2026-10-01",
                next_expected_release="2027-07-01",
                root=tmp_root,
            )

        assert summary["total_volumes"] == 4
        assert summary["source_ids"] == [
            "example_act_vol1",
            "example_act_vol2",
            "example_act_vol3",
            "example_act_vol4",
        ]
        manifest = json.loads((tmp_root / "sources" / "manifest.json").read_text(encoding="utf-8"))
        sources = manifest["sources"]
        assert len(sources) == 4
        assert all(s["total_volumes"] == 4 and s["title_id"] == "C2000A00099" for s in sources)

        # Seeded failing fixture: citing only volumes 1 and 2 of a 4-volume Act MUST fail.
        errs = law_tools.check_complete_volumes(sources, ["example_act_vol1", "example_act_vol2"])
        assert len(errs) == 1
        assert "missing volumes [3, 4]" in errs[0]

        # Citing all 4 volumes passes cleanly.
        assert law_tools.check_complete_volumes(sources, summary["source_ids"]) == []


def test_discover_enabled_instruments_filters_by_title_id_and_declares_gaps():
    def fake_get_json(url: str, *, timeout: int = 30) -> dict:
        if "/versions?" in url:
            return {"value": [{"titleId": "C2000A00099", "name": "Example Regulation Act 2000"}]}
        return {
            "value": [
                {
                    "id": "F2025L00100",
                    "name": "Example Regulation (Fees) Determination 2025",
                    "subCollection": "LegislativeInstrument",
                    "isInForce": True,
                    "authorisedBy": [
                        {"affectingTitleId": "C2000A00099", "affectingProvisions": "s 51ABP, s 51ABX"},
                    ],
                },
                {
                    "id": "F2025L00200",
                    "name": "Unrelated Instrument 2025",
                    "subCollection": "LegislativeInstrument",
                    "isInForce": True,
                    "authorisedBy": [
                        {"affectingTitleId": "C1999A99999", "affectingProvisions": "s 10"},
                    ],
                },
            ]
        }

    with patch.object(law_tools, "_frl_get_json", side_effect=fake_get_json):
        res = law_tools.discover_enabled_instruments("C2099C00012", provision_filters=["51ABP"])

    assert res["title_id"] == "C2000A00099"
    assert res["instrument_count"] == 1
    assert res["instruments"][0]["id"] == "F2025L00100"
    assert res["instruments"][0]["matches_target_provisions"] is True
    assert len(res["gaps"]) >= 1


def test_build_law_index_mandatory_reads_duplicates_external_acts_and_unread():
    vol1 = "\n".join(
        [
            "Part I—Preliminary",
            "1  Short title",
            "This Act may be cited as the Example Market Act 2010.",
            "4  Definitions",
            "In this Act, Commission means the Regulator.",
            "5  Extended application of this Act",
            "This Act extends to conduct outside Australia under the Legislation Act 2003.",
            "Part II—Unrelated Consumer Labelling",
            "20  Country of origin labels",
            "Goods must carry a label.",
            "Part IV—Restrictive Trade Practices",
            "50  Prohibition of acquisitions",
            "A corporation must not acquire shares if it substantially lessens competition.",
        ]
    )
    vol2 = "\n".join(
        [
            "Part X—Transitional and savings provisions",
            "120  Transitional arrangements for pending applications",
            "Pending applications continue under the Intergovernmental Agreement with each State or Territory.",
            "Schedule 1—Mirror Competition Code",
            "50  Prohibition of acquisitions",
            "A person must not acquire shares; see also the Other Regulator Act 2015.",
        ]
    )

    idx = law_tools.build_law_index(
        [("vol1", vol1), ("vol2", vol2)],
        act_name="Example Market Act 2010",
        target_sections=["50"],
    )

    # Mandatory reads ALWAYS include Definitions (s 4), Application (s 5), and Transitional (s 120)
    mandatory_secs = {m["section"] for m in idx["mandatory_read_sections"]}
    assert {"4", "5", "120"}.issubset(mandatory_secs)

    # Duplicate section 50 across vol1 Part IV and vol2 Schedule 1 is caught automatically
    dups = {d["section"]: d["occurrences"] for d in idx["duplicate_sections"]}
    assert "50" in dups
    assert len(dups["50"]) == 2
    assert {o["volume"] for o in dups["50"]} == {"vol1", "vol2"}

    # External Acts cited are extracted (and self-citation excluded)
    ext_names = {a["act_name"] for a in idx["external_act_references"]}
    assert "Legislation Act 2003" in ext_names
    assert "Other Regulator Act 2015" in ext_names
    assert "Example Market Act 2010" not in ext_names

    # State agreement reference caught
    assert len(idx["state_agreement_references"]) >= 1
    assert any("Intergovernmental Agreement" in h["snippet"] for h in idx["state_agreement_references"])

    # Unread units explicitly list Part II (neither mandatory nor focus hit)
    unread_keys = {u["unit_key"] for u in idx["unread_units"]}
    assert "vol1:Part II" in unread_keys
    assert "vol1:Part I" not in unread_keys
    assert "vol1:Part IV" not in unread_keys
    assert "vol2:Part X" not in unread_keys
    assert "vol2:Schedule 1" not in unread_keys

    # Declared gaps always populated
    assert len(idx["gaps"]) >= 1
