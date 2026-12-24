"""
Data-Driven Bill Generator & Integrity Checks (`scripts/bill_checks.py`)
========================================================================
Item B (replaces fragile regex Bill-text parsing):
  1. `render_bill_from_amendments(amendments_data)`: generates OPC-formatted `bill.md`
     deterministically from structured `packages/<x>/amendments.json`.
  2. `check_amendments_against_act(amendments_data, vol_structures, ...)`: runs directly
     on `amendments.json` + Word-style `.docx` structures (`extract_docx_structure`):
     - Verifies every `target_path` resolves to an exact node in the Act (unique full path
       including volume, Schedule, Chapter, Part, Division, section — never merges NDIS
       Part 2 of Chapter 4 with Part 2 of Chapter 3).
     - Verifies every `omit` / `substitute` `old_text` exists verbatim inside that exact node.
     - Automatically expands repealed container paths (`Part`, `Division`, `Schedule`) to
       every section under that `target_path` prefix.
     - Scans all non-repealed, non-amended sections across all volumes for leftover
       references; excuses a section ONLY if an amendment's `target_path` targets that exact
       section (in that volume) or a reasoned `clause_map.json::reference_exceptions` entry
       covers it.
  3. `check_instrument_disclosures`: derives affected subordinate instruments directly from
     the expanded repealed/amended targets in `amendments.json` and flags general-power
     regulations/codes (e.g. s 172) for explicit review.
  4. Fails if zero Act volumes load or `amendments.json` is missing when required.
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
VALID_ACTIONS = {"repeal", "omit", "substitute", "insert", "transitional"}
GENERAL_REG_POWER_RE = re.compile(
    r"^(?:s\s*\d+[A-Z]?(?:\(\d+\))?|the\s+Act|regulation[- ]making\s+power)$", re.I
)


def _norm_ws(s: str) -> str:
    return s.replace("\u00a0", " ")


def render_bill_from_amendments(data: dict) -> str:
    """Deterministically generate OPC-formatted Markdown Bill text from `amendments.json`."""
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
        "Schedules commence on the later of 1 July 2027 and the day after Royal Assent.",
        "",
        "### Section 3 — Schedules",
        "Legislation specified in a Schedule is amended or repealed as set out in that Schedule.",
        "",
    ]
    for sched in data.get("schedules") or []:
        lines.append(f"## Schedule {sched['schedule_id']} — {sched['title']}")
        lines.append("")
        lines.append(f"*{data['principal_act']}*")
        lines.append("")
        for it in sched.get("items") or []:
            lines.append(f"{it['item_num']}  {it['target_label']}")
            action = it["action"]
            if it.get("instruction_text"):
                lines.append(it["instruction_text"])
            elif action == "repeal":
                lines.append(f"Repeal {it['target_label']}.")
            elif action == "omit":
                lines.append(f'Omit "{it["old_text"]}".')
            elif action == "substitute":
                lines.append(f'Omit "{it["old_text"]}", substitute "{it["new_text"]}".')
            elif action == "insert":
                lines.append(f'Insert "{it["new_text"]}".')
            elif action == "transitional":
                lines.append(it.get("new_text") or "Transitional provision.")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _index_act_nodes(vol_structures: list[dict]) -> tuple[dict[str, dict], list[dict]]:
    by_path: dict[str, dict] = {}
    all_sections: list[dict] = []
    for vs in vol_structures:
        for node in vs.get("nodes") or []:
            by_path[node["full_path"]] = node
        for sec in vs.get("sections") or []:
            all_sections.append(sec)
    return by_path, all_sections


def expand_amendments(
    amendments_data: dict,
    vol_structures: list[dict],
) -> tuple[set[str], set[str], set[str], set[str], list[str]]:
    """
    Resolve every amendment in `amendments.json` against the Word-style Act structures.
    Returns `(repealed_paths, repealed_section_paths, repealed_part_labels, amended_section_paths, errors)`.
    """
    by_path, all_sections = _index_act_nodes(vol_structures)
    repealed_paths: set[str] = set()
    repealed_section_paths: set[str] = set()
    repealed_part_labels: set[str] = set()
    amended_section_paths: set[str] = set()
    errs: list[str] = []

    for sched in amendments_data.get("schedules") or []:
        if sched.get("is_transitional"):
            continue
        for it in sched.get("items") or []:
            inum = it.get("item_num", "?")
            action = it.get("action")
            if action not in VALID_ACTIONS:
                errs.append(f"{GATE} Item {inum}: invalid action {action!r}")
                continue
            if action == "transitional":
                continue
            tpath = str(it.get("target_path") or "")
            node = by_path.get(tpath)
            if node is None:
                errs.append(
                    f"{GATE} Item {inum}: target_path {tpath!r} does not exist in the loaded Act Word-style index"
                )
                continue

            if action == "repeal":
                repealed_paths.add(tpath)
                if node.get("section") is not None:
                    repealed_section_paths.add(tpath)
                else:
                    if node.get("kind") in ("Part", "Division", "Subdivision", "Schedule"):
                        repealed_part_labels.add(f"{node['kind']} {node['id']}")
                    # Exact prefix expansion: only sections inside THIS unique full path!
                    prefix = tpath + "/"
                    for sec in all_sections:
                        if sec["full_path"].startswith(prefix):
                            repealed_section_paths.add(sec["full_path"])
            elif action in ("omit", "substitute"):
                old_text = it.get("old_text")
                if not isinstance(old_text, str) or not old_text:
                    errs.append(f"{GATE} Item {inum}: action '{action}' requires non-empty old_text")
                elif _norm_ws(old_text) not in _norm_ws(node.get("text", "")):
                    errs.append(
                        f"{GATE} Item {inum}: old_text {old_text!r} not found verbatim inside target_path {tpath!r}"
                    )
                if action == "substitute" and (not isinstance(it.get("new_text"), str)):
                    errs.append(f"{GATE} Item {inum}: action 'substitute' requires new_text")
                amended_section_paths.add(tpath)
            elif action == "insert":
                if not isinstance(it.get("new_text"), str) or not it["new_text"]:
                    errs.append(f"{GATE} Item {inum}: action 'insert' requires non-empty new_text")
                amended_section_paths.add(tpath)

    return repealed_paths, repealed_section_paths, repealed_part_labels, amended_section_paths, errs


def check_amendments_against_act(
    amendments_data: dict,
    vol_structures: list[dict],
    *,
    reference_exceptions: list[dict] | None = None,
) -> list[str]:
    """Run target resolution, verbatim omit/substitute checks, and cross-volume leftover-reference checks."""
    if not vol_structures:
        return [f"{GATE} No Act Word-style volume structures loaded; refusing to skip checks"]

    rep_paths, rep_sec_paths, rep_part_labels, amended_sec_paths, errs = expand_amendments(
        amendments_data, vol_structures
    )
    by_path, all_sections = _index_act_nodes(vol_structures)

    # Collect repealed section numbers (from repealed_section_paths)
    rep_sec_nums: set[str] = set()
    for sp in rep_sec_paths:
        n = by_path.get(sp)
        if n and n.get("section"):
            rep_sec_nums.add(str(n["section"]))

    if not rep_part_labels and not rep_sec_nums:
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

    part_pats = [(p, re.compile(rf"\b{re.escape(p)}\b")) for p in sorted(rep_part_labels)]
    sec_pats = [
        (
            s,
            re.compile(
                rf"\b(?:section|subsection|paragraph|subparagraph|sections)\s+{re.escape(s)}(?:\b|\(|$)",
                re.I,
            ),
        )
        for s in sorted(rep_sec_nums)
    ]

    for sec in all_sections:
        spath = sec["full_path"]
        # Excuse ONLY if this exact section (in this volume/path) is repealed or amended in amendments.json!
        if spath in rep_sec_paths or spath in amended_sec_paths:
            continue
        if any(spath.startswith(rp + "/") for rp in rep_paths):
            continue

        body = _norm_ws(sec.get("text", ""))
        for p, pat in part_pats:
            if pat.search(body) and not _is_exempt(p, sec):
                errs.append(
                    f"{GATE} Leftover reference to repealed '{p}' in {spath}; "
                    "add an amendment targeting that exact path or a reasoned entry in clause_map.json::reference_exceptions"
                )
        for s, pat in sec_pats:
            if str(sec["section"]) != s and pat.search(body) and not _is_exempt(s, sec):
                errs.append(
                    f"{GATE} Leftover reference to repealed section '{s}' in {spath}; "
                    "add an amendment targeting that exact path or a reasoned entry in clause_map.json::reference_exceptions"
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
        _, rep_sec_paths, rep_part_labels, amended_sec_paths, _ = expand_amendments(amendments_data, vol_structures)
        by_path, _ = _index_act_nodes(vol_structures)
        for p in rep_part_labels:
            target_tokens.add(p)
            target_tokens.add(p.replace("Part ", "pt "))
        for sp in rep_sec_paths | amended_sec_paths:
            n = by_path.get(sp)
            if n and n.get("section"):
                target_tokens.add(str(n["section"]))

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


def check_bill_integrity(pkg_dir: Path, root: Path = ROOT, *, require: bool = False) -> list[str]:
    """Run data-driven Gate 21 checks using `amendments.json` and `.docx` Word-style structures."""
    amend_path = pkg_dir / "amendments.json"
    if not amend_path.exists():
        return [f"{GATE} Missing amendments.json (structured amendment data required for every new package)"] if require else []

    amendments_data = json.loads(amend_path.read_text(encoding="utf-8"))
    cmap_path = pkg_dir / "clause_map.json"
    cmap = json.loads(cmap_path.read_text(encoding="utf-8")) if cmap_path.exists() else {}
    manifest_path = root / "sources" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"sources": []}
    by_id = {s["id"]: s for s in manifest.get("sources", []) if "id" in s}

    vol_structures: list[dict] = []
    for src in cmap.get("sources", []):
        sid = src if isinstance(src, str) else src.get("id")
        rec = by_id.get(sid)
        if not rec or not rec.get("register_id"):
            continue
        raw_rel = rec.get("local_path")
        if raw_rel and (root / raw_rel).exists() and str(raw_rel).lower().endswith(".docx"):
            vol_structures.append(extract_docx_structure(root / raw_rel, volume_id=sid))

    if not vol_structures:
        return [
            f"{GATE} No .docx Act volumes loaded for {pkg_dir.name} (check clause_map.json::sources "
            "and sources/manifest.json); refusing to skip Bill checks"
        ]

    errs = check_amendments_against_act(
        amendments_data,
        vol_structures,
        reference_exceptions=cmap.get("reference_exceptions"),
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
