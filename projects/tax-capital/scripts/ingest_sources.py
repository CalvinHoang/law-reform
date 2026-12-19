"""
Stage 2: Canonical Primary Source Ingestion, SHA-256 Provenance & Deterministic Extraction.
Downloads official Australian Commonwealth legislation (.docx + API metadata),
ABS Taxation Revenue & Total Value of Dwellings (.xlsx), Treasury TEIS (.xlsx),
and Budget Paper No. 1 2026-27 (.csv / .xlsx) into projects/tax-capital/sources/raw/.
Computes SHA-256 hashes into sources/manifest.json and extracts .docx to line-numbered .txt.
"""

import hashlib
import json
import os
import re
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "sources" / "raw"
EXT_DIR = BASE_DIR / "sources" / "extracted"
MANIFEST_PATH = BASE_DIR / "sources" / "manifest.json"

RAW_DIR.mkdir(parents=True, exist_ok=True)
EXT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

SOURCES = [
    # --- Legislation (Federal Register of Legislation) ---
    {
        "id": "ffra_2009_comp14",
        "category": "legislation_principal",
        "title": "Federal Financial Relations Act 2009 (Cth) - Compilation No. 14 (C2024C00843)",
        "url": "https://www.legislation.gov.au/C2009A00011/2024-12-11/2024-12-11/text/original/word",
        "filename": "C2024C00843_FFRA2009_Comp14.docx",
    },
    {
        "id": "itra_1986_comp66",
        "category": "legislation_principal",
        "title": "Income Tax Rates Act 1986 (Cth) - Compilation No. 66 (C2026C00300)",
        "url": "https://www.legislation.gov.au/C2004A03348/2026-07-01/2026-07-01/text/original/word",
        "filename": "C2026C00300_ITRA1986_Comp66.docx",
    },
    {
        "id": "itaa_1997_comp269_vol01",
        "category": "legislation_principal",
        "title": "Income Tax Assessment Act 1997 (Cth) - Compilation No. 269 Vol 1 (C2026C00558)",
        "url": "https://www.legislation.gov.au/C2004A05138/2026-12-01/2026-12-01/text/original/word/1",
        "filename": "C2026C00558_ITAA1997_Vol01.docx",
    },
    {
        "id": "itaa_1997_comp269_vol02",
        "category": "legislation_principal",
        "title": "Income Tax Assessment Act 1997 (Cth) - Compilation No. 269 Vol 2 (C2026C00558)",
        "url": "https://www.legislation.gov.au/C2004A05138/2026-12-01/2026-12-01/text/original/word/2",
        "filename": "C2026C00558_ITAA1997_Vol02.docx",
    },
    {
        "id": "itaa_1997_comp269_vol03",
        "category": "legislation_principal",
        "title": "Income Tax Assessment Act 1997 (Cth) - Compilation No. 269 Vol 3 (C2026C00558)",
        "url": "https://www.legislation.gov.au/C2004A05138/2026-12-01/2026-12-01/text/original/word/3",
        "filename": "C2026C00558_ITAA1997_Vol03.docx",
    },
    {
        "id": "itaa_1997_comp269_vol04",
        "category": "legislation_principal",
        "title": "Income Tax Assessment Act 1997 (Cth) - Compilation No. 269 Vol 4 (C2026C00558)",
        "url": "https://www.legislation.gov.au/C2004A05138/2026-12-01/2026-12-01/text/original/word/4",
        "filename": "C2026C00558_ITAA1997_Vol04.docx",
    },
    {
        "id": "itaa_1997_comp269_vol12",
        "category": "legislation_principal",
        "title": "Income Tax Assessment Act 1997 (Cth) - Compilation No. 269 Vol 12 (Definitions Div 995)",
        "url": "https://www.legislation.gov.au/C2004A05138/2026-12-01/2026-12-01/text/original/word/12",
        "filename": "C2026C00558_ITAA1997_Vol12.docx",
    },
    # --- Uncommenced Future-Law Amending Acts (commencing 2027-01-01) ---
    {
        "id": "tla_tax_reform3_2026",
        "category": "legislation_future_amending",
        "title": "Treasury Laws Amendment (Tax Reform No. 3) Act 2026 (Cth) (C2026A00112)",
        "url": "https://www.legislation.gov.au/C2026A00112/2026-12-02/2026-12-02/text/original/word",
        "filename": "C2026A00112_TLA_TaxReform3_2026.docx",
    },
    {
        "id": "itra_mintax_trusts_2026",
        "category": "legislation_future_amending",
        "title": "Income Tax Rates Amendment (Minimum Tax on Discretionary Trusts) Act 2026 (Cth) (C2026A00113)",
        "url": "https://www.legislation.gov.au/C2026A00113/2026-12-02/2026-12-02/text/original/word",
        "filename": "C2026A00113_ITRA_MinTaxTrusts_2026.docx",
    },
    # --- API Metadata Snapshots ---
    {
        "id": "api_meta_itaa1997",
        "category": "legislation_api_metadata",
        "title": "FRL API v1 Metadata + Versions: Income Tax Assessment Act 1997 (C2004A05138)",
        "url": "https://api.prod.legislation.gov.au/v1/titles/C2004A05138?$expand=versions",
        "filename": "api_C2004A05138_versions.json",
    },
    {
        "id": "api_meta_ffra2009",
        "category": "legislation_api_metadata",
        "title": "FRL API v1 Metadata + Versions: Federal Financial Relations Act 2009 (C2009A00011)",
        "url": "https://api.prod.legislation.gov.au/v1/titles/C2009A00011?$expand=versions",
        "filename": "api_C2009A00011_versions.json",
    },
    {
        "id": "api_meta_itra1986",
        "category": "legislation_api_metadata",
        "title": "FRL API v1 Metadata + Versions: Income Tax Rates Act 1986 (C2004A03348)",
        "url": "https://api.prod.legislation.gov.au/v1/titles/C2004A03348?$expand=versions",
        "filename": "api_C2004A03348_versions.json",
    },
    # --- ABS Official Fiscal & Housing Datasets ---
    {
        "id": "abs_tax_rev_2024_25_t1",
        "category": "abs_fiscal_data",
        "title": "ABS Taxation Revenue, Australia 2024-25 - Data Cube 1 (55060DO001_202425.xlsx)",
        "url": "https://www.abs.gov.au/statistics/economy/government/taxation-revenue-australia/2024-25/55060DO001_202425.xlsx",
        "filename": "ABS_55060DO001_202425.xlsx",
    },
    {
        "id": "abs_tax_rev_2024_25_t2",
        "category": "abs_fiscal_data",
        "title": "ABS Taxation Revenue, Australia 2024-25 - Data Cube 2 (55060DO002_202425.xlsx)",
        "url": "https://www.abs.gov.au/statistics/economy/government/taxation-revenue-australia/2024-25/55060DO002_202425.xlsx",
        "filename": "ABS_55060DO002_202425.xlsx",
    },
    {
        "id": "abs_dwellings_sep2026",
        "category": "abs_housing_data",
        "title": "ABS Total Value of Dwellings, Sep Qtr 2026 (643201.xlsx)",
        "url": "https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/total-value-dwellings/sep-quarter-2026/643201.xlsx",
        "filename": "ABS_643201_Dwellings_Sep2026.xlsx",
    },
    # --- Treasury TEIS & Budget Paper No. 1 (2026-27) ---
    {
        "id": "treasury_teis_2024_25",
        "category": "treasury_tax_expenditures",
        "title": "Treasury Tax Expenditures and Insights Statement 2024-25 - Chart & Table Data",
        "url": "https://treasury.gov.au/sites/default/files/2024-12/p2024-607085-chart-data.xlsx",
        "filename": "Treasury_TEIS_2024_25_chart_data.xlsx",
    },
    {
        "id": "budget_2026_27_bp1_s5_t1",
        "category": "budget_paper_1",
        "title": "Budget 2026-27 BP1 Statement 5 Table 1: Australian Government Cash Receipts",
        "url": "https://budget.gov.au/content/bp1/download/bp1_s5-online_t1.csv",
        "filename": "Budget_2026_27_BP1_s5_t1.csv",
    },
    {
        "id": "budget_2026_27_bp1_s5_t2",
        "category": "budget_paper_1",
        "title": "Budget 2026-27 BP1 Statement 5 Table 2: Major Categories of Cash Receipts (% GDP)",
        "url": "https://budget.gov.au/content/bp1/download/bp1_s5-online_t2.csv",
        "filename": "Budget_2026_27_BP1_s5_t2.csv",
    },
    {
        "id": "budget_2026_27_bp1_s5_t3",
        "category": "budget_paper_1",
        "title": "Budget 2026-27 BP1 Statement 5 Table 3: Australian Government Accrual Revenue",
        "url": "https://budget.gov.au/content/bp1/download/bp1_s5-online_t3.csv",
        "filename": "Budget_2026_27_BP1_s5_t3.csv",
    },
    {
        "id": "budget_2026_27_bp1_s2_gdp",
        "category": "budget_paper_1",
        "title": "Budget 2026-27 BP1 Statement 2: Nominal GDP Data",
        "url": "https://budget.gov.au/content/bp1/download/bp1_s2-data-nominal-GDP.xlsx",
        "filename": "Budget_2026_27_BP1_s2_nominal_GDP.xlsx",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_docx_to_txt(docx_path: Path, txt_path: Path) -> int:
    """Deterministically extract all paragraphs and table rows from a .docx file."""
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines = []
    with zipfile.ZipFile(docx_path, "r") as z:
        xml_bytes = z.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    body = root.find("w:body", ns)
    if body is None:
        return 0
    for child in body:
        tag = child.tag.split("}")[-1]
        if tag == "p":
            texts = [t.text for t in child.findall(".//w:t", ns) if t.text]
            line = "".join(texts).strip()
            if line:
                lines.append(line)
        elif tag == "tbl":
            for tr in child.findall(".//w:tr", ns):
                cells = []
                for tc in tr.findall("./w:tc", ns):
                    ctexts = [t.text for t in tc.findall(".//w:t", ns) if t.text]
                    cells.append(" ".join("".join(ctexts).split()))
                row_line = " | ".join(cells).strip()
                if row_line and row_line != "|":
                    lines.append(row_line)
    with open(txt_path, "w", encoding="utf-8") as f:
        for idx, l in enumerate(lines, 1):
            f.write(f"{idx:06d}: {l}\n")
    return len(lines)


def main():
    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "project": "tax-capital",
        "sources": [],
    }
    for s in SOURCES:
        out_path = RAW_DIR / s["filename"]
        print(f"Fetching {s['id']} -> {s['filename']} ...", flush=True)
        try:
            req = urllib.request.Request(s["url"], headers=HEADERS)
            with urllib.request.urlopen(req, timeout=45) as r:
                data = r.read()
            with open(out_path, "wb") as f:
                f.write(data)
            digest = sha256_file(out_path)
            rec = {
                **s,
                "local_path": str(out_path.relative_to(BASE_DIR)).replace("\\", "/"),
                "size_bytes": len(data),
                "sha256": digest,
                "status": "verified",
            }
            if out_path.suffix.lower() == ".docx":
                txt_path = EXT_DIR / (out_path.stem + ".txt")
                n_lines = extract_docx_to_txt(out_path, txt_path)
                rec["extracted_txt"] = str(txt_path.relative_to(BASE_DIR)).replace("\\", "/")
                rec["extracted_lines"] = n_lines
                print(f"  OK ({len(data):,} bytes, sha256={digest[:12]}..., {n_lines:,} lines)")
            else:
                print(f"  OK ({len(data):,} bytes, sha256={digest[:12]}...)")
            manifest["sources"].append(rec)
        except Exception as e:
            print(f"  ERROR: {e}")
            manifest["sources"].append({**s, "status": "error", "error": str(e)})

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    ok_count = sum(1 for x in manifest["sources"] if x["status"] == "verified")
    print(f"\nIngestion complete: {ok_count}/{len(SOURCES)} verified. Manifest saved to {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
