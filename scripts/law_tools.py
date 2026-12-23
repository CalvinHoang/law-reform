"""
General Mechanical Legislation Tools (`scripts/law_tools.py`)
=============================================================
Mechanical tools called by an AI agent during the "Reform law X" workflow.
No policy judgements or reform choices live here.

Subcommands:
  - fetch       : fetch an Act/instrument from an official register (or ingest a local
                  file), SHA-256 hash it, extract text, and record in sources/manifest.json.
  - fetch-act   : dynamically discover and fetch ALL volumes of a Commonwealth Act from
                  the Federal Register of Legislation (never hardcoding volume counts).
  - instruments : discover in-force legislative instruments authorised by an Act on FRL.
  - index       : build a full multi-volume structural index (mandatory definitions,
                  application & transitional reads, duplicate sections, external Acts,
                  State agreements, focus hits, and unread units).
  - split       : split an extracted Act/instrument text into numbered sections.
  - xref        : build an internal cross-reference map and detect dangling references.
  - audit       : run a general cross-reference & uncommenced-amendment collision audit.
  - skeleton    : create an empty `packages/<x>/` skeleton ready for the 6-stage workflow.

Jurisdiction adapters: Commonwealth (`cth`) Federal Register of Legislation is built in;
state/territory registers plug into `REGISTER_ADAPTERS`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "sources" / "raw"
EXT_DIR = ROOT / "sources" / "extracted"
MANIFEST_PATH = ROOT / "sources" / "manifest.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AusLaw-Reform-Engine/1.0"}


# ============================================================================
# 1. REGISTER ADAPTERS (Commonwealth built in; state registers plug in here)
# ============================================================================
def _cth_frl_url(
    register_id: str,
    *,
    doc_type: str = "Primary",
    fmt: str = "Word",
    volume_number: int = 0,
) -> str:
    return (
        "https://api.prod.legislation.gov.au/v1/documents/"
        f"find(registerId='{register_id}',type='{doc_type}',format='{fmt}',"
        f"uniqueTypeNumber=0,volumeNumber={volume_number},rectificationVersionNumber=0)"
    )


FRL_API_BASE = "https://api.prod.legislation.gov.au/v1"


def _frl_get_json(url: str, *, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def discover_cth_volumes(register_id: str, *, preferred_format: str = "Word") -> dict:
    """
    Query the Federal Register of Legislation API to discover every volume of a
    Commonwealth Act compilation dynamically (never hardcoding a volume count).
    """
    rid = register_id.strip()
    docs_url = f"{FRL_API_BASE}/documents?$filter=registerId%20eq%20'{urllib.parse.quote(rid)}'&$top=100"
    docs_payload = _frl_get_json(docs_url)
    doc_items = docs_payload.get("value", docs_payload if isinstance(docs_payload, list) else [])

    primary_docs = [d for d in doc_items if d.get("type") == "Primary"]
    fmt = preferred_format
    matching = [d for d in primary_docs if d.get("format") == fmt]
    if not matching:
        for fallback in ("PDF", "Word", "HTML"):
            matching = [d for d in primary_docs if d.get("format") == fallback]
            if matching:
                fmt = fallback
                break
    volumes = sorted({int(d.get("volumeNumber", 0)) for d in matching})
    if not volumes:
        raise ValueError(f"No Primary documents found on FRL for registerId={rid!r}")

    ver_url = f"{FRL_API_BASE}/versions?$filter=registerId%20eq%20'{urllib.parse.quote(rid)}'&$top=5"
    ver_payload = _frl_get_json(ver_url)
    ver_items = ver_payload.get("value", [])
    ver = ver_items[0] if ver_items else {}
    return {
        "register_id": rid,
        "title_id": ver.get("titleId"),
        "name": ver.get("name"),
        "compilation_number": ver.get("compilationNumber"),
        "status": ver.get("status"),
        "format": fmt,
        "volumes": volumes,
        "total_volumes": len(volumes),
    }


def _act_stem(act_name: str) -> str:
    """Strip trailing ' Act YYYY' / ' (Cth)' from an Act title to build an FRL name-contains stem."""
    s = re.sub(r"\s*\(Cth\)\s*$", "", act_name.strip(), flags=re.I)
    s = re.sub(r"\s+Act\s+\d{4}\s*$", "", s, flags=re.I)
    return s.strip()


def discover_enabled_instruments(
    register_id: str,
    *,
    title_id: str | None = None,
    act_name: str | None = None,
    provision_filters: list[str] | None = None,
    max_pages: int = 10,
) -> dict:
    """
    Discover in-force Commonwealth legislative instruments authorised by an Act on FRL.
    Combines FRL name-stem OData queries and full-text title search with `$expand=authorisedBy`,
    strictly filtering to instruments whose `authorisedBy` references `title_id`.
    Always states known Register search gaps explicitly.
    """
    if not title_id or not act_name:
        ver_url = f"{FRL_API_BASE}/versions?$filter=registerId%20eq%20'{urllib.parse.quote(register_id)}'&$top=5"
        ver_items = _frl_get_json(ver_url).get("value", [])
        ver = ver_items[0] if ver_items else {}
        title_id = title_id or ver.get("titleId")
        act_name = act_name or ver.get("name") or register_id
    if not title_id:
        raise ValueError(f"Could not resolve parent titleId on FRL for registerId={register_id!r}")

    stem = _act_stem(act_name)
    by_id: dict[str, dict] = {}
    queries: list[str] = []
    if stem:
        enc_stem = urllib.parse.quote(stem.replace("'", "''"), safe="")
        queries.append(
            f"{FRL_API_BASE}/titles?$filter=isInForce%20eq%20true%20and%20"
            f"collection%20eq%20'LegislativeInstrument'%20and%20contains(name,'{enc_stem}')"
            "&$expand=authorisedBy&$top=100"
        )
    crit = f'and(status(InForce),collection(LegislativeInstrument),text("{act_name}"))'
    enc_crit = urllib.parse.quote(crit, safe="(),'")
    queries.append(f"{FRL_API_BASE}/titles/search(criteria='{enc_crit}')?$expand=authorisedBy&$top=100")

    for start_url in queries:
        next_url: str | None = start_url
        pages = 0
        while next_url and pages < max_pages:
            payload = _frl_get_json(next_url)
            for item in payload.get("value", []):
                iid = item.get("id")
                if not iid:
                    continue
                auth = [
                    a for a in (item.get("authorisedBy") or [])
                    if a.get("affectingTitleId") == title_id
                ]
                if not auth:
                    continue
                provs = [a.get("affectingProvisions") for a in auth if a.get("affectingProvisions")]
                by_id[iid] = {
                    "id": iid,
                    "name": item.get("name"),
                    "sub_collection": item.get("subCollection"),
                    "is_in_force": bool(item.get("isInForce", True)),
                    "affecting_provisions": provs,
                }
            next_url = payload.get("@odata.nextLink")
            pages += 1

    instruments = sorted(by_id.values(), key=lambda x: (x["id"] or ""))
    if provision_filters:
        pats = [re.compile(rf"\b{re.escape(p)}\b", re.I) for p in provision_filters]
        for inst in instruments:
            joined = " ".join(inst["affecting_provisions"])
            inst["matches_target_provisions"] = any(p.search(joined) for p in pats)

    return {
        "register_id": register_id,
        "title_id": title_id,
        "act_name": act_name,
        "instrument_count": len(instruments),
        "instruments": instruments,
        "gaps": [
            (
                "FRL OData does not support a direct server-side filter on `authorisedBy/affectingTitleId`; "
                f"discovery used name-stem ('{stem}') and Register text search. Instruments titled under "
                "a former Act name or unrelated short title may require manual verification on legislation.gov.au."
            )
        ],
    }


REGISTER_ADAPTERS: dict[str, Callable[..., str]] = {
    "cth": _cth_frl_url,
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_docx_text(docx_path: Path) -> str:
    """Extract paragraph plain text from a .docx file deterministically."""
    with zipfile.ZipFile(docx_path) as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines: list[str] = []
    for p in root.findall(".//w:p", ns):
        texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
        if texts:
            lines.append("".join(texts))
    return "\n".join(lines) + "\n"


VALID_UPDATE_MODES = {"auto", "semi", "manual", "one_off"}


def fetch_and_hash_source(
    source_id: str,
    *,
    title: str,
    register_id: str | None = None,
    jurisdiction: str = "cth",
    source_url: str | None = None,
    local_raw_path: Path | None = None,
    effective_date: str | None = None,
    update_mode: str = "semi",
    review_by: str | None = None,
    release_cadence: str | None = None,
    reference_period: str | None = None,
    next_expected_release: str | None = None,
    max_age_months: float | None = None,
    root: Path = ROOT,
) -> dict:
    """
    Fetch an Act/instrument from the official register (or copy from `local_raw_path`),
    hash it with SHA-256, extract `.txt` into `sources/extracted/`, and upsert its entry
    in `sources/manifest.json`.

    Every manifest entry carries an `update_mode` (auto / semi / manual / one_off);
    a `one_off` source must also carry a `review_by` date; and every source carries the
    currency metadata (`release_cadence`, `reference_period`, `next_expected_release`,
    `max_age_months`) that `ingest_sources.py --check-currency` requires. All are validated
    here so an ingested source can never be written without them.
    """
    if update_mode not in VALID_UPDATE_MODES:
        raise ValueError(f"update_mode must be one of {sorted(VALID_UPDATE_MODES)}, got {update_mode!r}")
    if update_mode == "one_off" and not review_by:
        raise ValueError("update_mode='one_off' requires a review_by date")
    currency = {
        "release_cadence": release_cadence,
        "reference_period": reference_period,
        "next_expected_release": next_expected_release,
        "max_age_months": max_age_months,
    }
    missing_currency = sorted(k for k, v in currency.items() if v in (None, ""))
    if missing_currency:
        raise ValueError(
            f"Currency metadata required for every source (checked by ingest_sources.py --check-currency): missing {missing_currency}"
        )
    for k in ("reference_period", "next_expected_release"):
        date.fromisoformat(str(currency[k]))
    raw_dir = root / "sources" / "raw"
    ext_dir = root / "sources" / "extracted"
    manifest_path = root / "sources" / "manifest.json"
    raw_dir.mkdir(parents=True, exist_ok=True)
    ext_dir.mkdir(parents=True, exist_ok=True)

    if local_raw_path is not None:
        src_path = Path(local_raw_path)
        if not src_path.exists():
            raise FileNotFoundError(f"Local raw file not found: {src_path}")
        raw_out = raw_dir / src_path.name
        if src_path.resolve() != raw_out.resolve():
            raw_out.write_bytes(src_path.read_bytes())
        url = source_url or f"local://{src_path.name}"
    else:
        if not source_url:
            if not register_id:
                raise ValueError("Specify either `register_id`, `source_url`, or `local_raw_path`")
            if jurisdiction not in REGISTER_ADAPTERS:
                raise ValueError(f"Unsupported jurisdiction '{jurisdiction}'. Registered: {sorted(REGISTER_ADAPTERS)}")
            source_url = REGISTER_ADAPTERS[jurisdiction](register_id)
        url = source_url
        from urllib.parse import urlparse

        url_suffix = Path(urlparse(url).path).suffix.lower()
        if url_suffix not in {".docx", ".pdf", ".csv", ".xlsx", ".xls", ".txt", ".md", ".xml", ".json", ".zip"}:
            url_suffix = ".docx"
        fname = f"{register_id or source_id}_{source_id}{url_suffix}"
        raw_out = raw_dir / fname
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw_out.write_bytes(resp.read())

    suffix = raw_out.suffix.lower()
    ext_out = ext_dir / f"{source_id}.txt"
    if suffix == ".docx":
        ext_out.write_text(extract_docx_text(raw_out), encoding="utf-8")
    elif suffix in {".txt", ".md", ".csv"}:
        ext_out.write_text(raw_out.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
    elif suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(str(raw_out))
        pages = [page.extract_text() or "" for page in reader.pages]
        ext_out.write_text("\n".join(pages) + "\n", encoding="utf-8")
    else:
        ext_out = raw_out

    digest = sha256_file(raw_out)
    entry = {
        "id": source_id,
        "title": title,
        "register_id": register_id,
        "jurisdiction": jurisdiction,
        "source_url": url,
        "local_path": raw_out.relative_to(root).as_posix(),
        "extracted_path": ext_out.relative_to(root).as_posix(),
        "sha256": digest,
        "size_bytes": raw_out.stat().st_size,
        "effective_date": effective_date,
        "ingested_at": datetime.now(timezone.utc).isoformat(),
        "update_mode": update_mode,
        **currency,
    }
    if review_by:
        entry["review_by"] = review_by
    return _upsert_manifest_entry(entry, manifest_path)


def _upsert_manifest_entry(entry: dict, manifest_path: Path) -> dict:
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = {"sources": []}
    sources = [s for s in manifest.get("sources", []) if s.get("id") != entry["id"]]
    sources.append(entry)
    manifest["sources"] = sources
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return entry


def fetch_act_volumes(
    base_id: str,
    *,
    register_id: str,
    title: str | None = None,
    effective_date: str | None = None,
    update_mode: str = "auto",
    release_cadence: str = "ad_hoc_amendment",
    reference_period: str,
    next_expected_release: str,
    max_age_months: float = 24.0,
    root: Path = ROOT,
) -> dict:
    """
    Dynamically discover and fetch EVERY volume of a Commonwealth Act from FRL.
    Records `volume_number`, `total_volumes`, and `title_id` on each manifest entry.
    """
    meta = discover_cth_volumes(register_id)
    vols = meta["volumes"]
    total = meta["total_volumes"]
    act_title = title or meta.get("name") or register_id
    comp = meta.get("compilation_number")
    comp_tag = f" (Comp {comp}, {register_id})" if comp else f" ({register_id})"
    manifest_path = root / "sources" / "manifest.json"

    entries: list[dict] = []
    for vol in vols:
        sid = f"{base_id}_vol{vol}" if total > 1 else base_id
        vol_title = f"{act_title} Vol {vol}{comp_tag}" if total > 1 else f"{act_title}{comp_tag}"
        url = _cth_frl_url(register_id, fmt=meta["format"], volume_number=vol)
        entry = fetch_and_hash_source(
            sid,
            title=vol_title,
            register_id=register_id,
            jurisdiction="cth",
            source_url=url,
            effective_date=effective_date or reference_period,
            update_mode=update_mode,
            release_cadence=release_cadence,
            reference_period=reference_period,
            next_expected_release=next_expected_release,
            max_age_months=max_age_months,
            root=root,
        )
        entry["volume_number"] = vol
        entry["total_volumes"] = total
        if meta.get("title_id"):
            entry["title_id"] = meta["title_id"]
        _upsert_manifest_entry(entry, manifest_path)
        entries.append(entry)

    return {
        "base_id": base_id,
        "register_id": register_id,
        "title_id": meta.get("title_id"),
        "act_name": act_title,
        "total_volumes": total,
        "volumes": vols,
        "source_ids": [e["id"] for e in entries],
        "entries": entries,
    }


def check_complete_volumes(
    manifest_sources: list[dict],
    cited_source_ids: list[str],
    *,
    expected_volumes_by_register_id: dict[str, int] | None = None,
) -> list[str]:
    """
    Verify that for every multi-volume Act cited by a package, ALL volumes (`1..total_volumes`)
    are present in `manifest_sources` and included in `cited_source_ids`.
    Never hardcodes a volume count: uses `total_volumes` recorded from the Register (or
    `expected_volumes_by_register_id` when supplied by a live check/test).
    """
    by_id = {s["id"]: s for s in manifest_sources if "id" in s}
    cited_set = set(cited_source_ids)
    by_reg: dict[str, list[dict]] = {}
    for sid in cited_source_ids:
        rec = by_id.get(sid)
        if rec and rec.get("register_id"):
            by_reg.setdefault(str(rec["register_id"]), []).append(rec)

    errors: list[str] = []
    for rid, recs in sorted(by_reg.items()):
        # Determine total expected volumes from metadata or Register lookup map
        recorded_totals = [int(r["total_volumes"]) for r in recs if r.get("total_volumes") is not None]
        # Also inspect any other manifest entries with the same register_id
        all_reg_recs = [s for s in manifest_sources if s.get("register_id") == rid]
        for r in all_reg_recs:
            if r.get("total_volumes") is not None:
                recorded_totals.append(int(r["total_volumes"]))

        expected = (expected_volumes_by_register_id or {}).get(rid)
        if expected is None and recorded_totals:
            expected = max(recorded_totals)
        if expected is None:
            # Infer from explicit volumeNumber=N in source_url if multiple volumes exist in manifest
            inferred_vols: set[int] = set()
            for r in all_reg_recs:
                if r.get("volume_number") is not None:
                    inferred_vols.add(int(r["volume_number"]))
                else:
                    m = re.search(r"volumeNumber=(\d+)", str(r.get("source_url") or ""))
                    if m and int(m.group(1)) > 0:
                        inferred_vols.add(int(m.group(1)))
            if len(inferred_vols) > 1:
                expected = max(inferred_vols)

        if not expected or expected <= 1:
            continue

        loaded_vols: set[int] = set()
        for r in recs:
            if r.get("id") not in cited_set:
                continue
            if r.get("volume_number") is not None:
                loaded_vols.add(int(r["volume_number"]))
            else:
                m = re.search(r"volumeNumber=(\d+)", str(r.get("source_url") or ""))
                if m:
                    loaded_vols.add(int(m.group(1)))

        expected_set = set(range(1, expected + 1))
        missing = sorted(expected_set - loaded_vols)
        if missing:
            errors.append(
                f"Incomplete multi-volume Act {rid}: loaded volumes {sorted(loaded_vols)} "
                f"of {expected}; missing volumes {missing}. Run `law_tools.py fetch-act`."
            )
    return errors


# ============================================================================
# 2. SECTION SPLITTING & CROSS-REFERENCE MAP
# ============================================================================
SECTION_HEADING_PATTERNS = (
    re.compile(r"^(\d+[A-Z]{0,4})  ([A-Z].*)$"),
    re.compile(r"^Section\s+(\d+[A-Z]{0,4})[\s:\u2014\-]+([A-Z].*)$"),
    re.compile(r"^(\d+[A-Z]{0,4})\.\s+([A-Z].*)$"),
)

XREF_PATTERN = re.compile(
    r"\b(?:section|subsection|paragraph|subparagraph|sections)\s+(\d+[A-Z]{0,4})(?:\b|\()",
    re.I,
)


def _match_section_heading(line: str) -> tuple[str, str] | None:
    for pat in SECTION_HEADING_PATTERNS:
        m = pat.match(line)
        if m:
            return m.group(1), m.group(2).strip()
    return None


def split_act_sections(text: str) -> dict[str, dict]:
    """
    Split an extracted Act or instrument text into numbered sections.
    Returns `{sec_num: {section, heading, start_line, end_line, text}}`.
    """
    lines = text.splitlines()
    hits: list[tuple[int, str, str]] = []
    seen: set[str] = set()
    for idx, line in enumerate(lines, 1):
        m = _match_section_heading(line)
        if m:
            sec, heading = m
            if sec not in seen:
                seen.add(sec)
                hits.append((idx, sec, heading))

    sections: dict[str, dict] = {}
    for i, (start_ln, sec, heading) in enumerate(hits):
        end_ln = (hits[i + 1][0] - 1) if (i + 1 < len(hits)) else len(lines)
        sections[sec] = {
            "section": sec,
            "heading": heading,
            "start_line": start_ln,
            "end_line": end_ln,
            "text": "\n".join(lines[start_ln - 1 : end_ln]),
        }
    return sections


def build_xref_map(
    text: str,
    target_sections: list[str] | None = None,
) -> dict:
    """
    Build an internal cross-reference map for an Act/instrument.
    Detects:
      - `missing_target_sections`: requested targets absent from the Act;
      - `dangling_references`: references to section numbers not present in the Act.
    """
    lines = text.splitlines()
    sections = split_act_sections(text)
    targets = list(target_sections) if target_sections is not None else list(sections.keys())

    sec_starts: dict[str, int] = {
        s: sections[s]["start_line"] for s in targets if s in sections
    }
    missing_targets = [s for s in targets if s not in sections]

    sec_refs: dict[str, list[dict]] = {s: [] for s in targets}
    dangling: list[dict] = []

    current_sec = "FrontMatter"
    for idx, line in enumerate(lines, 1):
        hm = _match_section_heading(line)
        if hm:
            current_sec = hm[0]
        # Target-specific cross-reference summary (preserves exact audit_bill_collisions semantics)
        for s in targets:
            if current_sec != s and re.search(
                rf"\b(?:section|subsection|paragraph|subparagraph|sections)\s+{re.escape(s)}(?:\b|\()",
                line,
                re.I,
            ):
                if len(sec_refs[s]) < 40:
                    sec_refs[s].append({"in_section": current_sec, "line": idx, "snippet": line[:120]})
        # Dangling cross-reference check across all section mentions in body
        if current_sec != "FrontMatter":
            for xm in XREF_PATTERN.finditer(line):
                ref_sec = xm.group(1)
                if ref_sec not in sections:
                    dangling.append(
                        {
                            "in_section": current_sec,
                            "referenced_section": ref_sec,
                            "line": idx,
                            "snippet": line[:120],
                        }
                    )

    return {
        "section_count": len(sections),
        "sections": {
            s: {"heading": d["heading"], "start_line": d["start_line"], "end_line": d["end_line"]}
            for s, d in sections.items()
        },
        "section_start_lines": sec_starts,
        "missing_target_sections": missing_targets,
        "cross_references_summary": {
            s: {
                "referenced_in_sections": sorted(set(r["in_section"] for r in sec_refs[s])),
                "sample_count": len(sec_refs[s]),
            }
            for s in targets
        },
        "dangling_references": dangling,
    }


# ============================================================================
# 2B. FULL-LAW MULTI-VOLUME INDEXER
# ============================================================================
STRUCTURAL_HEADING_RE = re.compile(
    r"^(Chapter|Part|Division|Schedule)\s+([0-9A-Z]+(?:\.[0-9A-Z]+)?)\s*[\u2014\u2013\-:]\s*(.+)$"
)

MANDATORY_SECTION_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("definitions", re.compile(r"\b(?:definitions?|interpretation|dictionary|meaning of)\b", re.I)),
    (
        "application",
        re.compile(
            r"\b(?:application|extended application|objects?|binding the crown|crown to be bound|"
            r"extraterritorial|constitutional|scope of|operation of this)\b",
            re.I,
        ),
    ),
    (
        "transitional",
        re.compile(r"\b(?:transitional|savings?|application,\s*saving|saving and transitional)\b", re.I),
    ),
]

EXTERNAL_ACT_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9&'\(\)\-]+(?:\s+(?:and|of|for|in|to|on|or|by|with|from|[A-Z][A-Za-z0-9&'\(\)\-]+)){0,10}\s+Act\s+(?:19|20)\d{2})\b"
)

STATE_AGREEMENT_RE = re.compile(
    r"\b(?:intergovernmental agreement|State or Territory|States and Territories|"
    r"agreement of (?:the|each) (?:affected )?(?:jurisdiction|State|Territory)|"
    r"Competition Principles Agreement|Conduct Code Agreement|application law|"
    r"COAG|National Cabinet|Ministerial Council|referred power|section 51\(xxxvii\))\b",
    re.I,
)


def _extract_structural_units(volume_id: str, text: str) -> list[dict]:
    lines = text.splitlines()
    units: list[dict] = []
    for idx, raw in enumerate(lines, 1):
        norm = raw.replace("\u00a0", " ").strip()
        m = STRUCTURAL_HEADING_RE.match(norm)
        if m:
            units.append(
                {
                    "volume": volume_id,
                    "kind": m.group(1),
                    "id": m.group(2),
                    "title": m.group(3).strip(),
                    "unit_key": f"{volume_id}:{m.group(1)} {m.group(2)}",
                    "start_line": idx,
                    "end_line": len(lines),
                }
            )
    for i in range(len(units) - 1):
        units[i]["end_line"] = units[i + 1]["start_line"] - 1
    return units


def _extract_all_section_occurrences(volume_id: str, text: str) -> list[dict]:
    """Extract ALL section occurrences (including duplicates in Schedules within the same volume)."""
    lines = text.splitlines()
    occurrences: list[dict] = []
    cur_unit = f"{volume_id}:Body"
    for idx, raw in enumerate(lines, 1):
        norm = raw.replace("\u00a0", " ").strip()
        sm = STRUCTURAL_HEADING_RE.match(norm)
        if sm:
            cur_unit = f"{volume_id}:{sm.group(1)} {sm.group(2)}"
            continue
        hm = _match_section_heading(raw)
        if hm:
            occurrences.append(
                {
                    "volume": volume_id,
                    "unit_key": cur_unit,
                    "section": hm[0],
                    "heading": hm[1],
                    "start_line": idx,
                    "end_line": len(lines),
                }
            )
    for i in range(len(occurrences) - 1):
        occurrences[i]["end_line"] = occurrences[i + 1]["start_line"] - 1
    return occurrences


def build_law_index(
    volume_texts: list[tuple[str, str]],
    *,
    act_name: str | None = None,
    focus_terms: list[str] | None = None,
    target_sections: list[str] | None = None,
    instruments: dict | None = None,
    declared_gaps: list[str] | None = None,
) -> dict:
    """
    Build a complete multi-volume index of an Act so nothing in scope goes unread:
      - `structure`: all Chapter/Part/Division/Schedule units across every volume;
      - `mandatory_read_sections`: Definitions, Application/Objects, and Transitional
        provisions ALWAYS included even with zero search hits;
      - `duplicate_sections`: section numbers appearing in more than one volume or Schedule;
      - `external_act_references`: other Acts cited across all volumes;
      - `state_agreement_references`: intergovernmental / State-consent / application-law hits;
      - `focus_hits`: sections and units matching `focus_terms` or referencing `target_sections`;
      - `unread_units`: explicit list of structural units NOT in mandatory reads or focus hits;
      - `gaps`: explicit list of declared scope/register gaps.
    """
    if not volume_texts:
        raise ValueError("build_law_index requires at least one (volume_id, text) pair")

    vol_summaries: list[dict] = []
    all_units: list[dict] = []
    all_occs: list[dict] = []
    sec_by_num: dict[str, list[dict]] = {}
    ext_acts: dict[str, dict] = {}
    state_hits: list[dict] = []
    mandatory_sections: list[dict] = []
    mandatory_unit_keys: set[str] = set()
    focus_unit_keys: set[str] = set()
    focus_hits: list[dict] = []

    norm_self = (act_name or "").strip().lower()
    term_pats = [(t, re.compile(re.escape(t), re.I)) for t in (focus_terms or []) if t.strip()]
    target_set = set(target_sections or [])
    target_ref_pats = [
        (s, re.compile(rf"\b(?:section|subsection|paragraph|subparagraph|sections)\s+{re.escape(s)}(?:\b|\()", re.I))
        for s in (target_sections or [])
    ]

    for vol_id, text in volume_texts:
        lines = text.splitlines()
        units = _extract_structural_units(vol_id, text)
        occs = _extract_all_section_occurrences(vol_id, text)
        all_units.extend(units)
        all_occs.extend(occs)
        vol_summaries.append(
            {
                "volume": vol_id,
                "line_count": len(lines),
                "section_count": len(occs),
                "structural_unit_count": len(units),
            }
        )

        # Mark structural units whose own heading is mandatory (e.g. Transitional / Interpretation Schedule)
        for u in units:
            for category, pat in MANDATORY_SECTION_RULES:
                if pat.search(u["title"]):
                    mandatory_unit_keys.add(u["unit_key"])

        for occ in occs:
            sec_by_num.setdefault(occ["section"], []).append(occ)
            matched_cats = [cat for cat, pat in MANDATORY_SECTION_RULES if pat.search(occ["heading"])]
            if matched_cats or occ["unit_key"] in mandatory_unit_keys:
                mandatory_unit_keys.add(occ["unit_key"])
                mandatory_sections.append(
                    {
                        "volume": vol_id,
                        "unit_key": occ["unit_key"],
                        "section": occ["section"],
                        "heading": occ["heading"],
                        "start_line": occ["start_line"],
                        "categories": matched_cats or ["transitional_or_mandatory_unit"],
                    }
                )
            if occ["section"] in target_set:
                focus_unit_keys.add(occ["unit_key"])
                focus_hits.append(
                    {
                        "volume": vol_id,
                        "unit_key": occ["unit_key"],
                        "section": occ["section"],
                        "heading": occ["heading"],
                        "line": occ["start_line"],
                        "reason": "target_section",
                    }
                )

        # Line-level scan across the entire volume for external Acts, State agreements, focus terms & target refs
        cur_unit = f"{vol_id}:Body"
        cur_sec = "FrontMatter"
        for idx, raw in enumerate(lines, 1):
            norm = raw.replace("\u00a0", " ").strip()
            sm = STRUCTURAL_HEADING_RE.match(norm)
            if sm:
                cur_unit = f"{vol_id}:{sm.group(1)} {sm.group(2)}"
            hm = _match_section_heading(raw)
            if hm:
                cur_sec = hm[0]

            for am in EXTERNAL_ACT_RE.finditer(norm):
                cited = re.sub(r"\s+", " ", am.group(1)).strip()
                if norm_self and cited.lower() == norm_self:
                    continue
                rec = ext_acts.setdefault(
                    cited,
                    {"act_name": cited, "hit_count": 0, "volumes": set(), "sample_lines": []},
                )
                rec["hit_count"] += 1
                rec["volumes"].add(vol_id)
                if len(rec["sample_lines"]) < 5:
                    rec["sample_lines"].append({"volume": vol_id, "section": cur_sec, "line": idx})

            if STATE_AGREEMENT_RE.search(norm) and len(state_hits) < 100:
                state_hits.append(
                    {"volume": vol_id, "unit_key": cur_unit, "section": cur_sec, "line": idx, "snippet": norm[:140]}
                )

            if term_pats or target_ref_pats:
                for term, pat in term_pats:
                    if pat.search(norm):
                        focus_unit_keys.add(cur_unit)
                        if len(focus_hits) < 200:
                            focus_hits.append(
                                {
                                    "volume": vol_id,
                                    "unit_key": cur_unit,
                                    "section": cur_sec,
                                    "line": idx,
                                    "reason": f"term:{term}",
                                    "snippet": norm[:120],
                                }
                            )
                        break
                for tsec, pat in target_ref_pats:
                    if cur_sec != tsec and pat.search(norm):
                        focus_unit_keys.add(cur_unit)
                        if len(focus_hits) < 200:
                            focus_hits.append(
                                {
                                    "volume": vol_id,
                                    "unit_key": cur_unit,
                                    "section": cur_sec,
                                    "line": idx,
                                    "reason": f"references_section:{tsec}",
                                    "snippet": norm[:120],
                                }
                            )
                        break

    duplicate_sections = [
        {
            "section": sec,
            "occurrences": [
                {
                    "volume": o["volume"],
                    "unit_key": o["unit_key"],
                    "heading": o["heading"],
                    "start_line": o["start_line"],
                }
                for o in occ_list
            ],
        }
        for sec, occ_list in sorted(sec_by_num.items())
        if len(occ_list) > 1
    ]

    external_act_list = [
        {
            "act_name": rec["act_name"],
            "hit_count": rec["hit_count"],
            "volumes": sorted(rec["volumes"]),
            "sample_lines": rec["sample_lines"],
        }
        for rec in sorted(ext_acts.values(), key=lambda r: (-r["hit_count"], r["act_name"]))
    ]

    read_unit_keys = mandatory_unit_keys | focus_unit_keys
    unread_units = [
        {
            "volume": u["volume"],
            "kind": u["kind"],
            "id": u["id"],
            "title": u["title"],
            "unit_key": u["unit_key"],
            "start_line": u["start_line"],
            "end_line": u["end_line"],
        }
        for u in all_units
        if u["unit_key"] not in read_unit_keys
    ]

    gaps = list(declared_gaps or [])
    if instruments is None:
        gaps.append("Subordinate legislative instruments were not attached to this index; run `law_tools.py instruments`.")
    elif instruments.get("gaps"):
        gaps.extend(instruments["gaps"])
    gaps.append(
        "External Acts referencing this Act are only discoverable where cited inside this Act; "
        "outbound references from other Commonwealth or State Acts require separate Register search."
    )

    return {
        "act_name": act_name,
        "volume_count": len(volume_texts),
        "volumes": vol_summaries,
        "structure": all_units,
        "mandatory_read_sections": mandatory_sections,
        "duplicate_sections": duplicate_sections,
        "external_act_references": external_act_list,
        "state_agreement_references": state_hits,
        "focus_hits": focus_hits,
        "instruments": instruments,
        "unread_units": unread_units,
        "gaps": gaps,
    }


# ============================================================================
# 3. GENERAL UNCOMMENCED-AMENDMENT COLLISION SCANNER
# ============================================================================
def scan_uncommenced_collisions(
    amend_text: str,
    target_sections: list[str],
    *,
    uncommenced_dates: dict[tuple[str, str], str] | None = None,
    skip_lines: int = 0,
) -> list[dict]:
    """
    Scan an amending Act/instrument for parts touching `target_sections`.
    - When `uncommenced_dates` is provided (mapping `(Schedule, Part) -> commencement_str`),
      reports only those scheduled parts (exact compatibility with NDIS 2026 audit).
    - When `uncommenced_dates` is None, scans all Schedule/Part blocks (or whole text if
      no Schedule/Part headings exist) and reports any block touching `target_sections`.
    """
    lines = amend_text.splitlines()
    parts: list[dict] = []
    cur_sched: str | None = None
    cur_part: dict | None = None

    for idx, line in enumerate(lines, 1):
        if idx <= skip_lines:
            continue
        norm = line.replace("\u00a0", " ")
        ms = re.match(r"^(Schedule \d+)\u2014(.*)", norm)
        if ms:
            cur_sched = ms.group(1)
            continue
        mp = re.match(r"^(Part \d+[A-Z]?)\u2014(.*)", norm)
        if mp and cur_sched:
            if cur_part:
                cur_part["end_line"] = idx - 1
                parts.append(cur_part)
            cur_part = {
                "schedule": cur_sched,
                "part": mp.group(1),
                "title": mp.group(2).strip(),
                "start_line": idx,
                "end_line": len(lines),
            }
    if cur_part:
        parts.append(cur_part)

    if not parts and uncommenced_dates is None:
        parts = [
            {
                "schedule": "Schedule 1",
                "part": "Part 1",
                "title": "Amending provisions",
                "start_line": 1,
                "end_line": len(lines),
            }
        ]

    collisions: list[dict] = []
    for p in parts:
        key = (p["schedule"], p["part"])
        if uncommenced_dates is not None and key not in uncommenced_dates:
            continue
        block = lines[p["start_line"] - 1 : p["end_line"]]
        touched: list[dict] = []
        for s in target_sections:
            hits = [
                p["start_line"] + i
                for i, ln in enumerate(block)
                if re.search(rf"\b(?:section|subsection|paragraph|Section|Subsection)\s+{re.escape(s)}(?:\b|\()", ln)
            ]
            if hits:
                touched.append({"section": s, "lines": hits[:5], "hit_count": len(hits)})
        if uncommenced_dates is not None or touched:
            collisions.append(
                {
                    "schedule": p["schedule"],
                    "part": p["part"],
                    "title": p["title"],
                    "commencement": uncommenced_dates[key] if uncommenced_dates is not None else "uncommenced",
                    "line_range": [p["start_line"], p["end_line"]],
                    "touched_sections": touched,
                }
            )
    return collisions


def audit_collisions(
    act_text: str,
    target_sections: list[str],
    amend_texts: list[tuple[str, dict[tuple[str, str], str] | None]] | None = None,
) -> dict:
    """Run a general cross-reference and uncommenced-amendment collision audit."""
    xref = build_xref_map(act_text, target_sections)
    all_collisions: list[dict] = []
    for amend_txt, dates in (amend_texts or []):
        all_collisions.extend(
            scan_uncommenced_collisions(amend_txt, target_sections, uncommenced_dates=dates)
        )
    has_collisions = any(bool(c["touched_sections"]) for c in all_collisions)
    return {
        "act_audit": xref,
        "collisions": all_collisions,
        "has_missing_sections": bool(xref["missing_target_sections"]),
        "has_dangling_references": bool(xref["dangling_references"]),
        "has_collisions": has_collisions,
    }


# ============================================================================
# 4. PACKAGE SKELETON GENERATOR
# ============================================================================
def create_package_skeleton(pkg_name: str, *, root: Path = ROOT, force: bool = False) -> Path:
    """Create an empty `packages/<pkg_name>/` skeleton ready for the 6-stage workflow."""
    if not re.match(r"^[a-z][a-z0-9_]*$", pkg_name):
        raise ValueError(f"Invalid package name '{pkg_name}' (use lowercase snake_case)")
    pkg_dir = root / "packages" / pkg_name
    if pkg_dir.exists() and any(pkg_dir.iterdir()) and not force:
        raise FileExistsError(f"Package directory already exists and is non-empty: {pkg_dir}")
    pkg_dir.mkdir(parents=True, exist_ok=True)

    (pkg_dir / "__init__.py").write_text(f'"""Reform package: {pkg_name}."""\n', encoding="utf-8")
    (pkg_dir / "clause_map.json").write_text(
        json.dumps({"package": pkg_name, "sources": [], "provisions": []}, indent=2) + "\n",
        encoding="utf-8",
    )
    (pkg_dir / "diagnosis.md").write_text(
        f"# Diagnosis — {pkg_name}\n\n"
        "## Price theory\n\n"
        "## Public finance\n\n"
        "## Public choice\n\n"
        "## Law & economics\n",
        encoding="utf-8",
    )
    (pkg_dir / "config.py").write_text(
        f'"""Sourced inputs and mechanism configuration for `packages/{pkg_name}`."""\n\n'
        "from __future__ import annotations\n\n"
        "MECHANISMS: list[dict] = []\n",
        encoding="utf-8",
    )
    (pkg_dir / "model.py").write_text(
        f'"""Runner for `packages/{pkg_name}` composing `core/templates/` and `core/blocks/`."""\n\n'
        "from __future__ import annotations\n",
        encoding="utf-8",
    )
    # The five generated EM parts (scripts/bill_parts.py) and the empty answers file Gate 10 checks.
    (pkg_dir / "explanatory_memorandum.template.md").write_text(
        f"# Explanatory Memorandum — {pkg_name}\n\n## General outline\n\n"
        "{{part:financial_impact}}\n\n{{part:notes_on_clauses}}\n\n{{part:human_rights}}\n\n"
        "{{part:scrutiny}}\n\n{{part:delivery_path}}\n",
        encoding="utf-8",
    )
    (pkg_dir / "bill_parts.json").write_text(
        json.dumps(
            {
                "notes_on_clauses": {},
                "human_rights": {"overview": "", "schedules": {}, "conclusion": "", "conclusion_reasoning": ""},
                "scrutiny": {"issues": {}, "review_rights": {}},
                "delivery_path": {"dispositions": {}, "other_intergovernmental_dependencies": [], "none_reason": ""},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    # Step 2a (scripts/ambition.py): where the money goes, filled before any idea card is written.
    (pkg_dir / "cost_driver_map.json").write_text(
        json.dumps(
            {"annual_spend": {}, "drivers": [], "booked_measures": [], "levers": {}, "ambition_note": ""},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return pkg_dir


# ============================================================================
# CLI ENTRYPOINT
# ============================================================================
def main() -> int:
    ap = argparse.ArgumentParser(description="General mechanical legislation tools for the Reform Law X workflow.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_fetch = sub.add_parser("fetch", help="Fetch or ingest a source and hash into sources/manifest.json")
    p_fetch.add_argument("--id", required=True, dest="source_id")
    p_fetch.add_argument("--title", required=True)
    p_fetch.add_argument("--register-id", default=None)
    p_fetch.add_argument("--jurisdiction", default="cth")
    p_fetch.add_argument("--url", default=None)
    p_fetch.add_argument("--local", type=Path, default=None)
    p_fetch.add_argument("--effective-date", default=None)
    p_fetch.add_argument("--update-mode", default="semi", choices=sorted(VALID_UPDATE_MODES))
    p_fetch.add_argument("--review-by", default=None, help="Required when --update-mode one_off")
    p_fetch.add_argument("--release-cadence", required=True, help="e.g. as_amended, annual, quarterly, irregular")
    p_fetch.add_argument("--reference-period", required=True, help="ISO date the data or compilation refers to")
    p_fetch.add_argument("--next-expected-release", required=True, help="ISO date")
    p_fetch.add_argument("--max-age-months", required=True, type=float)

    p_fetch_act = sub.add_parser("fetch-act", help="Dynamically discover and fetch ALL volumes of a Cth Act from FRL")
    p_fetch_act.add_argument("--base-id", required=True, help="Base source id prefix (e.g. cca_2010)")
    p_fetch_act.add_argument("--register-id", required=True, help="FRL compilation registerId (e.g. C2026C00486)")
    p_fetch_act.add_argument("--title", default=None)
    p_fetch_act.add_argument("--effective-date", default=None)
    p_fetch_act.add_argument("--update-mode", default="auto", choices=sorted(VALID_UPDATE_MODES))
    p_fetch_act.add_argument("--release-cadence", default="ad_hoc_amendment")
    p_fetch_act.add_argument("--reference-period", required=True)
    p_fetch_act.add_argument("--next-expected-release", required=True)
    p_fetch_act.add_argument("--max-age-months", default=24.0, type=float)

    p_inst = sub.add_parser("instruments", help="Discover in-force legislative instruments authorised by a Cth Act")
    p_inst.add_argument("--register-id", required=True)
    p_inst.add_argument("--title-id", default=None)
    p_inst.add_argument("--act-name", default=None)
    p_inst.add_argument("--provisions", nargs="*", default=None, help="Optional section/part tokens to flag")
    p_inst.add_argument("--out", type=Path, default=None)

    p_idx = sub.add_parser("index", help="Build a full multi-volume law index (mandatory reads, duplicates, unread units)")
    p_idx.add_argument("vol_paths", nargs="+", type=Path, help="Extracted text files for every volume of the Act")
    p_idx.add_argument("--act-name", default=None)
    p_idx.add_argument("--terms", nargs="*", default=None)
    p_idx.add_argument("--targets", nargs="*", default=None)
    p_idx.add_argument("--instruments", type=Path, default=None, help="Optional JSON from `law_tools.py instruments`")
    p_idx.add_argument("--out", type=Path, default=None)

    p_split = sub.add_parser("split", help="Split an extracted Act text into sections")
    p_split.add_argument("act_path", type=Path)
    p_split.add_argument("--out", type=Path, default=None)

    p_xref = sub.add_parser("xref", help="Build cross-reference map for an Act")
    p_xref.add_argument("act_path", type=Path)
    p_xref.add_argument("--targets", nargs="*", default=None)
    p_xref.add_argument("--out", type=Path, default=None)

    p_audit = sub.add_parser("audit", help="Run general cross-reference & uncommenced collision audit")
    p_audit.add_argument("act_path", type=Path)
    p_audit.add_argument("--targets", nargs="+", required=True)
    p_audit.add_argument("--amend", type=Path, action="append", default=[])
    p_audit.add_argument("--out", type=Path, default=None)

    p_skel = sub.add_parser("skeleton", help="Create an empty packages/<x>/ skeleton")
    p_skel.add_argument("pkg_name")
    p_skel.add_argument("--force", action="store_true")

    args = ap.parse_args()
    if args.cmd == "fetch":
        entry = fetch_and_hash_source(
            args.source_id,
            title=args.title,
            register_id=args.register_id,
            jurisdiction=args.jurisdiction,
            source_url=args.url,
            local_raw_path=args.local,
            effective_date=args.effective_date,
            update_mode=args.update_mode,
            review_by=args.review_by,
            release_cadence=args.release_cadence,
            reference_period=args.reference_period,
            next_expected_release=args.next_expected_release,
            max_age_months=args.max_age_months,
        )
        print(json.dumps(entry, indent=2))
        return 0
    if args.cmd == "fetch-act":
        summary = fetch_act_volumes(
            args.base_id,
            register_id=args.register_id,
            title=args.title,
            effective_date=args.effective_date,
            update_mode=args.update_mode,
            release_cadence=args.release_cadence,
            reference_period=args.reference_period,
            next_expected_release=args.next_expected_release,
            max_age_months=args.max_age_months,
        )
        print(json.dumps({k: v for k, v in summary.items() if k != "entries"}, indent=2))
        return 0
    if args.cmd == "instruments":
        res = discover_enabled_instruments(
            args.register_id,
            title_id=args.title_id,
            act_name=args.act_name,
            provision_filters=args.provisions,
        )
        out = json.dumps(res, indent=2)
        if args.out:
            args.out.write_text(out + "\n", encoding="utf-8")
        else:
            print(out)
        return 0
    if args.cmd == "index":
        vols = [(p.stem, p.read_text(encoding="utf-8")) for p in args.vol_paths]
        inst_data = json.loads(args.instruments.read_text(encoding="utf-8")) if args.instruments else None
        res = build_law_index(
            vols,
            act_name=args.act_name,
            focus_terms=args.terms,
            target_sections=args.targets,
            instruments=inst_data,
        )
        out = json.dumps(res, indent=2)
        if args.out:
            args.out.write_text(out + "\n", encoding="utf-8")
        else:
            print(out)
        return 0
    if args.cmd == "split":
        secs = split_act_sections(args.act_path.read_text(encoding="utf-8"))
        out = json.dumps(secs, indent=2)
        if args.out:
            args.out.write_text(out + "\n", encoding="utf-8")
        else:
            print(f"Split {len(secs)} sections from {args.act_path}")
        return 0
    if args.cmd == "xref":
        res = build_xref_map(args.act_path.read_text(encoding="utf-8"), args.targets)
        out = json.dumps(res, indent=2)
        if args.out:
            args.out.write_text(out + "\n", encoding="utf-8")
        else:
            print(out)
        return 0
    if args.cmd == "audit":
        amends = [(p.read_text(encoding="utf-8"), None) for p in args.amend]
        res = audit_collisions(args.act_path.read_text(encoding="utf-8"), args.targets, amends)
        out = json.dumps(res, indent=2)
        if args.out:
            args.out.write_text(out + "\n", encoding="utf-8")
        else:
            print(out)
        return 0
    if args.cmd == "skeleton":
        p = create_package_skeleton(args.pkg_name, force=args.force)
        print(f"Created package skeleton at {p}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
