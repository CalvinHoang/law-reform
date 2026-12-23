"""
Unit tests for URL extension preservation in `scripts/law_tools.py::fetch_and_hash_source`.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import law_tools  # noqa: E402


class _FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestLawToolsUrlExtensions(unittest.TestCase):
    def test_url_download_preserves_csv_and_xlsx_extensions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp_root = Path(td)
            csv_bytes = b"col_a,col_b\n1,2\n"
            with patch("urllib.request.urlopen", return_value=_FakeResponse(csv_bytes)):
                entry = law_tools.fetch_and_hash_source(
                    "sample_abs_table",
                    title="Sample ABS CSV",
                    source_url="https://example.gov.au/data/table_1.csv?download=1",
                    release_cadence="annual",
                    reference_period="2026-07-01",
                    next_expected_release="2027-07-01",
                    max_age_months=18,
                    root=tmp_root,
                )
            self.assertTrue(entry["local_path"].endswith(".csv"), entry["local_path"])
            self.assertTrue(entry["extracted_path"].endswith(".txt"), entry["extracted_path"])
            self.assertIn("col_a,col_b", (tmp_root / entry["extracted_path"]).read_text(encoding="utf-8"))

            xlsx_bytes = b"PK\x03\x04fake_xlsx_bytes"
            with patch("urllib.request.urlopen", return_value=_FakeResponse(xlsx_bytes)):
                entry_x = law_tools.fetch_and_hash_source(
                    "sample_xlsx_table",
                    title="Sample XLSX",
                    source_url="https://example.gov.au/data/workbook.xlsx",
                    release_cadence="annual",
                    reference_period="2026-07-01",
                    next_expected_release="2027-07-01",
                    max_age_months=18,
                    root=tmp_root,
                )
            self.assertTrue(entry_x["local_path"].endswith(".xlsx"), entry_x["local_path"])
            self.assertEqual(entry_x["extracted_path"], entry_x["local_path"])

            manifest = json.loads((tmp_root / "sources" / "manifest.json").read_text(encoding="utf-8"))
            ids = {s["id"] for s in manifest["sources"]}
            self.assertEqual(ids, {"sample_abs_table", "sample_xlsx_table"})

    def test_url_without_extension_defaults_to_docx(self) -> None:
        buf = io.BytesIO()
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>1 Short title</w:t></w:r></w:p></w:body></w:document>"
        )
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("word/document.xml", xml)
        docx_bytes = buf.getvalue()

        with tempfile.TemporaryDirectory() as td:
            tmp_root = Path(td)
            with patch("urllib.request.urlopen", return_value=_FakeResponse(docx_bytes)):
                entry = law_tools.fetch_and_hash_source(
                    "sample_act",
                    title="Sample Act",
                    register_id="C2026C00001",
                    release_cadence="ad_hoc_amendment",
                    reference_period="2026-07-01",
                    next_expected_release="2027-07-01",
                    max_age_months=24,
                    root=tmp_root,
                )
            self.assertTrue(entry["local_path"].endswith(".docx"), entry["local_path"])
            self.assertIn("1 Short title", (tmp_root / entry["extracted_path"]).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
