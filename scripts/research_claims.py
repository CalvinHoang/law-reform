"""
Research Claim Validation, Authoritative Calculations, Safe Summaries & Provenance Lineage
==========================================================================================
Implements `.agents/skills/legislative-fiscal-reform/references/research/implementation.md` §§1-3
and `.agents/skills/legislative-fiscal-reform/references/research/claim_integrity.md` §§1-4:
  - Closed 6-string `evidence_class` enum (rejects letter codes A-F; preserves A-D `evidence_grade`).
  - Distinct `result_type` and `value_status` (`quantified`, `proven_zero`, `unknown`, `immaterial`,
    `unavailable`) so missing evidence never enters sums, ranks, percentiles, or displays as zero.
  - Authoritative calculation verification against a small closed registry of named transforms
    (`identity`, `unit_scale`, `multiply`, `breakeven_share`, `constant_zero`) with dimensional
    unit checks, benchmark SHA-256 binding, and weakest-premise vs. permitted-use checks.
  - Safe summaries: `summarize_claims_safely` returns IDs and counts by status only; explicit
    compatibility-checked subtotals require `compute_additive_subtotal`.
  - Partial subtotal vs. lower-bound enforcement when unsupported adverse channels are excluded.
  - Foreign transfer review / scenario downgrade enforcement.
  - Budget transfer vs. output and clause-overlap reconciliation enforcement.
  - Breakeven share formatting (0.002 -> `0.2%`) and anti-forecast guardrail.
  - Persistent-growth guardrail (prevents temporary level gains from being booked as permanent growth).
  - Provenance lineage walker over `derive()` nested provenance in `core/data_entry.py` (without
    runtime taint tracking or general Python dataflow analysis).
  - Distinct `research_only` vs `verified_package` statuses and standalone `research/<x>/` checks.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

SCHEMA_VERSION = "1.0"
EVIDENCE_CLASSES = (
    "measured",
    "local_causal",
    "transferred_causal",
    "structural",
    "descriptive",
    "unsupported",
)
VALID_EVIDENCE_GRADES = ("A", "B", "C", "D")
RESULT_TYPES = (
    "measured_component",
    "causal_estimate",
    "conditional_model",
    "threshold_or_bound",
    "qualitative_or_unresolved",
)
VALUE_STATUSES = ("quantified", "proven_zero", "unknown", "immaterial", "unavailable")
MISSING_VALUE_STATUSES = {"unknown", "immaterial", "unavailable"}
EVIDENCE_GAP_TYPES = (
    "genuinely_unavailable",
    "available_uncollected",
    "requires_original_empirical_analysis",
    "amenable_to_bounds_or_switching",
)
ASSESSMENT_STATUSES = (
    "research_only",
    "conditional_legislative_package",
    "quantified_legislative_package",
    "verified_package",
)
VALID_OUTCOMES = (
    "budget",
    "real_gdp_level",
    "gdp_per_capita",
    "output_per_hour",
    "multifactor_productivity",
    "gni_per_capita",
    "incumbent_income",
    "persistent_growth",
    "welfare",
    "distribution",
)
OUTPUT_OUTCOMES = {
    "real_gdp_level",
    "gdp_per_capita",
    "output_per_hour",
    "multifactor_productivity",
    "gni_per_capita",
    "incumbent_income",
}
VALID_REVIEWER_DECISIONS = ("pending", "accepted", "narrowed", "withdrawn", "unresolved")

SOURCED_INPUT_BUCKETS = ("sourced", "conventions", "structural", "policy")
ALL_INPUT_BUCKETS = ("sourced", "conventions", "structural", "policy", "assumptions")

NAMED_TRANSFORMS = ("identity", "unit_scale", "multiply", "breakeven_share", "constant_zero")

# Closed dimensional conversion table: (source_unit, target_unit) -> exact scale factor
ALLOWED_UNIT_CONVERSIONS: dict[tuple[str, str], float] = {
    ("AUD_billions_per_event", "AUD_per_filing"): 1_000_000_000.0,
    ("AUD_billions_per_event", "AUD_per_event"): 1_000_000_000.0,
    ("AUD_billions_per_event", "AUD_billions_per_event"): 1.0,
    ("AUD_billions_per_year", "AUD_per_year"): 1_000_000_000.0,
    ("AUD_billions_per_year", "AUD_millions_per_year"): 1_000.0,
    ("AUD_billions_per_year", "AUD_billions_per_year"): 1.0,
    ("AUD_billions_npv_7pct", "AUD_billions_npv_7pct"): 1.0,
    ("AUD_billions_npv_7pct", "AUD_millions_npv_7pct"): 1_000.0,
    ("AUD_per_hour", "AUD_per_hour"): 1.0,
    ("persons", "persons"): 1.0,
}

NON_ADDITIVE_UNIT_RE = re.compile(r"(?:share|rate|(?<![0-9])pct|percent|per_filing|per_event|per_hour|ratio|(?<![a-z])pp(?![a-z])|index)", re.I)
BUDGET_INPUT_RE = re.compile(r"(?:resourcing|budget|appropriation|fee|revenue|receipt)", re.I)

LOWER_BOUND_RE = re.compile(r"(?<!\bno )(?<!\bnot a )\b(?:lower[- ]bound|floor\s+on\s+(?:net|all)|conservative\s+floor)\b", re.I)
FORECAST_RE = re.compile(
    r"\b(?:forecast|forecasts|forecasted|project|projects|projected|predict|predicts|predicted|expect|expects|expected\s+gain)\b",
    re.I,
)
UNQUALIFIED_CONSTITUTIONAL_RE = re.compile(
    r"\b(?:constitutionally\s+valid|guaranteed\s+valid|no\s+constitutional\s+risk|constitutionally\s+certain)\b",
    re.I,
)


def check_constitutional_claims(record: dict) -> list[str]:
    """
    R10: Reject unsupported claims of constitutional validity (failure-injection #22).
    Any unqualified constitutional-validity assertion requires documented primary_authority,
    strongest_challenge, and residual_uncertainty.
    """
    errs: list[str] = []
    if not isinstance(record, dict):
        return [f"{GATE} constitutional record must be a dict"]
    text = str(record.get("assessment") or record.get("summary") or "")
    if UNQUALIFIED_CONSTITUTIONAL_RE.search(text):
        has_auth = bool(record.get("primary_authority"))
        has_chal = isinstance(record.get("strongest_challenge"), str) and len(record["strongest_challenge"].strip()) >= 15
        has_unc = isinstance(record.get("residual_uncertainty"), str) and len(record["residual_uncertainty"].strip()) >= 15
        if not (has_auth and has_chal and has_unc):
            errs.append(
                f"{GATE} unsupported claim of constitutional validity: must document primary_authority, "
                "strongest_challenge (>= 15 chars), and residual_uncertainty (>= 15 chars)"
            )
    return errs


def check_review_independence(review_meta: dict) -> list[str]:
    """
    R13: Reject author self-review represented as independent review (failure-injection #21).
    """
    errs: list[str] = []
    if not isinstance(review_meta, dict):
        return [f"{GATE} review metadata must be a dict"]
    claims_indep = bool(review_meta.get("independent_review")) or review_meta.get("reviewer_independence") == "independent_zero_history"
    is_self = bool(review_meta.get("is_self_check")) or review_meta.get("reviewer_independence") == "author_self_check"
    same_actor = (
        bool(review_meta.get("author_id"))
        and bool(review_meta.get("reviewer_id"))
        and str(review_meta["author_id"]).strip().lower() == str(review_meta["reviewer_id"]).strip().lower()
    )
    if claims_indep and (is_self or same_actor):
        errs.append(
            f"{GATE} author self-review cannot be represented as independent_review "
            "(mark is_self_check=true and independent_review=false)"
        )
    return errs

GATE = "[Gate 22: research claims]"

INPUT_ROLES = (
    "empirical_observation",
    "estimated_causal_parameter",
    "structural_parameter",
    "policy_choice",
    "reporting_convention",
    "mathematical_constant",
    "scenario_parameter",
    "derived_result",
)
VALID_VERIFICATION_STATUSES = (
    "independently_verified",
    "automated_hashed",
    "manual_unverified",
    "restricted_unavailable",
)
VALID_PERIOD_KINDS = ("calendar_year", "financial_year", "partial_year", "transition_window", "multi_year", "point_in_time")
VALID_STOCK_FLOW = ("stock", "flow", "rate", "ratio")
RESEARCH_ALLOWED_CONSTANTS = {0, 1, 2, 10, 100, 1000, 1e3, 1e6, 1e9, 0.0, 1.0, 2.0, 100.0, 1e-6, 1e-9, 1e-12}


def check_research_script_literals(script_path: Path) -> list[str]:
    """
    R01: AST guard for research analysis scripts (`research/**/analysis.py`).
    Rejects bare empirical numeric literals while allowing controlled mathematical/unit
    constants ({0, 1, 2, 10, 100, 1000, 1e6, 1e9}), round(..., ndigits), range(...),
    subscripts, json.dumps(indent=...), Path.parents[...], and main() exit codes.
    """
    src = script_path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    exempt_ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fname = node.func.id if isinstance(node.func, ast.Name) else (
                node.func.attr if isinstance(node.func, ast.Attribute) else None
            )
            if fname == "round" and len(node.args) == 2:
                exempt_ids.add(id(node.args[1]))
            elif fname == "range":
                for a in node.args:
                    exempt_ids.add(id(a))
            elif fname == "dumps":
                for kw in node.keywords:
                    if kw.arg == "indent":
                        exempt_ids.add(id(kw.value))
            elif fname == "enumerate":
                for kw in node.keywords:
                    if kw.arg == "start":
                        exempt_ids.add(id(kw.value))
        elif isinstance(node, ast.Subscript):
            for sub in ast.walk(node.slice):
                exempt_ids.add(id(sub))
        elif isinstance(node, ast.FunctionDef) and node.name == "main":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return) and isinstance(sub.value, ast.Constant) and isinstance(sub.value.value, int):
                    exempt_ids.add(id(sub.value))

    errs: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            if id(node) in exempt_ids:
                continue
            if node.value not in RESEARCH_ALLOWED_CONSTANTS:
                errs.append(
                    f"{GATE} {script_path.name} line {node.lineno}: bare empirical numeric literal {node.value!r} "
                    "(load observations from observations.json / hashed manifest instead)"
                )
    return errs


def validate_observations_registry(data: dict) -> list[str]:
    """
    R01 & R02: Validate structured empirical observations (`observations.json`).
    Requires source_id, publisher, document_version, locator, observation_window, population,
    unit, input_role, extraction_method, and verification_status; forbids manual_unverified
    extractions from claiming independently_verified status.
    """
    errs: list[str] = []
    if not isinstance(data, dict):
        return [f"{GATE} observations registry must be a JSON object"]
    obs_list = data.get("observations")
    if not isinstance(obs_list, list) or not obs_list:
        return [f"{GATE} observations registry must contain a non-empty 'observations' list"]
    seen: set[str] = set()
    for idx, obs in enumerate(obs_list):
        if not isinstance(obs, dict):
            errs.append(f"{GATE} observations[{idx}] must be an object")
            continue
        oid = str(obs.get("id") or f"#{idx}")
        if oid in seen:
            errs.append(f"{GATE} duplicate observation id '{oid}'")
        seen.add(oid)
        role = obs.get("input_role")
        if role not in INPUT_ROLES:
            errs.append(f"{GATE} observation '{oid}' has invalid input_role {role!r}; expected one of {list(INPUT_ROLES)}")
        vstatus = obs.get("verification_status")
        if vstatus not in VALID_VERIFICATION_STATUSES:
            errs.append(f"{GATE} observation '{oid}' has invalid verification_status {vstatus!r}")
        if obs.get("extraction_method") == "manual_unverified" and vstatus == "independently_verified":
            errs.append(
                f"{GATE} observation '{oid}' uses extraction_method='manual_unverified' "
                "and cannot claim verification_status='independently_verified'"
            )
        if role in ("empirical_observation", "estimated_causal_parameter", "policy_choice"):
            for req in ("source_id", "publisher", "document_version", "locator", "unit"):
                if not isinstance(obs.get(req), str) or not obs[req].strip():
                    errs.append(f"{GATE} observation '{oid}' ({role}) missing required field '{req}'")
            if vstatus != "restricted_unavailable" and obs.get("value") is None:
                errs.append(f"{GATE} observation '{oid}' missing numeric value (use verification_status='restricted_unavailable' if unavailable)")
    return errs


def check_period_cohort_compatibility(
    claims: list[dict],
    *,
    require_same_group_compatibility: bool = False,
) -> list[str]:
    """
    R03: Enforce period, population, and cohort consistency across claims.
    Rejects unsupported annualisation of partial-year data, unreconciled overlapping cohorts,
    and stock-vs-flow or denominator mismatches within the same additive group.
    """
    errs: list[str] = []
    by_group: dict[str, list[tuple[str, dict]]] = {}
    for c in claims:
        if not isinstance(c, dict):
            continue
        cid = str(c.get("claim_id") or "?")
        pc = c.get("period_cohort")
        if not isinstance(pc, dict):
            continue
        pkind = pc.get("period_kind")
        if pkind and pkind not in VALID_PERIOD_KINDS:
            errs.append(f"{GATE} claim '{cid}' has invalid period_cohort.period_kind {pkind!r}")
        sof = pc.get("stock_or_flow")
        if sof and sof not in VALID_STOCK_FLOW:
            errs.append(f"{GATE} claim '{cid}' has invalid period_cohort.stock_or_flow {sof!r}")
        if pc.get("is_partial_year") and pc.get("annualised"):
            just = str(pc.get("annualisation_justification") or "").strip()
            if len(just) < 15:
                errs.append(
                    f"{GATE} claim '{cid}' annualises partial-year data ({pc.get('start_date')}..{pc.get('end_date')}) "
                    "without a substantive annualisation_justification (>= 15 chars)"
                )
        if (pc.get("overlaps_cohort_ids") or []) and pc.get("cohort_reconciled") is not True:
            errs.append(
                f"{GATE} claim '{cid}' overlaps cohort(s) {pc.get('overlaps_cohort_ids')} without cohort_reconciled=true"
            )
        grp = c.get("additive_group")
        if grp:
            by_group.setdefault(str(grp), []).append((cid, pc))

    if require_same_group_compatibility or by_group:
        for grp, items in by_group.items():
            if len(items) < 2:
                continue
            for field in ("stock_or_flow", "denominator_unit", "geographic_scope"):
                vals = {str(pc.get(field)) for _, pc in items if pc.get(field)}
                if len(vals) > 1:
                    errs.append(
                        f"{GATE} additive_group '{grp}' mixes incompatible period_cohort.{field}: {sorted(vals)}"
                    )
    return errs


def _sha256_benchmark_json(path: Path) -> str:
    """Hash a generated JSON benchmark using canonical LF line endings (cross-platform Windows/Linux).
    Raw-byte SHA-256 verification for primary-source documents in sources/manifest.json is unaffected."""
    raw = path.read_bytes()
    canonical = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(canonical).hexdigest()


def format_breakeven_share_pct(share: float | None) -> str:
    """Format a breakeven share fraction (e.g. 0.002) as a percentage (`0.2%`), never coercing None to 0."""
    if share is None:
        return "Unknown (unresolved)"
    return f"{float(share) * 100.0:.1f}%"


def summarize_claims_safely(claims: list[dict]) -> dict[str, Any]:
    """
    Return claim IDs and counts by status ONLY (never indiscriminately sums mixed claims).
    Use `compute_additive_subtotal()` with an explicit compatible additive group for subtotals.
    """
    quantified_ids: list[str] = []
    proven_zero_ids: list[str] = []
    missing_ids: list[str] = []
    counts_by_status: dict[str, int] = {s: 0 for s in VALUE_STATUSES}

    for c in claims:
        cid = str(c.get("claim_id") or "?")
        vstatus = c.get("value_status")
        if vstatus in counts_by_status:
            counts_by_status[vstatus] += 1
        if vstatus in MISSING_VALUE_STATUSES or c.get("result_type") == "qualitative_or_unresolved":
            missing_ids.append(cid)
        elif vstatus == "proven_zero":
            proven_zero_ids.append(cid)
        elif vstatus == "quantified":
            quantified_ids.append(cid)
        else:
            missing_ids.append(cid)

    return {
        "quantified_ids": quantified_ids,
        "proven_zero_ids": proven_zero_ids,
        "missing_ids": missing_ids,
        "counts_by_status": counts_by_status,
        "has_unresolved_components": bool(missing_ids),
    }


def compute_additive_subtotal(claims: list[dict], *, group_id: str | None = None) -> dict[str, Any]:
    """
    Prove compatibility before summing a set of claims (or an explicit `additive_group`).
    Rejects mixed outcomes, options, baselines, units, horizons, price bases, populations,
    rates/thresholds/baselines/LOO effects, unreconciled overlaps, and mixed scenario/measured types.
    """
    selected = [c for c in claims if group_id is None or c.get("additive_group") == group_id]
    if not selected:
        return {
            "ok": False,
            "subtotal": None,
            "errors": [f"No claims matched additive_group={group_id!r}"],
            "included_ids": [],
            "proven_zero_ids": [],
            "missing_ids": [],
            "can_claim_lower_bound": False,
        }

    errs: list[str] = []
    included_ids: list[str] = []
    proven_zero_ids: list[str] = []
    missing_ids: list[str] = []
    has_adverse_missing = False
    values: list[float] = []

    compat_keys: dict[str, set[str]] = {
        "outcome": set(),
        "option": set(),
        "baseline": set(),
        "units": set(),
        "horizon": set(),
        "price_basis": set(),
        "population": set(),
    }
    result_types_seen: set[str] = set()

    for c in selected:
        cid = str(c.get("claim_id") or "?")
        vstatus = c.get("value_status")
        rtype = str(c.get("result_type") or "")
        units = str(c.get("units") or "")

        if vstatus in MISSING_VALUE_STATUSES or rtype == "qualitative_or_unresolved":
            missing_ids.append(cid)
            if c.get("is_adverse_channel"):
                has_adverse_missing = True
            continue

        if rtype == "threshold_or_bound":
            errs.append(f"claim '{cid}' is a threshold_or_bound and cannot be summed")
        if c.get("is_baseline_envelope"):
            errs.append(f"claim '{cid}' is a baseline envelope and cannot be summed")
        if c.get("is_loo"):
            errs.append(f"claim '{cid}' is a leave-one-out effect and cannot be summed")
        if NON_ADDITIVE_UNIT_RE.search(units):
            errs.append(f"claim '{cid}' has non-additive unit {units!r} (rates/shares/per-unit fees cannot be summed)")
        if (c.get("overlaps_claim_ids") or []) and c.get("reconciled") is not True:
            errs.append(f"claim '{cid}' has unreconciled overlapping claims {c.get('overlaps_claim_ids')}")

        calc = c.get("calculation") if isinstance(c.get("calculation"), dict) else {}
        compat_keys["outcome"].add(str(c.get("outcome") or ""))
        compat_keys["option"].add(str(c.get("option") or ""))
        compat_keys["baseline"].add(str(c.get("baseline") or ""))
        compat_keys["units"].add(units)
        compat_keys["horizon"].add(str(c.get("horizon") or ""))
        if calc.get("price_basis"):
            compat_keys["price_basis"].add(str(calc["price_basis"]))
        if calc.get("population"):
            compat_keys["population"].add(str(calc["population"]))
        result_types_seen.add(rtype)

        val = c.get("value")
        if not isinstance(val, (int, float)) or isinstance(val, bool):
            errs.append(f"claim '{cid}' has non-numeric value {val!r}")
            continue
        if vstatus == "proven_zero":
            proven_zero_ids.append(cid)
        included_ids.append(cid)
        values.append(float(val))

    for field, vals in compat_keys.items():
        if len(vals) > 1:
            errs.append(f"incompatible {field} across claims: {sorted(vals)}")
    if "conditional_model" in result_types_seen and "measured_component" in result_types_seen:
        errs.append("cannot sum conditional_model claims with measured_component claims in one subtotal")

    if errs:
        return {
            "ok": False,
            "subtotal": None,
            "errors": errs,
            "included_ids": included_ids,
            "proven_zero_ids": proven_zero_ids,
            "missing_ids": missing_ids,
            "can_claim_lower_bound": False,
        }

    return {
        "ok": True,
        "subtotal": round(sum(values), 9) if values else None,
        "errors": [],
        "included_ids": included_ids,
        "proven_zero_ids": proven_zero_ids,
        "missing_ids": missing_ids,
        "can_claim_lower_bound": not (missing_ids or has_adverse_missing),
    }


def _index_results_inputs(results_inputs: dict) -> tuple[dict[str, tuple[str, dict]], set[str]]:
    """Return ({input_id: (bucket, record)}, assumption_names)."""
    by_id: dict[str, tuple[str, dict]] = {}
    assumptions: set[str] = set()
    for bucket in ALL_INPUT_BUCKETS:
        sect = results_inputs.get(bucket) or {}
        if not isinstance(sect, dict):
            continue
        for name, rec in sect.items():
            if isinstance(rec, dict):
                by_id[name] = (bucket, rec)
                if bucket == "assumptions" or (rec.get("provenance") or {}).get("kind") == "assumption":
                    assumptions.add(name)
    return by_id, assumptions


def _walk_provenance_dict(
    prov: dict,
    by_id: dict[str, tuple[str, dict]],
    *,
    stack: tuple[str, ...],
    leaves: set[str],
    assumption_leaves: set[str],
    errors: list[str],
    label: str,
) -> None:
    """Walk nested provenance emitted by `derive()` / `band_from_bounds()` in `core/data_entry.py`."""
    if not isinstance(prov, dict):
        return
    kind = prov.get("kind")
    pname = prov.get("name")

    if kind == "assumption":
        assumption_leaves.add(str(pname or "<unnamed_assumption>"))
        if pname:
            leaves.add(str(pname))
        return

    if kind in ("sourced", "convention", "structural", "policy"):
        if pname:
            leaves.add(str(pname))
        elif prov.get("source_id"):
            leaves.add(f"source:{prov['source_id']}")
        return

    if kind == "derived":
        for uid in prov.get("input_ids") or []:
            uid_s = str(uid)
            if uid_s in stack:
                errors.append(
                    f"{GATE} {label}: provenance cycle detected involving input '{uid_s}' ({' -> '.join(stack + (uid_s,))})"
                )
                continue
            if uid_s not in by_id:
                errors.append(f"{GATE} {label}: derived provenance references unknown upstream input '{uid_s}'")
                continue
            bucket, rec = by_id[uid_s]
            if bucket == "assumptions" or (rec.get("provenance") or {}).get("kind") == "assumption":
                assumption_leaves.add(uid_s)
                leaves.add(uid_s)
            else:
                leaves.add(uid_s)
                _walk_provenance_dict(
                    rec.get("provenance") or {},
                    by_id,
                    stack=stack + (uid_s,),
                    leaves=leaves,
                    assumption_leaves=assumption_leaves,
                    errors=errors,
                    label=label,
                )
        for child in prov.get("inputs") or []:
            if isinstance(child, dict):
                _walk_provenance_dict(
                    child,
                    by_id,
                    stack=stack,
                    leaves=leaves,
                    assumption_leaves=assumption_leaves,
                    errors=errors,
                    label=label,
                )
        for key in ("low_provenance", "high_provenance", "central_provenance", "cross_check_provenance"):
            sub = prov.get(key)
            if isinstance(sub, dict):
                _walk_provenance_dict(
                    sub,
                    by_id,
                    stack=stack,
                    leaves=leaves,
                    assumption_leaves=assumption_leaves,
                    errors=errors,
                    label=label,
                )


def check_derived_provenance_lineage(
    results_inputs: dict,
    *,
    declared_inputs_used: list[str],
    label: str = "identified_floor",
    forbid_assumptions: bool = True,
) -> list[str]:
    """
    Walk nested provenance for every input in `declared_inputs_used`:
      - Flags unknown input IDs.
      - Flags provenance cycles.
      - When `forbid_assumptions=True`, flags any assumption leaf present inside derived
        provenance even if omitted from `declared_inputs_used`.
    """
    by_id, assumptions = _index_results_inputs(results_inputs)
    errs: list[str] = []
    for name in declared_inputs_used:
        if name not in by_id:
            errs.append(f"{GATE} {label}: declared input '{name}' is unknown (not found in results.json inputs)")
            continue
        bucket, rec = by_id[name]
        if forbid_assumptions and (bucket == "assumptions" or name in assumptions):
            errs.append(
                f"{GATE} {label}: declared input '{name}' is an unsourced assumption; "
                "cannot enter an identified/sourced component"
            )
            continue
        leaves: set[str] = set()
        assumption_leaves: set[str] = set()
        _walk_provenance_dict(
            rec.get("provenance") or {},
            by_id,
            stack=(name,),
            leaves=leaves,
            assumption_leaves=assumption_leaves,
            errors=errs,
            label=f"{label}.{name}",
        )
        if forbid_assumptions and assumption_leaves:
            errs.append(
                f"{GATE} {label}: input '{name}' depends on unsourced assumption(s) "
                f"{sorted(assumption_leaves)} in its derived provenance (omitted from inputs_used); "
                "reject downstream central claim and preserve only supported upstream counts"
            )
    return errs


def _resolve_benchmark_results(
    data: dict,
    *,
    results_data: dict | None,
    root: Path | None,
) -> tuple[dict | None, list[str]]:
    """Resolve `benchmark_ref` relative to `root`, verifying file existence and optional SHA-256."""
    if results_data is not None:
        return results_data, []
    bref = data.get("benchmark_ref")
    if not isinstance(bref, dict) or not bref.get("path"):
        return None, []
    base = root if root is not None else ROOT
    target = (base / str(bref["path"])).resolve()
    if not target.exists():
        return None, [f"{GATE} benchmark_ref.path '{bref['path']}' not found relative to {base}"]
    expected_sha = bref.get("sha256")
    if expected_sha:
        actual_sha = _sha256_benchmark_json(target)
        if actual_sha != expected_sha:
            return None, [
                f"{GATE} benchmark_ref SHA-256 mismatch for '{bref['path']}': "
                f"expected {expected_sha[:12]}..., actual {actual_sha[:12]}... (stale benchmark digest)"
            ]
    try:
        loaded = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, [f"{GATE} benchmark_ref '{bref['path']}' contains malformed JSON: {exc}"]
    return loaded, []


def _validate_claim_calculation(
    claim: dict,
    cid: str,
    results_inputs: dict,
) -> list[str]:
    """Verify a quantified claim's authoritative `calculation` against `results_inputs`."""
    calc = claim.get("calculation")
    if not isinstance(calc, dict):
        return [f"{GATE} claim '{cid}' is quantified and requires an authoritative `calculation` specification"]

    transform = calc.get("transform")
    if transform not in NAMED_TRANSFORMS:
        return [f"{GATE} claim '{cid}' has unsupported calculation.transform {transform!r}; allowed: {list(NAMED_TRANSFORMS)}"]

    by_id, assumptions = _index_results_inputs(results_inputs)
    errs: list[str] = []

    calc_ids = [str(x) for x in (calc.get("input_ids") or [])]
    up_ids = [str(x) for x in (claim.get("upstream_input_ids") or [])]

    if transform != "constant_zero" and not calc_ids:
        errs.append(f"{GATE} claim '{cid}' calculation.input_ids must be non-empty for transform '{transform}'")

    # Every calculation input must be declared in upstream_input_ids and exist in results_inputs
    missing_from_upstream = sorted(set(calc_ids) - set(up_ids))
    if missing_from_upstream:
        errs.append(
            f"{GATE} claim '{cid}' omits calculation input(s) {missing_from_upstream} from upstream_input_ids"
        )

    assumption_deps: set[str] = set()
    for uid in calc_ids:
        if uid not in by_id:
            errs.append(f"{GATE} claim '{cid}' calculation references unknown input '{uid}'")
            continue
        bucket, rec = by_id[uid]
        if bucket == "assumptions" or uid in assumptions:
            assumption_deps.add(uid)
        leaves: set[str] = set()
        aleaves: set[str] = set()
        _walk_provenance_dict(
            rec.get("provenance") or {},
            by_id,
            stack=(uid,),
            leaves=leaves,
            assumption_leaves=aleaves,
            errors=errs,
            label=f"claim[{cid}].{uid}",
        )
        assumption_deps.update(aleaves)

    # Weakest-premise vs permitted-use check
    ev_class = claim.get("evidence_class")
    rtype = claim.get("result_type")
    if assumption_deps:
        if ev_class in ("measured", "local_causal"):
            errs.append(
                f"{GATE} claim '{cid}' depends on assumption(s) {sorted(assumption_deps)} "
                f"so evidence_class cannot be {ev_class!r} (downgrade evidence_class and mark conditional)"
            )
        if rtype in ("measured_component", "causal_estimate"):
            errs.append(
                f"{GATE} claim '{cid}' depends on assumption(s) {sorted(assumption_deps)} "
                f"so result_type cannot be {rtype!r} (use conditional_model or threshold_or_bound)"
            )
        if not claim.get("is_conditional"):
            errs.append(
                f"{GATE} claim '{cid}' depends on assumption(s) {sorted(assumption_deps)} "
                "and must set is_conditional=true"
            )

    if errs:
        return errs

    # Execute authoritative named transform
    computed: float | None = None
    claim_units = str(claim.get("units") or "")

    if transform == "constant_zero":
        computed = 0.0
    elif transform == "identity":
        if len(calc_ids) != 1:
            errs.append(f"{GATE} claim '{cid}' identity transform requires exactly 1 input_id")
        else:
            _, rec = by_id[calc_ids[0]]
            src_unit = str(rec.get("unit") or "")
            if src_unit and src_unit != claim_units:
                errs.append(
                    f"{GATE} claim '{cid}' unit mismatch: input '{calc_ids[0]}' has unit {src_unit!r} "
                    f"but claim declares {claim_units!r} (use unit_scale for explicit conversions)"
                )
            computed = float(rec["central"])
    elif transform == "unit_scale":
        if len(calc_ids) != 1:
            errs.append(f"{GATE} claim '{cid}' unit_scale transform requires exactly 1 input_id")
        else:
            _, rec = by_id[calc_ids[0]]
            src_unit = str(rec.get("unit") or calc.get("source_unit") or "")
            tgt_unit = str(calc.get("target_unit") or claim_units)
            if tgt_unit != claim_units:
                errs.append(f"{GATE} claim '{cid}' calculation.target_unit {tgt_unit!r} != claim.units {claim_units!r}")
            expected_scale = ALLOWED_UNIT_CONVERSIONS.get((src_unit, tgt_unit))
            if expected_scale is None:
                errs.append(
                    f"{GATE} claim '{cid}' dimensional conversion from {src_unit!r} to {tgt_unit!r} is invalid or unregistered"
                )
            else:
                declared_scale = calc.get("scale")
                if not isinstance(declared_scale, (int, float)) or not math.isclose(
                    float(declared_scale), expected_scale, rel_tol=1e-9
                ):
                    errs.append(
                        f"{GATE} claim '{cid}' scale {declared_scale!r} does not match dimensional conversion "
                        f"{src_unit} -> {tgt_unit} (expected {expected_scale})"
                    )
                else:
                    computed = float(rec["central"]) * expected_scale
    elif transform == "multiply":
        prod_val = 1.0
        for uid in calc_ids:
            prod_val *= float(by_id[uid][1]["central"])
        computed = prod_val
    elif transform == "breakeven_share":
        from core.blocks.breakeven import compute_breakeven

        exp_id = str(calc.get("exposure_id") or "")
        harm_id = str(calc.get("harm_id") or "")
        db_ids = [str(x) for x in (calc.get("direct_benefit_input_ids") or [])]
        req_all = [x for x in [exp_id, harm_id, *db_ids] if x]
        missing_decl = sorted(set(req_all) - set(calc_ids))
        if not exp_id or not harm_id:
            errs.append(f"{GATE} claim '{cid}' breakeven_share requires exposure_id and harm_id")
        if missing_decl:
            errs.append(
                f"{GATE} claim '{cid}' breakeven_share must declare {missing_decl} in calculation.input_ids and upstream_input_ids"
            )
        missing_up = sorted(set(req_all) - set(up_ids))
        if missing_up:
            errs.append(f"{GATE} claim '{cid}' breakeven_share omits {missing_up} from upstream_input_ids")

        # Cross-ledger check: subtracting budget/agency resourcing from economic harm requires bridge or hypothetical tag
        uses_budget_benefit = any(BUDGET_INPUT_RE.search(x) for x in db_ids)
        has_bridge = (
            isinstance(calc.get("fiscal_to_income_bridge_note"), str)
            and len(calc["fiscal_to_income_bridge_note"].strip()) >= 15
        )
        if uses_budget_benefit and not (has_bridge or calc.get("hypothetical_arithmetic_only") is True):
            errs.append(
                f"{GATE} claim '{cid}' subtracts budget/agency input(s) {db_ids} from economic harm '{harm_id}' "
                "without a documented fiscal_to_income_bridge_note or hypothetical_arithmetic_only=true"
            )

        # GVA share is not a per-capita GNI amount
        if claim_units == "share_of_exposed_value_added" and claim.get("outcome") == "gni_per_capita":
            if not calc.get("transmission_term_note"):
                errs.append(
                    f"{GATE} claim '{cid}' pairs share_of_exposed_value_added with outcome='gni_per_capita' "
                    "without a transmission_term_note (a GVA share is not a per-capita GNI amount)"
                )

        if not errs:
            exposure = float(by_id[exp_id][1]["central"])
            harm = float(by_id[harm_id][1]["central"])
            direct_benefit = 1.0 if db_ids else 0.0
            for did in db_ids:
                direct_benefit *= float(by_id[did][1]["central"])
            be_out = compute_breakeven(direct_benefit, harm, exposure)
            computed = float(be_out["breakeven_wedge_pct"])

    if computed is not None and not errs:
        claim_val = float(claim["value"])
        disp_dec = calc.get("display_decimals")
        target_val = round(computed, int(disp_dec)) if isinstance(disp_dec, int) else computed
        tol = max(1e-6, 1e-4 * abs(target_val))
        if abs(claim_val - target_val) > tol:
            errs.append(
                f"{GATE} claim '{cid}' recorded value {claim_val!r} does not match authoritative computed value "
                f"{target_val!r} (unrounded {computed!r}) from {transform}({calc_ids})"
            )

    return errs


def validate_claim_record(
    data: dict,
    *,
    results_data: dict | None = None,
    options_data: dict | None = None,
    root: Path | None = None,
) -> list[str]:
    """Validate a versioned `claims.json` record against `implementation.md` §§1-3 and `claim_integrity.md` §§1-4."""
    errs: list[str] = []
    if not isinstance(data, dict):
        return [f"{GATE} claims record must be a JSON object"]

    if data.get("schema_version") != SCHEMA_VERSION:
        errs.append(f"{GATE} schema_version must be {SCHEMA_VERSION!r}, got {data.get('schema_version')!r}")

    status = data.get("assessment_status")
    if status not in ASSESSMENT_STATUSES:
        errs.append(f"{GATE} assessment_status must be one of {list(ASSESSMENT_STATUSES)}, got {status!r}")

    baseline = data.get("baseline")
    if not isinstance(baseline, dict) or not baseline.get("as_of_date") or not baseline.get("description"):
        errs.append(f"{GATE} baseline must include as_of_date and description")

    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        return errs + [f"{GATE} claims must be a non-empty list"]

    resolved_results, ref_errs = _resolve_benchmark_results(data, results_data=results_data, root=root)
    errs.extend(ref_errs)
    results_inputs = (resolved_results or {}).get("inputs") if isinstance(resolved_results, dict) else None

    seen_ids: set[str] = set()
    excluded_adverse_by_opt: dict[str, list[str]] = {}
    for c in claims:
        if not isinstance(c, dict):
            continue
        if c.get("is_adverse_channel") and (
            c.get("evidence_class") == "unsupported"
            or c.get("value_status") in MISSING_VALUE_STATUSES
            or c.get("result_type") == "qualitative_or_unresolved"
        ):
            opt = str(c.get("option") or "")
            excluded_adverse_by_opt.setdefault(opt, []).append(str(c.get("claim_id") or "?"))

    for idx, c in enumerate(claims):
        if not isinstance(c, dict):
            errs.append(f"{GATE} claims[{idx}] must be an object")
            continue
        cid = str(c.get("claim_id") or f"#{idx}")
        if cid in seen_ids:
            errs.append(f"{GATE} duplicate claim_id '{cid}'")
        seen_ids.add(cid)

        for req_str in ("provision", "option", "baseline", "units", "horizon", "limitations", "reversal_test"):
            if not isinstance(c.get(req_str), str) or not c[req_str].strip():
                errs.append(f"{GATE} claim '{cid}' missing required non-empty field '{req_str}'")

        outcome = c.get("outcome")
        if outcome not in VALID_OUTCOMES:
            errs.append(f"{GATE} claim '{cid}' has invalid outcome {outcome!r}")

        ev_class = c.get("evidence_class")
        if ev_class not in EVIDENCE_CLASSES:
            errs.append(
                f"{GATE} claim '{cid}' has invalid evidence_class {ev_class!r}; "
                f"must be one of {list(EVIDENCE_CLASSES)} (letter codes A-F are forbidden)"
            )

        ev_grade = c.get("evidence_grade")
        if ev_grade is not None and ev_grade not in VALID_EVIDENCE_GRADES:
            errs.append(f"{GATE} claim '{cid}' has invalid evidence_grade {ev_grade!r}; expected A-D")

        rtype = c.get("result_type")
        if rtype not in RESULT_TYPES:
            errs.append(f"{GATE} claim '{cid}' has invalid result_type {rtype!r}; expected one of {list(RESULT_TYPES)}")

        vstatus = c.get("value_status")
        if vstatus not in VALUE_STATUSES:
            errs.append(f"{GATE} claim '{cid}' has invalid value_status {vstatus!r}; expected one of {list(VALUE_STATUSES)}")

        rdec = c.get("reviewer_decision")
        if rdec not in VALID_REVIEWER_DECISIONS:
            errs.append(f"{GATE} claim '{cid}' has invalid reviewer_decision {rdec!r}")

        val = c.get("value")
        wording = str(c.get("publishable_wording") or "")
        scope_label = c.get("scope_label")

        if vstatus == "proven_zero":
            if not isinstance(val, (int, float)) or isinstance(val, bool) or abs(float(val)) > 1e-12:
                errs.append(f"{GATE} claim '{cid}' has value_status='proven_zero' so value must be 0.0, got {val!r}")
        elif vstatus in MISSING_VALUE_STATUSES:
            if val is not None:
                errs.append(
                    f"{GATE} claim '{cid}' has value_status={vstatus!r} so numeric value is forbidden (must be null, got {val!r})"
                )
            if not isinstance(c.get("missing_reason"), str) or len(c["missing_reason"].strip()) < 10:
                errs.append(f"{GATE} claim '{cid}' ({vstatus}) requires a substantive missing_reason (>= 10 chars)")
            if not isinstance(c.get("next_test"), str) or len(c["next_test"].strip()) < 10:
                errs.append(f"{GATE} claim '{cid}' ({vstatus}) requires a substantive next_test (>= 10 chars)")
            gap_type = c.get("evidence_gap_type")
            if gap_type is not None:
                if gap_type not in EVIDENCE_GAP_TYPES:
                    errs.append(
                        f"{GATE} claim '{cid}' has invalid evidence_gap_type {gap_type!r}; "
                        f"expected one of {list(EVIDENCE_GAP_TYPES)}"
                    )
                else:
                    ex_log = c.get("exhaustion_log")
                    if not isinstance(ex_log, list) or not ex_log:
                        errs.append(
                            f"{GATE} claim '{cid}' ({gap_type}) requires a non-empty exhaustion_log listing "
                            "the specific public sources, registers, or datasets checked"
                        )
                    if gap_type == "available_uncollected":
                        barrier = str(c.get("access_barrier") or "").strip()
                        if len(barrier) < 15:
                            errs.append(
                                f"{GATE} claim '{cid}' has evidence_gap_type='available_uncollected' without a "
                                "documented access_barrier (>= 15 chars); collect publicly available evidence "
                                "rather than exiting early as unresolved"
                            )
                    elif gap_type == "amenable_to_bounds_or_switching":
                        sw = c.get("switching_or_bound_analysis")
                        if not isinstance(sw, (dict, str)) or (isinstance(sw, str) and len(sw.strip()) < 15) or (isinstance(sw, dict) and not sw):
                            errs.append(
                                f"{GATE} claim '{cid}' is marked amenable_to_bounds_or_switching and must include "
                                "a defensible switching_or_bound_analysis"
                            )
                    elif gap_type in ("genuinely_unavailable", "requires_original_empirical_analysis"):
                        sw = c.get("switching_or_bound_analysis")
                        why_no = str(c.get("why_no_switching_bound") or "").strip()
                        if not sw and len(why_no) < 15:
                            errs.append(
                                f"{GATE} claim '{cid}' ({gap_type}) must either provide switching_or_bound_analysis "
                                "or explain precisely in why_no_switching_bound (>= 15 chars) why no switching bound can be established"
                            )
        elif vstatus == "quantified":
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                errs.append(f"{GATE} claim '{cid}' has value_status='quantified' so value must be numeric, got {val!r}")

        if rtype == "qualitative_or_unresolved":
            if val is not None:
                errs.append(f"{GATE} claim '{cid}' (qualitative_or_unresolved) forbids numeric value (must be null)")
            if not isinstance(c.get("next_test"), str) or len(c["next_test"].strip()) < 10:
                errs.append(f"{GATE} claim '{cid}' (qualitative_or_unresolved) requires next_test")
        elif rtype == "measured_component":
            if not isinstance(scope_label, str) or len(scope_label.strip()) < 5:
                errs.append(f"{GATE} claim '{cid}' (measured_component) requires an explicit scope_label")
        elif rtype == "threshold_or_bound":
            if FORECAST_RE.search(wording):
                errs.append(
                    f"{GATE} claim '{cid}' (threshold_or_bound) must never be described as a forecast: {wording!r}"
                )
        elif rtype == "causal_estimate":
            if ev_class in ("descriptive", "unsupported"):
                errs.append(
                    f"{GATE} claim '{cid}' cannot have result_type='causal_estimate' with evidence_class={ev_class!r} "
                    "(descriptive statistics cannot establish causal proof)"
                )

        # R03: Period & cohort checks on individual claims
        if isinstance(c.get("period_cohort"), dict):
            errs.extend(check_period_cohort_compatibility([c]))

        # Case 4: Unsupported adverse effect excluded -> reject lower-bound wording
        opt = str(c.get("option") or "")
        excluded_adverse = excluded_adverse_by_opt.get(opt) or []
        claims_lower_bound = bool(c.get("is_lower_bound")) or bool(
            LOWER_BOUND_RE.search(wording) or (isinstance(scope_label, str) and LOWER_BOUND_RE.search(scope_label))
        )
        if claims_lower_bound and excluded_adverse:
            errs.append(
                f"{GATE} claim '{cid}' claims a lower bound for option '{opt}', but unsupported/missing adverse "
                f"channel(s) {excluded_adverse} are excluded; remove lower-bound wording and label as partial"
            )

        # Case 5: Valid foreign study applied to a different treatment -> require transfer review or conditional_model
        if ev_class == "transferred_causal" and rtype != "conditional_model":
            tr = c.get("transfer_review")
            if (
                not isinstance(tr, dict)
                or tr.get("reviewed") is not True
                or not isinstance(tr.get("setting_comparison"), str)
                or len(tr["setting_comparison"].strip()) < 15
                or not isinstance(tr.get("invariant_mechanism"), str)
                or len(tr["invariant_mechanism"].strip()) < 15
            ):
                errs.append(
                    f"{GATE} claim '{cid}' uses transferred_causal evidence with result_type={rtype!r} "
                    "without a completed transfer_review (setting_comparison + invariant_mechanism); "
                    "complete transfer_review or downgrade result_type to 'conditional_model'"
                )

        # Case 6a: Budget transfer counted as output requires reconciliation
        if c.get("is_budget_transfer_only") and outcome in OUTPUT_OUTCOMES:
            if not (
                c.get("reconciled") is True
                and isinstance(c.get("reconciliation_note"), str)
                and len(c["reconciliation_note"].strip()) >= 10
            ):
                errs.append(
                    f"{GATE} claim '{cid}' counts a budget transfer under output outcome '{outcome}' "
                    "without reconciliation (set reconciled=true with reconciliation_note or move to outcome='budget')"
                )

        # Case 6b: Duplicated / overlapping clause benefit requires reconciliation
        overlaps = c.get("overlaps_claim_ids") or []
        if overlaps:
            if not (
                c.get("reconciled") is True
                and isinstance(c.get("reconciliation_note"), str)
                and len(c["reconciliation_note"].strip()) >= 10
            ):
                errs.append(
                    f"{GATE} claim '{cid}' overlaps claim(s) {overlaps} without reconciliation "
                    "(set reconciled=true with reconciliation_note before publishing affected total)"
                )

        # Case 8: Temporary level gain repeated as permanent growth
        if outcome == "persistent_growth" and vstatus == "quantified":
            pge = c.get("persistent_growth_evidence")
            if (
                ev_class in ("descriptive", "unsupported")
                or not isinstance(pge, dict)
                or not all(
                    isinstance(pge.get(k), str) and len(pge[k].strip()) >= 10
                    for k in ("mechanism", "duration_evidence", "fade_out_alternative")
                )
            ):
                errs.append(
                    f"{GATE} claim '{cid}' quantifies persistent_growth without credible duration evidence "
                    "and fade-out alternative (withhold persistent-growth claim pending evidence)"
                )

        # Authoritative calculation check (claim_integrity.md §1):
        # A missing local results.json must NEVER silently disable validation of a quantified claim
        # when root is supplied or a calculation block is present.
        if vstatus == "quantified" and (isinstance(c.get("calculation"), dict) or root is not None):
            if results_inputs is None:
                if not ref_errs:
                    errs.append(
                        f"{GATE} claim '{cid}' is quantified but no resolvable local results.json or benchmark_ref "
                        "was supplied; quantified claims cannot skip calculation verification"
                    )
            else:
                errs.extend(_validate_claim_calculation(c, cid, results_inputs))
        elif results_inputs and (c.get("upstream_input_ids") or []):
            forbid_assump = rtype == "measured_component"
            errs.extend(
                check_derived_provenance_lineage(
                    results_inputs,
                    declared_inputs_used=[str(u) for u in c["upstream_input_ids"]],
                    label=f"claim[{cid}]",
                    forbid_assumptions=forbid_assump,
                )
            )

    if status == "verified_package":
        if data.get("preferred_option") == "unresolved":
            errs.append(
                f"{GATE} assessment_status='verified_package' is incompatible with preferred_option='unresolved'; "
                "use assessment_status='research_only' when no option can be verified"
            )
        if all(c.get("value_status") in MISSING_VALUE_STATUSES for c in claims if isinstance(c, dict)):
            errs.append(
                f"{GATE} assessment_status='verified_package' requires at least one verified quantified component; "
                "use assessment_status='research_only'"
            )

    return errs


def extract_neutral_claims_for_critic(claims_data: dict) -> dict:
    """
    Extract neutral empirical fields and calculation premises from `claims.json` for
    `critic_packet.json` digest. Strips author selection prose (`preferred_option`) while
    hashing benchmark_ref, evidence classes, values, calculation premises, and limitations
    so post-review edits to harms, exposures, or inputs invalidate stale critic verdicts.
    """
    neutral_claims: list[dict] = []
    for c in claims_data.get("claims") or []:
        if not isinstance(c, dict):
            continue
        neutral_claims.append(
            {
                "claim_id": c.get("claim_id"),
                "provision": c.get("provision"),
                "option": c.get("option"),
                "baseline": c.get("baseline"),
                "outcome": c.get("outcome"),
                "units": c.get("units"),
                "horizon": c.get("horizon"),
                "source_locators": c.get("source_locators"),
                "evidence_class": c.get("evidence_class"),
                "evidence_grade": c.get("evidence_grade"),
                "result_type": c.get("result_type"),
                "value_status": c.get("value_status"),
                "value": c.get("value"),
                "scope_label": c.get("scope_label"),
                "is_conditional": c.get("is_conditional"),
                "is_adverse_channel": c.get("is_adverse_channel"),
                "is_lower_bound": c.get("is_lower_bound"),
                "upstream_input_ids": c.get("upstream_input_ids"),
                "context_input_ids": c.get("context_input_ids"),
                "calculation": c.get("calculation"),
                "limitations": c.get("limitations"),
            }
        )
    return {
        "schema_version": claims_data.get("schema_version"),
        "regime": claims_data.get("regime"),
        "assessment_status": claims_data.get("assessment_status"),
        "benchmark_ref": claims_data.get("benchmark_ref"),
        "baseline": claims_data.get("baseline"),
        "claims": neutral_claims,
    }


def check_research_assessment(research_dir: Path, *, root: Path = ROOT) -> list[str]:
    """Validate a standalone `research/<x>/` assessment outside package discovery."""
    claims_path = research_dir / "claims.json"
    if not claims_path.exists():
        return [f"{GATE} Missing claims.json in {research_dir}"]
    try:
        claims_data = json.loads(claims_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"{GATE} Malformed JSON in {claims_path}: {exc}"]
    res_path = research_dir / "results.json"
    results_data = None
    if res_path.exists():
        try:
            results_data = json.loads(res_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            return [f"{GATE} Malformed JSON in {res_path}: {exc}"]
    opt_path = research_dir / "options.json"
    options_data = json.loads(opt_path.read_text(encoding="utf-8")) if opt_path.exists() else None
    return validate_claim_record(claims_data, results_data=results_data, options_data=options_data, root=root)
