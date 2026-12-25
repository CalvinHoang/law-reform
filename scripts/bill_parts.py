"""
Required Bill-package parts (`scripts/bill_parts.py`)
=====================================================
A Bill package is not complete with a Bill and a results table. Parliament also expects,
in or with the Explanatory Memorandum:

  1. **Notes on clauses** — one note per Bill section and per Schedule item, saying what the
     item does to the current law (read from `clause_map.json`) and why.
  2. **Statement of Compatibility with Human Rights** — required for every Commonwealth Bill
     by Part 3 of the *Human Rights (Parliamentary Scrutiny) Act 2011*.
  3. **Scrutiny of Bills matters** — review rights, delegated legislation, strict liability and
     the other matters in Senate standing order 24(1)(a).
  4. **Delivery path** — whether a schedule only works if an instrument is made that the Act
     says needs State or Territory agreement (or another intergovernmental agreement). Such a
     schedule's savings are *contingent*, and a draft intergovernmental agreement is generated.
  5. **Financial impact statement** — every figure from `results.json`.

Split of work between machine and agent:
  - The machine finds what must be answered: Bill items (parsed from `bill.template.md`),
    rights and scrutiny matters each schedule's text engages (pattern catalogues in
    `scripts/legal/`), and consent provisions in the Acts the package cites that govern a
    provision the Bill relies on (scanned from the hashed Act text).
  - The agent answers in `packages/<x>/bill_parts.json`. Checks here fail if an answer is
    missing, empty, boilerplate (repeated across entries), unanchored (a clause note that names
    none of the provisions in its item; a reason with no theory code), or contradicted by the
    mechanical findings (a vulnerable loser but no right limited; a Bill sentence that requires a
    consent-governed instrument dismissed as "not engaged").
  - `annotate_results` (called by each package's `build_results`) writes the delivery path and
    the financial impact statement into `results.json`, so the citizen page and the EM read the
    same contingent/unconditional split.

Quality of the answers is still a blind-reviewer matter (SKILL.md Stage 6.5): these checks
stop missing and copy-paste parts, not wrong reasoning.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEGAL_DIR = Path(__file__).resolve().parent / "legal"
PARTS_FILE = "bill_parts.json"
PART_MARKERS = ("financial_impact", "notes_on_clauses", "human_rights", "scrutiny", "delivery_path")
PART_MARKER_RE = re.compile(r"\{\{\s*part:([a-z_]+)\s*\}\}")
GATE = "[Gate 10: Bill parts]"

# Forward estimates: the Budget year plus three out-years (Charter of Budget Honesty Act 1998, s 12).
FORWARD_ESTIMATES_YEARS = 4
ANNUAL_SERIES_KEY = "net_fiscal_nom_saving_b"

# Anti-boilerplate thresholds.
MIN_WORDS = {"explanation": 25, "reason": 15, "analysis": 30, "limit_field": 15, "response": 20, "disposition": 25, "iga": 20, "iga_parties": 8}
MAX_SHINGLE_JACCARD = 0.5
SHINGLE = 3

THEORY_CODE_RE = re.compile(r"\b[MCD]\d+\b")
EXTRA_ALLOWED_IN_PARTS = (
    THEORY_CODE_RE,
    re.compile(r"\b(?:articles?|arts?\.?)\s+\d+(?:\(\d+\))?(?:\s*(?:,|and)\s*\d+(?:\(\d+\))?)*", re.I),
    re.compile(r"\bstanding orders?\s+\d+(?:\(\d+\))?(?:\([a-z]+\))*(?:\([ivx]+\))?", re.I),
)

# ---------------------------------------------------------------------------
# Bill structure
# ---------------------------------------------------------------------------
SCHEDULE_RE = re.compile(r"^#{2,3}\s+Schedule\s+(\d+[A-Z]?)\b\s*[—–-]?\s*(.*)$", re.M)
BODY_SECTION_RE = re.compile(r"^#{2,4}\s+Section\s+(\d+[A-Z]?)\s*[—–-]\s*(.*)$", re.M)
ITEM_RE = re.compile(r"^\s*(?:[-*]\s+)?\*\*Item\s+(\d+[A-Z]?)\b\s*[—–-]?\s*(.*?)\*\*", re.M)

REF_RE = re.compile(
    r"\b(?P<kind>sections?|subsections?|paragraphs?|subparagraphs?|ss?)\.?\s+"
    r"(?P<body>\d+[A-Z]{0,4}(?:\([0-9A-Za-z]+\))*(?:\s*(?:,|and|or)\s*(?:\d+[A-Z]{0,4})?(?:\([0-9A-Za-z]+\))+|\s*(?:,|and|or)\s*\d+[A-Z]{0,4}(?:\([0-9A-Za-z]+\))*)*)",
)
REF_TOKEN_RE = re.compile(r"(\d+[A-Z]{0,4})?((?:\([0-9A-Za-z]+\))*)")
OTHER_ACT_RE = re.compile(r"^\s*of\s+(?:the\s+[A-Z][\w ,'()]*?(?:Act|Regulations?|Rules|Constitution)\b|that Act)")
INSTRUMENT_BEFORE_REF_RE = re.compile(
    r"\b(?:rules|regulations|method|instrument|determination|standards?|scheme)\b[^.;:]{0,40}\b(?:for the purposes of|under|in accordance with)\s*$",
    re.I,
)


def parse_bill(text: str) -> dict:
    """Split a Bill template into body sections and schedules with items.

    Returns {"title", "sections": [{key, heading, text}], "schedules": [{key, number, heading,
    text, items: [{key, heading, text}]}]}. Keys are "Section 2", "Schedule 1", "Item 1".
    """
    title_m = re.search(r"^#\s+(.*)$", text, re.M)
    title = title_m.group(1).strip() if title_m else ""
    title = re.sub(r"^(?:Exposure Draft|Draft)\s*[—–-]\s*", "", title)
    sched_ms = list(SCHEDULE_RE.finditer(text))
    first_sched = sched_ms[0].start() if sched_ms else len(text)

    sections = []
    body_ms = [m for m in BODY_SECTION_RE.finditer(text) if m.start() < first_sched]
    for i, m in enumerate(body_ms):
        end = body_ms[i + 1].start() if i + 1 < len(body_ms) else first_sched
        sections.append({"key": f"Section {m.group(1)}", "heading": m.group(2).strip(), "text": text[m.start():end]})

    schedules = []
    for i, m in enumerate(sched_ms):
        end = sched_ms[i + 1].start() if i + 1 < len(sched_ms) else len(text)
        body = text[m.start():end]
        items = []
        item_ms = list(ITEM_RE.finditer(body))
        for j, im in enumerate(item_ms):
            iend = item_ms[j + 1].start() if j + 1 < len(item_ms) else len(body)
            items.append({"key": f"Item {im.group(1)}", "heading": im.group(2).strip().rstrip(":"), "text": body[im.start():iend]})
        schedules.append({"key": f"Schedule {m.group(1)}", "number": m.group(1), "heading": m.group(2).strip(), "text": body, "items": items})
    return {"title": title, "sections": sections, "schedules": schedules}


def extract_refs(text: str, *, keep_other_acts: bool = False) -> list[dict]:
    """Provision references in `text`: [{section, sub, ref, start, end}].

    `sub` is the first parenthetical (e.g. "1" in 10(1)), or None for a whole-section reference.
    References followed by "of the <X> Act" are references to another law and are dropped.
    A bare "(7A)" in a list ("subsections 32L(6) and (7A)") inherits the preceding section.
    """
    out: list[dict] = []
    for m in REF_RE.finditer(text):
        if not keep_other_acts and OTHER_ACT_RE.match(text[m.end(): m.end() + 120]):
            continue
        last_sec = None
        for tok in re.split(r"\s*(?:,|and|or)\s*", m.group("body")):
            tm = REF_TOKEN_RE.fullmatch(tok.strip())
            if not tm:
                continue
            sec = tm.group(1) or last_sec
            if not sec:
                continue
            last_sec = sec
            subs = re.findall(r"\(([0-9A-Za-z]+)\)", tm.group(2) or "")
            sub = subs[0] if subs else None
            out.append({"section": sec, "sub": sub, "ref": f"{sec}" + (f"({sub})" if sub else ""), "start": m.start(), "end": m.end()})
    return out


def refs_overlap(a: dict, b: dict) -> bool:
    """Same section, and either side is whole-section or the first subsections match."""
    if a["section"] != b["section"]:
        return False
    return a["sub"] is None or b["sub"] is None or a["sub"] == b["sub"]


# ---------------------------------------------------------------------------
# Delivery path: consent provisions in the Acts the package cites
# ---------------------------------------------------------------------------
JUR = r"(?:host jurisdictions?|States?(?:\s+and\s+Territor(?:y|ies))?|Territor(?:y|ies)|participating jurisdictions?|jurisdictions?|State or Territory)"
AGREE = r"(?:agree|agreed|agrees|agreement|consent|consented|approval|approved)"
CONDITION_RE = re.compile(r"\b(?:must not|may not|may only|only if|unless|with the (?:agreement|consent|approval) of)\b", re.I)
REQUIREMENT_KINDS = (
    ("majority", re.compile(rf"\bmajority of (?:the )?{JUR}[^.;]{{0,80}}\b{AGREE}\b", re.I)),
    ("unanimous", re.compile(rf"(?:\b(?:each|every|all)\s+(?:of the\s+)?{JUR}\b[^.;]{{0,80}}\b{AGREE}\b|\b{AGREE}\s+of\s+(?:each|every|all)\s+(?:of the\s+)?{JUR})", re.I)),
    ("affected_jurisdiction", re.compile(rf"(?:\b(?:the|that|a|any)\s+{JUR}\s+(?:has|have|had)\s+{AGREE}\b|\b{AGREE}\s+of\s+(?:the|that)\s+{JUR})", re.I)),
    ("consultation", re.compile(rf"(?:\bconsult\w*\b[^.;]{{0,60}}\b{JUR}|\b{JUR}\b[^.;]{{0,40}}\bconsulted\b)", re.I)),
)
CONTINGENT_KINDS = {"unanimous", "majority", "affected_jurisdiction"}


def _label_of(line: str) -> str | None:
    m = re.search(r"\bmake\s+(.+?)\s+(?:unless|only if|except)\b", line)
    if not m:
        return None
    words = m.group(1).split()
    return " ".join(words[:4]) if words else None


def _labels_line(label: str | None, line: str) -> bool:
    """A line belongs to an instrument label when it starts with it (e.g. a table row "1 | Category A ...").

    Labels mentioned later in a line ("All other rules, except Category B rules") do not count.
    """
    if not label:
        return False
    pos = line.find(label)
    return 0 <= pos <= LABEL_LEAD_CHARS


LABEL_LEAD_CHARS = 30


def scan_consent_provisions(act_text: str, *, source_id: str) -> list[dict]:
    """Find provisions whose instruments or decisions need State/Territory agreement or consultation.

    Returns one record per requirement: {source_id, section, heading, kind, label, requirement,
    governed: [ref dicts]}. A requirement is a line that states a condition (must not / unless /
    only if / with the agreement of) and names jurisdictions agreeing or being consulted.
    Provisions it governs are the references on the requirement line itself plus, where the
    requirement names an instrument label (e.g. "Category A ... rules"), references on every
    line of the same section carrying that label; if a section holds one requirement, all its
    references are governed by it.
    """
    from scripts.law_tools import split_act_sections

    out: list[dict] = []
    for sec, rec in split_act_sections(act_text).items():
        lines = rec["text"].splitlines()
        reqs = []
        for ln in lines:
            if not CONDITION_RE.search(ln) and not re.search(r"\bmust\b", ln):
                continue
            for kind, pat in REQUIREMENT_KINDS:
                if pat.search(ln):
                    reqs.append({"kind": kind, "label": _label_of(ln), "line": ln.strip()})
                    break
        if not reqs:
            continue
        for req in reqs:
            governed: list[dict] = []
            for ln in lines:
                applies = ln.strip() == req["line"]
                if not applies and _labels_line(req["label"], ln):
                    applies = True
                if not applies and len(reqs) == 1:
                    applies = True
                if applies:
                    for r in extract_refs(ln):
                        if r["section"] != sec:
                            governed.append({"section": r["section"], "sub": r["sub"], "ref": r["ref"]})
            seen = set()
            uniq = []
            for g in governed:
                if g["ref"] not in seen:
                    seen.add(g["ref"])
                    uniq.append(g)
            out.append(
                {
                    "source_id": source_id,
                    "section": sec,
                    "heading": rec["heading"],
                    "kind": req["kind"],
                    "label": req["label"],
                    "requirement": req["line"][:400],
                    "governed": uniq,
                }
            )
    return out


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _legislation_sources(pkg_dir: Path, root: Path) -> list[tuple[str, str]]:
    """(source_id, extracted text) for every Act or instrument the clause map cites."""
    cmap = _load_json(pkg_dir / "clause_map.json")
    manifest = {s["id"]: s for s in _load_json(root / "sources" / "manifest.json").get("sources", []) if "id" in s}
    out = []
    for sid in cmap.get("sources", []):
        sid = sid if isinstance(sid, str) else sid.get("id")
        rec = manifest.get(sid)
        if not rec or not re.fullmatch(r"[CF]\d{4}[A-Z]\d{5}", str(rec.get("register_id", ""))):
            continue
        ext = rec.get("extracted_path")
        if ext and (root / ext).exists():
            out.append((sid, (root / ext).read_text(encoding="utf-8", errors="ignore")))
    return out


def _sentence_around(text: str, start: int, end: int) -> str:
    left = max(text.rfind(".", 0, start), text.rfind("\n", 0, start), text.rfind(";", 0, start))
    right_candidates = [p for p in (text.find(".", end), text.find("\n", end), text.find(";", end)) if p != -1]
    right = min(right_candidates) if right_candidates else len(text)
    return text[left + 1: right].strip()


def schedule_number(label: str) -> str | None:
    m = re.match(r"\s*Schedule\s+(\d+[A-Z]?)\b", label or "")
    return m.group(1) if m else None


def compute_delivery_path(
    pkg_dir: Path, *, root: Path = ROOT, parts: dict | None = None, per_clause: list | None = None
) -> dict:
    """Match each Bill schedule's provision references against consent provisions in the cited Acts.

    A hit is *direct* when the Bill sentence imposes a requirement on an instrument made for the
    purposes of the governed provision ("A method specified for the purposes of subsection X");
    a direct hit with a consent requirement makes the schedule contingent whatever the package
    says. An *indirect* hit (the Bill mentions or overrides a governed provision) needs an agent
    disposition in `bill_parts.json` (`delivery_path.dispositions[<hit id>]`), and is contingent
    when the disposition says `engaged: true` or is missing. Consultation requirements are
    listed but never make a schedule contingent.
    """
    bill = parse_bill((pkg_dir / "bill.template.md").read_text(encoding="utf-8"))
    if parts is None:
        p = pkg_dir / PARTS_FILE
        parts = _load_json(p) if p.exists() else {}
    dispositions = (parts.get("delivery_path") or {}).get("dispositions") or {}
    if per_clause is None:
        results_path = pkg_dir / "results.json"
        per_clause = _load_json(results_path).get("per_clause", []) if results_path.exists() else []
    per_clause_sections: dict[str, list[str]] = {}
    for row in per_clause or []:
        n = schedule_number(row.get("clause_unit", ""))
        if n:
            per_clause_sections[n] = [str(s) for s in row.get("sections", [])]

    consent = []
    for sid, txt in _legislation_sources(pkg_dir, root):
        consent.extend(scan_consent_provisions(txt, source_id=sid))

    schedules_out = []
    for sch in bill["schedules"]:
        hits: dict[str, dict] = {}
        refs = extract_refs(sch["text"])
        text_sections = {r["section"] for r in refs}
        for s in per_clause_sections.get(sch["number"], []):
            sm = re.match(r"\d+[A-Z]{0,4}", s)
            if sm and sm.group(0) not in text_sections:
                refs.append({"section": sm.group(0), "sub": None, "ref": s, "start": -1, "end": -1})
        for r in refs:
            direct = False
            sentence = ""
            if r["start"] >= 0:
                sentence = _sentence_around(sch["text"], r["start"], r["end"])
                direct = bool(INSTRUMENT_BEFORE_REF_RE.search(sch["text"][max(0, r["start"] - 120): r["start"]]))
            for cp in consent:
                if not any(refs_overlap(r, g) for g in cp["governed"]):
                    continue
                hid = f"{sch['key']}|{cp['source_id']}:{cp['section']}|{r['ref']}"
                prev = hits.get(hid)
                if prev and (prev["direct"] or not direct):
                    continue
                hits[hid] = {
                    "id": hid,
                    "bill_ref": r["ref"],
                    "bill_sentence": sentence[:300] or "(schedule's clause-map sections)",
                    "consent_source": cp["source_id"],
                    "consent_section": cp["section"],
                    "consent_heading": cp["heading"],
                    "kind": cp["kind"],
                    "label": cp["label"],
                    "requirement": cp["requirement"],
                    "direct": direct,
                }
        contingent_on = []
        consultation = []
        for hid, h in sorted(hits.items()):
            if h["kind"] not in CONTINGENT_KINDS:
                consultation.append(hid)
                h["engaged"] = None
                continue
            disp = dispositions.get(hid) or {}
            engaged = True if h["direct"] else bool(disp.get("engaged", True))
            h["engaged"] = engaged
            if engaged:
                contingent_on.append(hid)
        schedules_out.append(
            {
                "schedule": sch["key"],
                "heading": sch["heading"],
                "hits": [hits[k] for k in sorted(hits)],
                "contingent": bool(contingent_on),
                "contingent_on": contingent_on,
                "consultation_required": consultation,
            }
        )
    return {
        "consent_provisions_found": [
            {k: cp[k] for k in ("source_id", "section", "heading", "kind", "label", "requirement")} | {"governed_count": len(cp["governed"])}
            for cp in consent
        ],
        "schedules": schedules_out,
        "contingent_schedules": [s["schedule"] for s in schedules_out if s["contingent"]],
    }


def compute_financial_impact(results: dict, delivery: dict) -> dict:
    """Financial impact statement figures, all from the package's results payload."""
    is_cond_unquant = (
        results.get("package_mode") == "conditional_legislative_package"
        and bool((results.get("budget_impact") or {}).get("unquantified"))
    )
    central = (results.get("budget_impact") or {}).get("central") or {}
    series = central.get(ANNUAL_SERIES_KEY)
    if not isinstance(series, list) or not series:
        if is_cond_unquant:
            return {
                "unquantified": True,
                "years": [],
                "forward_estimates_years": FORWARD_ESTIMATES_YEARS,
                "forward_estimates_net_b": None,
                "ten_year_net_b": None,
                "other_ten_year_lines": [],
                "schedules": [],
                "contingent_ten_year_b": None,
                "unconditional_ten_year_b": None,
                "contingent_note": "Financial impact is unquantified (conditional legislative package; see claims.json).",
                "modules": [],
            }
        raise ValueError(f"budget_impact.central.{ANNUAL_SERIES_KEY} (annual net Budget series) is missing")
    years = [{"year": i + 1, "net_b": v} for i, v in enumerate(series)]
    fe = sum(series[:FORWARD_ESTIMATES_YEARS])
    total = central.get("ten_year_net_nom_b", sum(series))
    other = [
        {"key": k, "value_b": v}
        for k, v in sorted(central.items())
        if k != "ten_year_net_nom_b" and "ten_year" in k and isinstance(v, (int, float))
    ]
    contingent = {s["schedule"]: s for s in delivery.get("schedules", [])}
    rows = []
    contingent_total = 0.0
    for row in results.get("per_clause", []) or []:
        n = schedule_number(row.get("clause_unit", ""))
        key = f"Schedule {n}" if n else row.get("clause_unit", "")
        d = contingent.get(key, {})
        is_cont = bool(d.get("contingent"))
        val = row.get("budget_10yr_net_nom_b", 0.0)
        if is_cont:
            contingent_total += val
        rows.append(
            {
                "schedule": key,
                "clause_unit": row.get("clause_unit", ""),
                "budget_10yr_net_nom_b": val,
                "gni_npv_7pct_central_b": row.get("gni_npv_7pct_central_b"),
                "contingent": is_cont,
                "contingent_on": d.get("contingent_on", []),
            }
        )
    modules = [
        {
            "module": m.get("module"),
            "label": m.get("label"),
            "default": m.get("default"),
            "budget_10yr_change_b": m.get("budget_10yr_change_b"),
            "gni_npv_7pct_change_b": m.get("gni_npv_7pct_change_b"),
        }
        for m in results.get("module_ledger", []) or []
    ]
    return {
        "years": years,
        "forward_estimates_years": FORWARD_ESTIMATES_YEARS,
        "forward_estimates_net_b": fe,
        "ten_year_net_b": total,
        "other_ten_year_lines": other,
        "schedules": rows,
        "contingent_ten_year_b": contingent_total,
        "unconditional_ten_year_b": total - contingent_total,
        "contingent_note": (
            "Contingent amounts are each schedule's leave-one-out ten-year Budget effect; with interactions "
            "between schedules they need not add to the package total."
        ),
        "modules": modules,
    }


def annotate_results(payload: dict, pkg_dir: Path, *, root: Path = ROOT) -> dict:
    """Add `delivery_path` and `financial_impact` to a package's results payload (call from build_results)."""
    delivery = compute_delivery_path(pkg_dir, root=root, per_clause=payload.get("per_clause", []))
    payload["delivery_path"] = delivery
    payload["financial_impact"] = compute_financial_impact(payload, delivery)
    return payload


# ---------------------------------------------------------------------------
# Catalogues and triggers
# ---------------------------------------------------------------------------
def load_catalogue(name: str) -> dict:
    return _load_json(LEGAL_DIR / f"{name}_catalogue.json")


def _provisions_by_section(cmap: dict) -> dict[str, dict]:
    return {str(p.get("section")): p for p in cmap.get("provisions", []) if p.get("section") is not None}


def _per_clause_by_schedule(results: dict) -> dict[str, dict]:
    out = {}
    for row in results.get("per_clause", []) or []:
        n = schedule_number(row.get("clause_unit", ""))
        if n:
            out[f"Schedule {n}"] = row
    return out


def schedule_corpus(sch: dict, cmap: dict, results: dict) -> str:
    """Text a schedule's rights assessment must answer to: its Bill text, the clause-map entries of
    the provisions it cites, and the losers the model attributes to it."""
    provs = _provisions_by_section(cmap)
    parts = [sch["text"]]
    for r in extract_refs(sch["text"]):
        p = provs.get(r["section"])
        if p:
            parts.extend(str(p.get(k, "")) for k in ("heading", "what_it_does", "who_it_affects", "reform_role"))
    row = _per_clause_by_schedule(results).get(sch["key"])
    if row:
        for los in row.get("losers", []):
            parts.append(f"{los.get('group', '')} {los.get('mechanism', '')}")
    return "\n".join(parts)


def triggered(catalogue_items: list[dict], text: str) -> dict[str, str]:
    """{item id: first matching snippet} for every catalogue item whose pattern matches `text`."""
    out = {}
    for item in catalogue_items:
        for pat in item["triggers"]:
            m = re.search(pat, text, re.I | re.S)
            if m:
                lo, hi = max(0, m.start() - 50), min(len(text), m.end() + 50)
                out[item["id"]] = " ".join(text[lo:hi].split())
                break
    return out


def scrutiny_units(bill: dict) -> list[dict]:
    units = [{"key": s["key"], "text": s["text"]} for s in bill["schedules"]]
    if bill["sections"]:
        units.insert(0, {"key": "Bill sections", "text": "\n".join(s["text"] for s in bill["sections"])})
    return units


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------
def _fmt(v: float, kind: str = "sb2") -> str:
    from scripts.render_package_docs import FORMATS

    return FORMATS[kind](v) if isinstance(v, (int, float)) else "n/a"


def _r(text: str, results: dict) -> str:
    from scripts.render_package_docs import render_template

    return render_template(str(text or ""), results).strip()


def render_financial_impact(results: dict) -> str:
    fi = results.get("financial_impact")
    if not fi:
        raise ValueError("results.json has no financial_impact; call scripts.bill_parts.annotate_results in build_results")
    if fi.get("unquantified"):
        return "\n".join(
            [
                "## Financial impact statement",
                "",
                fi.get("contingent_note")
                or "Financial impact is unquantified (conditional legislative package; see `claims.json`).",
                "",
            ]
        )
    years = fi["years"]
    lines = ["## Financial impact statement", ""]
    lines.append(
        "Nominal Commonwealth Budget effect (positive is a saving), by year after commencement, from "
        "`results.json` (`budget_impact`, `per_clause`, `delivery_path`)."
    )
    lines.append("")
    lines.append("| " + " | ".join(f"Year {y['year']}" for y in years) + " | Forward estimates | Ten years |")
    lines.append("|" + "---:|" * (len(years) + 2))
    lines.append(
        "| " + " | ".join(_fmt(y["net_b"]) for y in years) + f" | {_fmt(fi['forward_estimates_net_b'])} | {_fmt(fi['ten_year_net_b'])} |"
    )
    lines.append("")
    lines.append(f"Forward estimates are the first {fi['forward_estimates_years']} years after commencement.")
    for o in fi.get("other_ten_year_lines", []):
        lines.append(f"- `{o['key']}`: {_fmt(o['value_b'])} over ten years.")
    lines += ["", "| Schedule | Ten-year Budget effect | Ten-year GNI (present value, central rate) | Delivery |", "|---|---:|---:|---|"]
    for s in fi["schedules"]:
        deliv = "**Contingent** on intergovernmental agreement" if s["contingent"] else "Commonwealth alone"
        lines.append(f"| {s['clause_unit']} | {_fmt(s['budget_10yr_net_nom_b'])} | {_fmt(s['gni_npv_7pct_central_b'], 'sb3')} | {deliv} |")
    lines += [
        "",
        f"**Unconditional ten-year saving:** {_fmt(fi['unconditional_ten_year_b'])}. "
        f"**Contingent on State and Territory agreement:** {_fmt(fi['contingent_ten_year_b'])}. {fi['contingent_note']}",
    ]
    if fi.get("modules"):
        lines += ["", "| Severable module (default) | Change in ten-year Budget | Change in GNI |", "|---|---:|---:|"]
        for m in fi["modules"]:
            lines.append(f"| {m['label']} ({m['default']}) | {_fmt(m['budget_10yr_change_b'])} | {_fmt(m['gni_npv_7pct_change_b'], 'sb3')} |")
    return "\n".join(lines)


def render_notes_on_clauses(bill: dict, parts: dict, cmap: dict, results: dict) -> str:
    notes = parts.get("notes_on_clauses", {})
    provs = _provisions_by_section(cmap)
    per_sched = _per_clause_by_schedule(results)
    contingent = set((results.get("delivery_path") or {}).get("contingent_schedules", []))
    out = ["## Notes on clauses", ""]
    for sec in bill["sections"]:
        n = notes.get(sec["key"], {})
        out += [f"**{sec['key']} — {sec['heading']}**", "", _r(n.get("explanation"), results), ""]
    for sch in bill["schedules"]:
        sn = notes.get(sch["key"], {})
        out += [f"### {sch['key']} — {sch['heading']}", ""]
        row = per_sched.get(sch["key"])
        if row:
            losers = "; ".join(l.get("group", "") for l in row.get("losers", [])) or "none identified"
            out.append(
                f"*Modelled effect (leave one out):* ten-year Budget {_fmt(row.get('budget_10yr_net_nom_b'))}; "
                f"GNI present value {_fmt(row.get('gni_npv_7pct_central_b'), 'sb3')}. *Who loses:* {losers}."
                + (" *Delivery:* contingent on State and Territory agreement (see Delivery path)." if sch["key"] in contingent else "")
            )
            out.append("")
        if sn.get("overview"):
            out += [_r(sn["overview"], results), ""]
        for item in sch["items"]:
            n = (sn.get("items") or {}).get(item["key"], {})
            out += [f"**{item['key']} — {item['heading']}**", ""]
            cur = []
            for r in extract_refs(item["heading"]):
                p = provs.get(r["section"])
                if p and r["section"] not in {c[0] for c in cur}:
                    cur.append((r["section"], f"Section {r['section']} ({p.get('heading', '')}): {p.get('what_it_does', '')}".strip()))
            if cur:
                out += ["*Current law:* " + " ".join(c[1] for c in cur), ""]
            out += [_r(n.get("explanation"), results), "", "*Reason:* " + _r(n.get("reason"), results), ""]
    return "\n".join(out).rstrip()


CONCLUSIONS = {
    "compatible": "The Bill is compatible with human rights: it does not limit any of the rights assessed above.",
    "compatible_with_justified_limits": (
        "The Bill is compatible with human rights. To the extent that it limits rights, the limitations are "
        "for a legitimate objective, rationally connected to it, and proportionate, for the reasons given above."
    ),
    "incompatible": (
        "The Bill is not compatible with human rights in the respects identified above. The reasons for proceeding "
        "are stated below, as section 8 of the Act requires the statement to say why it is or is not compatible."
    ),
}
EFFECTS = {"promotes": "Promotes", "limits": "Limits"}


def render_human_rights(bill: dict, parts: dict, results: dict) -> str:
    cat = {r["id"]: r for r in load_catalogue("rights")["rights"]}
    hr = parts.get("human_rights", {})
    out = [
        "## Statement of Compatibility with Human Rights",
        "",
        "*Prepared in accordance with Part 3 of the Human Rights (Parliamentary Scrutiny) Act 2011*",
        "",
        f"**{bill['title']}** is assessed against the rights and freedoms recognised in the seven treaties listed in "
        "section 3 of that Act.",
        "",
        "### Overview of the Bill",
        "",
        _r(hr.get("overview"), results),
        "",
    ]
    for sch in bill["schedules"]:
        s = (hr.get("schedules") or {}).get(sch["key"], {})
        out += [f"### {sch['key']} — {sch['heading']}", ""]
        for e in s.get("engaged", []):
            r = cat.get(e.get("right"), {"name": e.get("right"), "articles": ""})
            out += [f"**{r['name']}** ({r['articles']}). {EFFECTS.get(e.get('effect'), e.get('effect'))}.", "", _r(e.get("analysis"), results), ""]
            if e.get("effect") == "limits":
                out += [
                    f"- *Legitimate objective:* {_r(e.get('legitimate_objective'), results)}",
                    f"- *Rational connection:* {_r(e.get('rational_connection'), results)}",
                    f"- *Proportionality:* {_r(e.get('proportionality'), results)}",
                    f"- *Less rights-restrictive alternatives considered:* {_r(e.get('less_restrictive_alternatives'), results)}",
                    "",
                ]
        ne = s.get("not_engaged", [])
        if ne:
            out.append("*Considered and not engaged:*")
            for e in ne:
                r = cat.get(e.get("right"), {"name": e.get("right"), "articles": ""})
                out.append(f"- {r['name']} ({r['articles']}): {_r(e.get('reason'), results)}")
            out.append("")
    out += ["### Conclusion", "", CONCLUSIONS.get(hr.get("conclusion"), str(hr.get("conclusion"))), "", _r(hr.get("conclusion_reasoning"), results)]
    return "\n".join(out).rstrip()


REVIEW_KINDS = {
    "merits_review": "Merits review",
    "internal_review_then_merits_review": "Internal review, then merits review",
    "judicial_review_only": "Judicial review only",
    "no_review": "No review",
}


def render_scrutiny(bill: dict, parts: dict, results: dict) -> str:
    cat = {i["id"]: i for i in load_catalogue("scrutiny")["issues"]}
    sc = parts.get("scrutiny", {})
    found = _scrutiny_triggers(bill)
    out = ["## Scrutiny of Bills matters", ""]
    out.append(
        "Each matter below was detected in the Bill text by `scripts/legal/scrutiny_catalogue.json`; the response explains how the Bill deals with it."
    )
    out.append("")
    for iid, item in cat.items():
        units = [u for u, hits in found.items() if iid in hits]
        if not units:
            continue
        out += [f"### {item['title']}", "", f"*{item['principle']}.* Detected in: {', '.join(units)}.", ""]
        for entry in (sc.get("issues") or {}).get(iid, []):
            out += [f"- *{', '.join(entry.get('units', []))}:* {_r(entry.get('response'), results)}"]
        out.append("")
    out += ["### Review rights by schedule", "", "| Unit | Decision | Review | Justification |", "|---|---|---|---|"]
    for unit in [u["key"] for u in scrutiny_units(bill)]:
        rr = (sc.get("review_rights") or {}).get(unit, {})
        decs = rr.get("decisions") or []
        if not decs:
            out.append(f"| {unit} | No new or changed decision | — | {_r(rr.get('no_decision_reason'), results)} |")
        for d in decs:
            out.append(
                f"| {unit} | {_r(d.get('decision'), results)} | {REVIEW_KINDS.get(d.get('review'), d.get('review'))} | {_r(d.get('justification'), results)} |"
            )
    return "\n".join(out).rstrip()


KIND_TEXT = {
    "unanimous": "agreement of the Commonwealth and every State/Territory (or host jurisdiction)",
    "majority": "agreement of a majority of jurisdictions",
    "affected_jurisdiction": "agreement of the affected jurisdiction",
    "consultation": "consultation with the jurisdictions",
}


def render_delivery_path(bill: dict, parts: dict, results: dict) -> str:
    dp = results.get("delivery_path") or {}
    pdp = parts.get("delivery_path") or {}
    disp = pdp.get("dispositions") or {}
    fi = results.get("financial_impact") or {}
    found = dp.get("consent_provisions_found", [])
    out = ["## Delivery path and intergovernmental dependencies", ""]
    out.append(
        f"The Acts and instruments cited in `clause_map.json` were scanned for provisions requiring State or Territory "
        f"agreement or consultation: {len(found)} requirement(s) found"
        + (" (" + "; ".join(sorted({f"{c['source_id']} s {c['section']} ({KIND_TEXT[c['kind']]})" for c in found})) + ")." if found else ".")
    )
    out.append("")
    for s in dp.get("schedules", []):
        hits = s.get("hits", [])
        status = "**contingent** on intergovernmental agreement" if s["contingent"] else "deliverable by the Commonwealth alone"
        out += [f"### {s['schedule']} — {status}", ""]
        if not hits:
            out += ["No provision this schedule relies on is governed by a consent or consultation requirement.", ""]
            continue
        for h in hits:
            how = "direct: the Bill requires an instrument made under the governed provision" if h["direct"] else "indirect"
            line = f"- {h['bill_ref']} is governed by {h['consent_source']} s {h['consent_section']} ({KIND_TEXT[h['kind']]}); {how}."
            if h["kind"] in CONTINGENT_KINDS:
                d = disp.get(h["id"], {})
                if h["direct"]:
                    line += " Treated as engaged."
                elif d:
                    line += (" Engaged: " if h["engaged"] else " Not engaged: ") + _r(d.get("reason"), results)
            out.append(line)
        out.append("")
    deps = pdp.get("other_intergovernmental_dependencies") or []
    out += ["### Other intergovernmental dependencies", ""]
    if deps:
        for d in deps:
            out.append(f"- *{', '.join(d.get('units', []))}:* {_r(d.get('dependency'), results)} {_r(d.get('treatment'), results)}")
    else:
        out.append(_r(pdp.get("none_reason"), results))
    out.append("")
    if dp.get("contingent_schedules"):
        out.append(
            f"Savings contingent on agreement: {_fmt(fi.get('contingent_ten_year_b'))} over ten years "
            f"({', '.join(dp['contingent_schedules'])}). A draft intergovernmental agreement is at "
            "[`intergovernmental_agreement.md`](./intergovernmental_agreement.md)."
        )
    else:
        out.append("No schedule is contingent on intergovernmental agreement, so no intergovernmental agreement is drafted.")
    return "\n".join(out).rstrip()


def render_iga(bill: dict, parts: dict, results: dict) -> str | None:
    dp = results.get("delivery_path") or {}
    cont = dp.get("contingent_schedules") or []
    if not cont:
        return None
    iga = parts.get("intergovernmental_agreement") or {}
    fi = {s["schedule"]: s for s in (results.get("financial_impact") or {}).get("schedules", [])}
    out = [
        f"# Draft Intergovernmental Agreement — {bill['title']}",
        "",
        "> **Status:** draft for negotiation, generated from the package. Not agreed by any government.",
        "",
        "## Parties",
        "",
        _r(iga.get("parties"), results),
        "",
        "## Purpose",
        "",
        _r(iga.get("purpose"), results),
        "",
    ]
    hits_by = {s["schedule"]: s for s in dp.get("schedules", [])}
    for sk in cont:
        s = hits_by[sk]
        e = (iga.get("schedules") or {}).get(sk, {})
        out += [f"## {sk} — {s.get('heading', '')}", ""]
        for hid in s["contingent_on"]:
            h = next(x for x in s["hits"] if x["id"] == hid)
            out.append(f"- *Requirement:* {h['consent_source']} s {h['consent_section']}: \"{h['requirement']}\"")
            out.append(f"- *What the Bill needs:* \"{h['bill_sentence']}\"")
        row = fi.get(sk)
        if row:
            out.append(f"- *Ten-year Budget effect at stake:* {_fmt(row['budget_10yr_net_nom_b'])}.")
        out += ["", f"**Commitments.** {_r(e.get('commitments'), results)}", "", f"**If a jurisdiction does not agree.** {_r(e.get('fallback'), results)}", ""]
    out += [
        "## Funding and cost sharing",
        "",
        _r(iga.get("cost_sharing"), results),
        "",
        "## Review and disputes",
        "",
        _r(iga.get("review_and_disputes"), results),
    ]
    return "\n".join(out).rstrip() + "\n"


def _scrutiny_triggers(bill: dict) -> dict[str, dict[str, str]]:
    issues = load_catalogue("scrutiny")["issues"]
    return {u["key"]: triggered(issues, u["text"]) for u in scrutiny_units(bill)}


def render_part(name: str, *, pkg_dir: Path, results: dict) -> str:
    bill_src_text = (pkg_dir / "bill.template.md").read_text(encoding="utf-8")
    if "{{part:amendment_schedules}}" in bill_src_text:
        amend_p = pkg_dir / "amendments.json"
        if amend_p.exists():
            from scripts.bill_checks import render_schedules_from_amendments

            sched_md = render_schedules_from_amendments(json.loads(amend_p.read_text(encoding="utf-8")))
            bill_src_text = bill_src_text.replace("{{part:amendment_schedules}}", sched_md)
        elif (pkg_dir / "bill.md").exists():
            bill_src_text = (pkg_dir / "bill.md").read_text(encoding="utf-8")
    bill = parse_bill(bill_src_text)
    parts = _load_json(pkg_dir / PARTS_FILE) if (pkg_dir / PARTS_FILE).exists() else {}
    cmap = _load_json(pkg_dir / "clause_map.json")
    if name == "financial_impact":
        return render_financial_impact(results)
    if name == "notes_on_clauses":
        return render_notes_on_clauses(bill, parts, cmap, results)
    if name == "human_rights":
        return render_human_rights(bill, parts, results)
    if name == "scrutiny":
        return render_scrutiny(bill, parts, results)
    if name == "delivery_path":
        return render_delivery_path(bill, parts, results)
    raise ValueError(f"unknown part {name!r}")


def render_extra_docs(pkg_dir: Path, results: dict) -> dict[str, str]:
    """Documents generated alongside the EM (the draft IGA when a schedule is contingent)."""
    if not (pkg_dir / "bill.template.md").exists():
        return {}
    bill = parse_bill((pkg_dir / "bill.template.md").read_text(encoding="utf-8"))
    parts = _load_json(pkg_dir / PARTS_FILE) if (pkg_dir / PARTS_FILE).exists() else {}
    iga = render_iga(bill, parts, results)
    return {"intergovernmental_agreement": iga} if iga else {}


# ---------------------------------------------------------------------------
# Checks (Gate 10)
# ---------------------------------------------------------------------------
def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", str(text or "").lower())


def _shingles(text: str) -> set[tuple[str, ...]]:
    w = _words(text)
    return {tuple(w[i: i + SHINGLE]) for i in range(max(0, len(w) - SHINGLE + 1))}


def boilerplate_pairs(entries: list[tuple[str, str]]) -> list[str]:
    """Labels of entry pairs whose word-trigram Jaccard similarity exceeds MAX_SHINGLE_JACCARD."""
    out = []
    sh = [(lbl, _shingles(t)) for lbl, t in entries]
    for i in range(len(sh)):
        for j in range(i + 1, len(sh)):
            a, b = sh[i][1], sh[j][1]
            if a and b and len(a & b) / len(a | b) > MAX_SHINGLE_JACCARD:
                out.append(f"{sh[i][0]} and {sh[j][0]} are near-duplicates (boilerplate)")
    return out


def _need(text, minimum: int, label: str, errs: list[str]) -> bool:
    n = len(_words(text))
    if n < minimum:
        errs.append(f"{GATE} {label} is missing or too short ({n} words; at least {minimum} required)")
        return False
    return True


def _all_strings(obj, path=""):
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _all_strings(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _all_strings(v, f"{path}[{i}]")


def _bare_numbers_in_parts(parts: dict) -> list[str]:
    from scripts.render_package_docs import find_bare_numbers

    errs = []
    for path, s in _all_strings(parts):
        clean = s
        for pat in EXTRA_ALLOWED_IN_PARTS:
            clean = pat.sub(" ", clean)
        for e in find_bare_numbers(clean):
            errs.append(f"{GATE} bill_parts.json {path}: {e.split(': ', 1)[-1]} (enter figures as {{{{r:...}}}} or {{{{p:...}}}} placeholders)")
    return errs


def _theory_codes(root: Path) -> set[str]:
    ref = root / ".agents" / "skills" / "legislative-fiscal-reform" / "references" / "theory_reference.md"
    return set(THEORY_CODE_RE.findall(ref.read_text(encoding="utf-8"))) if ref.exists() else set()


def check_notes(bill: dict, parts: dict, cmap: dict, codes: set[str]) -> list[str]:
    errs: list[str] = []
    notes = parts.get("notes_on_clauses") or {}
    provs = _provisions_by_section(cmap)
    corpus: list[tuple[str, str]] = []
    for sec in bill["sections"]:
        n = notes.get(sec["key"]) or {}
        if _need(n.get("explanation"), MIN_WORDS["explanation"] // 2, f"notes_on_clauses[{sec['key']}].explanation", errs):
            corpus.append((sec["key"], n["explanation"]))
    for sch in bill["schedules"]:
        sn = notes.get(sch["key"]) or {}
        if not sch["items"]:
            errs.append(f"{GATE} {sch['key']} has no '**Item N — ...**' headings, so it cannot have notes on clauses")
        for item in sch["items"]:
            lbl = f"notes_on_clauses[{sch['key']}].items[{item['key']}]"
            n = (sn.get("items") or {}).get(item["key"]) or {}
            exp, why = n.get("explanation", ""), n.get("reason", "")
            if _need(exp, MIN_WORDS["explanation"], f"{lbl}.explanation", errs):
                corpus.append((f"{sch['key']} {item['key']} explanation", exp))
                item_refs = extract_refs(item["text"], keep_other_acts=True)
                if item_refs and not any(refs_overlap(a, b) for a in extract_refs(exp, keep_other_acts=True) for b in item_refs):
                    errs.append(f"{GATE} {lbl}.explanation names none of the provisions in its item ({', '.join(sorted({r['ref'] for r in item_refs}))})")
                for r in item_refs:
                    p = provs.get(r["section"])
                    if p and _words(p.get("what_it_does")) and _shingles(p.get("what_it_does", "")) and _shingles(p["what_it_does"]) <= _shingles(exp):
                        errs.append(f"{GATE} {lbl}.explanation copies the clause map's description of current law; say what the item changes")
            if _need(why, MIN_WORDS["reason"], f"{lbl}.reason", errs):
                corpus.append((f"{sch['key']} {item['key']} reason", why))
                cited = set(THEORY_CODE_RE.findall(why))
                if not cited & codes:
                    errs.append(f"{GATE} {lbl}.reason cites no theory code from theory_reference.md (e.g. M1, D3)")
        for k in (sn.get("items") or {}):
            if k not in {i["key"] for i in sch["items"]}:
                errs.append(f"{GATE} notes_on_clauses[{sch['key']}] has a note for {k}, which is not in the Bill")
    errs.extend(f"{GATE} notes_on_clauses: {e}" for e in boilerplate_pairs(corpus))
    return errs


def check_human_rights(bill: dict, parts: dict, cmap: dict, results: dict) -> list[str]:
    errs: list[str] = []
    cat = load_catalogue("rights")["rights"]
    ids = {r["id"] for r in cat}
    hr = parts.get("human_rights") or {}
    _need(hr.get("overview"), MIN_WORDS["analysis"], "human_rights.overview", errs)
    per_sched = _per_clause_by_schedule(results)
    corpus: list[tuple[str, str]] = []
    any_limits = False
    for sch in bill["schedules"]:
        lbl = f"human_rights.schedules[{sch['key']}]"
        s = (hr.get("schedules") or {}).get(sch["key"])
        if s is None:
            errs.append(f"{GATE} {lbl} is missing")
            continue
        engaged = s.get("engaged") or []
        not_eng = s.get("not_engaged") or []
        covered = {e.get("right") for e in engaged} | {e.get("right") for e in not_eng}
        for rid in covered - ids:
            errs.append(f"{GATE} {lbl} names unknown right '{rid}' (see scripts/legal/rights_catalogue.json)")
        trig = triggered(cat, schedule_corpus(sch, cmap, results))
        for rid, snip in sorted(trig.items()):
            if rid not in covered:
                errs.append(f"{GATE} {lbl} does not assess '{rid}', which the schedule engages on its face (\"…{snip}…\")")
        limits_here = False
        for e in engaged:
            el = f"{lbl}.engaged[{e.get('right')}]"
            if e.get("effect") not in EFFECTS:
                errs.append(f"{GATE} {el}.effect must be 'promotes' or 'limits'")
            if _need(e.get("analysis"), MIN_WORDS["analysis"], f"{el}.analysis", errs):
                corpus.append((f"{el}.analysis", e["analysis"]))
            if e.get("effect") == "limits":
                limits_here = True
                fields = []
                for f in ("legitimate_objective", "rational_connection", "proportionality", "less_restrictive_alternatives"):
                    if _need(e.get(f), MIN_WORDS["limit_field"], f"{el}.{f}", errs):
                        fields.append((f"{el}.{f}", e[f]))
                errs.extend(f"{GATE} {x}" for x in boilerplate_pairs(fields))
        for e in not_eng:
            if _need(e.get("reason"), MIN_WORDS["limit_field"], f"{lbl}.not_engaged[{e.get('right')}].reason", errs):
                corpus.append((f"{lbl}.not_engaged[{e.get('right')}]", e["reason"]))
        row = per_sched.get(sch["key"])
        vulnerable = [l.get("group") for l in (row or {}).get("losers", []) if l.get("class") == "vulnerable_or_capped"]
        if vulnerable and not limits_here:
            errs.append(
                f"{GATE} {lbl}: the model says {', '.join(vulnerable)} lose (class vulnerable_or_capped), but no right is assessed as limited"
            )
        any_limits = any_limits or limits_here
    concl = hr.get("conclusion")
    if concl not in CONCLUSIONS:
        errs.append(f"{GATE} human_rights.conclusion must be one of {sorted(CONCLUSIONS)}")
    elif any_limits and concl == "compatible":
        errs.append(f"{GATE} human_rights.conclusion is 'compatible' but some schedule limits a right; use compatible_with_justified_limits or incompatible")
    elif not any_limits and concl != "compatible":
        errs.append(f"{GATE} human_rights.conclusion says rights are limited but no schedule assesses a limit")
    _need(hr.get("conclusion_reasoning"), MIN_WORDS["analysis"], "human_rights.conclusion_reasoning", errs)
    errs.extend(f"{GATE} human_rights: {e}" for e in boilerplate_pairs(corpus))
    return errs


def check_scrutiny(bill: dict, parts: dict) -> list[str]:
    errs: list[str] = []
    sc = parts.get("scrutiny") or {}
    found = _scrutiny_triggers(bill)
    issues = sc.get("issues") or {}
    corpus: list[tuple[str, str]] = []
    for iid in issues:
        if iid not in {i["id"] for i in load_catalogue("scrutiny")["issues"]}:
            errs.append(f"{GATE} scrutiny.issues names unknown matter '{iid}'")
    for unit, hits in found.items():
        for iid, snip in sorted(hits.items()):
            entries = [e for e in issues.get(iid, []) if unit in (e.get("units") or [])]
            if not entries:
                errs.append(f"{GATE} scrutiny.issues[{iid}] does not answer {unit}, where the Bill text engages it (\"…{snip}…\")")
    for iid, entries in issues.items():
        for i, e in enumerate(entries):
            if _need(e.get("response"), MIN_WORDS["response"], f"scrutiny.issues[{iid}][{i}].response", errs):
                corpus.append((f"scrutiny.issues[{iid}][{i}]", e["response"]))
    rr = sc.get("review_rights") or {}
    decision_matters = {"review_rights", "broad_discretion", "automated_decisions"}
    for unit, hits in found.items():
        entry = rr.get(unit)
        lbl = f"scrutiny.review_rights[{unit}]"
        if entry is None:
            errs.append(f"{GATE} {lbl} is missing")
            continue
        decs = entry.get("decisions") or []
        if not decs:
            if decision_matters & set(hits):
                errs.append(f"{GATE} {lbl} lists no decisions, but the text creates or changes one (\"…{hits[sorted(decision_matters & set(hits))[0]]}…\")")
            elif _need(entry.get("no_decision_reason"), MIN_WORDS["response"], f"{lbl}.no_decision_reason", errs):
                corpus.append((lbl, entry["no_decision_reason"]))
        for i, d in enumerate(decs):
            if d.get("review") not in REVIEW_KINDS:
                errs.append(f"{GATE} {lbl}.decisions[{i}].review must be one of {sorted(REVIEW_KINDS)}")
            _need(d.get("decision"), 3, f"{lbl}.decisions[{i}].decision", errs)
            minimum = MIN_WORDS["response"] * (2 if d.get("review") in ("judicial_review_only", "no_review") else 1)
            if _need(d.get("justification"), minimum, f"{lbl}.decisions[{i}].justification", errs):
                corpus.append((f"{lbl}.decisions[{i}]", d["justification"]))
    errs.extend(f"{GATE} scrutiny: {e}" for e in boilerplate_pairs(corpus))
    return errs


def check_delivery_path(pkg_dir: Path, bill: dict, parts: dict, results: dict, root: Path) -> list[str]:
    errs: list[str] = []
    fresh = compute_delivery_path(pkg_dir, root=root, parts=parts, per_clause=results.get("per_clause", []))
    pdp = parts.get("delivery_path") or {}
    disp = pdp.get("dispositions") or {}
    all_hits = {h["id"]: h for s in fresh["schedules"] for h in s["hits"]}
    corpus: list[tuple[str, str]] = []
    for hid, h in sorted(all_hits.items()):
        if h["kind"] not in CONTINGENT_KINDS:
            continue
        d = disp.get(hid)
        if h["direct"]:
            if d is not None and d.get("engaged") is False:
                errs.append(
                    f"{GATE} delivery_path.dispositions[{hid}] says not engaged, but the Bill itself requires an instrument "
                    f"made under {h['bill_ref']}, which {h['consent_source']} s {h['consent_section']} makes subject to {KIND_TEXT[h['kind']]}"
                )
            continue
        if d is None:
            errs.append(
                f"{GATE} delivery_path.dispositions[{hid}] is missing: {h['bill_ref']} is governed by "
                f"{h['consent_source']} s {h['consent_section']} ({KIND_TEXT[h['kind']]}). Say whether the schedule needs that agreement."
            )
            continue
        if not isinstance(d.get("engaged"), bool):
            errs.append(f"{GATE} delivery_path.dispositions[{hid}].engaged must be true or false")
        if _need(d.get("reason"), MIN_WORDS["disposition"], f"delivery_path.dispositions[{hid}].reason", errs):
            corpus.append((hid, d["reason"]))
            if h["consent_section"] not in d["reason"]:
                errs.append(f"{GATE} delivery_path.dispositions[{hid}].reason must engage with s {h['consent_section']} by number")
    for hid in disp:
        if hid not in all_hits:
            errs.append(f"{GATE} delivery_path.dispositions[{hid}] matches no detected dependency (stale or invented)")
    deps = pdp.get("other_intergovernmental_dependencies")
    if deps is None or (not deps and not pdp.get("none_reason")):
        errs.append(
            f"{GATE} delivery_path must list other_intergovernmental_dependencies (funding agreements, bilateral schedules, "
            "State delivery) or give none_reason"
        )
    for i, d in enumerate(deps or []):
        if _need(f"{d.get('dependency', '')} {d.get('treatment', '')}", MIN_WORDS["response"], f"delivery_path.other_intergovernmental_dependencies[{i}]", errs):
            corpus.append((f"dependency[{i}]", f"{d.get('dependency', '')} {d.get('treatment', '')}"))
    if not deps and pdp.get("none_reason"):
        _need(pdp.get("none_reason"), MIN_WORDS["response"], "delivery_path.none_reason", errs)
    central = (results.get("budget_impact") or {}).get("central") or {}
    state_lines = [k for k, v in central.items() if re.search(r"\bstates?\b|_states?_|^states?_", k) and isinstance(v, (int, float)) and v]
    if state_lines and not any(re.search(r"\bcost|\bfund|\bshift", f"{d.get('dependency', '')} {d.get('treatment', '')}", re.I) for d in deps or []):
        errs.append(
            f"{GATE} results show a State fiscal effect ({', '.join(state_lines)}) but delivery_path.other_intergovernmental_dependencies "
            "does not say how that cost shift is handled"
        )
    errs.extend(f"{GATE} delivery_path: {e}" for e in boilerplate_pairs(corpus))
    if fresh["contingent_schedules"]:
        iga = parts.get("intergovernmental_agreement") or {}
        _need(iga.get("parties"), MIN_WORDS["iga_parties"], "intergovernmental_agreement.parties", errs)
        for f in ("purpose", "cost_sharing", "review_and_disputes"):
            _need(iga.get(f), MIN_WORDS["iga"], f"intergovernmental_agreement.{f}", errs)
        for sk in fresh["contingent_schedules"]:
            e = (iga.get("schedules") or {}).get(sk) or {}
            _need(e.get("commitments"), MIN_WORDS["iga"], f"intergovernmental_agreement.schedules[{sk}].commitments", errs)
            _need(e.get("fallback"), MIN_WORDS["iga"], f"intergovernmental_agreement.schedules[{sk}].fallback", errs)
    if results.get("delivery_path") != json.loads(json.dumps(fresh)):
        errs.append(f"{GATE} results.json delivery_path differs from a fresh scan; build_results must call scripts.bill_parts.annotate_results")
    try:
        fi = compute_financial_impact(results, fresh)
        if results.get("financial_impact") != json.loads(json.dumps(fi)):
            errs.append(f"{GATE} results.json financial_impact is stale; build_results must call scripts.bill_parts.annotate_results")
    except ValueError as exc:
        errs.append(f"{GATE} {exc}")
    return errs


def check_bill_parts(pkg_name: str, *, root: Path = ROOT) -> list[str]:
    """Gate 10: every required part is present, answered, not boilerplate, and consistent with the scans."""
    pkg_dir = root / "packages" / pkg_name
    bill_tpl = pkg_dir / "bill.template.md"
    em_tpl = pkg_dir / "explanatory_memorandum.template.md"
    if not bill_tpl.exists() or not em_tpl.exists():
        return [f"{GATE} bill.template.md and explanatory_memorandum.template.md are both required"]
    errs: list[str] = []
    markers = set(PART_MARKER_RE.findall(em_tpl.read_text(encoding="utf-8")))
    for m in PART_MARKERS:
        if m not in markers:
            errs.append(f"{GATE} explanatory_memorandum.template.md lacks the {{{{part:{m}}}}} marker")
    allowed_markers = set(PART_MARKERS) | {"unresolved_critic_objections"}
    for m in markers - allowed_markers:
        errs.append(f"{GATE} explanatory_memorandum.template.md has unknown part marker {m}")
    p = pkg_dir / PARTS_FILE
    if not p.exists():
        return errs + [f"{GATE} Missing {PARTS_FILE} (notes on clauses, human rights, scrutiny, delivery path answers)"]
    try:
        parts = _load_json(p)
    except json.JSONDecodeError as exc:
        return errs + [f"{GATE} {PARTS_FILE} is not valid JSON: {exc}"]
    res_p = pkg_dir / "results.json"
    results = _load_json(res_p) if res_p.exists() else {}
    cmap = _load_json(pkg_dir / "clause_map.json") if (pkg_dir / "clause_map.json").exists() else {}
    bill_src_text = bill_tpl.read_text(encoding="utf-8")
    if "{{part:amendment_schedules}}" in bill_src_text and (pkg_dir / "bill.md").exists():
        bill_src_text = (pkg_dir / "bill.md").read_text(encoding="utf-8")
    bill = parse_bill(bill_src_text)
    if not bill["schedules"]:
        errs.append(f"{GATE} bill.template.md has no '## Schedule N' headings")
    errs += _bare_numbers_in_parts(parts)
    errs += check_notes(bill, parts, cmap, _theory_codes(root))
    errs += check_human_rights(bill, parts, cmap, results)
    errs += check_scrutiny(bill, parts)
    errs += check_delivery_path(pkg_dir, bill, parts, results, root)
    return errs
