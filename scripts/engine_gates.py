"""
Engine gates (`scripts/engine_gates.py`)
========================================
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
  Gate 18  Two-tier results (`identified_floor` vs `scenario_or_breakeven`): `identified_floor`
           must have strictly 0% unsourced inputs (no `assumption()` carrying `no_source_reason`
           may enter `identified_floor`); unsourced effects belong only in `scenario_or_breakeven`
           alongside explicit harm / breakeven accounting.
  Gate 19  Options comparison (`options.json`): symmetric pre-drafting comparison of `keep`,
           `narrow`, and `repeal` for each major part plus one `whole_scheme_redesign`, with
           two-way `durability` on every option, `regime_scope` mapping spend or exposed base,
           evidence symmetry (never drop solely for thin evidence), and package coherence check.
  Gate 20  Pre-drafting blind critic (`critic_log.json`): verifies a blind critic attacked
           `leading_option`, `status_quo`, `source_fit`, and `missed_bigger_reform`, that the
           critic itself stamped each objection `resolved` or `unresolved`, and that every
           `unresolved` objection is published alongside the Bill.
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


# ---------------------------------------------------------------------------
# Gate 18 — Two-tier results (0% unsourced share in identified_floor)
# ---------------------------------------------------------------------------
SOURCED_INPUT_BUCKETS = ("sourced", "conventions", "structural", "policy")
THIN_EVIDENCE_DROP_RE = re.compile(
    r"\b(?:no (?:sourced|published|primary)?\s*(?:source|evidence|data|estimate)|"
    r"unsourced|not quantified|lack of (?:a )?(?:source|evidence|data)|thin evidence)\b",
    re.I,
)


WORST_CASE_LABEL_RE = re.compile(r"\b(?:worst[- ]case|lower bound on all harms)\b", re.I)


def check_two_tier_results(results: dict, *, require: bool = False, conditional: bool = False) -> list[str]:
    """
    Enforce two-tier reporting in `results.json` (Items 6, 8):
      - `economic_impact.identified_floor`: strictly 0% unsourced inputs (every input in
        `inputs_used` must come from sourced/conventions/structural/policy — NEVER an
        `assumption()` carrying `no_source_reason`), and must NOT be described as a "worst case".
      - `economic_impact.scenario_or_breakeven`: REQUIRED alongside `identified_floor` (never
        omitted) with explicit harm or breakeven accounting.
    """
    g = "[Gate 18: two-tier results]"
    econ = results.get("economic_impact") or {}
    has_two_tier = "identified_floor" in econ or "scenario_or_breakeven" in econ
    if not has_two_tier and not require:
        return []

    errs: list[str] = []
    floor = econ.get("identified_floor")
    if not isinstance(floor, dict):
        return [f"{g} economic_impact.identified_floor is required when two-tier reporting is active"]

    if not isinstance(floor.get("npv_real_7pct_b"), (int, float)):
        if not (conditional and floor.get("npv_real_7pct_b") is None):
            errs.append(f"{g} identified_floor.npv_real_7pct_b must be numeric")

    for lbl_key in ("label", "description", "note"):
        val = floor.get(lbl_key)
        if isinstance(val, str) and WORST_CASE_LABEL_RE.search(val):
            errs.append(
                f"{g} identified_floor.{lbl_key} describes the floor as a worst case; "
                "it covers sourced effects only, not all harms"
            )

    unsourced_pct = floor.get("unsourced_share_pct", 0.0)
    if not isinstance(unsourced_pct, (int, float)) or float(unsourced_pct) > TOL:
        errs.append(
            f"{g} identified_floor.unsourced_share_pct is {unsourced_pct}; must be strictly 0.0 "
            "(unsourced effects belong only in scenario_or_breakeven)"
        )

    inputs_used = floor.get("inputs_used")
    if not isinstance(inputs_used, list) or (not inputs_used and not (conditional and floor.get("npv_real_7pct_b") is None)):
        errs.append(f"{g} identified_floor.inputs_used must list the sourced/policy/convention inputs used")
    else:
        all_inputs = results.get("inputs") or {}
        allowed_names: set[str] = set()
        for bucket in SOURCED_INPUT_BUCKETS:
            allowed_names.update((all_inputs.get(bucket) or {}).keys())
        assumptions = all_inputs.get("assumptions") or {}
        for name in inputs_used:
            if name in assumptions:
                prov = (assumptions[name] or {}).get("provenance") or {}
                reason = prov.get("no_source_reason")
                errs.append(
                    f"{g} identified_floor uses unsourced assumption '{name}'"
                    + (f" (no_source_reason: {reason[:80]})" if reason else "")
                    + "; move to scenario_or_breakeven so identified_floor stays 0% unsourced"
                )
            elif name not in allowed_names:
                errs.append(f"{g} identified_floor.inputs_used references unknown input '{name}'")
        if not errs and all_inputs:
            from scripts.research_claims import check_derived_provenance_lineage

            errs.extend(
                check_derived_provenance_lineage(
                    all_inputs,
                    declared_inputs_used=[str(x) for x in inputs_used],
                    label="identified_floor",
                    forbid_assumptions=True,
                )
            )

    # Item 8: scenario_or_breakeven is REQUIRED alongside identified_floor (cannot be left out)
    scen = econ.get("scenario_or_breakeven")
    if not isinstance(scen, (list, dict)) or not scen:
        errs.append(
            f"{g} economic_impact.scenario_or_breakeven is required alongside identified_floor "
            "(a repeal cannot show a sourced gain without explicit harm/breakeven accounting)"
        )
    else:
        items = scen if isinstance(scen, list) else list(scen.values())
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                errs.append(f"{g} scenario_or_breakeven[{idx}] must be an object")
                continue
            has_harm = any(
                k in item for k in ("harm_b", "harm_range_b", "breakeven_wedge_pct", "central_harm", "high_harm")
            )
            if not has_harm:
                errs.append(
                    f"{g} scenario_or_breakeven[{idx}] must include explicit harm or breakeven accounting "
                    "(e.g. harm_b, harm_range_b, or breakeven_wedge_pct)"
                )
    return errs


# ---------------------------------------------------------------------------
# Gate 19 — Symmetric Pre-Drafting Options Comparison (options.json)
# ---------------------------------------------------------------------------
REQUIRED_PART_OPTIONS = ("keep", "narrow", "repeal")
VALID_SELECTED_OPTIONS = {"keep", "narrow", "repeal", "whole_scheme_redesign"}
REQUIRED_OPTION_TEXT_FIELDS = ("what_it_costs", "what_it_protects", "dynamic_effects", "expected_growth_assessment")


def _check_option_eval(opt: dict, label: str, *, conditional: bool = False) -> list[str]:
    g = "[Gate 19: options]"
    errs: list[str] = []
    if not isinstance(opt, dict):
        return [f"{g} {label} must be an object"]
    for field in REQUIRED_OPTION_TEXT_FIELDS:
        if not isinstance(opt.get(field), str) or len(opt[field].strip()) < 10:
            errs.append(f"{g} {label}.{field} is missing or too short")
    dur = opt.get("durability")
    if not isinstance(dur, dict):
        errs.append(f"{g} {label}.durability is required (likelihood_to_last and reversal_cost)")
    else:
        for df in ("likelihood_to_last", "reversal_cost"):
            if not isinstance(dur.get(df), str) or len(dur[df].strip()) < 5:
                errs.append(f"{g} {label}.durability.{df} is missing or too short")
    if not isinstance(opt.get("identified_floor_npv_7pct_b"), (int, float)):
        if not (conditional and opt.get("identified_floor_npv_7pct_b") is None):
            errs.append(f"{g} {label}.identified_floor_npv_7pct_b must be numeric")
    if not isinstance(opt.get("scenario_or_breakeven"), dict) or not opt["scenario_or_breakeven"]:
        errs.append(f"{g} {label}.scenario_or_breakeven must be a non-empty object")
    dropped = opt.get("dropped_reason")
    if isinstance(dropped, str) and THIN_EVIDENCE_DROP_RE.search(dropped):
        errs.append(
            f"{g} {label} cannot be dropped solely for thin evidence or lack of a source: {dropped[:100]!r}"
        )
    return errs


def check_options_matrix(
    pkg_dir: Path,
    mechanisms: list[dict] | None = None,
    root: Path | None = None,
    *,
    require: bool = False,
    conditional: bool = False,
) -> list[str]:
    """
    Validate `packages/<x>/options.json` (Items 6, 7, 8, 9, 10):
      - Required when `require=True` (every non-legacy package).
      - `regime_scope.primary_base` is checked against its hashed source line via `check_sourced_figure`.
      - Every part compares `keep`, `narrow`, and `repeal` symmetrically + one `whole_scheme_redesign`.
      - Calculated figures: reconciles `options.json` against `options_computed.json` (when present or
        required) and flags negative-floor winners that lack a breakeven/upside justification.
      - Selection consistency: `whole_scheme_redesign.selected` must agree with part selections, and
        every mechanism must declare `part_id` matching a non-`keep` winner.
      - Part coverage: when `law_index.json` exists, every `Part` in `structure` must be either
        compared in `options.json::parts` or listed in `uncompared_parts` with a reason.
    """
    opt_path = pkg_dir / "options.json"
    g = "[Gate 19: options]"
    if not opt_path.exists():
        return [f"{g} Missing options.json (required for every new package)"] if require else []

    data = json.loads(opt_path.read_text(encoding="utf-8"))
    errs: list[str] = []

    scope = data.get("regime_scope")
    if not isinstance(scope, dict):
        errs.append(f"{g} missing regime_scope")
    else:
        if scope.get("law_kind") not in {"spending", "tax", "regulatory", "mixed"}:
            errs.append(f"{g} regime_scope.law_kind must be one of spending/tax/regulatory/mixed")
        pbase = scope.get("primary_base")
        if not isinstance(pbase, dict) or not pbase.get("source_id") or (
            not isinstance(pbase.get("value_b"), (int, float))
            and not (conditional and pbase.get("value_b") is None)
        ):
            errs.append(f"{g} regime_scope.primary_base must specify label, numeric value_b, and source_id")
        elif root is not None and isinstance(pbase.get("value_b"), (int, float)):
            man = _manifest(root)
            if man:
                from scripts.ambition import check_sourced_figure

                errs.extend(check_sourced_figure(pbase, "regime_scope.primary_base", root))
        if not isinstance(scope.get("booked_measures"), list):
            errs.append(f"{g} regime_scope.booked_measures must be a list")

    parts = data.get("parts")
    winners_by_part: dict[str, str] = {}
    compared_index_parts: set[str] = set()
    if not isinstance(parts, list) or not parts:
        errs.append(f"{g} parts must be a non-empty list")
    else:
        for p in parts:
            pid = p.get("part_id", "<unnamed>")
            opts = p.get("options") or {}
            for req_opt in REQUIRED_PART_OPTIONS:
                if req_opt not in opts:
                    errs.append(f"{g} part '{pid}' is missing required option '{req_opt}'")
                else:
                    errs.extend(_check_option_eval(opts[req_opt], f"part[{pid}].{req_opt}", conditional=conditional))
            sel = p.get("selected_option")
            if sel not in VALID_SELECTED_OPTIONS:
                errs.append(f"{g} part '{pid}' has invalid selected_option {sel!r}")
            else:
                winners_by_part[pid] = sel
                # Item 7: negative-floor winner must explicitly justify positive expected growth via breakeven/upside
                if sel in opts:
                    sel_floor = opts[sel].get("identified_floor_npv_7pct_b")
                    sel_scen = opts[sel].get("scenario_or_breakeven") or {}
                    if isinstance(sel_floor, (int, float)) and sel_floor < 0:
                        if not (
                            sel_scen.get("within_benchmark") is True
                            or isinstance(sel_scen.get("breakeven_wedge_pct"), (int, float))
                            or isinstance(sel_scen.get("upside_justification"), str)
                        ):
                            errs.append(
                                f"{g} part '{pid}' selected '{sel}' with negative identified_floor ({sel_floor}B) "
                                "without a breakeven or explicit upside_justification in scenario_or_breakeven"
                            )
            if not isinstance(p.get("selection_reason"), str) or len(p["selection_reason"].strip()) < 20:
                errs.append(f"{g} part '{pid}' needs a selection_reason (>= 20 chars)")
            for ip in (p.get("index_parts") or []):
                compared_index_parts.add(str(ip))
            compared_index_parts.add(str(pid))

    wsr = data.get("whole_scheme_redesign")
    wsr_selected = False
    if not isinstance(wsr, dict):
        errs.append(f"{g} missing whole_scheme_redesign")
    else:
        errs.extend(_check_option_eval(wsr, "whole_scheme_redesign", conditional=conditional))
        if not isinstance(wsr.get("selected"), bool):
            errs.append(f"{g} whole_scheme_redesign.selected must be a boolean")
        else:
            wsr_selected = wsr["selected"]

    # Item 9: Selection consistency between whole_scheme_redesign.selected and parts
    any_part_wsr = any(v == "whole_scheme_redesign" for v in winners_by_part.values())
    if wsr_selected and not any_part_wsr:
        errs.append(
            f"{g} contradiction: whole_scheme_redesign.selected is true, but no part selected 'whole_scheme_redesign'"
        )
    if any_part_wsr and not wsr_selected:
        errs.append(
            f"{g} contradiction: at least one part selected 'whole_scheme_redesign', but whole_scheme_redesign.selected is false"
        )

    # Item 6 & 7: Live-recompute options from model.py and check 0%-unsourced inputs_used on every option
    comp_path = pkg_dir / "options_computed.json"
    model_path = pkg_dir / "model.py"
    res_path = pkg_dir / "results.json"
    results_inputs = (
        json.loads(res_path.read_text(encoding="utf-8")).get("inputs") if res_path.exists() else None
    )
    from scripts.evaluate_options import reconcile_options_against_computed, run_package_options

    if model_path.exists() and root is not None:
        try:
            live_comp = run_package_options(pkg_dir.name, root=root)
        except Exception as exc:
            errs.append(f"{g} failed live evaluate_options() from model.py: {exc}")
        else:
            errs.extend(
                reconcile_options_against_computed(
                    data, live_comp, results_inputs=results_inputs, conditional=conditional
                )
            )
            if comp_path.exists():
                committed_comp = json.loads(comp_path.read_text(encoding="utf-8"))
                if committed_comp != live_comp:
                    errs.append(
                        f"{g} options_computed.json differs from live evaluate_options() output; "
                        f"re-run `python scripts/evaluate_options.py {pkg_dir.name}`"
                    )
            elif require:
                errs.append(
                    f"{g} Missing options_computed.json; run `python scripts/evaluate_options.py {pkg_dir.name}`"
                )
    elif comp_path.exists():
        errs.extend(
            reconcile_options_against_computed(
                data,
                json.loads(comp_path.read_text(encoding="utf-8")),
                results_inputs=results_inputs,
                conditional=conditional,
            )
        )
    elif require:
        errs.append(
            f"{g} Missing options_computed.json; run `python scripts/evaluate_options.py {pkg_dir.name}` "
            "so option figures are calculated from config.py/model.py rather than typed"
        )

    # Item 5 & 10: Every Part in law_index.json (keyed by full path so Chapter 4/Part 2 != Chapter 3/Part 2)
    # must be compared in options.json::parts or listed in uncompared_parts with a reason.
    idx_path = pkg_dir / "law_index.json"
    if idx_path.exists():
        idx_data = json.loads(idx_path.read_text(encoding="utf-8"))
        uncomp_map: dict[str, str] = {}
        for u in data.get("uncompared_parts") or []:
            if isinstance(u, dict) and u.get("part"):
                reason = str(u.get("reason") or "").strip()
                if len(reason) < 10:
                    errs.append(f"{g} uncompared_parts entry for '{u['part']}' needs a reason (>= 10 chars)")
                else:
                    uncomp_map[str(u["part"])] = reason
        for u in idx_data.get("structure") or []:
            if u.get("kind") != "Part" or not u.get("id"):
                continue
            full_p = str(u.get("path") or f"Part {u['id']}")
            short_p = f"Part {u['id']}"
            if full_p not in compared_index_parts and full_p not in uncomp_map:
                # Allow short_p match ONLY if Part ID is unique across the whole index
                same_id_count = sum(
                    1 for x in (idx_data.get("structure") or [])
                    if x.get("kind") == "Part" and x.get("id") == u["id"]
                )
                if same_id_count > 1 or (short_p not in compared_index_parts and short_p not in uncomp_map):
                    errs.append(
                        f"{g} '{full_p}' from law_index.json is neither compared in options.json::parts "
                        "nor listed in options.json::uncompared_parts with a reason"
                    )

    coh = data.get("package_coherence")
    if not isinstance(coh, dict) or not coh.get("overlaps_checked") or not coh.get("conflicts_checked"):
        errs.append(f"{g} package_coherence must confirm overlaps_checked=true and conflicts_checked=true")
    elif not isinstance(coh.get("summary"), str) or len(coh["summary"].strip()) < 20:
        errs.append(f"{g} package_coherence.summary is missing or too short")

    # Item 9: Every mechanism must declare part_id matching a non-keep winner
    if mechanisms:
        for m in mechanisms:
            mpid = m.get("part_id")
            if not mpid:
                errs.append(
                    f"{g} mechanism '{m.get('id')}' is missing required `part_id` linking it to a non-keep winner in options.json"
                )
            elif mpid == "whole_scheme_redesign":
                if not wsr_selected:
                    errs.append(
                        f"{g} mechanism '{m.get('id')}' targets whole_scheme_redesign, which is not selected"
                    )
            elif mpid not in winners_by_part:
                errs.append(f"{g} mechanism '{m.get('id')}' references unknown part_id '{mpid}'")
            elif winners_by_part[mpid] == "keep":
                errs.append(
                    f"{g} mechanism '{m.get('id')}' drafts changes for part '{mpid}', "
                    "but options.json selected 'keep'"
                )

    return errs


# ---------------------------------------------------------------------------
# Gate 20 — Symmetric Pre-Drafting Blind Critic (critic_log.json)
# ---------------------------------------------------------------------------
REQUIRED_CRITIC_CATEGORIES = {"leading_option", "status_quo", "source_fit", "missed_bigger_reform"}
VALID_AUTHOR_ACTIONS = {"changed_input", "changed_option", "rebutted_with_evidence", "deferred"}
VALID_CRITIC_VERDICTS = {"resolved", "unresolved"}


def check_critic_log(pkg_dir: Path, *, require: bool = False) -> list[str]:
    """
    Validate pre-drafting blind critic records (Items 12, 13, 14):
      - Supports separate critic-owned files (`critic_objections.json`, `critic_verdicts.json`)
        plus `author_responses.json`, or legacy `critic_log.json`.
      - Verifies `packet_sha256` against the live regenerated blind critic packet (which strips
        `selection_reason`), so any post-review edit to options or numbers requires fresh sign-off.
      - Verifies all 4 mandatory categories (`leading_option`, `status_quo`, `source_fit`,
        `missed_bigger_reform`).
      - Verifies every `unresolved` objection is published in FULL (exact ID header, objection
        text, author response, and critic verdict — never satisfied by a substring like CRIT-10
        matching CRIT-1) in `explanatory_memorandum.md`.
    """
    from scripts.critic_packet import build_critic_packet, load_critic_records

    g = "[Gate 20: blind critic]"
    meta, objs = load_critic_records(pkg_dir)
    if meta is None:
        return [
            f"{g} Missing blind critic files (critic_objections.json + author_responses.json + "
            "critic_verdicts.json, or critic_log.json)"
        ] if require else []

    errs: list[str] = []
    if meta.get("mode") == "split" and not meta.get("has_split_files"):
        errs.append(
            f"{g} Split critic mode requires all three files: critic_objections.json, "
            "author_responses.json, and critic_verdicts.json"
        )

    if meta.get("critic_blind_to_author_argument") is not True:
        errs.append(f"{g} critic_blind_to_author_argument must be true")

    # Item 13: Verify packet_sha256 matches live blind packet whenever options.json exists
    if (pkg_dir / "options.json").exists():
        _, live_sha = build_critic_packet(pkg_dir)
        obj_sha = meta.get("objections_packet_sha256")
        verd_sha = meta.get("verdicts_packet_sha256")
        if not obj_sha or not verd_sha:
            errs.append(
                f"{g} Missing packet_sha256 in critic sign-off (expected {live_sha}); "
                "run `python scripts/critic_packet.py <pkg>` and record packet_sha256"
            )
        elif obj_sha != live_sha or verd_sha != live_sha:
            errs.append(
                f"{g} Stale critic sign-off: options or numbers changed after review "
                f"(critic reviewed {verd_sha}, current packet is {live_sha}); fresh critic sign-off required"
            )
        if meta.get("mode") == "split":
            ir = meta.get("independent_ranking")
            opts_data = json.loads((pkg_dir / "options.json").read_text(encoding="utf-8"))
            part_ids = [p.get("part_id") for p in (opts_data.get("parts") or []) if isinstance(p, dict) and p.get("part_id")]
            if not isinstance(ir, dict) or not ir:
                errs.append(
                    f"{g} Split blind critic must record `independent_ranking` in critic_objections.json "
                    "ranking options per part before seeing the author's recommendation"
                )
            else:
                for pid in part_ids:
                    if pid not in ir:
                        errs.append(f"{g} independent_ranking is missing part '{pid}'")

    if not isinstance(objs, list) or not objs:
        return errs + [f"{g} objections must be a non-empty list"]

    seen_cats: set[str] = set()
    unresolved_objs: list[dict] = []
    seen_ids: set[str] = set()
    for i, obj in enumerate(objs):
        oid = str(obj.get("id") or f"#{i}")
        if oid in seen_ids:
            errs.append(f"{g} duplicate objection id '{oid}'")
        seen_ids.add(oid)
        cat = obj.get("category")
        if cat not in REQUIRED_CRITIC_CATEGORIES:
            errs.append(f"{g} objection '{oid}' has invalid category {cat!r}")
        else:
            seen_cats.add(cat)
        if not isinstance(obj.get("objection"), str) or len(obj["objection"].strip()) < 15:
            errs.append(f"{g} objection '{oid}' text is missing or too short")
        if obj.get("author_action") not in VALID_AUTHOR_ACTIONS:
            errs.append(f"{g} objection '{oid}' has invalid author_action {obj.get('author_action')!r}")
        if not isinstance(obj.get("author_response"), str) or len(obj["author_response"].strip()) < 15:
            errs.append(f"{g} objection '{oid}' author_response is missing or too short")
        verdict = obj.get("critic_verdict")
        if verdict not in VALID_CRITIC_VERDICTS:
            errs.append(f"{g} objection '{oid}' must carry critic_verdict ('resolved' or 'unresolved')")
        elif verdict == "unresolved":
            unresolved_objs.append(obj)
        if not isinstance(obj.get("critic_verdict_reason"), str) or len(obj["critic_verdict_reason"].strip()) < 10:
            errs.append(f"{g} objection '{oid}' critic_verdict_reason is missing or too short")

    missing_cats = sorted(REQUIRED_CRITIC_CATEGORIES - seen_cats)
    if missing_cats:
        errs.append(f"{g} critic records missing mandatory categories: {missing_cats}")

    unresolved_ids = {str(o["id"]) for o in unresolved_objs}
    pub = set(meta.get("published_unresolved_ids") or [])
    missing_pub = sorted(unresolved_ids - pub)
    if missing_pub:
        errs.append(f"{g} unresolved objection(s) missing from published_unresolved_ids: {missing_pub}")

    # Item 14: Exact token + full objection/response/verdict publication in EM (no CRIT-10 matching CRIT-1!)
    em_path = pkg_dir / "explanatory_memorandum.md"
    if unresolved_objs and em_path.exists():
        em_text = em_path.read_text(encoding="utf-8")
        for uobj in unresolved_objs:
            uid = str(uobj["id"])
            id_pat = re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(uid)}(?![A-Za-z0-9_-])")
            if not id_pat.search(em_text):
                errs.append(
                    f"{g} unresolved critic objection '{uid}' is not published as an exact ID in explanatory_memorandum.md"
                )
            elif (
                str(uobj["objection"]).strip() not in em_text
                or str(uobj["author_response"]).strip() not in em_text
                or str(uobj["critic_verdict_reason"]).strip() not in em_text
            ):
                errs.append(
                    f"{g} unresolved critic objection '{uid}' must publish full objection, author response, "
                    "and critic verdict in explanatory_memorandum.md (use critic_packet.render_unresolved_section)"
                )

    return errs
