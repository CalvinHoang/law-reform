"""
General Mechanical Legislation Tools (`scripts/law_tools.py`)
=============================================================
Mechanical tools called by an AI agent during the "Reform law X" workflow.
No policy judgements or reform choices live here.

Subcommands:
  - fetch    : fetch an Act/instrument from an official register (or ingest a local
               file), SHA-256 hash it, extract text, and record in sources/manifest.json.
  - split    : split an extracted Act/instrument text into numbered sections.
  - xref     : build an internal cross-reference map and detect dangling references.
  - audit    : run a general cross-reference & uncommenced-amendment collision audit.
  - skeleton : create an empty `packages/<x>/` skeleton ready for the 6-stage workflow.

Jurisdiction adapters: Commonwealth (`cth`) Federal Register of Legislation is built in;
state/territory registers plug into `REGISTER_ADAPTERS`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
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
def _cth_frl_url(register_id: str, *, doc_type: str = "Primary", fmt: str = "Word") -> str:
    return (
        "https://api.prod.legislation.gov.au/v1/documents/"
        f"find(registerId='{register_id}',type='{doc_type}',format='{fmt}',"
        "uniqueTypeNumber=0,volumeNumber=0,rectificationVersionNumber=0)"
    )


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

    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = {"sources": []}
    sources = [s for s in manifest.get("sources", []) if s.get("id") != source_id]
    sources.append(entry)
    manifest["sources"] = sources
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return entry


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
