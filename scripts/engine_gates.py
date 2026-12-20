"""
Engine gates added after the blind NDIS review (`scripts/engine_gates.py`)
=========================================================================
Called by `scripts/check_package.py` for every non-legacy package.

  Gate 1b  Self-cancelling derives: `derive("subtract", [x, x])` or `derive("divide", [x, x])`
           (also through a plain alias) manufactures an exact 0 or 1 that dodges the literal ban.
           Use `structural(name, value=0|1, reason=...)` instead.
  Gate 4b  Registered CLAUSE_SAVING_FUNCS may hold at most one arithmetic operation: a count times
           a share, nothing more. Anything larger is economics and belongs in a block.
  Gate 11  Timeline: results.json carries `timeline` (costing date, commencement, financial-year
           labels, share of each year in force) recomputed by `core.blocks.timeline`; commencement
           is not before the costing date; no Budget amount is booked in a year with nothing in force.
  Gate 12  Additionality: every mechanism declares `additionality` against measures already booked
           in a Budget paper: the booked sources checked, search terms (searched mechanically in
           those sources), the overlap found and, if partial, the input that nets it out. A
           mechanism whose terms hit the Budget text cannot claim "none" without engaging the hit
           by line number. "full" overlap fails: the saving is already booked.
  Gate 13  Idea attrition: every idea card in `ideas/` is either carried by a mechanism (its
           `idea_ids`) or has a resolution in `gate_log.jsonl`; a drop needs an earlier redesign
           attempt for the same idea. A package with no `ideas/` must say why in
           `exploration_status.json` (status `pending_migration`), which is reported, not hidden.
"""

from __future__ import annotations

import ast
import json
import re
from datetime import date
from pathlib import Path

ARITH_OPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)
BUDGET_TITLE_RE = re.compile(r"\b(?:Budget|MYEFO|Mid-Year Economic|PEFO|Pre-election|Portfolio Budget Statements?)\b", re.I)
OVERLAP_KINDS = {"none", "partial", "full"}
MIN_REASON_WORDS = 25
COMMENCEMENT_POLICY = "commencement_date"
COSTING_DATE_POLICY = "costing_date"
TOL = 1e-12


# ---------------------------------------------------------------------------
# Gate 1b
# ---------------------------------------------------------------------------
def find_self_cancelling_derives(src: str) -> list[str]:
    tree = ast.parse(src)
    alias: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Name):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    alias[t.id] = node.value.id

    def root(expr: ast.AST) -> str:
        if isinstance(expr, ast.Name):
            seen = set()
            name = expr.id
            while name in alias and name not in seen:
                seen.add(name)
                name = alias[name]
            return f"Name:{name}"
        return ast.dump(expr)

    out = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "derive"):
            continue
        if not node.args or not isinstance(node.args[0], ast.Constant) or node.args[0].value not in ("subtract", "divide"):
            continue
        if len(node.args) < 2 or not isinstance(node.args[1], (ast.List, ast.Tuple)) or len(node.args[1].elts) != 2:
            continue
        a, b = node.args[1].elts
        if root(a) == root(b):
            out.append(
                f"line {node.lineno}: derive(\"{node.args[0].value}\") of a value with itself makes an exact "
                f"{'0' if node.args[0].value == 'subtract' else '1'}; use structural(name, value=..., reason=...)"
            )
    return out


# ---------------------------------------------------------------------------
# Gate 4b
# ---------------------------------------------------------------------------
def check_clause_funcs(src: str, registered: set[str]) -> list[str]:
    out = []
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name in registered:
            ops = [n for n in ast.walk(node) if isinstance(n, ast.BinOp) and isinstance(n.op, ARITH_OPS)]
            ops += [n for n in ast.walk(node) if isinstance(n, ast.AugAssign)]
            calls = [n for n in ast.walk(node) if isinstance(n, ast.Call)]
            if len(ops) > 1:
                out.append(
                    f"registered clause function {node.name} has {len(ops)} arithmetic operations; at most one "
                    "(a count times a share) is allowed. Move the rest into a core block."
                )
            if calls:
                out.append(f"registered clause function {node.name} calls other functions; it may only combine its arguments")
    return out


# ---------------------------------------------------------------------------
# Gate 11
# ---------------------------------------------------------------------------
def _policy_date(results: dict, name: str) -> date | None:
    rec = (results.get("inputs", {}).get("policy", {}) or {}).get(name)
    if not rec:
        return None
    iso = (rec.get("provenance") or {}).get("iso_date")
    return date.fromisoformat(iso) if iso else date.fromordinal(int(rec["central"]))


def check_timeline(results: dict) -> list[str]:
    from core.blocks.timeline import compute_in_force_path

    g = "[Gate 11: timeline]"
    comm = _policy_date(results, COMMENCEMENT_POLICY)
    as_of = _policy_date(results, COSTING_DATE_POLICY)
    if comm is None or as_of is None:
        return [f"{g} inputs.policy must hold {COMMENCEMENT_POLICY} and {COSTING_DATE_POLICY} (policy_date entries)"]
    series = ((results.get("budget_impact") or {}).get("central") or {}).get("net_fiscal_nom_saving_b")
    if not isinstance(series, list) or not series:
        return [f"{g} budget_impact.central.net_fiscal_nom_saving_b (annual series) is missing"]
    try:
        fresh = compute_in_force_path(as_of=as_of, commencement=comm, horizon_years=len(series))
    except ValueError as exc:
        return [f"{g} {exc}"]
    errs = []
    if results.get("timeline") != fresh:
        errs.append(f"{g} results.json timeline is missing or differs from core.blocks.timeline for the declared dates")
    central = (results.get("budget_impact") or {}).get("central") or {}
    for key, vals in central.items():
        if isinstance(vals, list) and len(vals) == len(series):
            for t, (v, s) in enumerate(zip(vals, fresh["in_force"])):
                if s == 0 and abs(v) > TOL:
                    errs.append(f"{g} budget_impact.central.{key} books {v:+.4f} in {fresh['fy_labels'][t]}, before commencement ({comm.isoformat()})")
    return errs


# ---------------------------------------------------------------------------
# Gate 12
# ---------------------------------------------------------------------------
def _manifest(root: Path) -> dict[str, dict]:
    p = root / "sources" / "manifest.json"
    if not p.exists():
        return {}
    return {s["id"]: s for s in json.loads(p.read_text(encoding="utf-8")).get("sources", []) if "id" in s}


def search_booked_sources(terms: list[str], source_ids: list[str], root: Path) -> list[dict]:
    """Lines of the booked Budget sources that mention any search term: [{source_id, line, term, text}]."""
    man = _manifest(root)
    hits = []
    for sid in source_ids:
        rec = man.get(sid) or {}
        ext = rec.get("extracted_path")
        if not ext or not (root / ext).exists():
            continue
        for i, line in enumerate((root / ext).read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
            for term in terms:
                if re.search(re.escape(term), line, re.I):
                    hits.append({"source_id": sid, "line": i, "term": term, "text": line.strip()[:160]})
                    break
    return hits


def check_additionality(mechanisms: list[dict], results: dict, root: Path) -> list[str]:
    g = "[Gate 12: additionality]"
    man = _manifest(root)
    inputs = results.get("inputs", {}) or {}
    input_names = {k for sect in inputs.values() if isinstance(sect, dict) for k in sect}
    errs = []
    reasons = []
    for m in mechanisms:
        mid = m.get("id", "?")
        a = m.get("additionality")
        if not isinstance(a, dict):
            errs.append(f"{g} mechanism '{mid}' has no additionality declaration (checked against booked Budget measures)")
            continue
        srcs = a.get("booked_sources") or []
        if not srcs:
            errs.append(f"{g} mechanism '{mid}' names no booked Budget source")
        for sid in srcs:
            rec = man.get(sid)
            if not rec:
                errs.append(f"{g} mechanism '{mid}': booked source '{sid}' is not in sources/manifest.json")
            elif not BUDGET_TITLE_RE.search(str(rec.get("title", ""))):
                errs.append(f"{g} mechanism '{mid}': source '{sid}' is not a Budget, MYEFO or PBS document")
        terms = [t for t in (a.get("search_terms") or []) if isinstance(t, str) and len(t.strip()) >= 4]
        if len(terms) < 2:
            errs.append(f"{g} mechanism '{mid}' needs at least two search terms of four or more characters")
        overlap = a.get("overlap")
        if overlap not in OVERLAP_KINDS:
            errs.append(f"{g} mechanism '{mid}': overlap must be one of {sorted(OVERLAP_KINDS)}")
        reason = str(a.get("reason", ""))
        if len(re.findall(r"\w+", reason)) < MIN_REASON_WORDS:
            errs.append(f"{g} mechanism '{mid}': reason must be at least {MIN_REASON_WORDS} words")
        reasons.append((mid, reason))
        if overlap == "full":
            errs.append(f"{g} mechanism '{mid}' is fully booked already; redesign it beyond the booked measure or drop it")
        if overlap == "partial" and a.get("netted_by") not in input_names:
            errs.append(f"{g} mechanism '{mid}': partial overlap must name the input that nets it out (netted_by), found in results inputs")
        hits = search_booked_sources(terms, srcs, root) if terms else []
        if hits and overlap == "none":
            cited = {int(n) for n in re.findall(r"\blines?\s+(\d+)", reason)}
            if not cited & {h["line"] for h in hits}:
                first = hits[0]
                errs.append(
                    f"{g} mechanism '{mid}' says no overlap, but its terms appear in {first['source_id']} line {first['line']} "
                    f"(\"{first['text']}\") and {len(hits) - 1} other line(s); the reason must engage at least one hit by line number"
                )
    from scripts.bill_parts import boilerplate_pairs

    errs.extend(f"{g} {e}" for e in boilerplate_pairs(reasons))
    return errs


# ---------------------------------------------------------------------------
# Gate 13
# ---------------------------------------------------------------------------
RESOLUTIONS = {"selected", "redesigned", "dropped", "module"}


def check_idea_attrition(pkg_dir: Path, mechanisms: list[dict]) -> tuple[list[str], list[str]]:
    """Returns (errors, visible warnings)."""
    g = "[Gate 13: idea attrition]"
    ideas_dir = pkg_dir / "ideas"
    status_p = pkg_dir / "exploration_status.json"
    if not ideas_dir.exists():
        if status_p.exists():
            st = json.loads(status_p.read_text(encoding="utf-8"))
            if st.get("status") == "pending_migration" and len(re.findall(r"\w+", str(st.get("reason", "")))) >= 10:
                return [], [f"{g} packages/{pkg_dir.name} has no explorer run: {st['reason']}"]
        return [f"{g} packages/{pkg_dir.name} has no ideas/ (explorer stage) and no exploration_status.json saying why"], []
    cards = {}
    for p in sorted(ideas_dir.glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        cards[c.get("idea_id", p.stem)] = c
    carried = {i for m in mechanisms for i in (m.get("idea_ids") or [])}
    for i in carried - set(cards):
        mid = next(m.get("id") for m in mechanisms if i in (m.get("idea_ids") or []))
        return_err = f"{g} mechanism '{mid}' carries idea '{i}', which has no card in ideas/"
        return [return_err], []
    log: dict[str, list[dict]] = {}
    lp = pkg_dir / "gate_log.jsonl"
    if lp.exists():
        for line in lp.read_text(encoding="utf-8").splitlines():
            if line.strip():
                e = json.loads(line)
                log.setdefault(e.get("idea_id"), []).append(e)
    errs = []
    for iid in sorted(cards):
        entries = log.get(iid, [])
        for e in entries:
            if e.get("resolution") not in RESOLUTIONS:
                errs.append(f"{g} gate_log entry for '{iid}' has resolution {e.get('resolution')!r}; use one of {sorted(RESOLUTIONS)}")
            if len(re.findall(r"\w+", str(e.get("note", "")))) < 8:
                errs.append(f"{g} gate_log entry for '{iid}' needs a note saying what failed and what was done")
        res = [e.get("resolution") for e in entries]
        if iid not in carried and not entries:
            errs.append(f"{g} idea '{iid}' vanished: no mechanism carries it and gate_log.jsonl records no resolution")
        if "dropped" in res and "redesigned" not in res[: res.index("dropped")]:
            errs.append(f"{g} idea '{iid}' was dropped without a logged redesign attempt first")
        if res and res[-1] in ("selected", "redesigned") and iid not in carried:
            errs.append(f"{g} idea '{iid}' is logged as {res[-1]} but no mechanism's idea_ids carries it")
    return errs, []
