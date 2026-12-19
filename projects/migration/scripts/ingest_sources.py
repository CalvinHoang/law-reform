"""Stage 2: Canonical Source Ingestion, SHA-256 Provenance, and Deterministic Extraction.

Fetches official primary legal and statistical sources into projects/migration/sources/raw/,
computes SHA-256 hashes, writes sources/manifest.json, and extracts .docx to line-numbered
plain text and .xlsx sheets to normalized CSVs in sources/extracted/.
"""

import csv
import hashlib
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "sources" / "raw"
EXT_DIR = ROOT / "sources" / "extracted"
MANIFEST_PATH = ROOT / "sources" / "manifest.json"

RAW_DIR.mkdir(parents=True, exist_ok=True)
EXT_DIR.mkdir(parents=True, exist_ok=True)


def get_frl_word_url(title_id: str, volume: int | None = None) -> tuple[str, str]:
    """Resolve the exact latest Word download URL from api.prod.legislation.gov.au."""
    flt = f"titleId eq '{title_id}' and isLatest eq true"
    api_url = f"https://api.prod.legislation.gov.au/v1/Versions?$filter={urllib.parse.quote(flt)}"
    req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    ver = data["value"][0]
    reg_id = ver["registerId"]
    start_date = ver["start"][:10]
    if volume is not None:
        url = f"https://www.legislation.gov.au/{title_id}/{start_date}/{start_date}/text/original/word/{volume}"
    else:
        url = f"https://www.legislation.gov.au/{title_id}/{start_date}/{start_date}/text/original/word"
    return url, reg_id


SOURCES = [
    {
        "id": "migration_act_1958_vol1",
        "title": "Migration Act 1958 (Cth) - Latest Compilation Vol 1 (ss 1-261K)",
        "category": "legislation_primary",
        "filename": "migration_act_1958_vol1_C2026C00522.docx",
        "frl_id": "C1958A00062",
        "frl_vol": 1,
    },
    {
        "id": "migration_act_1958_vol2",
        "title": "Migration Act 1958 (Cth) - Latest Compilation Vol 2 (ss 262-507, Schedule, Endnotes)",
        "category": "legislation_primary",
        "filename": "migration_act_1958_vol2_C2026C00522.docx",
        "frl_id": "C1958A00062",
        "frl_vol": 2,
    },
    {
        "id": "admin_judicial_review_act_2026",
        "title": "Administrative and Judicial Review Legislation Amendment Act 2026 (C2026A00110) - Uncommenced Sch 1 items 29-30",
        "category": "legislation_amending_uncommenced",
        "filename": "admin_judicial_review_act_2026_C2026A00110.docx",
        "frl_id": "C2026A00110",
        "frl_vol": None,
    },
    {
        "id": "migration_regs_1994_vol1",
        "title": "Migration Regulations 1994 (Cth) - Latest Compilation Vol 1 (Parts 1-5)",
        "category": "legislation_subordinate",
        "filename": "migration_regs_1994_vol1_F2026C01333.docx",
        "frl_id": "F1996B03551",
        "frl_vol": 1,
    },
    {
        "id": "migration_regs_2026_points_test",
        "title": "Migration Amendment (Points Test Reform) Regulations 2026 (F2026L01742)",
        "category": "legislation_amending",
        "filename": "migration_regs_2026_points_test_F2026L01742.docx",
        "frl_id": "F2026L01742",
        "frl_vol": None,
    },
    {
        "id": "migration_regs_2026_student_reform",
        "title": "Migration Amendment (Student Visa Reform) Regulations 2026 (F2026L01347)",
        "category": "legislation_amending",
        "filename": "migration_regs_2026_student_reform_F2026L01347.docx",
        "frl_id": "F2026L01347",
        "frl_vol": None,
    },
    {
        "id": "treasury_fiona_chartdata",
        "title": "Australian Treasury (2021) - Lifetime Fiscal Impact of the Australian Permanent Migration Program (FIONA) Chart Data",
        "category": "fiscal_model_official",
        "filename": "treasury_fiona_2021_chartdata.xlsx",
        "url": "https://treasury.gov.au/sites/default/files/2021-11/p2021-220773-chartdata.xlsx",
    },
    {
        "id": "treasury_fiona_paper",
        "title": "Australian Treasury Working Paper (2021) - Lifetime Fiscal Impact of the Australian Permanent Migration Program (PDF)",
        "category": "fiscal_model_official",
        "filename": "treasury_fiona_2021_paper.pdf",
        "url": "https://treasury.gov.au/sites/default/files/2021-11/p2021-220773-lifetime-fiscal-impact.pdf",
    },
    {
        "id": "abs_overseas_migration_do004",
        "title": "ABS Overseas Migration 2025-26 - Data Cube 4 (34070DO004_202526.xlsx - NOM by Visa/Age)",
        "category": "statistics_abs",
        "filename": "abs_34070DO004_202526.xlsx",
        "url": "https://www.abs.gov.au/statistics/people/population/overseas-migration/2025-26/34070DO004_202526.xlsx",
    },
    {
        "id": "abs_overseas_migration_do001",
        "title": "ABS Overseas Migration 2025-26 - Data Cube 1 (34070DO001_202526.xlsx)",
        "category": "statistics_abs",
        "filename": "abs_34070DO001_202526.xlsx",
        "url": "https://www.abs.gov.au/statistics/people/population/overseas-migration/2025-26/34070DO001_202526.xlsx",
    },
    {
        "id": "abs_overseas_migration_do002",
        "title": "ABS Overseas Migration 2025-26 - Data Cube 2 (34070DO002_202526.xlsx)",
        "category": "statistics_abs",
        "filename": "abs_34070DO002_202526.xlsx",
        "url": "https://www.abs.gov.au/statistics/people/population/overseas-migration/2025-26/34070DO002_202526.xlsx",
    },
    {
        "id": "abs_overseas_migration_do003",
        "title": "ABS Overseas Migration 2025-26 - Data Cube 3 (34070DO003_202526.xlsx)",
        "category": "statistics_abs",
        "filename": "abs_34070DO003_202526.xlsx",
        "url": "https://www.abs.gov.au/statistics/people/population/overseas-migration/2025-26/34070DO003_202526.xlsx",
    },
    {
        "id": "abs_migrant_settlement_outcomes_2026",
        "title": "ABS Migrant Settlement Outcomes 2026 - Data Cube 1 (MSODC01_2026.xlsx)",
        "category": "statistics_abs",
        "filename": "abs_MSODC01_2026.xlsx",
        "url": "https://www.abs.gov.au/statistics/people/people-and-communities/migrant-settlement-outcomes/2026/MSODC01_2026.xlsx",
    },
    {
        "id": "homeaffairs_migration_program_2024_25",
        "title": "Department of Home Affairs - Report on Migration Program 2024-25 (PDF)",
        "category": "statistics_homeaffairs",
        "filename": "homeaffairs_report_migration_program_2024_25.pdf",
        "url": "https://www.homeaffairs.gov.au/research-and-stats/files/report-migration-program-2024-25.pdf",
    },
    {
        "id": "homeaffairs_migration_program_2023_24",
        "title": "Department of Home Affairs - Report on Migration Program 2023-24 (PDF)",
        "category": "statistics_homeaffairs",
        "filename": "homeaffairs_report_migration_program_2023_24.pdf",
        "url": "https://www.homeaffairs.gov.au/research-and-stats/files/report-migration-program-2023-24.pdf",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_magic(path: Path) -> bool:
    head = path.read_bytes()[:8]
    ext = path.suffix.lower()
    if ext in (".docx", ".xlsx"):
        return head.startswith(b"PK")
    if ext == ".pdf":
        return head.startswith(b"%PDF")
    return True


def download_file(url: str, dest: Path) -> tuple[bool, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "*/*",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        dest.write_bytes(data)
        if not validate_magic(dest):
            dest.unlink(missing_ok=True)
            return False, f"Invalid file signature (likely HTML/WAF redirect, {len(data)} bytes)"
        return True, f"HTTP 200 ({len(data):,} bytes)"
    except Exception as e:
        return False, str(e)


def extract_docx_to_txt(docx_path: Path, out_path: Path) -> int:
    """Deterministically extract all paragraphs and table rows from a .docx to plain text."""
    W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    lines: list[str] = []
    with zipfile.ZipFile(docx_path, "r") as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    body = root.find(f"{W_NS}body")
    if body is None:
        return 0

    def para_text(p) -> str:
        parts = []
        for elem in p.iter():
            if elem.tag == f"{W_NS}t" and elem.text:
                parts.append(elem.text)
            elif elem.tag == f"{W_NS}tab":
                parts.append("\t")
            elif elem.tag == f"{W_NS}br":
                parts.append(" ")
        return "".join(parts).strip()

    for child in body:
        if child.tag == f"{W_NS}p":
            txt = para_text(child)
            if txt:
                lines.append(txt)
        elif child.tag == f"{W_NS}tbl":
            for tr in child.findall(f".//{W_NS}tr"):
                cells = []
                for tc in tr.findall(f"{W_NS}tc"):
                    cell_paras = [para_text(p) for p in tc.findall(f"{W_NS}p")]
                    cell_txt = " / ".join(cp for cp in cell_paras if cp)
                    cells.append(cell_txt)
                row_txt = " | ".join(cells).strip()
                if row_txt.replace("|", "").strip():
                    lines.append(row_txt)

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


def slugify(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]+", "_", name).strip("_").lower()


def extract_xlsx_to_csvs(xlsx_path: Path, prefix: str) -> list[dict]:
    """Extract every worksheet in an .xlsx workbook to normalized CSV."""
    wb = openpyxl.load_workbook(xlsx_path, data_only=True, read_only=True)
    outputs = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        csv_name = f"{prefix}__{slugify(sheet_name)}.csv"
        csv_path = EXT_DIR / csv_name
        row_count = 0
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            for row in ws.iter_rows(values_only=True):
                if any(v is not None and str(v).strip() != "" for v in row):
                    writer.writerow(["" if v is None else str(v) for v in row])
                    row_count += 1
        outputs.append({
            "sheet": sheet_name,
            "csv_file": f"sources/extracted/{csv_name}",
            "rows": row_count,
        })
    wb.close()
    return outputs


def main():
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "sources": [],
    }
    for src in SOURCES:
        raw_path = RAW_DIR / src["filename"]
        url = src.get("url")
        reg_id = None
        if "frl_id" in src:
            try:
                url, reg_id = get_frl_word_url(src["frl_id"], src.get("frl_vol"))
            except Exception as e:
                print(f"[RESOLVE ERR] {src['id']}: {e}")
                manifest["sources"].append({
                    "id": src["id"],
                    "title": src["title"],
                    "category": src["category"],
                    "status": "failed",
                    "fetch_note": f"FRL API resolve error: {e}",
                })
                continue

        # Reuse valid cached raw file if already downloaded
        if raw_path.exists() and validate_magic(raw_path):
            ok, msg = True, f"Cached valid file ({raw_path.stat().st_size:,} bytes)"
        else:
            print(f"[FETCH] {src['id']} -> {src['filename']}")
            ok, msg = download_file(url, raw_path)

        entry = {
            "id": src["id"],
            "title": src["title"],
            "category": src["category"],
            "url": url,
            "register_id": reg_id,
            "raw_file": f"sources/raw/{src['filename']}",
            "status": "ok" if ok else "failed",
            "fetch_note": msg,
        }
        if ok:
            entry["bytes"] = raw_path.stat().st_size
            entry["sha256"] = sha256_file(raw_path)
            print(f"  OK [{src['id']}]: {entry['bytes']:,} bytes | sha256={entry['sha256'][:16]}...")
            if raw_path.suffix.lower() == ".docx":
                txt_path = EXT_DIR / (raw_path.stem + ".txt")
                n_lines = extract_docx_to_txt(raw_path, txt_path)
                entry["extracted_txt"] = f"sources/extracted/{txt_path.name}"
                entry["extracted_lines"] = n_lines
                print(f"  EXTRACTED TXT: {n_lines:,} lines -> {txt_path.name}")
            elif raw_path.suffix.lower() == ".xlsx":
                csvs = extract_xlsx_to_csvs(raw_path, raw_path.stem)
                entry["extracted_csvs"] = csvs
                print(f"  EXTRACTED CSVs: {len(csvs)} sheets")
        else:
            print(f"  FAILED [{src['id']}]: {msg}")
        manifest["sources"].append(entry)

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    ok_count = sum(1 for s in manifest["sources"] if s["status"] == "ok")
    print(f"\nDONE: {ok_count}/{len(manifest['sources'])} sources ingested -> {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
