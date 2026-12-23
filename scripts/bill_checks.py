"""
Executable Bill & Cross-Reference Checks (`scripts/bill_checks.py`)
===================================================================
Gate 21 — Deterministic checks against the full multi-volume extracted Act text (Items 15-19):
  - Item 15: Item-level Bill parser recognising heading + instruction (`Repeal the Part.`,
    `Repeal the Division.`, `Repeal the section.`, `Repeal the subsection.`, `Repeal the
    definition.`), explicit lists, section ranges, and hyphenated Part/section identifiers
    (`Part 3-2`, `section 6-5`).
  - Item 16: Repealing a Part or Division automatically expands to every section inside that
    Part/Division across the Act; a surviving reference in `(vol, section)` is excused ONLY
    if a Bill item actually amends/repeals that section (or a reasoned `reference_exceptions`
    entry covers it).
  - Item 17: Every `Omit "..."` target string is checked verbatim INSIDE the specific
    provision being amended by that item, not merely anywhere in the Act.
  - Item 18: Works out affected subordinate instruments directly from parsed repeals/amendments
    (does not depend on `--provisions`), flags instruments made under general regulation-making
    powers (e.g. s 172) for explicit review, and fails if `law_index.json` is missing when required.
  - Item 19: Fails if zero extracted Act volumes load (never silently skips checks).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.law_tools import (  # noqa: E402
    SECTION_NUM_TOKEN,
    STRUCTURAL_HEADING_RE,
    _extract_all_section_occurrences,
    _find_body_start_line,
    _match_section_heading,
)

GATE = "[Gate 21: Bill checks]"

PART_ID_RE = r"[0-9IVX]+(?:[.\-][0-9A-Z]+)*[A-Z]{0,3}"
DIV_ID_RE = r"[0-9A-Z]+(?:[.\-][0-9A-Z]+)*"
SUBSEC_RE = rf"{SECTION_NUM_TOKEN}(?:\(\d+[A-Z]?\))+"

ITEM_HEADER_RE = re.compile(
    r"^\s*(?:[-*]\s+)?(?:\*\*)?(?:Item\s+)?(\d+[A-Z]?)\b\s*[\u2014\u2013\-:]\s*(.+?)(?:\*\*)?\s*$",
    re.M,
)
SCHEDULE_HEADER_RE = re.compile(r"^#{1,3}\s+Schedule\s+(\d+[A-Z]?)\b(.*)$", re.M)

OMIT_QUOTED_RE = re.compile(r'\bOmit\s+["\u201c]([^"\u201d]{2,200})["\u201d]')

EXPLICIT_REPEAL_PART_RE = re.compile(rf"\bRepeal\s+(Part\s+{PART_ID_RE})\b")
EXPLICIT_REPEAL_DIV_RE = re.compile(rf"\bRepeal\s+(Division\s+{DIV_ID_RE})(?:\s+of\s+(Part\s+{PART_ID_RE}))?\b")
EXPLICIT_REPEAL_RANGE_RE = re.compile(
    rf"\b(?:Repeal\s+)?sections?\s+({SECTION_NUM_TOKEN})\s+to\s+({SECTION_NUM_TOKEN})\b", re.I
)
EXPLICIT_REPEAL_SEC_LIST_RE = re.compile(
    rf"\bRepeal\s+(?:sections?|subsections?)\s+((?:{SECTION_NUM_TOKEN}(?:\(\d+[A-Z]?\))?(?:\s*(?:,|and)\s*)?)+)",
    re.I,
)
GENERIC_REPEAL_RE = re.compile(
    r"\bRepeal\s+the\s+(Part|Division|Subdivision|section|subsection|paragraph|definition|Schedule)\b",
    re.I,
)
HEADING_PART_RE = re.compile(rf"\b(Part\s+{PART_ID_RE})\b")
HEADING_DIV_RE = re.compile(rf"\b(Division\s+{DIV_ID_RE})\b")
HEADING_SEC_RE = re.compile(rf"\b(?:sections?|subsections?|ss?\.?)\s+({SECTION_NUM_TOKEN}(?:\(\d+[A-Z]?\))?)\b", re.I)
HEADING_RANGE_RE = re.compile(rf"\bsections?\s+({SECTION_NUM_TOKEN})\s+to\s+({SECTION_NUM_TOKEN})\b", re.I)
ALL_SEC_TOKENS_RE = re.compile(rf"\b({SECTION_NUM_TOKEN})(?:\(\d+[A-Z]?\))?\b")


def _norm_ws(s: str) -> str:
    return s.replace("\u00a0", " ")


def parse_bill_items(bill_text: str) -> list[dict]:
    """
    Parse `bill.md` into structured amendatory items (`item_num`, `schedule`, `heading`,
    `body`, `omits`, `repealed_parts`, `repealed_divisions`, `repealed_sections`,
    `repealed_ranges`, `amended_sections`).
    Recognises both explicit (`Repeal Part 3-2`, `Repeal sections 77D, 77E and 81B`)
    and heading-driven OPC forms (`**Item 1 — Part IVA**\nRepeal the Part.`).
    """
    lines = bill_text.splitlines()
    items: list[dict] = []
    cur_sched = "Body"
    cur_item: dict | None = None

    for raw in lines:
        sm = SCHEDULE_HEADER_RE.match(raw.strip())
        if sm:
            if cur_item:
                items.append(cur_item)
                cur_item = None
            cur_sched = f"Schedule {sm.group(1)}"
            continue
        im = ITEM_HEADER_RE.match(raw)
        if im:
            if cur_item:
                items.append(cur_item)
            cur_item = {
                "schedule": cur_sched,
                "item_num": im.group(1),
                "heading": im.group(2).strip().rstrip("*").rstrip(":").strip(),
                "body_lines": [],
            }
            continue
        if cur_item is not None:
            cur_item["body_lines"].append(raw)
    if cur_item:
        items.append(cur_item)

    parsed: list[dict] = []
    for it in items:
        heading = it["heading"]
        body = "\n".join(it["body_lines"]).strip()
        full = f"{heading}\n{body}"

        rep_parts: set[str] = set(EXPLICIT_REPEAL_PART_RE.findall(body))
        rep_divs: set[tuple[str, str | None]] = {
            (m.group(1), m.group(2)) for m in EXPLICIT_REPEAL_DIV_RE.finditer(body)
        }
        rep_secs: set[str] = set()
        rep_ranges: list[tuple[str, str]] = []
        amended_secs: set[str] = set()

        # Explicit section ranges & lists in body
        for m in EXPLICIT_REPEAL_RANGE_RE.finditer(body):
            rep_ranges.append((m.group(1), m.group(2)))
        for m in EXPLICIT_REPEAL_SEC_LIST_RE.finditer(body):
            for tok in re.findall(rf"{SECTION_NUM_TOKEN}(?:\(\d+[A-Z]?\))?", m.group(1)):
                rep_secs.add(tok)

        # Heading-driven "Repeal the Part / Division / section / subsection / definition"
        for gm in GENERIC_REPEAL_RE.finditer(body):
            kind = gm.group(1).lower()
            if kind == "part":
                rep_parts.update(HEADING_PART_RE.findall(heading))
            elif kind == "division":
                hparts = HEADING_PART_RE.findall(heading)
                hp = hparts[0] if hparts else None
                for d in HEADING_DIV_RE.findall(heading):
                    rep_divs.add((d, hp))
            elif kind in ("section", "subsection", "paragraph", "definition"):
                for s in HEADING_SEC_RE.findall(heading):
                    if kind == "section":
                        rep_secs.add(s.split("(", 1)[0])
                    else:
                        rep_secs.add(s)
                        amended_secs.add(s.split("(", 1)[0])
                for rm in HEADING_RANGE_RE.finditer(heading):
                    rep_ranges.append((rm.group(1), rm.group(2)))

        # Sections directly targeted for amendment by this item's heading (or explicit Omit/Insert in body)
        for s in HEADING_SEC_RE.findall(heading):
            amended_secs.add(s.split("(", 1)[0])
        # Also catch bare leading section numbers in OPC headings like "50A (Heading)" or "Subsection 50(5B)"
        m_lead = re.match(rf"^({SECTION_NUM_TOKEN})(?:\(\d+[A-Z]?\))?\b", heading)
        if m_lead:
            amended_secs.add(m_lead.group(1))
        # Multi-section heading lists (e.g. "sections 4, 6, 51, 76 and 80")
        m_hlist = re.search(rf"\bsections?\s+((?:{SECTION_NUM_TOKEN}(?:\s*(?:,|and)\s*)?)+)", heading, re.I)
        if m_hlist:
            for tok in re.findall(rf"\b{SECTION_NUM_TOKEN}\b", m_hlist.group(1)):
                amended_secs.add(tok)
        # Body explicit "omit ... in section X" / "at the end of section X"
        for bm in re.finditer(
            rf"\b(?:in|of|to|after|before)\s+(?:section|subsection|paragraph)s?\s+({SECTION_NUM_TOKEN})\b",
            body,
            re.I,
        ):
            amended_secs.add(bm.group(1))
        for s in rep_secs:
            amended_secs.add(s.split("(", 1)[0])

        omits = [m.group(1) for m in OMIT_QUOTED_RE.finditer(body)]
        parsed.append(
            {
                "schedule": it["schedule"],
                "item_num": it["item_num"],
                "heading": heading,
                "body": body,
                "omits": omits,
                "repealed_parts": sorted(rep_parts),
                "repealed_divisions": sorted(rep_divs),
                "repealed_sections": sorted(rep_secs),
                "repealed_ranges": rep_ranges,
                "amended_sections": sorted(amended_secs),
                "is_transitional": "transitional" in it["schedule"].lower() or "transitional" in full.lower()[:120],
            }
        )
    return parsed


def _build_volume_section_map(volume_texts: list[tuple[str, str]]) -> tuple[dict[str, list[dict]], list[dict]]:
    """
    Index every body section across all volumes with its enclosing Part, Division, and text.
    Returns `(by_section_num, ordered_sections)`.
    """
    by_sec: dict[str, list[dict]] = {}
    ordered: list[dict] = []
    for vol_id, text in volume_texts:
        lines = text.splitlines()
        body_start = _find_body_start_line(lines)
        occs = _extract_all_section_occurrences(vol_id, text, body_start=body_start)

        # Map line -> (cur_part, cur_div)
        part_at: dict[int, str] = {}
        div_at: dict[int, str] = {}
        cur_part = ""
        cur_div = ""
        for idx in range(body_start, len(lines) + 1):
            norm = _norm_ws(lines[idx - 1]).strip()
            sm = STRUCTURAL_HEADING_RE.match(norm)
            if sm:
                if sm.group(1) in ("Part", "Chapter", "Schedule"):
                    cur_part = f"{sm.group(1)} {sm.group(2)}"
                    cur_div = ""
                elif sm.group(1) == "Division":
                    cur_div = f"Division {sm.group(2)}"
            part_at[idx] = cur_part
            div_at[idx] = cur_div

        for occ in occs:
            rec = {
                "volume": vol_id,
                "section": occ["section"],
                "heading": occ["heading"],
                "part": part_at.get(occ["start_line"], ""),
                "division": div_at.get(occ["start_line"], ""),
                "start_line": occ["start_line"],
                "end_line": occ["end_line"],
                "text": _norm_ws("\n".join(lines[occ["start_line"] - 1 : occ["end_line"]])),
            }
            by_sec.setdefault(occ["section"], []).append(rec)
            ordered.append(rec)
    return by_sec, ordered


def check_quoted_omits(bill_text: str, volume_texts: list[tuple[str, str]]) -> list[str]:
    """
    Item 17: Verify every `Omit "..."` target string exists verbatim INSIDE the specific
    provision being amended by that item (not merely anywhere in the Act).
    Never bans valid OPC phrases like "to the extent of".
    """
    if not volume_texts:
        return [f"{GATE} No extracted Act volume text loaded; cannot verify quoted Omit targets"]

    items = parse_bill_items(bill_text)
    by_sec, _ = _build_volume_section_map(volume_texts)
    combined = _norm_ws("\n".join(txt for _, txt in volume_texts))
    errs: list[str] = []

    if items:
        for it in items:
            if not it["omits"]:
                continue
            target_secs = it["amended_sections"]
            for quoted in it["omits"]:
                q_norm = _norm_ws(quoted)
                if target_secs:
                    candidate_texts = [
                        rec["text"] for s in target_secs for rec in by_sec.get(s, [])
                    ]
                    if not candidate_texts:
                        errs.append(
                            f"{GATE} Item {it['item_num']} targets section(s) {target_secs} not found in Act text "
                            f"for Omit {quoted!r}"
                        )
                    elif not any(q_norm in ct for ct in candidate_texts):
                        errs.append(
                            f"{GATE} Item {it['item_num']}: quoted Omit target {quoted!r} not found verbatim "
                            f"inside amended section(s) {target_secs}"
                        )
                elif q_norm not in combined:
                    errs.append(f"{GATE} Quoted omit target not found verbatim in extracted Act text: {quoted!r}")
    else:
        for m in OMIT_QUOTED_RE.finditer(bill_text):
            q_norm = _norm_ws(m.group(1))
            if q_norm not in combined:
                errs.append(f"{GATE} Quoted omit target not found verbatim in extracted Act text: {m.group(1)!r}")
    return errs


def expand_repealed_targets(
    bill_text: str,
    volume_texts: list[tuple[str, str]],
) -> tuple[set[str], set[str], set[str], set[str]]:
    """
    Items 15-16: Expand repealed Parts, Divisions, section lists, and ranges into
    `(repealed_parts, repealed_sections, repealed_base_sections, amended_sections)`.
    Repealing a Part or Division automatically adds every section inside that Part/Division.
    """
    items = parse_bill_items(bill_text)
    _, ordered = _build_volume_section_map(volume_texts)
    ordered_nums = [r["section"] for r in ordered]

    rep_parts: set[str] = set()
    rep_divs: set[tuple[str, str | None]] = set()
    rep_secs: set[str] = set()
    amended_secs: set[str] = set()

    for it in items:
        if it["is_transitional"]:
            continue
        rep_parts.update(it["repealed_parts"])
        rep_divs.update(it["repealed_divisions"])
        rep_secs.update(it["repealed_sections"])
        amended_secs.update(it["amended_sections"])
        for start_s, end_s in it["repealed_ranges"]:
            if start_s in ordered_nums and end_s in ordered_nums:
                i0 = ordered_nums.index(start_s)
                i1 = ordered_nums.index(end_s)
                if i0 <= i1:
                    rep_secs.update(ordered_nums[i0 : i1 + 1])
            else:
                rep_secs.add(start_s)
                rep_secs.add(end_s)

    # Item 16: Repealing a Part or Division repeals every section inside it!
    for rec in ordered:
        if rec["part"] in rep_parts:
            rep_secs.add(rec["section"])
        for div_label, part_filter in rep_divs:
            if rec["division"] == div_label and (part_filter is None or rec["part"] == part_filter):
                rep_secs.add(rec["section"])

    rep_base_secs = {s.split("(", 1)[0] for s in rep_secs if "(" not in s}
    return rep_parts, rep_secs, rep_base_secs, amended_secs


def check_leftover_references(
    bill_text: str,
    volume_texts: list[tuple[str, str]],
    *,
    reference_exceptions: list[dict] | None = None,
) -> list[str]:
    """
    Items 15, 16, 19: Scan ALL volumes for surviving references to any repealed Part or
    section (including sections repealed via Part/Division repeal). Excuses a hit in
    `(vol, sec)` ONLY if `bill.md` actually amends/repeals that section or a reasoned
    entry in `clause_map.json::reference_exceptions` covers it.
    """
    if not volume_texts:
        return [f"{GATE} No extracted Act volume text loaded; cannot run leftover-reference scan"]

    rep_parts, rep_secs, rep_base_secs, amended_secs = expand_repealed_targets(bill_text, volume_texts)
    if not rep_parts and not rep_secs:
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

    part_pats = [(p, re.compile(rf"\b{re.escape(p)}\b")) for p in sorted(rep_parts)]
    sec_pats = [
        (
            s,
            re.compile(
                rf"\b(?:section|subsection|paragraph|subparagraph|sections)\s+{re.escape(s)}(?:\b|\(|$)",
                re.I,
            ),
        )
        for s in sorted(rep_secs)
    ]

    reported: set[tuple[str, str, str]] = set()
    for vol_id, text in volume_texts:
        lines = text.splitlines()
        body_start = _find_body_start_line(lines)
        cur_sec = "FrontMatter"
        cur_part = ""
        for ln_no in range(body_start, len(lines) + 1):
            norm = _norm_ws(lines[ln_no - 1])
            sm = STRUCTURAL_HEADING_RE.match(norm.strip())
            if sm and sm.group(1) in ("Part", "Chapter", "Schedule"):
                cur_part = f"{sm.group(1)} {sm.group(2)}"
            hm = _match_section_heading(norm)
            if hm:
                cur_sec = hm[0]
            # Skip sections inside a repealed Part, repealed whole sections, or directly amended sections
            if cur_sec == "FrontMatter" or cur_part in rep_parts or cur_sec in rep_base_secs or cur_sec in amended_secs:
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


GENERAL_REG_POWER_RE = re.compile(
    r"^(?:s\s*\d+[A-Z]?(?:\(\d+\))?|the\s+Act|regulation[- ]making\s+power)$", re.I
)


def check_instrument_disclosures(
    law_index: dict | None,
    em_text: str,
    bill_parts_data: dict | None = None,
    *,
    bill_text: str = "",
    volume_texts: list[tuple[str, str]] | None = None,
    require_index: bool = False,
) -> list[str]:
    """
    Item 18: Work out affected subordinate instruments directly from the Bill's parsed
    repeals/amendments (independent of `--provisions`), flag general-regulation-power
    instruments (such as industry codes citing only s 172) for explicit disclosure/review,
    and fail if `law_index.json` is missing when required.
    """
    if not law_index:
        return [f"{GATE} Missing law_index.json; cannot verify subordinate instrument disclosures"] if require_index else []

    inst_block = law_index.get("instruments") or {}
    instruments = inst_block.get("instruments") or []
    disclosed_ids = set((bill_parts_data or {}).get("disclosed_instruments") or [])
    reviewed_general_ids = set((bill_parts_data or {}).get("reviewed_general_power_instruments") or [])

    target_tokens: set[str] = set()
    if bill_text:
        rep_parts, rep_secs, _, amended_secs = expand_repealed_targets(bill_text, volume_texts or [])
        for p in rep_parts:
            target_tokens.add(p)
            target_tokens.add(p.replace("Part ", "pt "))
        target_tokens.update(rep_secs)
        target_tokens.update(amended_secs)

    token_pats = [re.compile(rf"\b{re.escape(t)}\b", re.I) for t in sorted(target_tokens) if t]

    errs: list[str] = []
    for inst in instruments:
        iid = str(inst.get("id") or "")
        name = str(inst.get("name") or "")
        provs = inst.get("affecting_provisions") or []
        joined = " ".join(str(p) for p in provs).strip()

        directly_affected = bool(inst.get("matches_target_provisions")) or (
            bool(token_pats) and any(p.search(joined) for p in token_pats)
        )
        if directly_affected:
            if not (iid in disclosed_ids or (iid and iid in em_text) or (name and name in em_text)):
                errs.append(
                    f"{GATE} Affected subordinate instrument {iid} ({name}, authorised by {joined!r}) "
                    "is not disclosed in explanatory_memorandum.md or bill_parts.json::disclosed_instruments"
                )
            continue

        # Flag instruments made solely under a general regulation-making power (e.g. s 172)
        # whose title indicates a Regulation or Code, so codes citing only s 172 are reviewed!
        is_general_reg_code = (
            bool(joined)
            and bool(GENERAL_REG_POWER_RE.match(joined))
            and bool(re.search(r"\b(?:Code|Regulations?)\b", name, re.I))
            and bool(target_tokens)
        )
        if is_general_reg_code:
            if not (
                iid in disclosed_ids
                or iid in reviewed_general_ids
                or (iid and iid in em_text)
                or (name and name in em_text)
            ):
                errs.append(
                    f"{GATE} Instrument {iid} ({name}) cites only general power {joined!r}; "
                    "confirm whether it is affected by disclosing it or listing it in "
                    "bill_parts.json::reviewed_general_power_instruments"
                )
    return errs


def check_bill_integrity(pkg_dir: Path, root: Path = ROOT, *, require: bool = False) -> list[str]:
    """Run Gate 21 on a package (fails if no Act text loads when active/required)."""
    bill_path = pkg_dir / "bill.md"
    idx_path = pkg_dir / "law_index.json"
    opt_path = pkg_dir / "options.json"
    if not bill_path.exists():
        return [f"{GATE} Missing bill.md"] if require else []
    if not require and not idx_path.exists() and not opt_path.exists():
        return []

    bill_text = bill_path.read_text(encoding="utf-8")
    cmap_path = pkg_dir / "clause_map.json"
    cmap = json.loads(cmap_path.read_text(encoding="utf-8")) if cmap_path.exists() else {}
    manifest_path = root / "sources" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"sources": []}
    by_id = {s["id"]: s for s in manifest.get("sources", []) if "id" in s}

    volume_texts: list[tuple[str, str]] = []
    for src in cmap.get("sources", []):
        sid = src if isinstance(src, str) else src.get("id")
        rec = by_id.get(sid)
        if not rec or not rec.get("register_id"):
            continue
        ext = rec.get("extracted_path")
        if ext and (root / ext).exists():
            volume_texts.append((sid, (root / ext).read_text(encoding="utf-8", errors="ignore")))

    # Item 19: Fail if no Act text loads instead of silently skipping checks
    if not volume_texts:
        return [
            f"{GATE} No extracted Act text loaded for {pkg_dir.name} (check clause_map.json::sources "
            "and sources/manifest.json); refusing to skip Bill checks"
        ]

    errs: list[str] = []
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
    errs.extend(
        check_instrument_disclosures(
            law_index,
            em_text,
            bp_data,
            bill_text=bill_text,
            volume_texts=volume_texts,
            require_index=require,
        )
    )
    return errs


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python scripts/bill_checks.py <package_name>")
        return 2
    pkg_dir = ROOT / "packages" / sys.argv[1]
    errs = check_bill_integrity(pkg_dir, root=ROOT, require=True)
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        return 1
    print(f"BILL CHECKS OK: {pkg_dir.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
