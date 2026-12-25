"""
In-Memory Act Patcher & Single-Source Bill Checks (`scripts/bill_checks.py`)
============================================================================
Core principle: apply `amendments.json` directly to the Act's Word-style text in memory,
then check the resulting post-patch Act (Items 1-4):
  - Item 1: Single source of truth for `bill.md` — `render_schedules_from_amendments`
    generates all amendment schedules for `{{part:amendment_schedules}}` in `bill.template.md`;
    Gate 21 fails if `bill.md` differs from the generated schedules.
  - Item 2: Sub-section granularity (`sub_target`: subsection, paragraph, subparagraph,
    definition, table_item, heading) plus `repeal_and_substitute`, so repealing subsection
    `50A(7A)` removes only `(7A)` rather than treating all of `s 50A` as repealed.
  - Item 3: Scans the POST-PATCH Act text (including remaining text in amended sections and
    newly inserted text) for leftover references to repealed Parts, Divisions, or whole
    sections — editing one unrelated word in `s 4` can NEVER hide 30 leftover references.
  - Item 4: No free-text `instruction_text` override — instructions are always generated
    deterministically from `action`, `sub_target`, `old_text`, and `new_text`; commencement
    and transitional schedules come from `amendments.json` (nothing hardcoded).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.law_tools import extract_docx_structure  # noqa: E402

GATE = "[Gate 21: Bill checks]"
VALID_ACTIONS = {"repeal", "omit", "substitute", "repeal_and_substitute", "insert", "transitional"}
VALID_SUBTARGET_KINDS = {"subsection", "paragraph", "subparagraph", "definition", "table_item", "heading", "note"}
GENERAL_REG_POWER_RE = re.compile(
    r"^(?:s\s*\d+[A-Z]?(?:\(\d+\))?|the\s+Act|regulation[- ]making\s+power)$", re.I
)


def _norm_ws(s: str) -> str:
    return s.replace("\u00a0", " ")


def _render_item_instruction(it: dict) -> str:
    """Item 4: Always generate OPC wording deterministically from structured fields (no override)."""
    action = it["action"]
    sub = it.get("sub_target")
    kind_word = sub["kind"].replace("_", " ") if isinstance(sub, dict) and sub.get("kind") else "provision"
    if action == "repeal":
        return f"Repeal the {kind_word}." if sub else f"Repeal {it['target_label']}."
    if action == "omit":
        return f'Omit "{it["old_text"]}".'
    if action == "substitute":
        return f'Omit "{it["old_text"]}", substitute "{it["new_text"]}".'
    if action == "repeal_and_substitute":
        return f'Repeal the {kind_word}, substitute:\n\n{it["new_text"]}'
    if action == "insert":
        return f'Insert:\n\n{it["new_text"]}'
    if action == "transitional":
        return it.get("new_text") or "Transitional provision."
    raise ValueError(f"Unsupported action {action!r}")


def render_schedules_from_amendments(data: dict) -> str:
    """Render all amendment & transitional schedules deterministically from `amendments.json`."""
    lines: list[str] = []
    for sched in data.get("schedules") or []:
        lines.append(f"## Schedule {sched['schedule_id']} — {sched['title']}")
        lines.append("")
        if not sched.get("is_transitional"):
            lines.append(f"*{data['principal_act']}*")
            lines.append("")
        for it in sched.get("items") or []:
            lines.append(f"- **Item {it['item_num']} — {it['target_label']}:**")
            inst = _render_item_instruction(it)
            for ln in inst.splitlines():
                lines.append(f"  {ln}" if ln else "")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_bill_from_amendments(data: dict) -> str:
    """Generate a complete OPC-formatted Markdown Bill from `amendments.json` (no hardcoded dates)."""
    lines: list[str] = [
        f"# Exposure Draft — {data['short_title']}",
        "",
        f"> **Long Title:** {data['long_title']}",
        f"> **Principal Act:** {data['principal_act']}",
        "",
        "**The Parliament of Australia enacts:**",
        "",
        "### Section 1 — Short title",
        f"This Act is the *{data['short_title']}*.",
        "",
        "### Section 2 — Commencement",
        "",
        "| Provisions | Commencement | Date/Details |",
        "|---|---|---|",
    ]
    for row in data.get("commencement_rows") or []:
        lines.append(f"| {row['provisions']} | {row['commencement']} | {row.get('details', '')} |")
    lines.extend(
        [
            "",
            "### Section 3 — Schedules",
            "Legislation specified in a Schedule is amended or repealed as set out in that Schedule.",
            "",
            render_schedules_from_amendments(data).rstrip(),
            "",
        ]
    )
    return "\n".join(lines)


def _index_act_nodes(vol_structures: list[dict]) -> tuple[dict[str, dict], list[dict]]:
    by_path: dict[str, dict] = {}
    all_sections: list[dict] = []
    for vs in vol_structures:
        for node in vs.get("nodes") or []:
            by_path[node["full_path"]] = node
        for sec in vs.get("sections") or []:
            all_sections.append(sec)
    return by_path, all_sections


def _find_single_level_spans(sec_text: str, sub_target: dict) -> list[tuple[int, int]]:
    """Return ALL matching character spans `(start, end)` for one sub_target level."""
    kind = sub_target["kind"]
    sid = str(sub_target["id"]).strip()
    lines = sec_text.splitlines(keepends=True)
    if not lines:
        return []

    offsets: list[int] = []
    pos = 0
    for ln in lines:
        offsets.append(pos)
        pos += len(ln)

    if kind == "heading":
        return [(0, len(lines[0]))]

    matches: list[tuple[int, int]] = []
    if kind == "subsection":
        tok = sid if sid.startswith("(") else f"({sid})"
        start_pat = re.compile(rf"^\s*{re.escape(tok)}(?:\s|$)")
        next_pat = re.compile(r"^\s*\(\d+[A-Z]*\)(?:\s|$)")
        for i, ln in enumerate(lines):
            if start_pat.match(_norm_ws(ln)):
                j = i + 1
                while j < len(lines) and not next_pat.match(_norm_ws(lines[j])):
                    j += 1
                end = offsets[j] if j < len(lines) else pos
                matches.append((offsets[i], end))
        return matches

    if kind in ("paragraph", "subparagraph"):
        tok = sid if sid.startswith("(") else f"({sid})"
        start_pat = re.compile(rf"^\s*{re.escape(tok)}(?:\s|$)")
        next_pat = re.compile(r"^\s*\((?:[a-z]{1,4}|\d+[A-Z]*)\)(?:\s|$)")
        for i, ln in enumerate(lines):
            if start_pat.match(_norm_ws(ln)):
                j = i + 1
                while j < len(lines) and not next_pat.match(_norm_ws(lines[j])):
                    j += 1
                end = offsets[j] if j < len(lines) else pos
                matches.append((offsets[i], end))
        return matches

    if kind == "definition":
        def_pat = re.compile(
            rf"^\s*{re.escape(sid)}\s*(?:means\b|has\s+the\s+meaning\b|includes\b|:|\u2014)",
            re.I,
        )
        next_def_pat = re.compile(r"^\s*[A-Za-z][A-Za-z0-9 ,\-']{1,60}\s+(?:means|has\s+the\s+meaning|includes)\b", re.I)
        for i, ln in enumerate(lines):
            if def_pat.search(_norm_ws(ln)):
                j = i + 1
                while j < len(lines) and not next_def_pat.search(_norm_ws(lines[j])) and not re.match(r"^\s*\(\d+[A-Z]*\)", _norm_ws(lines[j])):
                    j += 1
                end = offsets[j] if j < len(lines) else pos
                matches.append((offsets[i], end))
        return matches

    if kind == "table_item":
        item_pat = re.compile(rf"^\s*{re.escape(sid)}(?:\t|\s+)")
        for i, ln in enumerate(lines):
            if item_pat.match(_norm_ws(ln)):
                matches.append((offsets[i], offsets[i] + len(ln)))
        return matches

    if kind == "note":
        note_pat = re.compile(rf"^\s*{re.escape(sid)}\s*:", re.I)
        for i, ln in enumerate(lines):
            if note_pat.match(_norm_ws(ln)):
                matches.append((offsets[i], offsets[i] + len(ln)))
        return matches

    return []


def _locate_sub_target_span(sec_text: str, sub_target: dict) -> tuple[int, int] | None:
    """
    Locate a unique character span `(start, end)` for a single or nested `sub_target`
    (supporting `child` chaining, e.g. subsection (2) -> paragraph (a)).
    Raises `ValueError` if ambiguous (multiple matches at any level).
    """
    spans = _find_single_level_spans(sec_text, sub_target)
    if not spans:
        return None
    if len(spans) > 1:
        raise ValueError(
            f"Ambiguous sub_target {sub_target.get('kind')} {sub_target.get('id')!r}: "
            f"matched {len(spans)} locations in section; disambiguate with a parent subsection/paragraph"
        )
    s0, e0 = spans[0]
    child = sub_target.get("child")
    if isinstance(child, dict):
        sub_span = _locate_sub_target_span(sec_text[s0:e0], child)
        if sub_span is None:
            return None
        return s0 + sub_span[0], s0 + sub_span[1]
    return s0, e0


def apply_amendments_to_act(
    amendments_data: dict,
    vol_structures: list[dict],
) -> dict:
    """
    Item 2 & Item 3: Apply EVERY amendment in `amendments.json` directly to the Act's
    in-memory text, returning:
      - `post_patch_sections`: dict `{full_path: patched_section_dict}` for every surviving section;
      - `repealed_container_paths`: set of repealed Part/Division/Schedule paths;
      - `repealed_part_labels`: set of repealed `Part X` / `Division Y` labels;
      - `repealed_whole_section_nums`: set of section numbers whose ENTIRE section was repealed;
      - `touched_section_nums`: set of all section numbers repealed or amended (for instrument check);
      - `applied_count`, `failed_count`, `errors`.
    """
    by_path, all_sections = _index_act_nodes(vol_structures)
    # Mutable copy of all sections keyed by full_path
    live_sections: dict[str, dict] = {
        s["full_path"]: dict(s, text=_norm_ws(s.get("text", ""))) for s in all_sections
    }

    repealed_container_paths: set[str] = set()
    repealed_part_labels: set[str] = set()
    repealed_whole_section_nums: set[str] = set()
    touched_section_nums: set[str] = set()
    errors: list[str] = []
    applied_count = 0
    failed_count = 0

    for sched in amendments_data.get("schedules") or []:
        if sched.get("is_transitional"):
            continue
        for it in sched.get("items") or []:
            inum = it.get("item_num", "?")
            action = it.get("action")
            if "instruction_text" in it:
                errors.append(
                    f"{GATE} Item {inum}: free-text `instruction_text` is forbidden (Item 4); "
                    "instructions are generated from action, sub_target, old_text, and new_text"
                )
                failed_count += 1
                continue
            if action not in VALID_ACTIONS:
                errors.append(f"{GATE} Item {inum}: invalid action {action!r}")
                failed_count += 1
                continue
            if action == "transitional":
                applied_count += 1
                continue

            tpath = str(it.get("target_path") or "")
            node = by_path.get(tpath)
            if node is None:
                errors.append(f"{GATE} Item {inum}: target_path {tpath!r} does not exist in the Act Word-style index")
                failed_count += 1
                continue

            sub = it.get("sub_target")
            if sub is not None:
                if not isinstance(sub, dict) or sub.get("kind") not in VALID_SUBTARGET_KINDS or not sub.get("id"):
                    errors.append(f"{GATE} Item {inum}: invalid sub_target {sub!r}")
                    failed_count += 1
                    continue

            # Container repeal (Part / Division / Subdivision / Schedule)
            if node.get("section") is None:
                if action != "repeal":
                    errors.append(f"{GATE} Item {inum}: container path {tpath!r} only supports action='repeal'")
                    failed_count += 1
                    continue
                repealed_container_paths.add(tpath)
                if node.get("kind") in ("Part", "Division", "Subdivision", "Schedule"):
                    repealed_part_labels.add(f"{node['kind']} {node['id']}")
                prefix = tpath + "/"
                for sp in list(live_sections):
                    if sp.startswith(prefix):
                        sec_num = str(live_sections[sp]["section"])
                        repealed_whole_section_nums.add(sec_num)
                        touched_section_nums.add(sec_num)
                        del live_sections[sp]
                applied_count += 1
                continue

            # Section-level or sub-target amendment
            sec_num = str(node["section"])
            touched_section_nums.add(sec_num)
            if tpath not in live_sections:
                errors.append(f"{GATE} Item {inum}: section {tpath!r} was already repealed by an earlier item")
                failed_count += 1
                continue

            cur_text = live_sections[tpath]["text"]

            if action == "repeal" and sub is None and not it.get("old_text"):
                # Whole-section repeal
                repealed_whole_section_nums.add(sec_num)
                del live_sections[tpath]
                applied_count += 1
                continue

            if action in ("repeal", "repeal_and_substitute") and sub is not None:
                replacement = it.get("new_text", "") if action == "repeal_and_substitute" else ""
                if action == "repeal_and_substitute" and not isinstance(it.get("new_text"), str):
                    errors.append(f"{GATE} Item {inum}: repeal_and_substitute requires new_text")
                    failed_count += 1
                    continue
                old_text = it.get("old_text")
                if isinstance(old_text, str) and old_text:
                    ot = _norm_ws(old_text)
                    if ot not in cur_text:
                        errors.append(
                            f"{GATE} Item {inum}: old_text {old_text!r} not found verbatim inside {tpath!r}"
                        )
                        failed_count += 1
                        continue
                    live_sections[tpath]["text"] = cur_text.replace(ot, replacement, 1)
                else:
                    try:
                        span = _locate_sub_target_span(cur_text, sub)
                    except ValueError as exc:
                        errors.append(f"{GATE} Item {inum}: {exc} in {tpath!r}")
                        failed_count += 1
                        continue
                    if span is None:
                        errors.append(
                            f"{GATE} Item {inum}: sub_target {sub!r} not found inside {tpath!r}"
                        )
                        failed_count += 1
                        continue
                    live_sections[tpath]["text"] = cur_text[: span[0]] + replacement + cur_text[span[1] :]
                applied_count += 1
                continue

            if action in ("omit", "substitute"):
                old_text = it.get("old_text")
                if not isinstance(old_text, str) or not old_text:
                    errors.append(f"{GATE} Item {inum}: action '{action}' requires non-empty old_text")
                    failed_count += 1
                    continue
                if action == "substitute" and not isinstance(it.get("new_text"), str):
                    errors.append(f"{GATE} Item {inum}: action 'substitute' requires new_text")
                    failed_count += 1
                    continue
                ot = _norm_ws(old_text)
                if sub is not None:
                    try:
                        span = _locate_sub_target_span(cur_text, sub)
                    except ValueError as exc:
                        errors.append(f"{GATE} Item {inum}: {exc} in {tpath!r}")
                        failed_count += 1
                        continue
                    if span is None:
                        errors.append(f"{GATE} Item {inum}: sub_target {sub!r} not found inside {tpath!r}")
                        failed_count += 1
                        continue
                    sub_slice = cur_text[span[0] : span[1]]
                    if ot not in sub_slice:
                        errors.append(
                            f"{GATE} Item {inum}: old_text {old_text!r} not found verbatim inside {sub!r} of {tpath!r}"
                        )
                        failed_count += 1
                        continue
                    rep_val = it.get("new_text", "") if action == "substitute" else ""
                    live_sections[tpath]["text"] = cur_text[: span[0]] + sub_slice.replace(ot, rep_val, 1) + cur_text[span[1] :]
                else:
                    if ot not in cur_text:
                        errors.append(f"{GATE} Item {inum}: old_text {old_text!r} not found verbatim inside {tpath!r}")
                        failed_count += 1
                        continue
                    rep_val = it.get("new_text", "") if action == "substitute" else ""
                    live_sections[tpath]["text"] = cur_text.replace(ot, rep_val, 1)
                applied_count += 1
                continue

            if action == "insert":
                new_text = it.get("new_text")
                if not isinstance(new_text, str) or not new_text:
                    errors.append(f"{GATE} Item {inum}: action 'insert' requires non-empty new_text")
                    failed_count += 1
                    continue
                live_sections[tpath]["text"] = cur_text.rstrip() + "\n" + new_text + "\n"
                applied_count += 1
                continue

            if action == "repeal_and_substitute":
                new_text = it.get("new_text")
                if not isinstance(new_text, str) or not new_text:
                    errors.append(f"{GATE} Item {inum}: action 'repeal_and_substitute' requires non-empty new_text")
                    failed_count += 1
                    continue
                live_sections[tpath]["text"] = new_text
                applied_count += 1
                continue

    return {
        "post_patch_sections": live_sections,
        "repealed_container_paths": repealed_container_paths,
        "repealed_part_labels": repealed_part_labels,
        "repealed_whole_section_nums": repealed_whole_section_nums,
        "touched_section_nums": touched_section_nums,
        "applied_count": applied_count,
        "failed_count": failed_count,
        "errors": errors,
        "application_report": {
            "applied_count": applied_count,
            "failed_count": failed_count,
            "post_patch_section_count": len(live_sections),
            "repealed_containers": sorted(repealed_container_paths),
            "repealed_whole_sections": sorted(repealed_whole_section_nums),
            "coverage_complete": failed_count == 0 and len(errors) == 0,
        },
    }


def check_amendments_against_act(
    amendments_data: dict,
    vol_structures: list[dict],
    *,
    reference_exceptions: list[dict] | None = None,
) -> list[str]:
    """
    Apply amendments in memory to the Act text, then scan ALL remaining post-patch text
    (including remaining text inside amended sections and newly inserted text) for leftover
    references to repealed Parts/Divisions or repealed whole sections.
    """
    if not vol_structures:
        return [f"{GATE} No Act Word-style volume structures loaded; refusing to skip checks"]

    patch = apply_amendments_to_act(amendments_data, vol_structures)
    errs = list(patch["errors"])
    rep_parts = patch["repealed_part_labels"]
    rep_secs = patch["repealed_whole_section_nums"]
    if not rep_parts and not rep_secs:
        return errs

    valid_exceptions: set[tuple[str, str]] = set()
    for idx, exc in enumerate(reference_exceptions or []):
        reason = str(exc.get("reason") or "").strip()
        if len(reason) < 10:
            errs.append(f"{GATE} reference_exceptions[{idx}] requires a substantive reason (>= 10 chars)")
            continue
        valid_exceptions.add((str(exc.get("target") or ""), str(exc.get("path") or exc.get("section") or "*")))

    def _is_exempt(target: str, sec_node: dict) -> bool:
        return (
            (target, sec_node["full_path"]) in valid_exceptions
            or (target, str(sec_node["section"])) in valid_exceptions
            or (target, "*") in valid_exceptions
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

    # Item 3: Scan EVERY surviving section's POST-PATCH text (amended sections are NOT blindly excused!)
    for spath, sec in patch["post_patch_sections"].items():
        body = sec["text"]
        for p, pat in part_pats:
            if pat.search(body) and not _is_exempt(p, sec):
                errs.append(
                    f"{GATE} Post-patch leftover reference to repealed '{p}' in {spath}; "
                    "remove it via an amendment or add a reasoned entry in clause_map.json::reference_exceptions"
                )
        for s, pat in sec_pats:
            if str(sec["section"]) != s and pat.search(body) and not _is_exempt(s, sec):
                errs.append(
                    f"{GATE} Post-patch leftover reference to repealed section '{s}' in {spath}; "
                    "remove it via an amendment or add a reasoned entry in clause_map.json::reference_exceptions"
                )
    return errs


def check_instrument_disclosures(
    law_index: dict | None,
    em_text: str,
    bill_parts_data: dict | None = None,
    *,
    amendments_data: dict | None = None,
    vol_structures: list[dict] | None = None,
    require_index: bool = False,
) -> list[str]:
    """Derive affected instruments directly from `amendments.json` + Word structures and flag general-power codes."""
    if not law_index:
        return [f"{GATE} Missing law_index.json; cannot verify subordinate instrument disclosures"] if require_index else []

    inst_block = law_index.get("instruments") or {}
    instruments = inst_block.get("instruments") or []
    disclosed_ids = set((bill_parts_data or {}).get("disclosed_instruments") or [])
    reviewed_general_ids = set((bill_parts_data or {}).get("reviewed_general_power_instruments") or [])

    target_tokens: set[str] = set()
    if amendments_data and vol_structures:
        patch = apply_amendments_to_act(amendments_data, vol_structures)
        for p in patch["repealed_part_labels"]:
            target_tokens.add(p)
            target_tokens.add(p.replace("Part ", "pt "))
        target_tokens.update(patch["touched_section_nums"])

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


VALID_EXT_COVERAGE_STATUSES = {
    "verified_dependencies",
    "no_dependencies_found_within_coverage",
    "incomplete_search",
}
VALID_EXT_DISPOSITIONS = {
    "consequential_amendment_in_bill",
    "preserved_provision",
    "explicitly_not_repealed",
    "confirmed_unrelated_homonym",
}


def scan_external_act_dependencies(
    amendments_data: dict,
    vol_structures: list[dict],
    *,
    root: Path = ROOT,
    principal_register_ids: set[str] | None = None,
) -> list[dict]:
    """
    Scan all OTHER Commonwealth Acts and subordinate instruments in `sources/manifest.json`
    for references to any Part, section, or definition repealed/substituted/redefined in
    `amendments_data`.
    """
    manifest_path = root / "sources" / "manifest.json"
    if not manifest_path.exists():
        return []
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    sources = manifest.get("sources", [])

    # Collect repealed Part labels, repealed section numbers (including sections inside repealed Parts),
    # and changed definitions from amendments_data + vol_structures.
    repealed_parts: set[str] = set()
    repealed_secs: set[str] = set()
    changed_defs: set[str] = set()

    for sch in amendments_data.get("schedules") or []:
        if sch.get("is_transitional"):
            continue
        for it in sch.get("items") or []:
            act = str(it.get("action") or "")
            tpath = str(it.get("target_path") or "")
            tlabel = str(it.get("target_label") or "")
            sub = it.get("sub_target")
            if act == "repeal" and not sub and not it.get("old_text"):
                if "/s " in tpath:
                    repealed_secs.add(tpath.split("/s ", 1)[1].strip())
                else:
                    # Whole Part or Division repeal
                    m_part = re.search(r"/(Part\s+[0-9A-Za-z-]+)$", tpath)
                    if m_part:
                        repealed_parts.add(m_part.group(1))
                    # Also collect all sections residing under tpath in vol_structures
                    prefix = tpath + "/"
                    for vs in vol_structures:
                        for sec in vs.get("sections") or []:
                            if str(sec.get("full_path") or "").startswith(prefix):
                                snum = str(sec.get("section") or "").strip()
                                if snum:
                                    repealed_secs.add(snum)
            if isinstance(sub, dict) and sub.get("kind") == "definition" and sub.get("id"):
                changed_defs.add(str(sub["id"]).strip())
            elif re.search(r"definition of ([A-Za-z0-9 _-]+)", tlabel, re.I):
                m_def = re.search(r"definition of ([A-Za-z0-9 _-]+)", tlabel, re.I)
                if m_def:
                    changed_defs.add(m_def.group(1).strip().rstrip(")"))

    if not repealed_parts and not repealed_secs and not changed_defs:
        return []

    principal_rids = set(principal_register_ids or set())
    principal_name = str(amendments_data.get("principal_act") or "").strip()

    # Build compiled patterns for repealed parts and repealed sections (only multi-char/distinctive section IDs
    # or sections cited alongside the principal Act name)
    part_pats = [(p, re.compile(rf"\b{re.escape(p).replace(r'\ ', r'[\s\xa0]+')}\b")) for p in sorted(repealed_parts)]
    sec_pats = [
        (s, re.compile(rf"\b(?:section|subsection|paragraph|s|ss)[\s\xa0]+{re.escape(s)}\b", re.I))
        for s in sorted(repealed_secs)
    ]

    hits: list[dict] = []
    for src in sources:
        sid = str(src.get("id") or "")
        rid = str(src.get("register_id") or "")
        if not sid or not rid:
            continue
        if rid in principal_rids:
            continue
        ext_rel = src.get("extracted_path")
        if not ext_rel or not (root / ext_rel).exists():
            continue
        txt = (root / ext_rel).read_text(encoding="utf-8", errors="ignore")
        # Require that the external Act/instrument actually references the principal Act (avoid homonyms in unrelated Acts)
        if principal_name and principal_name.lower() not in txt.lower():
            continue
        matched_tokens: list[str] = []
        for tok, pat in part_pats:
            if pat.search(txt):
                matched_tokens.append(tok)
        for tok, pat in sec_pats:
            if pat.search(txt):
                matched_tokens.append(f"s {tok}")
        if matched_tokens:
            hits.append(
                {
                    "source_id": sid,
                    "register_id": rid,
                    "title": str(src.get("title") or sid),
                    "matched_tokens": sorted(set(matched_tokens)),
                }
            )
    return hits


def check_external_dependencies(
    amendments_data: dict,
    vol_structures: list[dict],
    cmap: dict,
    *,
    root: Path = ROOT,
    principal_register_ids: set[str] | None = None,
    require: bool = False,
) -> list[str]:
    """
    Gate 21 (cross-Act external dependency verification):
      - Detects any external Commonwealth Act or subordinate instrument in `sources/manifest.json`
        that cites a Part, section, or definition repealed/redefined by `amendments_data`.
      - Requires `clause_map.json::external_dependency_audit` when repeals/substitutions/definition
        changes are present (if `require=True` or if the field is provided), distinguishing:
          * `verified_dependencies`
          * `no_dependencies_found_within_coverage`
          * `incomplete_search` (NEVER accepted as proof of absence for a repeal).
      - Requires an explicit disposition for every detected external dependency.
    """
    has_destructive_edit = False
    for sch in amendments_data.get("schedules") or []:
        if sch.get("is_transitional"):
            continue
        for it in sch.get("items") or []:
            act = str(it.get("action") or "")
            if act in ("repeal", "repeal_and_substitute", "omit", "substitute"):
                has_destructive_edit = True
                break
        if has_destructive_edit:
            break

    if not has_destructive_edit:
        return []

    errs: list[str] = []
    detected = scan_external_act_dependencies(
        amendments_data,
        vol_structures,
        root=root,
        principal_register_ids=principal_register_ids,
    )
    audit = cmap.get("external_dependency_audit")
    if audit is None:
        if detected:
            for d in detected:
                errs.append(
                    f"{GATE} Unresolved cross-Act external dependency: {d['source_id']} ({d['register_id']}, "
                    f"{d['title']}) references repealed provision(s) {d['matched_tokens']}; "
                    "add clause_map.json::external_dependency_audit with an explicit disposition or preserve the provision"
                )
        elif require:
            errs.append(
                f"{GATE} Missing clause_map.json::external_dependency_audit for Bill containing repeals/substitutions "
                "(must record coverage_status, searched_corpora, and dispositions)"
            )
        return errs

    if not isinstance(audit, dict):
        return [f"{GATE} clause_map.json::external_dependency_audit must be an object"]

    cov = str(audit.get("coverage_status") or "").strip()
    if cov not in VALID_EXT_COVERAGE_STATUSES:
        errs.append(
            f"{GATE} external_dependency_audit.coverage_status must be one of "
            f"{sorted(VALID_EXT_COVERAGE_STATUSES)}, got {cov!r}"
        )
    elif cov == "incomplete_search":
        errs.append(
            f"{GATE} external_dependency_audit.coverage_status is 'incomplete_search'; "
            "an incomplete or failed dependency search cannot be treated as proof of absence to authorise a repeal"
        )

    corpora = audit.get("searched_corpora")
    if not isinstance(corpora, list) or not corpora:
        errs.append(f"{GATE} external_dependency_audit.searched_corpora must be a non-empty list")

    deps = audit.get("dependencies") or []
    disposed_by_sid: dict[str, dict] = {}
    for idx, dep in enumerate(deps):
        if not isinstance(dep, dict):
            errs.append(f"{GATE} external_dependency_audit.dependencies[{idx}] must be an object")
            continue
        dsid = str(dep.get("source_id") or dep.get("register_id") or "").strip()
        disp = str(dep.get("disposition") or "").strip()
        reason = str(dep.get("reason") or "").strip()
        if disp not in VALID_EXT_DISPOSITIONS:
            errs.append(
                f"{GATE} external_dependency_audit.dependencies[{idx}] ({dsid}) has invalid disposition {disp!r}; "
                f"expected one of {sorted(VALID_EXT_DISPOSITIONS)}"
            )
        if len(reason) < 15:
            errs.append(
                f"{GATE} external_dependency_audit.dependencies[{idx}] ({dsid}) requires a substantive reason (>= 15 chars)"
            )
        if dsid:
            disposed_by_sid[dsid] = dep
            if dep.get("register_id"):
                disposed_by_sid[str(dep["register_id"])] = dep

    for d in detected:
        dep_rec = disposed_by_sid.get(d["source_id"]) or disposed_by_sid.get(d["register_id"])
        if not dep_rec:
            errs.append(
                f"{GATE} Cross-Act dependency in {d['source_id']} ({d['register_id']}) referencing "
                f"{d['matched_tokens']} is not disclosed in external_dependency_audit.dependencies"
            )
        elif dep_rec.get("disposition") in ("preserved_provision", "explicitly_not_repealed"):
            errs.append(
                f"{GATE} external_dependency_audit claims {d['source_id']} dependency on {d['matched_tokens']} "
                f"is {dep_rec.get('disposition')!r}, but amendments.json still repeals those provisions"
            )
    if detected and cov == "no_dependencies_found_within_coverage":
        errs.append(
            f"{GATE} external_dependency_audit.coverage_status is 'no_dependencies_found_within_coverage', "
            f"but external dependencies were detected in {[d['source_id'] for d in detected]}"
        )
    return errs


def check_bill_integrity(pkg_dir: Path, root: Path = ROOT, *, require: bool = False) -> list[str]:
    """Run data-driven Gate 21 checks: single-source bill.md sync, in-memory patch, leftover refs & instruments."""
    amend_path = pkg_dir / "amendments.json"
    if not amend_path.exists():
        return [f"{GATE} Missing amendments.json (structured amendment data required for every new package)"] if require else []

    amendments_data = json.loads(amend_path.read_text(encoding="utf-8"))
    errs: list[str] = []

    # Item 1: Single source of truth — if bill.md exists, it MUST contain the exact schedules generated from amendments.json
    bill_path = pkg_dir / "bill.md"
    if bill_path.exists():
        expected_schedules = render_schedules_from_amendments(amendments_data).strip()
        bill_text = bill_path.read_text(encoding="utf-8")
        if expected_schedules not in bill_text:
            errs.append(
                f"{GATE} bill.md differs from the amendment schedules generated from amendments.json; "
                "use {{part:amendment_schedules}} in bill.template.md and re-render via scripts/render_package_docs.py"
            )
    tpl_path = pkg_dir / "bill.template.md"
    if tpl_path.exists():
        tpl_text = tpl_path.read_text(encoding="utf-8")
        if "{{part:amendment_schedules}}" not in tpl_text:
            errs.append(
                f"{GATE} bill.template.md must include {{part:amendment_schedules}} so schedules come solely from amendments.json"
            )

    cmap_path = pkg_dir / "clause_map.json"
    cmap = json.loads(cmap_path.read_text(encoding="utf-8")) if cmap_path.exists() else {}
    manifest_path = root / "sources" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"sources": []}
    by_id = {s["id"]: s for s in manifest.get("sources", []) if "id" in s}

    vol_structures: list[dict] = []
    principal_rids: set[str] = set()
    for src in cmap.get("sources", []):
        sid = src if isinstance(src, str) else src.get("id")
        rec = by_id.get(sid)
        if not rec or not rec.get("register_id"):
            continue
        raw_rel = rec.get("local_path")
        if raw_rel and (root / raw_rel).exists() and str(raw_rel).lower().endswith(".docx"):
            vol_structures.append(extract_docx_structure(root / raw_rel, volume_id=sid))
            principal_rids.add(str(rec["register_id"]))

    if not vol_structures:
        return errs + [
            f"{GATE} No .docx Act volumes loaded for {pkg_dir.name} (check clause_map.json::sources "
            "and sources/manifest.json); refusing to skip Bill checks"
        ]

    errs.extend(
        check_amendments_against_act(
            amendments_data,
            vol_structures,
            reference_exceptions=cmap.get("reference_exceptions"),
        )
    )
    errs.extend(
        check_external_dependencies(
            amendments_data,
            vol_structures,
            cmap,
            root=root,
            principal_register_ids=principal_rids,
            require=require,
        )
    )

    idx_path = pkg_dir / "law_index.json"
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
            amendments_data=amendments_data,
            vol_structures=vol_structures,
            require_index=require,
        )
    )
    return errs


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python scripts/bill_checks.py <package_name> [--render]")
        return 2
    pkg_dir = ROOT / "packages" / sys.argv[1]
    if "--render" in sys.argv[2:]:
        data = json.loads((pkg_dir / "amendments.json").read_text(encoding="utf-8"))
        out = render_bill_from_amendments(data)
        (pkg_dir / "bill.md").write_text(out, encoding="utf-8")
        print(f"Rendered {pkg_dir / 'bill.md'} from amendments.json")
        return 0
    errs = check_bill_integrity(pkg_dir, root=ROOT, require=True)
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        return 1
    print(f"BILL CHECKS OK: {pkg_dir.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
