"""
Research Claim Validation, Honest Missing-Evidence Handling & Provenance Lineage
================================================================================
Implements `.agents/skills/legislative-fiscal-reform/references/research/implementation.md` §§1-3:
  - Closed 6-string `evidence_class` enum (rejects letter codes A-F; preserves A-D `evidence_grade`).
  - Distinct `result_type` and `value_status` (`quantified`, `proven_zero`, `unknown`, `immaterial`,
    `unavailable`) so missing evidence never enters sums, ranks, percentiles, or displays as zero.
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

import json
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
ASSESSMENT_STATUSES = ("research_only", "verified_package")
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

LOWER_BOUND_RE = re.compile(r"\b(?:lower[- ]bound|floor\s+on\s+(?:net|all)|conservative\s+floor)\b", re.I)
FORECAST_RE = re.compile(r"\b(?:forecast|forecasts|forecasted|project|projects|projected|predict|predicts|predicted|expect|expects|expected\s+gain)\b", re.I)

GATE = "[Gate 22: research claims]"


def format_breakeven_share_pct(share: float | None) -> str:
    """Format a breakeven share fraction (e.g. 0.002) as a percentage (`0.2%`), never coercing None to 0."""
    if share is None:
        return "Unknown (unresolved)"
    return f"{float(share) * 100.0:.1f}%"


def summarize_claims_safely(claims: list[dict]) -> dict[str, Any]:
    """
    Aggregate claim statuses without ever coercing `unknown`/`immaterial`/`unavailable` to zero.
    Preserves `proven_zero` (0.0) separately from missing entries.
    """
    quantified_ids: list[str] = []
    proven_zero_ids: list[str] = []
    missing_ids: list[str] = []
    quantified_vals: list[float] = []

    for c in claims:
        cid = str(c.get("claim_id") or "?")
        vstatus = c.get("value_status")
        val = c.get("value")
        if vstatus in MISSING_VALUE_STATUSES or c.get("result_type") == "qualitative_or_unresolved":
            missing_ids.append(cid)
        elif vstatus == "proven_zero":
            proven_zero_ids.append(cid)
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                quantified_vals.append(float(val))
        elif vstatus == "quantified" and isinstance(val, (int, float)) and not isinstance(val, bool):
            quantified_ids.append(cid)
            quantified_vals.append(float(val))
        else:
            missing_ids.append(cid)

    return {
        "quantified_ids": quantified_ids,
        "proven_zero_ids": proven_zero_ids,
        "missing_ids": missing_ids,
        "quantified_sum_excluding_missing": round(sum(quantified_vals), 9) if quantified_vals else None,
        "has_unresolved_components": bool(missing_ids),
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
        # 1. Explicit `input_ids` declared on derived provenance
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
        # 2. Nested provenance dicts emitted by `derive()` (`inputs`) and `band_from_bounds()`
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


def validate_claim_record(
    data: dict,
    *,
    results_data: dict | None = None,
    options_data: dict | None = None,
) -> list[str]:
    """Validate a versioned `claims.json` record against `implementation.md` §§1-3 rules."""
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

    seen_ids: set[str] = set()
    # Track unsupported/missing adverse channels by (option, outcome) for lower-bound enforcement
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

    results_inputs = (results_data or {}).get("inputs") if isinstance(results_data, dict) else None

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

        # Value status rules: proven_zero vs missing vs quantified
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
        elif vstatus == "quantified":
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                errs.append(f"{GATE} claim '{cid}' has value_status='quantified' so value must be numeric, got {val!r}")

        # Result-type specific rules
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
            if not (c.get("reconciled") is True and isinstance(c.get("reconciliation_note"), str) and len(c["reconciliation_note"].strip()) >= 10):
                errs.append(
                    f"{GATE} claim '{cid}' counts a budget transfer under output outcome '{outcome}' "
                    "without reconciliation (set reconciled=true with reconciliation_note or move to outcome='budget')"
                )

        # Case 6b: Duplicated / overlapping clause benefit requires reconciliation
        overlaps = c.get("overlaps_claim_ids") or []
        if overlaps:
            if not (c.get("reconciled") is True and isinstance(c.get("reconciliation_note"), str) and len(c["reconciliation_note"].strip()) >= 10):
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
                or not all(isinstance(pge.get(k), str) and len(pge[k].strip()) >= 10 for k in ("mechanism", "duration_evidence", "fade_out_alternative"))
            ):
                errs.append(
                    f"{GATE} claim '{cid}' quantifies persistent_growth without credible duration evidence "
                    "and fade-out alternative (withhold persistent-growth claim pending evidence)"
                )

        # Lineage check against results.json inputs when available
        up_ids = c.get("upstream_input_ids") or []
        if results_inputs and up_ids:
            forbid_assump = rtype == "measured_component"
            errs.extend(
                check_derived_provenance_lineage(
                    results_inputs,
                    declared_inputs_used=[str(u) for u in up_ids],
                    label=f"claim[{cid}]",
                    forbid_assumptions=forbid_assump,
                )
            )

    # Distinct status check: verified_package cannot have unresolved preferred_option or pending/unresolved claims with no package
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
    Extract neutral empirical fields from `claims.json` for `critic_packet.json` digest.
    Deliberately strips author selection prose (`preferred_option`) while hashing evidence
    classes, values, result types, source locators, and limitations so post-review evidence edits
    invalidate stale critic verdicts.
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
                "upstream_input_ids": c.get("upstream_input_ids"),
                "limitations": c.get("limitations"),
            }
        )
    return {
        "schema_version": claims_data.get("schema_version"),
        "regime": claims_data.get("regime"),
        "assessment_status": claims_data.get("assessment_status"),
        "baseline": claims_data.get("baseline"),
        "claims": neutral_claims,
    }


def check_research_assessment(research_dir: Path, *, root: Path = ROOT) -> list[str]:
    """Validate a standalone `research/<x>/` assessment outside package discovery."""
    claims_path = research_dir / "claims.json"
    if not claims_path.exists():
        return [f"{GATE} Missing claims.json in {research_dir}"]
    claims_data = json.loads(claims_path.read_text(encoding="utf-8"))
    res_path = research_dir / "results.json"
    results_data = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else None
    opt_path = research_dir / "options.json"
    options_data = json.loads(opt_path.read_text(encoding="utf-8")) if opt_path.exists() else None
    return validate_claim_record(claims_data, results_data=results_data, options_data=options_data)
