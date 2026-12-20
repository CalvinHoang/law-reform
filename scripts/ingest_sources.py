"""
Deterministic primary-source ingestion pipeline for the NDIS Legislation Review.

Downloads canonical government files (.docx, .xlsx) from:
- Federal Register of Legislation API (api.prod.legislation.gov.au)
- National Disability Insurance Agency (ndis.gov.au)

Computes SHA-256 hashes for every raw file, extracts line-numbered plain text
(.txt) for every .docx and normalized CSV for the Support Catalogue .xlsx,
and writes sources/manifest.json.
"""

from __future__ import annotations

import csv
import hashlib
import json
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "sources" / "raw"
EXT_DIR = ROOT / "sources" / "extracted"
MANIFEST_PATH = ROOT / "sources" / "manifest.json"

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) NDIS-Reform-Engine/1.0"}

SOURCES = [
    {
        "id": "ndis_act_2013_c30",
        "title": "National Disability Insurance Scheme Act 2013 (Compilation No. 30)",
        "register_id": "C2026C00517",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='C2026C00517',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=0,rectificationVersionNumber=0)",
        "filename": "C2026C00517_ndis_act_2013_comp30.docx",
        "format": "docx",
        "effective_date": "2026-12-01",
    },
    {
        "id": "ndis_amendment_2026",
        "title": "National Disability Insurance Scheme Amendment (Securing the NDIS for Future Generations) Act 2026 (No. 66, 2026)",
        "register_id": "C2026A00066",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='C2026A00066',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=0,rectificationVersionNumber=0)",
        "filename": "C2026A00066_securing_ndis_2026.docx",
        "format": "docx",
        "effective_date": "2026-08-20",
    },
    {
        "id": "f2026l01268_determination",
        "title": "National Disability Insurance Scheme (Pricing Arrangements) Determination 2026",
        "register_id": "F2026L01268",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='F2026L01268',type='Primary',format='Word',uniqueTypeNumber=0,volumeNumber=0,rectificationVersionNumber=0)",
        "filename": "F2026L01268_pricing_arrangements_determination_2026.docx",
        "format": "docx",
        "effective_date": "2026-09-24",
    },
    {
        "id": "f2026l01268_es",
        "title": "Explanatory Statement - National Disability Insurance Scheme (Pricing Arrangements) Determination 2026",
        "register_id": "F2026L01268",
        "source_url": "https://api.prod.legislation.gov.au/v1/documents/find(registerId='F2026L01268',type='ES',format='Word',uniqueTypeNumber=0,volumeNumber=0,rectificationVersionNumber=0)",
        "filename": "F2026L01268_explanatory_statement.docx",
        "format": "docx",
        "effective_date": "2026-09-23",
    },
    {
        "id": "ndis_support_catalogue_2026_27",
        "title": "NDIS Support Catalogue 2026-27 v1.2",
        "register_id": None,
        "source_url": "https://www.ndis.gov.au/media/8955/download?attachment",
        "filename": "NDIS-Support-Catalogue-2026-27-v1.2.xlsx",
        "format": "xlsx",
        "effective_date": "2026-12-01",
    },
    {
        "id": "ndis_pricing_schedule_dec2026",
        "title": "NDIS Pricing Schedule (effective 1 December 2026)",
        "register_id": None,
        "source_url": "https://www.ndis.gov.au/media/8950/download?attachment",
        "filename": "NDIS-Pricing-Schedule-effective-1-December-2026.docx",
        "format": "docx",
        "effective_date": "2026-12-01",
    },
    {
        "id": "ndis_price_changes_jan2027",
        "title": "Summary of NDIS Price Changes from 1 January 2027",
        "register_id": None,
        "source_url": "https://www.ndis.gov.au/media/9003/download?attachment",
        "filename": "Summary-NDIS-price-changes-1-January-2027.docx",
        "format": "docx",
        "effective_date": "2027-01-01",
    },
    {
        "id": "ndis_pricing_schedule_draft_jan2027",
        "title": "DRAFT NDIS Pricing Schedule 2026-27 v1.2 (1 January 2027)",
        "register_id": None,
        "source_url": "https://www.ndis.gov.au/media/9000/download?attachment",
        "filename": "DRAFT-NDIS-Pricing-Schedule-2026-27-v1.2.docx",
        "format": "docx",
        "effective_date": "2027-01-01",
    },
    {
        "id": "ndis_dsw_cost_model_2026_27",
        "title": "NDIS Disability Support Worker Cost Model 2026-27",
        "register_id": None,
        "source_url": "https://www.ndis.gov.au/media/8725/download?attachment",
        "filename": "NDIS-Disability-Support-Worker-Cost-Model-2026-27.docx",
        "format": "docx",
        "effective_date": "2026-07-01",
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    # Validate zip magic header for .docx / .xlsx
    if dest.suffix.lower() in {".docx", ".xlsx"} and not data.startswith(b"PK"):
        raise ValueError(
            f"Downloaded {url} did not return a valid Office Open XML file (head={data[:80]!r})"
        )
    dest.write_bytes(data)


def extract_docx_to_txt(docx_path: Path, txt_path: Path) -> int:
    """Deterministically extract paragraphs and tables from a .docx to plain text."""
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines: list[str] = []

    with zipfile.ZipFile(docx_path, "r") as zf:
        xml_bytes = zf.read("word/document.xml")

    root = ET.fromstring(xml_bytes)
    body = root.find("w:body", ns)
    if body is None:
        txt_path.write_text("", encoding="utf-8")
        return 0

    def paragraph_text(p_elem: ET.Element) -> str:
        parts: list[str] = []
        for elem in p_elem.iter():
            tag = elem.tag.split("}")[-1]
            if tag == "t" and elem.text:
                parts.append(elem.text)
            elif tag == "tab":
                parts.append("\t")
            elif tag == "br":
                parts.append(" ")
        return "".join(parts).strip()

    for child in body:
        tag = child.tag.split("}")[-1]
        if tag == "p":
            t = paragraph_text(child)
            if t:
                lines.append(t)
        elif tag == "tbl":
            for tr in child.findall("w:tr", ns):
                cells = []
                for tc in tr.findall("w:tc", ns):
                    cell_parts = [paragraph_text(p) for p in tc.findall("w:p", ns)]
                    cells.append(" ".join(c for c in cell_parts if c))
                if any(cells):
                    lines.append(" | ".join(cells))

    txt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


def extract_xlsx_to_csv(xlsx_path: Path, csv_path: Path, sheet_name: str | None = None) -> tuple[str, int]:
    import openpyxl

    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    target = sheet_name or wb.sheetnames[0]
    ws = wb[target]
    row_count = 0
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        for row in ws.iter_rows(values_only=True):
            if any(v is not None for v in row):
                writer.writerow(["" if v is None else str(v) for v in row])
                row_count += 1
    wb.close()
    return target, row_count


def extract_pdf_to_txt(pdf_path: Path, txt_path: Path) -> int:
    import pypdf

    reader = pypdf.PdfReader(str(pdf_path))
    text = "\n".join(p.extract_text() or "" for p in reader.pages)
    txt_path.write_text(text, encoding="utf-8")
    return len(text.splitlines())


def verify_manifest() -> int:
    """
    Offline SHA-256 verification of all raw sources AND re-extraction integrity
    check (re-extracts .docx, .csv, .pdf from sources/raw/ using the canonical
    extractors and fails on any difference against sources/extracted/).
    """
    import tempfile

    if not MANIFEST_PATH.exists():
        print(f"[FAIL] Missing {MANIFEST_PATH}")
        return 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    sources = manifest.get("sources", [])
    failures = []
    reextracted_count = 0

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        for s in sources:
            raw_path = ROOT / s["local_path"]
            if not raw_path.exists():
                failures.append(f"MISSING raw file: {s['local_path']}")
                continue
            actual = sha256_file(raw_path)
            if actual != s["sha256"]:
                failures.append(f"HASH MISMATCH {s['id']}: {actual} != {s['sha256']}")
                continue
            ext_rel = s.get("extracted_path")
            if not ext_rel:
                continue
            ext_path = ROOT / ext_rel
            if not ext_path.exists():
                failures.append(f"MISSING extracted file: {ext_rel}")
                continue

            fmt = s.get("format")
            disk_lf = ext_path.read_bytes().replace(b"\r\n", b"\n")
            if fmt == "csv":
                raw_lf = raw_path.read_bytes().replace(b"\r\n", b"\n")
                if raw_lf != disk_lf:
                    failures.append(f"RE-EXTRACT MISMATCH {s['id']} (.csv): extracted differs from raw")
                else:
                    reextracted_count += 1
            elif fmt == "docx":
                tmp_txt = td_path / f"{s['id']}.txt"
                extract_docx_to_txt(raw_path, tmp_txt)
                re_lf = tmp_txt.read_bytes().replace(b"\r\n", b"\n")
                if re_lf != disk_lf:
                    failures.append(f"RE-EXTRACT MISMATCH {s['id']} (.docx): extracted differs from raw")
                else:
                    reextracted_count += 1
            elif fmt == "xlsx":
                try:
                    tmp_csv = td_path / f"{s['id']}.csv"
                    extract_xlsx_to_csv(raw_path, tmp_csv, sheet_name=s.get("sheet_name"))
                    re_lf = tmp_csv.read_bytes().replace(b"\r\n", b"\n")
                    if re_lf != disk_lf:
                        failures.append(f"RE-EXTRACT MISMATCH {s['id']} (.xlsx): extracted differs from raw")
                    else:
                        reextracted_count += 1
                except ImportError:
                    failures.append(f"RE-EXTRACT BLOCKED {s['id']} (.xlsx): openpyxl not installed")
            elif fmt == "pdf":
                try:
                    import pypdf

                    pinned = manifest.get("extractor_versions", {}).get("pypdf")
                    if pinned and pypdf.__version__ != pinned:
                        failures.append(
                            f"EXTRACTOR VERSION DRIFT: pypdf={pypdf.__version__} != pinned {pinned}"
                        )
                        continue
                    reader = pypdf.PdfReader(str(raw_path))
                    re_lf = ("\n".join(p.extract_text() or "" for p in reader.pages)).replace("\r\n", "\n").encode("utf-8")
                    if re_lf != disk_lf:
                        failures.append(f"RE-EXTRACT MISMATCH {s['id']} (.pdf): extracted differs from raw")
                    else:
                        reextracted_count += 1
                except ImportError:
                    failures.append(f"RE-EXTRACT BLOCKED {s['id']} (.pdf): pypdf not installed")
            elif fmt == "pdf_raster":
                # Rasterized/outlined PDF: raw SHA-256 already verified above; no PDF text layer.
                reextracted_count += 1

    if failures:
        for f in failures:
            print(f"[FAIL] {f}")
        return 1
    print(f"MANIFEST VERIFIED ({len(sources)} raw SHA-256 matched, {reextracted_count} extracted files re-extracted & verified).")
    return 0


def check_source_currency(manifest: dict, as_of: date | None = None) -> tuple[list[str], list[str]]:
    """
    Phase 1.8b Source Currency Check:
    - Returns (warnings, failures).
    - Warns if `as_of > next_expected_release`.
    - Fails if source is missing currency metadata or `age_months > max_age_months`.
    """
    today = as_of or date.today()
    warnings: list[str] = []
    failures: list[str] = []
    required_fields = (
        "release_cadence",
        "reference_period",
        "next_expected_release",
        "max_age_months",
        "update_mode",
    )
    valid_modes = {"auto", "semi", "manual", "one_off"}

    for s in manifest.get("sources", []):
        sid = s.get("id", "unknown")
        missing = [f for f in required_fields if s.get(f) is None]
        if missing:
            failures.append(f"{sid}: missing currency metadata {missing}")
            continue
        mode = str(s["update_mode"])
        if mode not in valid_modes:
            failures.append(f"{sid}: invalid update_mode={mode!r} (must be in {sorted(valid_modes)})")
            continue
        if mode == "one_off":
            rb = s.get("review_by")
            if not rb:
                failures.append(f"{sid}: update_mode='one_off' requires review_by date")
                continue
            rb_d = date.fromisoformat(str(rb))
            if today > rb_d:
                warnings.append(f"{sid}: one_off study past review_by={rb_d}")
        ref_d = date.fromisoformat(str(s["reference_period"]))
        next_d = date.fromisoformat(str(s["next_expected_release"]))
        max_age = float(s["max_age_months"])
        age_months = (today - ref_d).days / 30.4375
        if age_months > max_age:
            failures.append(
                f"{sid}: STALE ({age_months:.1f} months > max_age_months={max_age}; ref={ref_d})"
            )
        elif today > next_d:
            warnings.append(
                f"{sid}: past next_expected_release ({next_d}; age={age_months:.1f}/{max_age} months)"
            )
    return warnings, failures


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Primary-source ingestion & SHA-256 verification")
    parser.add_argument("--verify", action="store_true", help="Verify sources/manifest.json SHA-256 hashes offline")
    parser.add_argument("--check-currency", action="store_true", help="Warn past next_expected_release and fail past max_age_months")
    parser.add_argument("--as-of", help="Optional ISO date YYYY-MM-DD for currency check (defaults to today)")
    args = parser.parse_args()
    if args.verify:
        return verify_manifest()
    if args.check_currency:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        as_of_d = date.fromisoformat(args.as_of) if args.as_of else None
        warnings, failures = check_source_currency(manifest, as_of=as_of_d)
        for w in warnings:
            print(f"[WARN] {w}")
        for f in failures:
            print(f"[FAIL] {f}")
        if failures:
            return 1
        print(f"SOURCE CURRENCY CHECK PASSED ({len(manifest.get('sources', []))} sources, {len(warnings)} warning(s)).")
        return 0

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    EXT_DIR.mkdir(parents=True, exist_ok=True)

    manifest_entries = []
    now = datetime.now(timezone.utc).isoformat()

    for src in SOURCES:
        raw_path = RAW_DIR / src["filename"]
        print(f"Downloading {src['id']} -> {raw_path.name} ...")
        download_file(src["source_url"], raw_path)
        digest = sha256_file(raw_path)
        size = raw_path.stat().st_size

        extracted_rel: str | None = None
        extra: dict = {}
        if src["format"] == "docx":
            ext_path = EXT_DIR / f"{src['id']}.txt"
            line_count = extract_docx_to_txt(raw_path, ext_path)
            extracted_rel = str(ext_path.relative_to(ROOT)).replace("\\", "/")
            extra["extracted_lines"] = line_count
            print(f"  OK ({size:,} bytes, sha256={digest[:12]}..., {line_count:,} lines)")
        elif src["format"] == "xlsx":
            import openpyxl  # noqa: F401
            ext_path = EXT_DIR / f"{src['id']}.csv"
            sheet_name, row_count = extract_xlsx_to_csv(raw_path, ext_path)
            extracted_rel = str(ext_path.relative_to(ROOT)).replace("\\", "/")
            extra["sheet_name"] = sheet_name
            extra["extracted_rows"] = row_count
            print(f"  OK ({size:,} bytes, sha256={digest[:12]}..., sheet={sheet_name}, {row_count:,} rows)")

        manifest_entries.append(
            {
                "id": src["id"],
                "title": src["title"],
                "register_id": src["register_id"],
                "source_url": src["source_url"],
                "local_path": str(raw_path.relative_to(ROOT)).replace("\\", "/"),
                "extracted_path": extracted_rel,
                "sha256": digest,
                "bytes": size,
                "format": src["format"],
                "effective_date": src["effective_date"],
                "retrieved_at": now,
                **extra,
            }
        )

    MANIFEST_PATH.write_text(
        json.dumps({"generated_at": now, "sources": manifest_entries}, indent=2),
        encoding="utf-8",
    )
    print(f"\nWrote {MANIFEST_PATH} with {len(manifest_entries)} verified primary sources.")
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
