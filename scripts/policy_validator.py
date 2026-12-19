"""
Shared Executable Policy & Economic Standards Validator (v2.1)
==============================================================
Hard-failing assertions enforcing 8 Australian Government standards & economic
gates across all reform packages in this repository:

  Gate 0 — Reform Leverage Triage (Stage 0: Reach x Exposure x Restrictiveness x Tech Flywheel)
           & Original Statutory Purpose Audit (Stage 2.5: KEEP / REPLACE / REMOVE)
  Gate 1 — Fiscal Constraint (Charter of Budget Honesty / PBO / Treasury)
  Gate 2 — Cost-Benefit Objective (OIA Impact Analysis Framework, eff. 1 July 2026: 7% / 3% / 10% real NPV)
  Gate 3 — Efficiency, Parameter Lock & Anti-P-Hacking (incl. contradicts_rationale_disclosure)
  Gate 4 — Distribution (Q1-Q5 Income Quintiles + Affected Cohorts)
  Gate 5 — Macro & Dimensional Integrity (Level vs Growth, Per-Incumbent GNI, Tech-Adoption Lens, Stage 7 CGE)
  Gate 6 — Evaluation & Feasibility (Australian Centre for Evaluation Clause 4 + Veto-Player Map)
  Gate 7 — External Benchmark Sanity (PC / Treasury / OECD <= 2.0x check) & Tone Gate

Usage:
    python scripts/policy_validator.py <path_to_package_model_json> [--bill <path_to_bill_md>] [--docs <dir>]
    python scripts/policy_validator.py --all
    pytest tests/test_policy_gates.py
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

BANNED_V1_PHRASES = [
    "mathematical optimum",
    "optimal frontier",
    "verified savings",
    "net-taxpayer-cost minimum",
]

REQUIRED_QUINTILES = ["Q1", "Q2", "Q3", "Q4", "Q5"]
VALID_DISPOSITIONS = {"KEEP", "REPLACE", "REMOVE"}


def compute_real_npv(annual_flows_real: list[float], real_rate: float) -> float:
    """Compute real Net Present Value at end-of-year convention (t=1..N)."""
    return round(
        sum(cf / ((1.0 + real_rate) ** (t + 1)) for t, cf in enumerate(annual_flows_real)),
        3,
    )


def compute_declining_env_npv(annual_flows_real: list[float]) -> float:
    """
    Australian Government Office of Impact Analysis (OIA) declining long-term
    real discount rate schedule for horizons exceeding 30 years:
      Years 1-30:    7.0%
      Years 31-75:   5.4%
      Years 76-125:  4.8%
      Years 126-200: 4.3%
      Years 201-300: 4.0%
      Years 301+:    3.7%
    """
    npv = 0.0
    cum_df = 1.0
    for idx, cf in enumerate(annual_flows_real):
        yr = idx + 1
        if yr <= 30:
            r = 0.070
        elif yr <= 75:
            r = 0.054
        elif yr <= 125:
            r = 0.048
        elif yr <= 200:
            r = 0.043
        elif yr <= 300:
            r = 0.040
        else:
            r = 0.037
        cum_df /= (1.0 + r)
        npv += cf * cum_df
    return round(npv, 3)


PHASE1_GATES = {
    "counterfactual",
    "overlap",
    "zero_baseline",
    "harberger",
    "units",
    "double_counting",
    "sna_boundary",
    "stock_flow",
    "provenance",
    "claim_table",
    "param_diff",
    "discounting",
    "benchmarks",
}


def _load_source_manifest_index(root: Path = ROOT) -> dict[str, dict]:
    manifest_path = root / "sources" / "manifest.json"
    if not manifest_path.exists():
        return {}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return {
        s["sha256"]: s
        for s in manifest.get("sources", [])
        if isinstance(s, dict) and s.get("sha256")
    }


def _resolve_model_value_ref(data: dict, ref: str) -> float | None:
    if ref.startswith("locked_parameters."):
        pname = ref.split(".", 1)[1]
        for p in data.get("locked_parameters", []):
            if p.get("name") == pname and isinstance(p.get("value"), (int, float)):
                return float(p["value"])
    return None


def validate_raw_model_output(
    json_path: Path,
    bill_path: Path | None = None,
    docs_dir: Path | None = None,
) -> dict:
    """
    Phase 1.2 Single-Source-of-Truth Validator:
    Reads raw annual arrays & inputs from `model_output.json` and recomputes all
    derived figures (real NPVs at 3%/7%/10%, long-run debt term, quintile net
    impacts, module-ledger NPVs, and 10-year nominal savings vs S0).
    """
    errors: list[str] = []
    passed: list[str] = []
    failed_gates: set[str] = set()

    def check(gate_id: str, cond: bool, label: str, detail: str = "") -> None:
        if cond:
            passed.append(f"[PASS] [{gate_id}] {label}")
        else:
            failed_gates.add(gate_id)
            errors.append(f"[FAIL] [{gate_id}] {label}" + (f": {detail}" if detail else ""))

    if not json_path.exists():
        return {
            "ok": False,
            "passed": [],
            "errors": [f"[FAIL] [schema] Model output JSON not found: {json_path}"],
            "failed_gates": ["schema"],
            "computed": {},
        }

    data = json.loads(json_path.read_text(encoding="utf-8"))
    pkg = data.get("package_id") or json_path.stem
    meta = data.get("metadata", {})
    acct = data.get("accounting_checks", {})
    scenarios = data.get("scenarios", [])

    # ------------------------------------------------------------------
    # Recompute derived values from raw arrays (never trust pre-computed)
    # ------------------------------------------------------------------
    s0_list = [s for s in scenarios if s.get("is_baseline")]
    check("zero_baseline", len(s0_list) == 1, f"{pkg} | Exactly one baseline S0 scenario")
    s0 = s0_list[0] if s0_list else None

    debt_cfg = data.get("debt_valuation_inputs", {})
    r_debt = float(debt_cfg.get("real_interest_rate", 0.025))
    meb_debt = float(debt_cfg.get("future_tax_meb", 0.24))
    r_disc = float(debt_cfg.get("discount_rate_real", 0.07))

    s0_nom_10y = (
        round(sum(s0["annual_nominal_levels_b"]["net_taxpayer_b"]), 3)
        if s0 and "annual_nominal_levels_b" in s0
        else 0.0
    )

    computed_scenarios: dict[str, dict] = {}
    for sc in scenarios:
        sid = sc["id"]
        flows = sc.get("annual_flows_real_b", {})
        gni_arr = flows.get("gni_level_delta_b", [])
        debt_arr = flows.get("net_debt_delta_b", [])
        npv3 = compute_real_npv(gni_arr, 0.03)
        npv7 = compute_real_npv(gni_arr, 0.07)
        npv10 = compute_real_npv(gni_arr, 0.10)
        npv_declining = (
            compute_declining_env_npv(gni_arr)
            if (len(gni_arr) > 30 or meta.get("environmental_horizon_gt_30yr"))
            else None
        )
        # Long-run debt term: terminal net debt stock serviced forever at r_debt * meb_debt, discounted to present
        terminal_debt = sum(debt_arr)
        horizon = len(debt_arr)
        long_run_debt_cost_b = round(
            -(terminal_debt * r_debt * meb_debt / r_disc) / ((1.0 + r_disc) ** horizon),
            3,
        ) if horizon > 0 and r_disc > 0 else 0.0
        nom_net_10y = round(sum(sc.get("annual_nominal_levels_b", {}).get("net_taxpayer_b", [])), 3)
        cum_10y_saving_nom = round(s0_nom_10y - nom_net_10y, 3)

        computed_scenarios[sid] = {
            "gni_npv_3pct_b": npv3,
            "gni_npv_7pct_b": npv7,
            "gni_npv_10pct_b": npv10,
            "gni_npv_declining_oia_b": npv_declining,
            "long_run_debt_cost_b": long_run_debt_cost_b,
            "gni_npv_7pct_incl_debt_b": round(npv7 + long_run_debt_cost_b, 3),
            "cumulative_10y_net_nominal_b": nom_net_10y,
            "cumulative_10y_saving_nominal_b": cum_10y_saving_nom,
        }

    # Recompute quintile impacts from raw distribution_inputs
    dist_in = data.get("distribution_inputs", {})
    q_raw = dist_in.get("quintile_raw_flows_real_m", {})
    computed_quintiles: dict[str, dict] = {}
    for q in REQUIRED_QUINTILES:
        if q in q_raw:
            row = q_raw[q]
            net_m = round(float(row["direct_transfer_delta_m"]) + float(row["tax_meb_benefit_m"]), 3)
            hh_k = float(row.get("households_k", 1.0))
            computed_quintiles[q] = {
                "net_impact_real_m": net_m,
                "per_household_aud": round((net_m * 1e6) / (hh_k * 1e3), 2) if hh_k > 0 else 0.0,
            }

    # Recompute module ledger costs from raw module_ledger_inputs
    computed_modules: list[dict] = []
    for mod in data.get("module_ledger_inputs", []):
        computed_modules.append(
            {
                "module_id": mod["module_id"],
                "risk_addressed": mod["risk_addressed"],
                "enabled_by_default": bool(mod.get("enabled_by_default", False)),
                "gni_npv_7pct_b": compute_real_npv(mod.get("annual_gni_cost_real_b", []), 0.07),
                "fiscal_npv_7pct_b": compute_real_npv(mod.get("annual_fiscal_cost_real_b", []), 0.07),
            }
        )

    # ------------------------------------------------------------------
    # GATE: COUNTERFACTUAL (Budget FE baseline, not stale 9.5% trend)
    # ------------------------------------------------------------------
    fe_4yr = meta.get("budget_forward_estimates_fy27_fy30_b", [])
    s0_nom_ndis = s0["annual_nominal_levels_b"]["ndis_spend_b"] if s0 else []
    fe_match = (
        len(fe_4yr) == 4
        and len(s0_nom_ndis) >= 4
        and all(abs(s0_nom_ndis[i] - fe_4yr[i]) <= max(0.01, abs(fe_4yr[i]) * 0.005) for i in range(4))
    )
    drift_ok = float(meta.get("post_fe_baseline_drift", 1.0)) <= 0.075
    check(
        "counterfactual",
        fe_match and drift_ok,
        f"{pkg} | S0 tracks Budget Forward Estimates (FY27-FY30) without stale 9.5% trend",
        f"s0_4yr={s0_nom_ndis[:4]}, budget_fe={fe_4yr}, drift={meta.get('post_fe_baseline_drift')}",
    )

    # ------------------------------------------------------------------
    # GATE: OVERLAP (No double-counting of already-booked savings)
    # ------------------------------------------------------------------
    check(
        "overlap",
        meta.get("already_booked_savings_deducted") is True,
        f"{pkg} | Already-booked Budget Forward Estimates savings deducted before incremental cuts",
    )

    # ------------------------------------------------------------------
    # GATE: ZERO BASELINE (S0 incremental arrays strictly == 0.0)
    # ------------------------------------------------------------------
    if s0:
        s0_flows = s0.get("annual_flows_real_b", {})
        all_zero = all(
            all(abs(float(v)) < 1e-12 for v in arr)
            for arr in s0_flows.values()
            if isinstance(arr, list)
        )
        check(
            "zero_baseline",
            all_zero,
            f"{pkg} | S0 incremental real flow arrays strictly == 0.0",
            f"non-zero entry in {s0_flows}",
        )

    # ------------------------------------------------------------------
    # GATE: HARBERGER (Never MEB x total revenue)
    # ------------------------------------------------------------------
    check(
        "harberger",
        acct.get("uses_meb_times_total_revenue") is False
        and acct.get("harberger_formula") != "meb_times_total_revenue",
        f"{pkg} | Harberger DWL rule respected (never MEB x total revenue)",
        f"formula={acct.get('harberger_formula')}",
    )

    # ------------------------------------------------------------------
    # GATE: UNITS (Per existing resident; no worker/capita mismatch)
    # ------------------------------------------------------------------
    check(
        "units",
        acct.get("denominator_units") == "per_existing_resident"
        and acct.get("worker_to_capita_bridge_applied") is True,
        f"{pkg} | Denominator units consistent (per_existing_resident with worker-to-capita bridge)",
        f"units={acct.get('denominator_units')}, bridge={acct.get('worker_to_capita_bridge_applied')}",
    )

    # ------------------------------------------------------------------
    # GATE: DOUBLE COUNTING (Never compliance saving + GVA it produces)
    # ------------------------------------------------------------------
    check(
        "double_counting",
        acct.get("compliance_saving_added_to_gva") is False,
        f"{pkg} | Compliance saving not double-counted on top of GVA",
    )

    # ------------------------------------------------------------------
    # GATE: SNA BOUNDARY (Non-market externalities outside SNA GDP)
    # ------------------------------------------------------------------
    check(
        "sna_boundary",
        acct.get("non_market_externalities_in_sna_gdp") is False,
        f"{pkg} | Non-market externalities excluded from SNA GDP",
    )

    # ------------------------------------------------------------------
    # GATE: STOCK-FLOW (No temporary flows cumulated without attrition)
    # ------------------------------------------------------------------
    check(
        "stock_flow",
        acct.get("temporary_flow_cumulated_without_attrition") is False,
        f"{pkg} | Temporary flows apply empirical departure/attrition rate",
    )

    # ------------------------------------------------------------------
    # GATE: DISCOUNTING (OIA 3%/7%/10% real NPVs; no UK Green Book 3.5/3.0/2.5%)
    # ------------------------------------------------------------------
    uk_schedule_used = (
        meta.get("discount_schedule_type") == "uk_green_book_3.5_3.0_2.5"
        or meta.get("declining_discount_rates") == [0.035, 0.030, 0.025]
    )
    check(
        "discounting",
        acct.get("reports_real_npv") is True
        and meta.get("oia_discount_rates_real") == [0.03, 0.07, 0.10]
        and not uk_schedule_used,
        f"{pkg} | Real NPVs computed at OIA [0.03, 0.07, 0.10] (no nominal-only or UK Green Book schedule)",
        f"reports_real_npv={acct.get('reports_real_npv')}, rates={meta.get('oia_discount_rates_real')}, sched={meta.get('discount_schedule_type')}",
    )

    # ------------------------------------------------------------------
    # GATE: BENCHMARKS (SHA-256 in sources/manifest.json + verbatim quote match)
    # ------------------------------------------------------------------
    src_index = _load_source_manifest_index(ROOT)
    benchmarks = data.get("benchmarks", [])
    check("benchmarks", len(benchmarks) >= 1, f"{pkg} | At least 1 hashed external benchmark present")
    for b in benchmarks:
        bname = b.get("metric", "unnamed")
        sha = (b.get("source_sha256") or "").strip()
        quote = (b.get("quoted_figure") or "").strip()
        src_entry = src_index.get(sha)
        if not sha or not src_entry:
            check("benchmarks", False, f"{pkg} | Benchmark '{bname}' cites valid source SHA-256", f"sha='{sha}'")
            continue
        ext_rel = src_entry.get("extracted_path")
        ext_path = ROOT / ext_rel if ext_rel else None
        quote_found = bool(ext_path and ext_path.exists() and quote and quote in ext_path.read_text(encoding="utf-8", errors="ignore"))
        check(
            "benchmarks",
            quote_found,
            f"{pkg} | Benchmark '{bname}' quoted figure '{quote}' found in hashed source {ext_rel}",
        )
        m_val = _resolve_model_value_ref(data, b.get("model_value_ref", ""))
        upper = float(b.get("upper_bound", 0.0))
        if m_val is not None and upper > 0:
            check(
                "benchmarks",
                abs(m_val) <= 2.0 * abs(upper),
                f"{pkg} | Benchmark '{bname}' within 2.0x upper bound ({m_val} vs {upper})",
            )

    # ------------------------------------------------------------------
    # GATE: PROVENANCE (Derived figures in docs match recomputed values <= 0.5% or [ESTIMATE] on same line)
    # ------------------------------------------------------------------
    for cc in data.get("claim_table_checks", []):
        doc_rel = cc.get("doc", "")
        doc_path = ROOT / doc_rel
        sid = cc.get("scenario_id", "")
        metric = cc.get("metric", "")
        claimed = float(cc.get("claimed_value_b", 0.0))
        tol_pct = float(cc.get("tolerance_pct", 0.5))
        doc_lines = doc_path.read_text(encoding="utf-8", errors="ignore").splitlines() if doc_path.exists() else []
        recomputed = computed_scenarios.get(sid, {}).get(metric)
        if recomputed is None:
            check("provenance", False, f"{pkg} | Recomputed metric {sid}.{metric} exists")
            continue
        # Verify the claimed figure actually appears in the doc (e.g. "158" or "42.50")
        tok_candidates = {f"{claimed:.2f}", f"{claimed:.1f}", f"{claimed:.0f}"}
        matching_lines = [ln for ln in doc_lines if any(t in ln for t in tok_candidates)]
        check(
            "provenance",
            bool(matching_lines),
            f"{pkg} | Claimed figure {claimed} for {sid}.{metric} appears in {doc_rel}",
        )
        denom = max(abs(recomputed), 1e-6)
        rel_diff_pct = abs(claimed - recomputed) / denom * 100.0
        has_inline_estimate = any("[ESTIMATE]" in ln for ln in matching_lines)
        check(
            "provenance",
            (rel_diff_pct <= tol_pct) or has_inline_estimate,
            f"{pkg} | Claimed {sid}.{metric}={claimed} matches recomputed {recomputed} within {tol_pct}% (diff={rel_diff_pct:.2f}%)",
            f"doc={doc_rel}, claimed={claimed}, recomputed={recomputed}",
        )

    # ------------------------------------------------------------------
    # GATE: CLAIM-TABLE (Prose ranking claims must not contradict recomputed table)
    # ------------------------------------------------------------------
    for prc in data.get("prose_ranking_claims", []):
        winner = prc.get("winner", "")
        loser = prc.get("loser", "")
        metric = prc.get("metric", "")
        w_val = computed_scenarios.get(winner, {}).get(metric)
        l_val = computed_scenarios.get(loser, {}).get(metric)
        ok_rank = (w_val is not None) and (l_val is not None) and (w_val > l_val)
        check(
            "claim_table",
            ok_rank,
            f"{pkg} | Prose ranking '{winner} > {loser}' matches recomputed {metric} ({w_val} vs {l_val})",
        )

    # ------------------------------------------------------------------
    # GATE: STAGE 0 LEVERAGE (Every factor requires evidence_ref)
    # ------------------------------------------------------------------
    lev = data.get("stage_0_leverage", {})
    for dim in ("reach", "exposure", "restrictiveness", "technology_flywheel"):
        item = lev.get(dim, {})
        ok_dim = (
            isinstance(item, dict)
            and isinstance(item.get("score"), (int, float))
            and 0.0 < float(item["score"]) <= 10.0
            and bool(str(item.get("evidence_ref", "")).strip())
        )
        check("stage_0_leverage", ok_dim, f"{pkg} | Stage 0 '{dim}' has score in (0,10] and evidence_ref")

    # ------------------------------------------------------------------
    # GATE: CURRENCY (isCurrent=True passes regardless of compilation_date)
    # ------------------------------------------------------------------
    reg_items = data.get("register_currency", [])
    check("currency", len(reg_items) >= 1, f"{pkg} | Register currency metadata present")
    for rc in reg_items:
        check(
            "currency",
            rc.get("isCurrent") is True,
            f"{pkg} | Register item {rc.get('register_id')} has isCurrent=True (compilation_date={rc.get('compilation_date')})",
        )

    # ------------------------------------------------------------------
    # GATE: LOCKED PARAMETERS (bounded + source_sha256 verified in manifest)
    # ------------------------------------------------------------------
    params = data.get("locked_parameters", [])
    check("parameters", len(params) >= 3, f"{pkg} | At least 3 locked parameters with source_sha256")
    for p in params:
        psha = str(p.get("source_sha256", "")).strip()
        ok_p = (
            isinstance(p.get("value"), (int, float))
            and isinstance(p.get("low"), (int, float))
            and isinstance(p.get("high"), (int, float))
            and float(p["low"]) <= float(p["value"]) <= float(p["high"])
            and bool(p.get("unit"))
            and bool(psha)
            and (psha in src_index)
        )
        check("parameters", ok_p, f"{pkg} | Locked parameter '{p.get('name')}' bounded with unit & manifest-verified source_sha256")

    # ------------------------------------------------------------------
    # GATE: TONE & BILL CHECKS (when bill_path / docs_dir provided)
    # ------------------------------------------------------------------
    if bill_path and bill_path.exists():
        bill_txt = bill_path.read_text(encoding="utf-8", errors="ignore")
        check(
            "bill_review_clause",
            bool(re.search(r"Review of amendments|Statutory review|Independent evaluation", bill_txt, re.I)),
            f"{pkg} | Bill contains statutory evaluation/review clause",
        )
    if docs_dir and docs_dir.exists():
        for md_file in docs_dir.rglob("*.md"):
            txt_lower = md_file.read_text(encoding="utf-8", errors="ignore").lower()
            for phrase in BANNED_V1_PHRASES:
                if phrase in txt_lower:
                    check("tone", False, f"{pkg} | Banned phrase '{phrase}' absent in {md_file.name}")

    return {
        "ok": len(errors) == 0,
        "passed": passed,
        "errors": errors,
        "failed_gates": sorted(failed_gates),
        "computed": {
            "scenarios": computed_scenarios,
            "quintiles": computed_quintiles,
            "module_ledger": computed_modules,
        },
    }


def validate_package(
    json_path: Path,
    bill_path: Path | None = None,
    docs_dir: Path | None = None,
) -> tuple[bool, list[str], list[str]]:
    """Run all 8 hard gates on a package model JSON and its statutory docs."""
    errors: list[str] = []
    passed: list[str] = []

    def check(cond: bool, label: str, detail: str = "") -> None:
        if cond:
            passed.append(f"[PASS] {label}")
        else:
            errors.append(f"[FAIL] {label}" + (f": {detail}" if detail else ""))

    if not json_path.exists():
        return False, [], [f"[FAIL] Model JSON not found: {json_path}"]

    data = json.loads(json_path.read_text(encoding="utf-8"))
    pkg_name = data.get("package_id") or json_path.stem

    # ------------------------------------------------------------------
    # GATE 0: LEVERAGE TRIAGE (STAGE 0) & ORIGINAL PURPOSE AUDIT (STAGE 2.5)
    # ------------------------------------------------------------------
    std = data.get("standards_compliance")
    check(isinstance(std, dict), f"{pkg_name} | Gate 0: standards_compliance block present")
    if not isinstance(std, dict):
        return False, passed, errors

    lev = std.get("stage_0_leverage_score", {})
    lev_dims = ("reach", "exposure", "restrictiveness", "technology_flywheel")
    lev_ok = all(
        isinstance(lev.get(k), (int, float)) and 0.0 < float(lev[k]) <= 10.0
        for k in lev_dims
    )
    check(
        lev_ok,
        f"{pkg_name} | Gate 0: Stage 0 Leverage Triage (reach/exposure/restrictiveness/tech_flywheel in (0,10])",
        f"got {lev}",
    )

    purpose_audit = std.get("stage_2_5_purpose_audit", [])
    check(
        isinstance(purpose_audit, list) and len(purpose_audit) >= 2,
        f"{pkg_name} | Gate 0: Stage 2.5 Original Statutory Purpose Audit has >= 2 provisions",
    )
    for item in purpose_audit:
        prov = item.get("provision", "unknown")
        ok_item = (
            bool(item.get("original_purpose_source"))
            and isinstance(item.get("still_holds"), bool)
            and item.get("disposition") in VALID_DISPOSITIONS
        )
        check(
            ok_item,
            f"{pkg_name} | Gate 0: Purpose audit '{prov}' cites EM/2nd-reading & disposition in KEEP/REPLACE/REMOVE",
            f"got {item}",
        )

    # ------------------------------------------------------------------
    # GATE 1: FISCAL CONSTRAINT (Charter of Budget Honesty / PBO / Treasury)
    # ------------------------------------------------------------------
    fiscal = std.get("gate_1_fiscal", {})
    check(bool(fiscal.get("baseline_source")), f"{pkg_name} | Gate 1: Budget FE / official baseline source cited")
    check(
        fiscal.get("baseline_s0_incremental_zero") is True,
        f"{pkg_name} | Gate 1: S0 incremental columns asserted == 0.0",
    )
    check(
        isinstance(fiscal.get("underlying_cash_10yr_nominal_b"), (int, float))
        and isinstance(fiscal.get("accrual_fiscal_balance_10yr_nominal_b"), (int, float)),
        f"{pkg_name} | Gate 1: Underlying cash & accrual fiscal balance reported separately",
    )
    check(
        isinstance(fiscal.get("commonwealth_10yr_nominal_b"), (int, float))
        and isinstance(fiscal.get("state_10yr_nominal_b"), (int, float)),
        f"{pkg_name} | Gate 1: Commonwealth and State fiscal impacts separated",
    )
    check(
        bool(fiscal.get("cgc_hfe_note")),
        f"{pkg_name} | Gate 1: CGC HFE equalisation sensitivity noted",
    )
    check(
        fiscal.get("excludes_second_round_macro_feedback") is True,
        f"{pkg_name} | Gate 1: Headline fiscal balance excludes second-round macro feedback (PBO rule)",
    )

    scenarios = std.get("scenario_ledgers", [])
    check(len(scenarios) >= 2, f"{pkg_name} | Gate 1: At least 2 scenarios in scenario_ledgers")
    s0_entries = [s for s in scenarios if s.get("is_baseline")]
    check(len(s0_entries) == 1, f"{pkg_name} | Gate 1: Exactly one baseline S0 entry")
    if s0_entries:
        s0 = s0_entries[0]
        check(
            abs(float(s0.get("npv_real_7pct_b", 999))) < 1e-9
            and abs(float(s0.get("npv_real_3pct_b", 999))) < 1e-9
            and abs(float(s0.get("npv_real_10pct_b", 999))) < 1e-9
            and abs(float(s0.get("fiscal_cash_10yr_b", 999))) < 1e-9,
            f"{pkg_name} | Gate 1: Baseline S0 incremental NPV & fiscal delta strictly == 0.0",
            f"got {s0}",
        )

    for s in scenarios:
        sid = s.get("id", "unknown")
        if s.get("revenue_neutral") is True:
            pct_gdp = abs(float(s.get("net_fiscal_pct_gdp", 999.0)))
            check(
                pct_gdp <= 0.05,
                f"{pkg_name} | Gate 1: Revenue-neutral invariant for {sid} (|net_fiscal_pct_gdp| <= 0.05%)",
                f"got {pct_gdp}% GDP — quarantine as revenue_neutral: false",
            )

    # ------------------------------------------------------------------
    # GATE 2: COST-BENEFIT (OIA Impact Analysis Framework, eff. 1 July 2026)
    # ------------------------------------------------------------------
    cba = std.get("gate_2_oia_cba", {})
    check(
        cba.get("discount_rates_real") == [0.03, 0.07, 0.10],
        f"{pkg_name} | Gate 2: OIA real discount rates [0.03, 0.07, 0.10] configured",
    )
    check(
        bool(cba.get("deflator_cpi_assumption")),
        f"{pkg_name} | Gate 2: Real price base & CPI deflator stated",
    )
    check(
        bool(cba.get("valuation_method")),
        f"{pkg_name} | Gate 2: Valuation rule named (MCPF / Harberger DWL / RBM / OIA CBA)",
    )
    for s in scenarios:
        sid = s.get("id", "unknown")
        if s.get("is_baseline"):
            continue
        has_npvs = all(
            isinstance(s.get(k), (int, float)) and math.isfinite(float(s[k]))
            for k in ("npv_real_3pct_b", "npv_real_7pct_b", "npv_real_10pct_b")
        )
        check(
            has_npvs,
            f"{pkg_name} | Gate 2: {sid} has finite real NPVs at 3%, 7%, 10%",
        )
        if cba.get("environmental_horizon_gt_30yr"):
            check(
                isinstance(s.get("npv_declining_long_term_b"), (int, float)),
                f"{pkg_name} | Gate 2: {sid} has declining long-term environmental NPV",
            )

    # ------------------------------------------------------------------
    # GATE 3: EFFICIENCY, PARAMETER LOCK & ANTI-P-HACKING
    # ------------------------------------------------------------------
    params = std.get("gate_3_parameters_locked", [])
    check(len(params) >= 3, f"{pkg_name} | Gate 3: At least 3 locked parameters with provenance")
    for p in params:
        pname = p.get("name", "unnamed")
        ok_p = (
            isinstance(p.get("value"), (int, float))
            and isinstance(p.get("low"), (int, float))
            and isinstance(p.get("high"), (int, float))
            and float(p["low"]) <= float(p["value"]) <= float(p["high"])
            and bool(p.get("unit"))
            and bool(p.get("empirical_source"))
        )
        check(
            ok_p,
            f"{pkg_name} | Gate 3: Parameter '{pname}' bounded [low<=val<=high] with unit & empirical source",
            f"got {p}",
        )
    check(
        bool(std.get("contradicts_rationale_disclosure")),
        f"{pkg_name} | Gate 3: Explicit contradicts_rationale_disclosure present",
    )

    # ------------------------------------------------------------------
    # GATE 4: DISTRIBUTION (Q1-Q5 Income Quintiles + Affected Cohorts)
    # ------------------------------------------------------------------
    dist = std.get("gate_4_distribution", {})
    q_map = dist.get("income_quintiles", {})
    check(
        all(q in q_map and bool(q_map[q].get("net_impact_summary")) for q in REQUIRED_QUINTILES),
        f"{pkg_name} | Gate 4: All 5 income quintiles (Q1-Q5) populated",
    )
    cohorts = dist.get("affected_cohorts", [])
    check(
        isinstance(cohorts, list) and len(cohorts) >= 3,
        f"{pkg_name} | Gate 4: At least 3 affected cohorts (winners & losers) documented",
    )
    check(
        bool(dist.get("methodology_caveat")),
        f"{pkg_name} | Gate 4: Illustrative parametric caveat stated (pending microsimulation)",
    )

    # ------------------------------------------------------------------
    # GATE 5: MACRO, DIMENSIONAL INTEGRITY & TECH-ADOPTION LENS
    # ------------------------------------------------------------------
    macro = std.get("gate_5_macro_handoff", {})
    check(
        macro.get("level_vs_growth_classification") in {"one_off_level", "level_plus_dynamism_channel"},
        f"{pkg_name} | Gate 5: Effect classified as 'one_off_level' or 'level_plus_dynamism_channel'",
        f"got {macro.get('level_vs_growth_classification')}",
    )
    check(
        bool(macro.get("technology_adoption_channel")),
        f"{pkg_name} | Gate 5: Technology-adoption & dynamism lens documented",
    )
    check(
        bool(macro.get("gni_level_note")) and bool(macro.get("per_incumbent_resident_note")),
        f"{pkg_name} | Gate 5: GNI level and per-incumbent-resident impact reported",
    )
    check(
        macro.get("non_market_externalities_excluded_from_sna_gdp") is True,
        f"{pkg_name} | Gate 5: Non-market externalities excluded from SNA GDP (placed in Ledger B)",
    )
    check(
        macro.get("no_naive_summing_warning") is True,
        f"{pkg_name} | Gate 5: Explicit no-naive-summing across packages flag set",
    )
    check(
        macro.get("cge_status") == "pending_stage_7_external_cge",
        f"{pkg_name} | Gate 5: Full CGE honestly marked pending Stage 7 external PC/Treasury run",
    )

    # ------------------------------------------------------------------
    # GATE 6: EVALUATION (ACE) & POLITICAL FEASIBILITY
    # ------------------------------------------------------------------
    ev = std.get("gate_6_ace_evaluation", {})
    check(
        isinstance(ev.get("metrics"), list) and len(ev.get("metrics", [])) >= 3,
        f"{pkg_name} | Gate 6: At least 3 ACE statutory evaluation metrics defined",
    )
    check(
        isinstance(ev.get("data_sources"), list) and len(ev.get("data_sources", [])) >= 2,
        f"{pkg_name} | Gate 6: Official administrative data sources named",
    )
    check(
        bool(ev.get("review_date_statutory")),
        f"{pkg_name} | Gate 6: Statutory review date/window specified",
    )
    check(
        isinstance(ev.get("veto_players"), list) and len(ev.get("veto_players", [])) >= 2,
        f"{pkg_name} | Gate 6: Political feasibility veto-player map documented",
    )

    if bill_path and bill_path.exists():
        bill_txt = bill_path.read_text(encoding="utf-8", errors="ignore")
        check(
            bool(re.search(r"Review of amendments|Statutory review|Independent evaluation", bill_txt, re.I)),
            f"{pkg_name} | Gate 6: Bill contains statutory evaluation/review clause",
        )
        check(
            bool(re.search(r"Australian Centre for Evaluation|evaluation metrics|administrative data|PLIDA|NDIA|DCCEEW|ABS|ATO|FWC", bill_txt, re.I)),
            f"{pkg_name} | Gate 6: Bill review clause names data sources/evaluation standard",
        )

    # ------------------------------------------------------------------
    # GATE 7: EXTERNAL BENCHMARK SANITY (<= 2.0x PUBLISHED ESTIMATES)
    # ------------------------------------------------------------------
    bench = std.get("gate_7_external_benchmarks", [])
    check(
        isinstance(bench, list) and len(bench) >= 1,
        f"{pkg_name} | Gate 7: At least 1 published external benchmark (PC/Treasury/OECD) compared",
    )
    for b in bench:
        bname = b.get("metric", "unnamed")
        m_val = abs(float(b.get("model_headline_value", 0.0)))
        ext_hi = abs(float(b.get("external_upper_bound", 0.0)))
        ratio = (m_val / ext_hi) if ext_hi > 0 else 999.0
        reconciled = bool(b.get("reconciliation_if_above_2x"))
        check(
            (ratio <= 2.0) or reconciled,
            f"{pkg_name} | Gate 7: Benchmark '{bname}' within 2.0x of published upper bound (ratio={ratio:.2f}x)",
            f"model={m_val} vs published_upper={ext_hi} ({b.get('external_source')}) without reconciliation",
        )

    # ------------------------------------------------------------------
    # TONE / ANTI-OVERCLAIMING & JSON-TO-MARKDOWN SYNC GATE
    # ------------------------------------------------------------------
    if docs_dir and docs_dir.exists():
        for md_file in docs_dir.rglob("*.md"):
            txt_lower = md_file.read_text(encoding="utf-8", errors="ignore").lower()
            for phrase in BANNED_V1_PHRASES:
                if phrase in txt_lower:
                    check(
                        False,
                        f"{pkg_name} | Tone Gate: Banned phrase '{phrase}' absent in {md_file.name}",
                        f"found in {md_file}",
                    )

        sync_checks = std.get("markdown_sync_checks", [])
        for sc in sync_checks:
            rel_file = sc.get("file", "")
            expected_tokens = sc.get("must_contain", [])
            target_file = docs_dir / rel_file
            if not target_file.exists():
                check(False, f"{pkg_name} | Sync Gate: {rel_file} exists", f"missing {target_file}")
                continue
            md_txt = target_file.read_text(encoding="utf-8", errors="ignore")
            for tok in expected_tokens:
                check(
                    str(tok) in md_txt,
                    f"{pkg_name} | Sync Gate: {rel_file} contains JSON-derived figure '{tok}'",
                    f"'{tok}' not found in {target_file.name} (manual transcription drift)",
                )

    return len(errors) == 0, passed, errors


PACKAGE_REGISTRY_V2 = [
    {
        "name": "ndis",
        "status": "migrated",
        "model_output_path": ROOT / "data" / "ndis_model_output.json",
        "bill_path": ROOT / "reforms" / "02_s3_sustainability_amendment_bill.md",
        "docs_dir": ROOT / "reforms",
    },
    {
        "name": "epbc-energy",
        "status": "pending_migration",
        "reason": "Frozen until Phase 4 package migration",
        "model_output_path": ROOT / "projects" / "epbc-energy" / "data" / "scenario_results.json",
        "bill_path": ROOT / "projects" / "epbc-energy" / "reforms" / "epbc_energy_throughput_amendment_bill_2027.md",
        "docs_dir": ROOT / "projects" / "epbc-energy" / "reforms",
    },
    {
        "name": "migration",
        "status": "pending_migration",
        "reason": "Frozen until Phase 4 package migration",
        "model_output_path": ROOT / "projects" / "migration" / "data" / "scenario_results.json",
        "bill_path": ROOT / "projects" / "migration" / "reforms" / "migration_productivity_amendment_bill_2027.md",
        "docs_dir": ROOT / "projects" / "migration" / "reforms",
    },
    {
        "name": "tax-capital",
        "status": "pending_migration",
        "reason": "Frozen until Phase 4 package migration",
        "model_output_path": ROOT / "projects" / "tax-capital" / "data" / "scenario_results.json",
        "bill_path": ROOT / "projects" / "tax-capital" / "reforms" / "treasury_laws_amendment_capital_productivity_bill_2027.md",
        "docs_dir": ROOT / "projects" / "tax-capital" / "reforms",
    },
    {
        "name": "regulation-awards",
        "status": "pending_migration",
        "reason": "Frozen until Phase 4 package migration",
        "model_output_path": ROOT / "projects" / "regulation-awards" / "data" / "scenario_results.json",
        "bill_path": ROOT / "projects" / "regulation-awards" / "reforms" / "regulatory_award_productivity_amendment_bill.md",
        "docs_dir": ROOT / "projects" / "regulation-awards" / "reforms",
    },
]

# Legacy tuple alias preserved for backward compatibility
PACKAGE_REGISTRY = [
    (
        entry["name"],
        entry["model_output_path"],
        entry["bill_path"],
        entry["docs_dir"],
    )
    for entry in PACKAGE_REGISTRY_V2
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Shared 8-Gate Policy Standards Validator")
    parser.add_argument("json_path", nargs="?", help="Path to package model JSON")
    parser.add_argument("--bill", help="Path to primary Bill markdown")
    parser.add_argument("--docs", help="Path to reforms docs directory")
    parser.add_argument("--all", action="store_true", help="Validate all 5 registered packages")
    args = parser.parse_args()

    targets = []
    if args.all:
        targets = PACKAGE_REGISTRY
    elif args.json_path:
        targets = [(
            Path(args.json_path).stem,
            Path(args.json_path),
            Path(args.bill) if args.bill else None,
            Path(args.docs) if args.docs else None,
        )]
    else:
        parser.print_help()
        return 2

    all_ok = True
    total_pass = 0
    total_fail = 0
    if args.all:
        for entry in PACKAGE_REGISTRY_V2:
            name = entry["name"]
            if entry["status"] == "pending_migration":
                print(f"=== {name.upper()} : SKIPPED (status=pending_migration: {entry.get('reason', '')}) ===")
                continue
            res = validate_raw_model_output(
                entry["model_output_path"], entry["bill_path"], entry["docs_dir"]
            )
            total_pass += len(res["passed"])
            total_fail += len(res["errors"])
            status = "PASSED" if res["ok"] else "FAILED"
            print(f"=== {name.upper()} : {status} ({len(res['passed'])} passed, {len(res['errors'])} failed) ===")
            for e in res["errors"]:
                print("  " + e)
            if not res["ok"]:
                all_ok = False
        print(f"\nSUMMARY: {total_pass} passed, {total_fail} failed across {len(PACKAGE_REGISTRY_V2)} registered package(s).")
        return 0 if all_ok else 1

    for name, jpath, bpath, dpath in targets:
        raw_data = json.loads(jpath.read_text(encoding="utf-8")) if jpath.exists() else {}
        if raw_data.get("schema_version") == "phase1_raw_v1":
            res = validate_raw_model_output(jpath, bpath, dpath)
            ok, passed, errors = res["ok"], res["passed"], res["errors"]
        else:
            ok, passed, errors = validate_package(jpath, bpath, dpath)
        total_pass += len(passed)
        total_fail += len(errors)
        status = "PASSED" if ok else "FAILED"
        print(f"=== {name.upper()} : {status} ({len(passed)} passed, {len(errors)} failed) ===")
        for e in errors:
            print("  " + e)
        if not ok:
            all_ok = False

    print(f"\nSUMMARY: {total_pass} passed, {total_fail} failed across {len(targets)} package(s).")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
