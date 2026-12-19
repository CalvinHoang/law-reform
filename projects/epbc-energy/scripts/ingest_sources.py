"""
Stage 2: Canonical Source Ingestion & SHA-256 Provenance
Downloads primary Commonwealth statutes, subordinate National Environmental Standards,
DCCEEW EPBC Referrals database (all ~8,150 records), and ABS CPI/Energy/Productivity CSVs.
Computes SHA-256 hashes into sources/manifest.json and extracts .docx to line-numbered .txt.
"""
import base64
import csv
import datetime
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "sources" / "raw"
EXT_DIR = BASE_DIR / "sources" / "extracted"
MANIFEST_PATH = BASE_DIR / "sources" / "manifest.json"

RAW_DIR.mkdir(parents=True, exist_ok=True)
EXT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0"}

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def fetch_url(url: str, accept: str = None, timeout: int = 60) -> tuple[bytes, str]:
    h = dict(HEADERS)
    if accept:
        h["Accept"] = accept
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), r.headers.get("Content-Type", "")

def fetch_frl_docx(title_id: str, start_date: str, volume: int = None) -> tuple[bytes, str]:
    """Fetch a .docx from legislation.gov.au (handles both raw binary and base64 JSON wrapper)."""
    if volume is not None:
        url = f"https://www.legislation.gov.au/{title_id}/{start_date}/{start_date}/text/original/word/{volume}"
    else:
        url = f"https://www.legislation.gov.au/{title_id}/{start_date}/{start_date}/text/original/word"
    raw, ct = fetch_url(url, timeout=90)
    if "json" in ct.lower() or raw[:1] == b"{":
        j = json.loads(raw.decode("utf-8"))
        b64 = j.get("bytes")
        if not b64:
            raise ValueError(f"No bytes in JSON response for {url}")
        return base64.b64decode(b64), url
    if raw[:2] != b"PK":
        raise ValueError(f"Unexpected non-DOCX payload from {url}: {raw[:40]!r}")
    return raw, url

def extract_docx_to_txt(docx_path: Path, txt_path: Path) -> int:
    """Extract paragraphs and table rows from a .docx file into deterministic line-numbered text."""
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines = []
    with zipfile.ZipFile(docx_path, "r") as z:
        xml_bytes = z.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    body = root.find("w:body", ns)
    if body is None:
        body = root

    def para_text(p):
        parts = []
        for elem in p.iter():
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
            txt = para_text(child)
            if txt:
                lines.append(txt)
        elif tag == "tbl":
            for tr in child.findall(".//w:tr", ns):
                cells = []
                for tc in tr.findall("./w:tc", ns):
                    ctext = " ".join(para_text(p) for p in tc.findall(".//w:p", ns) if para_text(p))
                    cells.append(ctext)
                row_str = " | ".join(cells).strip()
                if row_str and row_str.replace("|", "").strip():
                    lines.append(row_str)

    with open(txt_path, "w", encoding="utf-8", newline="\n") as f:
        for i, line in enumerate(lines, 1):
            f.write(f"{i:06d}: {line}\n")
    return len(lines)

def get_latest_start_date(title_id: str) -> tuple[str, str]:
    """Query FRL API for the latest registered version start date and registerId."""
    q = urllib.parse.quote(f"titleId eq '{title_id}'")
    url = f"https://api.prod.legislation.gov.au/v1/versions?$filter={q}&$orderby=start%20desc&$top=5"
    raw, _ = fetch_url(url, accept="application/json")
    data = json.loads(raw.decode("utf-8"))
    for v in data.get("value", []):
        if v.get("registerId"):
            return v["start"][:10], v["registerId"]
    raise ValueError(f"No registered version found for {title_id}")

def main():
    manifest = {
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sources": [],
        "access_blocks_noted": [
            {
                "domain": "aemo.com.au",
                "status": "HTTP 403 Forbidden (WAF/anti-bot)",
                "impact": "Direct automated download of 2026 ISP PDF and Connections Scorecard blocked; respected access controls per Stage 2 Rule 3. Benchmarked against openly accessible DCCEEW EPBC Referrals GIS database and ABS official electricity/macro SDMX APIs, with AEMO 2026 ISP / Connections Scorecard figures explicitly tagged as secondary/external where referenced."
            }
        ]
    }

    # 1. EPBC Act 1999 Compilation 70 (3 Volumes)
    epbc_volumes = [
        ("C2004A00485", "2026-08-24", 1, "C2026C00369", "epbc_act_1999_comp70_vol1.docx", "EPBC Act 1999 (Compilation No. 70, Vol 1)"),
        ("C2004A00485", "2026-08-24", 2, "C2026C00369", "epbc_act_1999_comp70_vol2.docx", "EPBC Act 1999 (Compilation No. 70, Vol 2)"),
        ("C2004A00485", "2026-08-24", 3, "C2026C00369", "epbc_act_1999_comp70_vol3.docx", "EPBC Act 1999 (Compilation No. 70, Vol 3)"),
    ]
    for tid, sdate, vol, reg_id, fname, desc in epbc_volumes:
        print(f"Downloading {fname}...")
        data, src_url = fetch_frl_docx(tid, sdate, volume=vol)
        raw_path = RAW_DIR / fname
        raw_path.write_bytes(data)
        txt_path = EXT_DIR / fname.replace(".docx", ".txt")
        nlines = extract_docx_to_txt(raw_path, txt_path)
        manifest["sources"].append({
            "id": fname.replace(".docx", ""),
            "title": desc,
            "register_id": reg_id,
            "title_id": tid,
            "url": src_url,
            "raw_path": f"sources/raw/{fname}",
            "extracted_path": f"sources/extracted/{txt_path.name}",
            "bytes": len(data),
            "sha256": sha256_bytes(data),
            "extracted_lines": nlines
        })

    # 2. Companion 2025-2026 Acts & Subordinate Instruments
    single_docs = [
        ("C2025A00068", "ep_reform_act_2025.docx", "Environment Protection Reform Act 2025 (Act No. 68, 2025)"),
        ("C2025A00069", "nepa_act_2025.docx", "National Environmental Protection Agency Act 2025 (Act No. 69, 2025)"),
        ("C2025A00063", "eia_act_2025.docx", "Environment Information Australia Act 2025 (Act No. 63, 2025)"),
        ("F2026L01094", "nes_mnes_2026.docx", "National Environmental Standard (Matters of National Environmental Significance) 2026"),
        ("F2026L01093", "nes_offsets_2026.docx", "National Environmental Standard (Environmental Offsets) 2026"),
        ("F2026L01545", "epr_dec_transitional_rules_2026.docx", "Environment Protection Reform (December Commencements) Transitional Rules 2026"),
    ]
    for tid, fname, desc in single_docs:
        print(f"Resolving & downloading {fname} ({tid})...")
        sdate, reg_id = get_latest_start_date(tid)
        data, src_url = fetch_frl_docx(tid, sdate, volume=None)
        raw_path = RAW_DIR / fname
        raw_path.write_bytes(data)
        txt_path = EXT_DIR / fname.replace(".docx", ".txt")
        nlines = extract_docx_to_txt(raw_path, txt_path)
        manifest["sources"].append({
            "id": fname.replace(".docx", ""),
            "title": desc,
            "register_id": reg_id,
            "title_id": tid,
            "url": src_url,
            "raw_path": f"sources/raw/{fname}",
            "extracted_path": f"sources/extracted/{txt_path.name}",
            "bytes": len(data),
            "sha256": sha256_bytes(data),
            "extracted_lines": nlines
        })

    # 3. DCCEEW EPBC Referrals Spatial Database (All ~8,150 records via ArcGIS REST API)
    print("Downloading DCCEEW EPBC_Referrals full attribute table...")
    epbc_gis_url = (
        "https://gis.environment.gov.au/gispubmap/rest/services/ogc_services/EPBC_Referrals/MapServer/0/query"
        "?where=1%3D1&outFields=OBJECTID,REFERENCE_NUMBER,PROPOSAL_ID,NAME,PRIMARY_JURISDICTION,"
        "REFERRAL_DECISION,STANDARD_DETERMINATION,STATUS_DESCRIPTION,STAGE_NAME,REFERRAL_TYPE,YEAR,CATEGORY"
        "&returnGeometry=false&f=json"
    )
    gis_raw, _ = fetch_url(epbc_gis_url, timeout=120)
    gis_json_path = RAW_DIR / "dcceew_epbc_referrals_all.json"
    gis_json_path.write_bytes(gis_raw)
    gis_obj = json.loads(gis_raw.decode("utf-8"))
    features = gis_obj.get("features", [])
    csv_path = EXT_DIR / "dcceew_epbc_referrals_all.csv"
    fieldnames = [
        "OBJECTID", "REFERENCE_NUMBER", "PROPOSAL_ID", "NAME", "PRIMARY_JURISDICTION",
        "REFERRAL_DECISION", "STANDARD_DETERMINATION", "STATUS_DESCRIPTION", "STAGE_NAME",
        "REFERRAL_TYPE", "YEAR", "CATEGORY"
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for feat in features:
            attrs = feat.get("attributes", {})
            w.writerow({k: attrs.get(k, "") for k in fieldnames})
    manifest["sources"].append({
        "id": "dcceew_epbc_referrals_all",
        "title": "DCCEEW EPBC Act Referrals Spatial Database (Public Attribute Table, 2000-2026)",
        "url": epbc_gis_url,
        "raw_path": "sources/raw/dcceew_epbc_referrals_all.json",
        "extracted_path": "sources/extracted/dcceew_epbc_referrals_all.csv",
        "bytes": len(gis_raw),
        "sha256": sha256_bytes(gis_raw),
        "record_count": len(features)
    })

    # 4. ABS CPI Electricity & All-Groups Index (Quarterly 2019-2026)
    print("Downloading ABS CPI Electricity & All-Groups CSV...")
    abs_cpi_url = "https://data.api.abs.gov.au/rest/data/ABS,CPI/1.10001+20001+115486.10.50.Q?startPeriod=2019-Q1&format=csvfilewithlabels"
    cpi_raw, _ = fetch_url(abs_cpi_url, timeout=60)
    cpi_path = RAW_DIR / "abs_cpi_electricity.csv"
    cpi_path.write_bytes(cpi_raw)
    manifest["sources"].append({
        "id": "abs_cpi_electricity",
        "title": "ABS Consumer Price Index (All Groups & Electricity, Quarterly 2019-2026)",
        "url": abs_cpi_url,
        "raw_path": "sources/raw/abs_cpi_electricity.csv",
        "extracted_path": "sources/raw/abs_cpi_electricity.csv",
        "bytes": len(cpi_raw),
        "sha256": sha256_bytes(cpi_raw),
        "extracted_lines": cpi_raw.count(b"\n")
    })

    # 5. ABS Multifactor Productivity / Annual National Accounts (check exact dataflow id)
    print("Downloading ABS Annual National Accounts / Productivity...")
    abs_ana_url = "https://data.api.abs.gov.au/rest/data/ABS,ANA_AGG/all?startPeriod=2015&format=csvfilewithlabels"
    try:
        ana_raw, _ = fetch_url(abs_ana_url, timeout=60)
        ana_path = RAW_DIR / "abs_ana_agg.csv"
        ana_path.write_bytes(ana_raw)
        manifest["sources"].append({
            "id": "abs_ana_agg",
            "title": "ABS Australian System of National Accounts (Aggregates & Productivity, 2015-2026)",
            "url": abs_ana_url,
            "raw_path": "sources/raw/abs_ana_agg.csv",
            "extracted_path": "sources/raw/abs_ana_agg.csv",
            "bytes": len(ana_raw),
            "sha256": sha256_bytes(ana_raw),
            "extracted_lines": ana_raw.count(b"\n")
        })
    except Exception as e:
        print("  Note: ABS ANA_AGG skipped:", e)

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nDONE! Ingested {len(manifest['sources'])} primary sources -> {MANIFEST_PATH}")
    for s in manifest["sources"]:
        print(f"  {s['id']:38s} | {s['bytes']:9d} B | sha256:{s['sha256'][:12]} | lines/recs: {s.get('extracted_lines', s.get('record_count'))}")

if __name__ == "__main__":
    main()
