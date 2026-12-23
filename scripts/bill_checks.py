"""
Executable Bill & Cross-Reference Checks (`scripts/bill_checks.py`)
===================================================================
Gate 21 — Deterministic checks against the full multi-volume extracted Act text:
  1. Verbatim quoted-text check: every `Omit "..."` target string in `bill.md` must exist
     verbatim in the extracted Act text (never bans valid OPC phrases like "to the extent of").
  2. Leftover-reference scan with reviewed exceptions: scans ALL volumes of the Act for
     surviving references to any Part, Division, or section repealed by `bill.md`; allows
     explicit reasoned exceptions in `clause_map.json::reference_exceptions`.
  3. Subordinate instrument disclosure: every enabled legislative instrument flagged in
     `law_index.json` as matching a repealed/amended provision must be disclosed in
     `explanatory_memorandum.md` or `bill_parts.json::disclosed_instruments`.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.law_tools import STRUCTURAL_HEADING_RE, _match_section_heading  # noqa: E402

GATE = "[Gate 21: Bill checks]"

OMIT_QUOTED_RE = re.compile(r'\bOmit\s+["\u201c]([^"\u201d]{2,200})["\u201d]')

REPEAL_PART_RE = re.compile(r"\bRepeal\s+(Part\s+[0-9IVX]+[A-Z]{0,3})\b")
REPEAL_SECTION_RE = re.compile(r"\bRepeal\s+(?:sections?\s+|subsections?\s+)(\d+[A-Z]{0,4}(?:\(\d+[A-Z]?\))?)\b")
TOUCHED_SECTION_RE = re.compile(r"\b(?:sections?|subsections?|ss?\.?)\s+(\d+[A-Z]{0,4})\b", re.I)


def _norm_ws(s: str) -> str:
    return s.replace("\u00a0", " ")


def extract_quoted_omits(bill_text: str) -> list[str]:
    """Return every quoted string targeted by `Omit "..."` in `bill.md`."""
    return [m.group(1) for m in OMIT_QUOTED_RE.finditer(bill_text)]


def check_quoted_omits(bill_text: str, volume_texts: list[tuple[str, str]]) -> list[str]:
    """Verify every `Omit "..."` string in `bill.md` exists verbatim in the extracted Act."""
    combined = _norm_ws("\n".join(txt for _, txt in volume_texts))
    errs: list[str] = []
    for quoted in extract_quoted_omits(bill_text):
        q_norm = _norm_ws(quoted)
        if q_norm not in combined:
            errs.append(f"{GATE} Quoted omit target not found verbatim in extracted Act text: {quoted!r}")
    return errs


def extract_repealed_targets(bill_text: str) -> tuple[list[str], list[str], set[str]]:
    """
    Extract (repealed_parts, repealed_sections, all_touched_sections) from `bill.md`.
    `all_touched_sections` includes base section numbers mentioned in any amendatory item.
    """
    parts = sorted(set(REPEAL_PART_RE.findall(bill_text)))
    secs = sorted(set(REPEAL_SECTION_RE.findall(bill_text)))
    touched = set(TOUCHED_SECTION_RE.findall(bill_text))
    for s in secs:
        touched.add(s.split("(", 1)[0])
    return parts, secs, touched


def check_leftover_references(
    bill_text: str,
    volume_texts: list[tuple[str, str]],
    *,
    reference_exceptions: list[dict] | None = None,
) -> list[str]:
    """
    Scan ALL volumes of the extracted Act for surviving references to Parts or sections
    repealed by `bill.md` inside sections NOT touched by `bill.md`.

    Each entry in `reference_exceptions` may suppress a specific collision if it carries
    `target`, `section` (or `volume`), and a non-empty `reason` (>= 10 chars).
    """
    repealed_parts, repealed_secs, touched_secs = extract_repealed_targets(bill_text)
    if not repealed_parts and not repealed_secs:
        return []

    valid_exceptions: set[tuple[str, str, str]] = set()
    errs: list[str] = []
    for idx, exc in enumerate(reference_exceptions or []):
        reason = str(exc.get("reason") or "").strip()
        if len(reason) < 10:
            errs.append(f"{GATE} reference_exceptions[{idx}] requires a substantive reason (>= 10 chars)")
            continue
        valid_exceptions.add(
            (str(exc.get("target") or ""), str(exc.get("volume") or "*"), str(exc.get("section") or "*"))
        )

    def _is_exempt(target: str, vol_id: str, sec: str) -> bool:
        return (
            (target, vol_id, sec) in valid_exceptions
            or (target, "*", sec) in valid_exceptions
            or (target, vol_id, "*") in valid_exceptions
        )

    part_pats = [(p, re.compile(rf"\b{re.escape(p)}\b")) for p in repealed_parts]
    sec_pats = [
        (
            s,
            re.compile(
                rf"\b(?:section|subsection|paragraph|subparagraph|sections)\s+{re.escape(s)}(?:\b|\(|$)",
                re.I,
            ),
        )
        for s in repealed_secs
    ]

    repealed_parts_set = set(repealed_parts)
    reported: set[tuple[str, str, str]] = set()
    for vol_id, text in volume_texts:
        cur_sec = "FrontMatter"
        cur_part = ""
        for ln_no, raw in enumerate(text.splitlines(), 1):
            norm = _norm_ws(raw)
            sm = STRUCTURAL_HEADING_RE.match(norm.strip())
            if sm and sm.group(1) in ("Part", "Chapter", "Schedule"):
                cur_part = f"{sm.group(1)} {sm.group(2)}"
            hm = _match_section_heading(norm)
            if hm:
                cur_sec = hm[0]
            if cur_sec == "FrontMatter" or cur_sec in touched_secs or cur_part in repealed_parts_set:
                continue

            for p, pat in part_pats:
                if pat.search(norm) and not _is_exempt(p, vol_id, cur_sec):
                    key = (p, vol_id, cur_sec)
                    if key not in reported:
                        reported.add(key)
                        errs.append(
                            f"{GATE} Leftover reference to repealed '{p}' in {vol_id} section {cur_sec} "
                            f"(line {ln_no}); amend it or add a reasoned entry in clause_map.json::reference_exceptions"
                        )
            for s, pat in sec_pats:
                base_s = s.split("(", 1)[0]
                if cur_sec != base_s and pat.search(norm) and not _is_exempt(s, vol_id, cur_sec):
                    key = (s, vol_id, cur_sec)
                    if key not in reported:
                        reported.add(key)
                        errs.append(
                            f"{GATE} Leftover reference to repealed section '{s}' in {vol_id} section {cur_sec} "
                            f"(line {ln_no}); amend it or add a reasoned entry in clause_map.json::reference_exceptions"
                        )
    return errs


def check_instrument_disclosures(
    law_index: dict | None,
    em_text: str,
    bill_parts_data: dict | None = None,
) -> list[str]:
    """
    Verify every subordinate instrument flagged in `law_index.json` as matching a target
    provision is explicitly disclosed in `explanatory_memorandum.md` or `bill_parts.json`.
    """
    if not law_index:
        return []
    inst_block = law_index.get("instruments") or {}
    instruments = inst_block.get("instruments") or []
    disclosed_ids = set((bill_parts_data or {}).get("disclosed_instruments") or [])
    errs: list[str] = []
    for inst in instruments:
        if not inst.get("matches_target_provisions"):
            continue
        iid = str(inst.get("id") or "")
        name = str(inst.get("name") or "")
        if iid in disclosed_ids or (iid and iid in em_text) or (name and name in em_text):
            continue
        errs.append(
            f"{GATE} Affected subordinate instrument {iid} ({name}) is not disclosed in "
            "explanatory_memorandum.md or bill_parts.json::disclosed_instruments"
        )
    return errs


def check_bill_integrity(pkg_dir: Path, root: Path = ROOT) -> list[str]:
    """Run Gate 21 on a package when `bill.md` and either `law_index.json` or `options.json` exist."""
    bill_path = pkg_dir / "bill.md"
    idx_path = pkg_dir / "law_index.json"
    opt_path = pkg_dir / "options.json"
    if not bill_path.exists() or (not idx_path.exists() and not opt_path.exists()):
        return []

    bill_text = bill_path.read_text(encoding="utf-8")
    cmap_path = pkg_dir / "clause_map.json"
    cmap = json.loads(cmap_path.read_text(encoding="utf-8")) if cmap_path.exists() else {}
    manifest_path = root / "sources" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"sources": []}
    by_id = {s["id"]: s for s in manifest.get("sources", []) if "id" in s}

    # Load all extracted Act volume texts cited in clause_map.json
    volume_texts: list[tuple[str, str]] = []
    for src in cmap.get("sources", []):
        sid = src if isinstance(src, str) else src.get("id")
        rec = by_id.get(sid)
        if not rec or not rec.get("register_id"):
            continue
        ext = rec.get("extracted_path")
        if ext and (root / ext).exists():
            volume_texts.append((sid, (root / ext).read_text(encoding="utf-8", errors="ignore")))

    errs: list[str] = []
    if volume_texts:
        errs.extend(check_quoted_omits(bill_text, volume_texts))
        errs.extend(
            check_leftover_references(
                bill_text,
                volume_texts,
                reference_exceptions=cmap.get("reference_exceptions"),
            )
        )

    law_index = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else None
    em_path = pkg_dir / "explanatory_memorandum.md"
    em_text = em_path.read_text(encoding="utf-8") if em_path.exists() else ""
    bp_path = pkg_dir / "bill_parts.json"
    bp_data = json.loads(bp_path.read_text(encoding="utf-8")) if bp_path.exists() else None
    errs.extend(check_instrument_disclosures(law_index, em_text, bp_data))
    return errs


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python scripts/bill_checks.py <package_name>")
        return 2
    pkg_dir = ROOT / "packages" / sys.argv[1]
    errs = check_bill_integrity(pkg_dir, root=ROOT)
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        return 1
    print(f"BILL CHECKS OK: {pkg_dir.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
