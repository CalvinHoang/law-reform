"""
Stage 2: Deterministic primary-source ingestion pipeline for Regulation & Modern Awards Reform.

Downloads canonical government files (.docx, .xlsx, .pdf) from:
- Federal Register of Legislation API (api.prod.legislation.gov.au)
- Australian Bureau of Statistics (abs.gov.au)
- Productivity Commission (assets.pc.gov.au)

Computes SHA-256 hashes for every raw file, extracts line-numbered plain text
(.txt) for every .docx and normalized CSVs for key .xlsx workbooks, and writes
sources/manifest.json.
"""

from __future__ import annotations

import csv
import hashlib
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "sources" / "raw"
EXT_DIR = ROOT / "sources" / "extracted"
MANIFEST_PATH = ROOT / "sources" / "manifest.json"

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Regulation-Awards-Reform/1.0"}

SOURCES = [
    {
        "id": "legislation_act_2003_c39",
        "title": "Legislation Act 2003 (Cth) — Compilation No. 39",
        "register_id": "C2019C00084",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='C2019C00084',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=0,rectificationVersionNumber=0)",
        "filename": "C2019C00084_legislation_act_2003_comp39.docx",
        "format": "docx",
        "effective_date": "2019-02-24",
    },
    {
        "id": "leomr_2015_c25",
        "title": "Legislation (Exemptions and Other Matters) Regulation 2015 (Cth) — Compilation No. 25",
        "register_id": "F2026C01317",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='F2026C01317',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=0,rectificationVersionNumber=0)",
        "filename": "F2026C01317_leomr_2015_comp25.docx",
        "format": "docx",
        "effective_date": "2026-12-11",
    },
    {
        "id": "fair_work_act_2009_c73_vol1",
        "title": "Fair Work Act 2009 (Cth) — Compilation No. 73, Volume 1 (ss 1-257)",
        "register_id": "C2026C00355",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='C2026C00355',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=1,rectificationVersionNumber=0)",
        "filename": "C2026C00355_fair_work_act_2009_comp73_vol1.docx",
        "format": "docx",
        "effective_date": "2026-07-07",
    },
    {
        "id": "fair_work_act_2009_c73_vol2",
        "title": "Fair Work Act 2009 (Cth) — Compilation No. 73, Volume 2 (ss 258-536NK)",
        "register_id": "C2026C00355",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='C2026C00355',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=2,rectificationVersionNumber=0)",
        "filename": "C2026C00355_fair_work_act_2009_comp73_vol2.docx",
        "format": "docx",
        "effective_date": "2026-07-07",
    },
    {
        "id": "fair_work_act_2009_c73_vol3",
        "title": "Fair Work Act 2009 (Cth) — Compilation No. 73, Volume 3 (ss 536NL-800)",
        "register_id": "C2026C00355",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='C2026C00355',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=3,rectificationVersionNumber=0)",
        "filename": "C2026C00355_fair_work_act_2009_comp73_vol3.docx",
        "format": "docx",
        "effective_date": "2026-07-07",
    },
    {
        "id": "fair_work_act_2009_c73_vol4",
        "title": "Fair Work Act 2009 (Cth) — Compilation No. 73, Volume 4 (Schedules & Endnotes)",
        "register_id": "C2026C00355",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='C2026C00355',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=4,rectificationVersionNumber=0)",
        "filename": "C2026C00355_fair_work_act_2009_comp73_vol4.docx",
        "format": "docx",
        "effective_date": "2026-07-07",
    },
    {
        "id": "wrla_building_coop_2026",
        "title": "Workplace Relations Legislation Amendment (Building Cooperative Workplaces No. 1) Act 2026 (No. 62, 2026) — includes uncommenced items 10-18",
        "register_id": "C2026A00062",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='C2026A00062',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=0,rectificationVersionNumber=0)",
        "filename": "C2026A00062_building_coop_workplaces_2026.docx",
        "format": "docx",
        "effective_date": "2026-07-06",
    },
    {
        "id": "abs_mfp_2024_25_t1",
        "title": "ABS Estimates of Industry Multifactor Productivity 2024-25 (5260.0.55.002) — Data Cube 1",
        "register_id": "ABS-5260.0.55.002-2024-25-1",
        "source_url": "https://www.abs.gov.au/statistics/industry/industry-overview/estimates-industry-multifactor-productivity/2024-25/52600550021_2025.xlsx",
        "filename": "52600550021_2025.xlsx",
        "format": "xlsx",
        "effective_date": "2025-11-01",
    },
    {
        "id": "abs_mfp_2024_25_t2",
        "title": "ABS Estimates of Industry Multifactor Productivity 2024-25 (5260.0.55.002) — Data Cube 2",
        "register_id": "ABS-5260.0.55.002-2024-25-2",
        "source_url": "https://www.abs.gov.au/statistics/industry/industry-overview/estimates-industry-multifactor-productivity/2024-25/52600550022_2025.xlsx",
        "filename": "52600550022_2025.xlsx",
        "format": "xlsx",
        "effective_date": "2025-11-01",
    },
    {
        "id": "abs_eeh_may2025_do009",
        "title": "ABS Employee Earnings and Hours, May 2025 (6306.0) — Data Cube 9 (Method of Setting Pay)",
        "register_id": "ABS-6306.0-202505-DO009",
        "source_url": "https://www.abs.gov.au/statistics/labour/earnings-and-working-conditions/employee-earnings-and-hours-australia/may-2025/63060DO009_202505.xlsx",
        "filename": "63060DO009_202505.xlsx",
        "format": "xlsx",
        "effective_date": "2025-05-01",
    },
    {
        "id": "abs_eeh_may2025_do010",
        "title": "ABS Employee Earnings and Hours, May 2025 (6306.0) — Data Cube 10 (Method of Setting Pay)",
        "register_id": "ABS-6306.0-202505-DO010",
        "source_url": "https://www.abs.gov.au/statistics/labour/earnings-and-working-conditions/employee-earnings-and-hours-australia/may-2025/63060DO010_202505.xlsx",
        "filename": "63060DO010_202505.xlsx",
        "format": "xlsx",
        "effective_date": "2025-05-01",
    },
    {
        "id": "abs_ana_sep2026_key",
        "title": "ABS Australian National Accounts Sep 2026 (5206.0) — Table 1 Key Aggregates",
        "register_id": "ABS-5206.0-202609-T1",
        "source_url": "https://www.abs.gov.au/statistics/economy/national-accounts/australian-national-accounts-national-income-expenditure-and-product/sep-2026/5206001_Key_Aggregates.xlsx",
        "filename": "5206001_Key_Aggregates.xlsx",
        "format": "xlsx",
        "effective_date": "2026-09-30",
    },
    {
        "id": "abs_ana_sep2026_gva",
        "title": "ABS Australian National Accounts Sep 2026 (5206.0) — Table 6 Industry GVA",
        "register_id": "ABS-5206.0-202609-T6",
        "source_url": "https://www.abs.gov.au/statistics/economy/national-accounts/australian-national-accounts-national-income-expenditure-and-product/sep-2026/5206006_Industry_GVA.xlsx",
        "filename": "5206006_Industry_GVA.xlsx",
        "format": "xlsx",
        "effective_date": "2026-09-30",
    },
    {
        "id": "pc_inquiry_factsheet6_wr",
        "title": "Productivity Commission 5-Year Productivity Inquiry — Factsheet 6: Workplace Relations",
        "register_id": "PC-2023-FS6-WR",
        "source_url": "https://assets.pc.gov.au/inquiries/completed/productivity/report/productivity-factsheet6-workplace-relations.pdf",
        "filename": "productivity-factsheet6-workplace-relations.pdf",
        "format": "pdf",
        "effective_date": "2023-03-17",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    dest.write_bytes(data)


def extract_docx_to_txt(docx_path: Path, txt_path: Path) -> int:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines: list[str] = []
    with zipfile.ZipFile(docx_path, "r") as zf:
        xml_bytes = zf.read("word/document.xml")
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
                    ctext = " ".join(
                        "".join(t.text for t in p.findall(".//w:t", ns) if t.text).strip()
                        for p in tc.findall(".//w:p", ns)
                    ).strip()
                    cells.append(ctext)
                row_str = " | ".join(cells).strip()
                if row_str and row_str.replace("|", "").strip():
                    lines.append(row_str)
    with txt_path.open("w", encoding="utf-8", newline="\n") as f:
        for idx, line in enumerate(lines, start=1):
            f.write(f"L{idx:05d}: {line}\n")
    return len(lines)


def extract_xlsx_index(xlsx_path: Path, out_dir: Path, prefix: str) -> dict:
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    sheet_info = {}
    for name in wb.sheetnames:
        ws = wb[name]
        safe = "".join(c if c.isalnum() else "_" for c in name).strip("_")[:40]
        csv_path = out_dir / f"{prefix}__{safe}.csv"
        row_count = 0
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            for row in ws.iter_rows(values_only=True):
                if any(v is not None for v in row):
                    writer.writerow(["" if v is None else str(v) for v in row])
                    row_count += 1
        sheet_info[name] = {"csv": csv_path.name, "rows": row_count}
    wb.close()
    return sheet_info


def fetch_frl_live_snapshot(dest: Path) -> dict:
    def get_json(url: str):
        req = urllib.request.Request(url, headers={**HEADERS, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))

    counts = {}
    for key, flt in [
        ("in_force_legislative_instruments", "isInForce eq true and collection eq 'LegislativeInstrument'"),
        ("total_registered_legislative_instruments", "collection eq 'LegislativeInstrument'"),
        ("in_force_acts", "isInForce eq true and collection eq 'Act'"),
        ("total_registered_acts", "collection eq 'Act'"),
    ]:
        q = urllib.parse.quote(flt)
        d = get_json(f"https://api.prod.legislation.gov.au/v1/titles?$filter={q}&$count=true&$top=1")
        counts[key] = d.get("@odata.count")

    titles = {}
    for tid in ["C2004A01224", "F2015L01475", "C2009A00028"]:
        td = get_json(f"https://api.prod.legislation.gov.au/v1/titles/{tid}")
        vd = get_json(f"https://api.prod.legislation.gov.au/v1/versions?$filter=titleId%20eq%20'{tid}'&$orderby=start%20desc&$top=5")
        titles[tid] = {
            "name": td.get("name"),
            "status": td.get("status"),
            "hasCommencedUnincorporatedAmendments": td.get("hasCommencedUnincorporatedAmendments"),
            "recent_versions": [
                {
                    "registerId": v.get("registerId"),
                    "start": v.get("start"),
                    "end": v.get("end"),
                    "isLatest": v.get("isLatest"),
                    "compilationNumber": v.get("compilationNumber"),
                }
                for v in vd.get("value", [])
            ],
        }

    payload = {
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "api_base": "https://api.prod.legislation.gov.au/v1",
        "counts": counts,
        "titles": titles,
    }
    dest.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    EXT_DIR.mkdir(parents=True, exist_ok=True)

    manifest_entries = []
    for src in SOURCES:
        raw_path = RAW_DIR / src["filename"]
        if not raw_path.exists():
            print(f"Downloading {src['id']} -> {raw_path.name} ...")
            download(src["source_url"], raw_path)
        else:
            print(f"Using cached {src['id']} -> {raw_path.name}")
        digest = sha256_file(raw_path)
        size = raw_path.stat().st_size
        entry = {
            **src,
            "raw_path": f"sources/raw/{raw_path.name}",
            "size_bytes": size,
            "sha256": digest,
            "ingested_utc": datetime.now(timezone.utc).isoformat(),
        }
        if src["format"] == "docx":
            txt_path = EXT_DIR / f"{raw_path.stem}.txt"
            nlines = extract_docx_to_txt(raw_path, txt_path)
            entry["extracted_path"] = f"sources/extracted/{txt_path.name}"
            entry["extracted_lines"] = nlines
            print(f"  OK {size:,} bytes | SHA256={digest[:12]}... | {nlines:,} lines")
        elif src["format"] == "xlsx":
            sheets = extract_xlsx_index(raw_path, EXT_DIR, raw_path.stem)
            entry["extracted_sheets"] = sheets
            print(f"  OK {size:,} bytes | SHA256={digest[:12]}... | {len(sheets)} sheets")
        else:
            print(f"  OK {size:,} bytes | SHA256={digest[:12]}...")
        manifest_entries.append(entry)

    # Live FRL API snapshot
    snap_path = RAW_DIR / "frl_live_instrument_counts.json"
    print("Capturing FRL live API snapshot...")
    snap = fetch_frl_live_snapshot(snap_path)
    snap_digest = sha256_file(snap_path)
    manifest_entries.append(
        {
            "id": "frl_live_api_snapshot",
            "title": "Federal Register of Legislation Live API Snapshot (In-Force Instrument Counts & Target Title Versions)",
            "register_id": "FRL-API-V1-LIVE",
            "source_url": "https://api.prod.legislation.gov.au/v1/titles",
            "filename": snap_path.name,
            "format": "json",
            "effective_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "raw_path": f"sources/raw/{snap_path.name}",
            "size_bytes": snap_path.stat().st_size,
            "sha256": snap_digest,
            "ingested_utc": datetime.now(timezone.utc).isoformat(),
        }
    )
    print(f"  OK FRL snapshot | SHA256={snap_digest[:12]}... | counts={snap['counts']}")

    manifest = {
        "project": "regulation-awards",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_count": len(manifest_entries),
        "sources": manifest_entries,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nManifest written to {MANIFEST_PATH} ({len(manifest_entries)} verified sources).")


if __name__ == "__main__":
    main()
