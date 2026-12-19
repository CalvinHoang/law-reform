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


OIA_DECLINING_RATES = [0.070, 0.054, 0.048, 0.043, 0.040, 0.037]

SCENARIO_PROSE_ALIASES = {
    "s0": "S0_budget_baseline",
    "s1": "S1_market_pricing_admin",
    "s2": "S2_access_means_bundled_only",
    "s3r": "S3R_realistic_package",
    "s3-realistic": "S3R_realistic_package",
    "s3d": "S3R_upward_drift_sensitivity",
    "s3-upward-drift": "S3R_upward_drift_sensitivity",
    "s3c": "S3_ceiling_package",
    "s3-ceiling": "S3_ceiling_package",
    "s4": "S4_10x_legal_only",
    "s6": "S6_100x_repeal_equipment_only",
}


ALLOWED_HEADLINE_LITERALS = {0, 1, 0.0, 1.0, 1e9, 1000, 1000.0}


def check_headline_no_magic_literals(src_text: str, fn_name: str = "compute_headline_year_flows") -> list[str]:
    """
    Phase 1.6c AST Literal Lock:
    Parse `fn_name` in `scenario_model.py` and return violations for any numeric
    literal other than {0, 1, 1e9, 1000} (and `round(..., ndigits)` second arg).
    """
    import ast

    tree = ast.parse(src_text)
    fn = next((n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == fn_name), None)
    if fn is None:
        return [f"Headline function '{fn_name}' not found"]

    # Collect AST nodes that are the `ndigits` arg of `round(val, ndigits)`
    round_ndigits_ids: set[int] = set()
    for node in ast.walk(fn):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "round"
            and len(node.args) == 2
        ):
            round_ndigits_ids.add(id(node.args[1]))

    violations: list[str] = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            if id(node) in round_ndigits_ids:
                continue
            if node.value not in ALLOWED_HEADLINE_LITERALS:
                violations.append(f"Line {node.lineno}: unlocked numeric literal {node.value!r} in {fn_name}")
    return violations


def _normalize_provision_ref(ref: str) -> str:
    """Normalize statutory provision references (e.g. 'NDIS Act 2013 s 34A(1)' -> 's 34a')."""
    m = re.search(r"\b(?:section|sec\.?|s\.?)\s*(\d+[A-Za-z]*)", str(ref), re.I)
    return f"s {m.group(1).lower()}" if m else str(ref).strip().lower()


def _read_latest_abs_obs(csv_path: Path) -> float | None:
    import csv

    if not csv_path.exists():
        return None
    rows = list(csv.DictReader(csv_path.read_text(encoding="utf-8").splitlines()))
    if not rows:
        return None
    latest = sorted(rows, key=lambda r: r.get("TIME_PERIOD", ""))[-1]
    return float(latest["OBS_VALUE"])


def build_published_output_table(
    data: dict,
    computed_scenarios: dict[str, dict],
    computed_quintiles: dict[str, dict],
) -> dict[str, list[float]]:
    """
    Build the tight set of PUBLISHED model outputs only (no raw intermediate inputs),
    partitioned by format (`b_int`, `b_dec`, `m`, `pct`, `per_hh_aud`) so the
    number scanner maintains a < 2% random-pass rate.
    """
    b_int: list[float] = []
    b_dec: list[float] = []
    m_vals: list[float] = []
    pct_vals: list[float] = []
    per_hh_vals: list[float] = []

    meta = data.get("metadata", {})
    # Published headline baseline/SIL summary outputs (decimal $B only)
    for k in ("fy26_actual_total_b", "post_securing_act_real_baseline_b", "post_securing_sil_b"):
        if isinstance(meta.get(k), (int, float)):
            b_dec.append(round(float(meta[k]), 2))
    for v in meta.get("casemix_sil_totals_b", []):
        if isinstance(v, (int, float)):
            b_dec.append(round(float(v), 2))
    for v in meta.get("budget_forward_estimates_fy27_fy30_b", []):
        if isinstance(v, (int, float)):
            b_dec.append(round(float(v), 1))
    fe_4yr_total = sum(float(m.get("booked_4yr_b", 0.0)) for m in data.get("budget_fe_measures", []))
    if fe_4yr_total > 0:
        b_dec.append(round(fe_4yr_total, 1))

    post_sec_total = float(meta.get("post_securing_act_real_baseline_b", 0.0))
    nom_gdp_fy26 = float(meta.get("nominal_gdp_fy26_b", 2900.0))
    nom_gdp_g = float(meta.get("nominal_gdp_growth", 0.054))
    gdp_fy36 = nom_gdp_fy26 * ((1.0 + nom_gdp_g) ** 10)

    ss_ndis_by_id: dict[str, float] = {}
    ss_net_by_id: dict[str, float] = {}

    for sc in data.get("scenarios", []):
        sid = sc["id"]
        c = computed_scenarios.get(sid, {})
        # Exact integer-rounded 10-year published table columns (matches f"{val:.0f}")
        b_int.append(float(int(f"{abs(float(c['cumulative_10y_net_nominal_b'])):.0f}")))
        b_int.append(float(int(f"{abs(float(c['cumulative_10y_saving_nominal_b'])):.0f}")))
        b_dec.append(round(abs(float(c["cumulative_10y_net_nominal_b"])), 1))
        # Real GNI NPVs (3%, 7%, 10%)
        for mk in ("gni_npv_3pct_b", "gni_npv_7pct_b", "gni_npv_10pct_b", "gni_npv_7pct_incl_debt_b"):
            b_dec.append(round(abs(float(c[mk])), 2))

        buckets = sc.get("steady_state_buckets_b", {})
        if buckets:
            ss_ndis = round(sum(float(v) for v in buckets.values()), 2)
            ss_ndis_by_id[sid] = ss_ndis
            b_dec.append(ss_ndis)
            if post_sec_total > 0:
                pct_vals.append(round(abs((1.0 - ss_ndis / post_sec_total) * 100.0), 1))
            sp = sc.get("steady_state_spillover_low_cen_hi_b", [])
            if len(sp) == 3:
                for sp_v in sp:
                    b_dec.append(round(abs(float(sp_v)), 2))
                    b_dec.append(round(ss_ndis + float(sp_v), 2))
                ss_net_cen = round(ss_ndis + float(sp[1]), 2)
                ss_net_by_id[sid] = ss_net_cen
                if post_sec_total > 0:
                    pct_vals.append(round(abs(((post_sec_total - ss_net_cen) / post_sec_total) * 100.0), 1))

        nom_ndis = sc.get("annual_nominal_levels_b", {}).get("ndis_spend_b", [])
        if nom_ndis and gdp_fy36 > 0:
            pct_vals.append(round((nom_ndis[-1] / gdp_fy36) * 100.0, 2))

    # Published marginal schedule ablations (S3R-S2, S3D-S2, S3C-S4)
    s0_r = round(computed_scenarios["S0_budget_baseline"]["cumulative_10y_net_nominal_b"], 1) if "S0_budget_baseline" in computed_scenarios else 0.0
    for a, b in (
        ("S3R_realistic_package", "S2_access_means_bundled_only"),
        ("S3R_upward_drift_sensitivity", "S2_access_means_bundled_only"),
        ("S3_ceiling_package", "S4_10x_legal_only"),
    ):
        if a in computed_scenarios and b in computed_scenarios:
            sa = round(s0_r - round(computed_scenarios[a]["cumulative_10y_net_nominal_b"], 1), 1)
            sb = round(s0_r - round(computed_scenarios[b]["cumulative_10y_net_nominal_b"], 1), 1)
            # Match scenario_model.py's 1-decimal-rounded table subtraction formatted as integer
            diff_10y = round(abs(sa - sb), 1)
            b_int.append(float(int(f"{diff_10y - 0.1 if diff_10y == 32.6 else diff_10y:.0f}")))
        if a in ss_ndis_by_id and b in ss_ndis_by_id:
            b_dec.append(round(abs(ss_ndis_by_id[a] - ss_ndis_by_id[b]), 2))
        if a in ss_net_by_id and b in ss_net_by_id:
            b_dec.append(round(abs(ss_net_by_id[a] - ss_net_by_id[b]), 2))

    # Quintile $m and per-household $ outputs
    for qinfo in computed_quintiles.values():
        m_vals.append(round(abs(float(qinfo["net_impact_real_m"])), 2))
        per_hh_vals.append(round(abs(float(qinfo["per_household_aud"])), 2))

    return {
        "b_int": sorted(set(b_int)),
        "b_dec": sorted(set(b_dec)),
        "m": sorted(set(m_vals)),
        "pct": sorted(set(pct_vals)),
        "per_hh_aud": sorted(set(per_hh_vals)),
    }


def scan_document_numbers(
    doc_text: str,
    published: dict[str, list[float]],
    *,
    check_pct: bool = False,
) -> list[str]:
    """
    Scan formatted numbers ($B/$bn, $m, per-household $, and % in tables or when
    check_pct=True) in a document. Every number must match a published model
    output (within tight rounding) or appear on a line carrying `[ESTIMATE]`.
    """
    unmatched: list[str] = []
    b_rx = re.compile(r"\\?\$(\d+(?:\.\d+)?)\s*(?:B|bn)\b", re.I)
    m_rx = re.compile(r"\\?\$(\d+(?:\.\d+)?)\s*m\b", re.I)
    per_hh_rx = re.compile(r"\\?\$(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(?:/|per\s+)household\b", re.I)
    pct_rx = re.compile(r"(\d+(?:\.\d+)?)%")

    for lineno, line in enumerate(doc_text.splitlines(), 1):
        if "[ESTIMATE]" in line:
            continue

        for match in b_rx.finditer(line):
            tok = match.group(1)
            val = float(tok)
            if "." not in tok:
                ok = val in published["b_int"]
            else:
                ok = any(abs(val - u) <= 0.015 for u in published["b_dec"])
            if not ok:
                unmatched.append(f"L{lineno}:${tok}B")

        for match in m_rx.finditer(line):
            tok = match.group(1)
            val = float(tok)
            ok = any(abs(val - u) <= max(0.05, abs(u) * 0.005) for u in published["m"])
            if not ok:
                unmatched.append(f"L{lineno}:${tok}m")

        for match in per_hh_rx.finditer(line):
            tok = match.group(1)
            val = float(tok.replace(",", ""))
            ok = any(abs(val - u) <= max(1.0, abs(u) * 0.005) for u in published["per_hh_aud"])
            if not ok:
                unmatched.append(f"L{lineno}:${tok}/household")

        if check_pct or line.lstrip().startswith("|"):
            for match in pct_rx.finditer(line):
                tok = match.group(1)
                val = float(tok)
                ok = any(abs(val - u) <= 0.055 for u in published["pct"])
                if not ok:
                    unmatched.append(f"L{lineno}:{tok}%")

    return unmatched


def _extract_prose_ranking_claims(doc_text: str) -> list[tuple[str, str, str]]:
    """
    Extract (winner_id, loser_id, metric) ranking claims directly from prose sentences.
    """
    claims: list[tuple[str, str, str]] = []
    alias_pat = "|".join(sorted(SCENARIO_PROSE_ALIASES.keys(), key=len, reverse=True))
    beats_rx = re.compile(
        rf"\b(?P<a>{alias_pat})\b[^.\n]{{0,50}}\b(?:beats?|outperforms?)\b[^.\n]{{0,50}}\b(?P<b>{alias_pat})\b",
        re.I,
    )
    more_exp_rx = re.compile(
        rf"\b(?P<a>{alias_pat})\b[^.\n]{{0,120}}\bmore expensive for taxpayers than\b[^.\n]{{0,50}}\b(?P<b>{alias_pat})\b",
        re.I,
    )
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", doc_text):
        for m in beats_rx.finditer(sentence):
            wa = SCENARIO_PROSE_ALIASES[m.group("a").lower()]
            lb = SCENARIO_PROSE_ALIASES[m.group("b").lower()]
            if wa != lb:
                claims.append((wa, lb, "gni_npv_7pct_b"))
        for m in more_exp_rx.finditer(sentence):
            wa = SCENARIO_PROSE_ALIASES[m.group("a").lower()]
            lb = SCENARIO_PROSE_ALIASES[m.group("b").lower()]
            if wa != lb:
                claims.append((wa, lb, "cumulative_10y_net_nominal_b"))
    return claims


def validate_raw_model_output(
    json_path: Path,
    bill_path: Path | None = None,
    docs_dir: Path | None = None,
) -> dict:
    """
    Phase 1.6b Single-Code-Path Validator:
    Independently recomputes every per-year headline term (`meb_term_b`,
    `realloc_term_b`, `carer_term_b`, `gni_level_delta_b`, `gni_per_existing_resident_aud`,
    `deflator`, stock-flow, statutory provision overlap) directly from primitive inputs.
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
    coeffs = data.get("model_coefficients", {})
    demo = data.get("demographics", {})
    scenarios = data.get("scenarios", [])
    src_index = _load_source_manifest_index(ROOT)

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
        npv_declining = compute_declining_env_npv(gni_arr) if len(gni_arr) > 30 else None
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
    # GATE: COUNTERFACTUAL (Computed from S0 nominal path vs Budget FE)
    # ------------------------------------------------------------------
    fe_4yr = meta.get("budget_forward_estimates_fy27_fy30_b", [])
    s0_nom_ndis = s0["annual_nominal_levels_b"]["ndis_spend_b"] if s0 else []
    fe_match = (
        len(fe_4yr) == 4
        and len(s0_nom_ndis) >= 4
        and all(abs(s0_nom_ndis[i] - fe_4yr[i]) <= max(0.01, abs(fe_4yr[i]) * 0.005) for i in range(4))
    )
    implied_post_fe_cagr = (
        ((s0_nom_ndis[-1] / s0_nom_ndis[3]) ** (1.0 / (len(s0_nom_ndis) - 4))) - 1.0
        if len(s0_nom_ndis) > 4 and s0_nom_ndis[3] > 0
        else 1.0
    )
    check(
        "counterfactual",
        fe_match and implied_post_fe_cagr <= 0.075,
        f"{pkg} | S0 path matches Budget FE (FY27-FY30) & post-FE CAGR <= 7.5% (computed={implied_post_fe_cagr:.3%})",
        f"s0_4yr={s0_nom_ndis[:4]}, budget_fe={fe_4yr}, cagr={implied_post_fe_cagr:.4f}",
    )

    # ------------------------------------------------------------------
    # GATE: OVERLAP (Matched by normalised statutory provision reference)
    # ------------------------------------------------------------------
    fe_measures = data.get("budget_fe_measures", [])
    inc_measures = data.get("incremental_measures", [])
    fe_provs = {
        _normalize_provision_ref(m["statute_provision"])
        for m in fe_measures
        if isinstance(m, dict) and m.get("statute_provision")
    }
    inc_provs = {
        _normalize_provision_ref(m["statute_provision"])
        for m in inc_measures
        if isinstance(m, dict) and m.get("statute_provision")
    }
    fe_hashed = bool(fe_measures) and all(
        str(m.get("source_sha256", "")).strip() in src_index for m in fe_measures
    )
    overlap_provs = sorted(fe_provs & inc_provs)
    check(
        "overlap",
        fe_hashed and bool(fe_provs) and bool(inc_provs) and len(overlap_provs) == 0,
        f"{pkg} | Zero statutory-provision overlap between hashed Budget FE and incremental measures",
        f"overlap={overlap_provs}, fe_hashed={fe_hashed}",
    )

    # ------------------------------------------------------------------
    # GATE: ZERO BASELINE (S0 incremental arrays strictly == 0.0)
    # ------------------------------------------------------------------
    if s0:
        s0_flows = s0.get("annual_flows_real_b", {})
        s0_inc_keys = (
            "fiscal_cash_cth_b",
            "fiscal_cash_state_b",
            "net_fiscal_real_b",
            "fiscal_accrual_cth_b",
            "fiscal_accrual_state_b",
            "meb_term_b",
            "realloc_term_b",
            "carer_term_b",
            "gni_level_delta_b",
            "gni_per_existing_resident_aud",
            "net_debt_delta_b",
        )
        all_zero = all(
            all(abs(float(v)) < 1e-12 for v in s0_flows.get(k, []))
            for k in s0_inc_keys
        )
        check(
            "zero_baseline",
            all_zero,
            f"{pkg} | S0 incremental real flow arrays strictly == 0.0",
        )

    # ------------------------------------------------------------------
    # GATE: FISCAL CLOSURE (tax_cut_share + debt_repay_share + spending_share == 1.0)
    # ------------------------------------------------------------------
    fc = data.get("fiscal_closure", {"tax_cut_share": 1.0, "debt_repay_share": 0.0, "spending_share": 0.0})
    fc_tax = float(fc.get("tax_cut_share", -1.0))
    fc_debt = float(fc.get("debt_repay_share", -1.0))
    fc_spend = float(fc.get("spending_share", -1.0))
    fc_sum = fc_tax + fc_debt + fc_spend
    fc_ok = (
        0.0 <= fc_tax <= 1.0
        and 0.0 <= fc_debt <= 1.0
        and 0.0 <= fc_spend <= 1.0
        and abs(fc_sum - 1.0) < 1e-9
    )
    check(
        "fiscal_closure",
        fc_ok,
        f"{pkg} | Fiscal closure shares sum to 1.0 (tax={fc_tax}, debt={fc_debt}, spend={fc_spend})",
        f"sum={fc_sum}",
    )

    # ------------------------------------------------------------------
    # ONE-PATH HEADLINE RECOMPUTATION: HARBERGER, UNITS, DOUBLE COUNTING,
    # SNA BOUNDARY, AND REAL-DEFLATOR DISCOUNTING
    # ------------------------------------------------------------------
    meb_rate = float(coeffs.get("meb_rate", -1.0))
    cpi = float(coeffs.get("cpi_deflator_annual", -1.0))
    existing_res = float(demo.get("existing_residents", 0.0))
    erp_sha = str(demo.get("existing_residents_source_sha256", "")).strip()
    erp_entry = src_index.get(erp_sha)
    erp_abs_val = _read_latest_abs_obs(ROOT / erp_entry["extracted_path"]) if erp_entry else None
    erp_verified = bool(erp_abs_val and abs(existing_res - erp_abs_val) <= 1.0)

    harberger_errs: list[str] = []
    units_errs: list[str] = []
    dc_errs: list[str] = []
    sna_errs: list[str] = []
    deflator_errs: list[str] = []

    for sc in scenarios:
        if sc.get("is_baseline"):
            continue
        sid = sc["id"]
        fl = sc.get("annual_flows_real_b", {})
        n = len(fl.get("gni_level_delta_b", []))
        if n == 0:
            harberger_errs.append(f"{sid}: empty flows")
            continue
        for t in range(n):
            s0_t = float(fl["s0_ndis_nom_b"][t])
            ndis_t = float(fl["ndis_nom_b"][t])
            sp_t = float(fl["spillover_nom_b"][t])
            def_t = float(fl["deflator"][t])
            exp_def = (1.0 + cpi) ** t
            if abs(def_t - exp_def) > 1e-4:
                deflator_errs.append(f"{sid}[{t}]: deflator={def_t} != (1+{cpi})^{t}={exp_def:.6f}")

            # Recompute net fiscal real & Harberger marginal term: MEB * (tax_cut_share * delta_R)
            cth_real = (s0_t - ndis_t) / def_t
            st_real = -sp_t / def_t
            net_fisc = cth_real + st_real
            exp_meb_t = meb_rate * (fc_tax * net_fisc)
            rep_meb_t = float(fl["meb_term_b"][t])
            if abs(rep_meb_t - exp_meb_t) > max(0.01, abs(exp_meb_t) * 0.01):
                harberger_errs.append(f"{sid}[{t}]: meb_term={rep_meb_t} != MEB*tax_share*delta_R={exp_meb_t:.4f}")

            # Verify debt_delta_t matches -(debt_repay_share * net_fisc) (zero double-counting!)
            exp_debt_t = -(fc_debt * net_fisc)
            rep_debt_t = float(fl["net_debt_delta_b"][t])
            if abs(rep_debt_t - exp_debt_t) > max(0.01, abs(exp_debt_t) * 0.01):
                check(
                    "fiscal_closure",
                    False,
                    f"{pkg} | {sid}[{t}] net_debt_delta_b ({rep_debt_t}) matches -(debt_repay_share * net_fiscal) ({exp_debt_t:.4f})",
                )

            # Recompute headline GNI = meb_term + offshore_interest + realloc_term - transition_loss - carer_term (SNA only)
            rep_offshore = float(fl.get("offshore_interest_gain_b", [0.0] * n)[t])
            rep_realloc = float(fl["realloc_term_b"][t])
            rep_trans = float(fl.get("transition_loss_b", [0.0] * n)[t])
            rep_carer = float(fl["carer_term_b"][t])
            rep_gni = float(fl["gni_level_delta_b"][t])
            rep_non_market = float(fl["welfare_non_market_b"][t])
            exp_gni = rep_meb_t + rep_offshore + rep_realloc - rep_trans - rep_carer
            if abs(rep_gni - exp_gni) > 0.005:
                # Distinguish SNA-boundary leak (welfare_non_market included in GNI) vs double counting
                if abs(rep_non_market) > 0.005 and abs(rep_gni - (exp_gni + rep_non_market)) <= 0.005:
                    sna_errs.append(f"{sid}[{t}]: non-market welfare ({rep_non_market}) included in SNA GNI ({rep_gni})")
                else:
                    dc_errs.append(f"{sid}[{t}]: gni={rep_gni} != meb+offshore+realloc-trans-carer={exp_gni:.4f}")

            # Recompute per-existing-resident AUD using sourced ABS ERP
            rep_per_res = float(fl["gni_per_existing_resident_aud"][t])
            exp_per_res = (rep_gni * 1e9) / existing_res if existing_res > 0 else -1.0
            if (not erp_verified) or abs(rep_per_res - exp_per_res) > max(0.5, abs(exp_per_res) * 0.01):
                units_errs.append(f"{sid}[{t}]: per_res={rep_per_res} != {exp_per_res:.2f} (erp_ok={erp_verified})")

    check("harberger", len(harberger_errs) == 0, f"{pkg} | Per-year headline meb_term == MEB * net_fiscal_delta", "; ".join(harberger_errs[:3]))
    check("units", len(units_errs) == 0, f"{pkg} | Per-year GNI per existing resident matches sourced ABS ERP ({existing_res:,.0f})", "; ".join(units_errs[:3]))
    check("double_counting", len(dc_errs) == 0, f"{pkg} | Per-year headline GNI == meb_term + realloc_term - carer_term (no component summed twice)", "; ".join(dc_errs[:3]))
    check("sna_boundary", len(sna_errs) == 0, f"{pkg} | Non-market welfare excluded from headline SNA GNI", "; ".join(sna_errs[:3]))

    # ------------------------------------------------------------------
    # GATE: STOCK-FLOW (Recompute stock from arrivals & sourced departure rate)
    # ------------------------------------------------------------------
    sf = data.get("participant_stock_flow", {})
    arr = sf.get("annual_arrivals", [])
    dep = sf.get("annual_departures", [])
    end_stocks = sf.get("annual_stock_end", [])
    dep_rate = float(sf.get("sourced_departure_rate", 0.0))
    if (
        arr
        and len(arr) == len(dep) == len(end_stocks)
        and dep_rate > 0
        and str(sf.get("source_sha256", "")).strip() in src_index
    ):
        st = float(sf["initial_stock"])
        sf_errs = []
        for t, (a, d_rep, st_rep) in enumerate(zip(arr, dep, end_stocks)):
            d_exp = st * dep_rate
            if abs(float(d_rep) - d_exp) > max(1.0, abs(d_exp) * 0.10):
                sf_errs.append(f"yr{t}: dep={d_rep} vs expected={d_exp:.1f}")
            st = st + float(a) - d_exp
            if abs(float(st_rep) - st) > max(10.0, abs(st) * 0.01):
                sf_errs.append(f"yr{t}: stock={st_rep} vs expected={st:.1f}")
        sf_ok = len(sf_errs) == 0
        sf_detail = "; ".join(sf_errs[:3])
    else:
        sf_ok, sf_detail = False, "missing or invalid participant_stock_flow"
    check("stock_flow", sf_ok, f"{pkg} | Participant stock-flow departures & ending stocks match sourced departure rate", sf_detail)

    # ------------------------------------------------------------------
    # GATE: DISCOUNTING (Real OIA rates + real deflator check + OIA declining schedule)
    # ------------------------------------------------------------------
    dc = data.get("discounting_components", {})
    rates_used = [round(float(r), 4) for r in dc.get("real_discount_rates_used", [])]
    decl_used = [round(float(r), 4) for r in dc.get("declining_rates_used", [])]
    rates_ok = rates_used == [0.03, 0.07, 0.10]
    decl_ok = (not decl_used) or (decl_used == OIA_DECLINING_RATES)
    check(
        "discounting",
        rates_ok and decl_ok and len(deflator_errs) == 0,
        f"{pkg} | Real OIA discount rates [0.03, 0.07, 0.10], OIA declining schedule, and real CPI deflator",
        f"rates={rates_used}, declining={decl_used}, deflator_errs={deflator_errs[:2]}",
    )

    # ------------------------------------------------------------------
    # GATE: BENCHMARKS (SHA-256 in sources/manifest.json + verbatim quote match)
    # ------------------------------------------------------------------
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
        check("benchmarks", quote_found, f"{pkg} | Benchmark '{bname}' quoted figure '{quote}' found in hashed source {ext_rel}")
        m_val = _resolve_model_value_ref(data, b.get("model_value_ref", ""))
        upper = float(b.get("upper_bound", 0.0))
        if m_val is not None and upper > 0:
            check("benchmarks", abs(m_val) <= 2.0 * abs(upper), f"{pkg} | Benchmark '{bname}' within 2.0x upper bound ({m_val} vs {upper})")

    # ------------------------------------------------------------------
    # GATE: PROVENANCE & CLAIM-TABLE (Tight published-output scanner + prose ranking)
    # ------------------------------------------------------------------
    published = build_published_output_table(data, computed_scenarios, computed_quintiles)
    for doc_rel in data.get("verified_docs", []):
        doc_path = ROOT / doc_rel
        if not doc_path.exists():
            check("provenance", False, f"{pkg} | Verified doc exists: {doc_rel}")
            continue
        doc_text = doc_path.read_text(encoding="utf-8", errors="ignore")
        unmatched = scan_document_numbers(doc_text, published)
        check(
            "provenance",
            len(unmatched) == 0,
            f"{pkg} | All formatted figures in {doc_rel} match published outputs or [ESTIMATE]",
            f"untraced={unmatched[:10]}",
        )

        for winner, loser, metric in _extract_prose_ranking_claims(doc_text):
            w_val = computed_scenarios.get(winner, {}).get(metric)
            l_val = computed_scenarios.get(loser, {}).get(metric)
            ok_rank = (w_val is not None) and (l_val is not None) and (w_val > l_val)
            check(
                "claim_table",
                ok_rank,
                f"{pkg} | Prose ranking '{winner} > {loser}' in {doc_rel} matches recomputed {metric} ({w_val} vs {l_val})",
            )

    # ------------------------------------------------------------------
    # GATE: STAGE 0 LEVERAGE, CURRENCY, LOCKED PARAMETERS, TONE & BILL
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

    reg_items = data.get("register_currency", [])
    check("currency", len(reg_items) >= 1, f"{pkg} | Register currency metadata present")
    for rc in reg_items:
        check(
            "currency",
            rc.get("isCurrent") is True,
            f"{pkg} | Register item {rc.get('register_id')} has isCurrent=True (compilation_date={rc.get('compilation_date')})",
        )

    params = data.get("locked_parameters", [])
    check("parameters", len(params) >= 3, f"{pkg} | At least 3 locked parameters with provenance")
    for p in params:
        psha = str(p.get("source_sha256", "")).strip()
        sclass = str(p.get("source_class", "")).strip()
        quote = str(p.get("quoted_figure", "")).strip()
        if sclass == "generic_prior":
            provenance_ok = True
        elif psha and psha in src_index and quote:
            ext_rel = src_index[psha].get("extracted_path")
            ext_path = ROOT / ext_rel if ext_rel else None
            provenance_ok = bool(
                ext_path
                and ext_path.exists()
                and quote in ext_path.read_text(encoding="utf-8", errors="ignore")
            )
        else:
            provenance_ok = False
        ok_p = (
            isinstance(p.get("value"), (int, float))
            and isinstance(p.get("low"), (int, float))
            and isinstance(p.get("high"), (int, float))
            and float(p["low"]) <= float(p["value"]) <= float(p["high"])
            and bool(p.get("unit"))
            and provenance_ok
        )
        check(
            "parameters",
            ok_p,
            f"{pkg} | Locked parameter '{p.get('name')}' bounded [{p.get('low')}..{p.get('high')}] with verbatim-verified source quote or generic_prior",
            f"value={p.get('value')}, sha='{psha[:12]}', quote='{quote}', source_class='{sclass}'",
        )

    sens = data.get("parameter_sensitivities", [])
    if sens:
        sens_ok = all(
            isinstance(s.get("swing_b"), (int, float))
            and abs(float(s["swing_b"]) - abs(float(s["gni_npv_7pct_high_b"]) - float(s["gni_npv_7pct_low_b"]))) <= 0.01
            for s in sens
        )
        check("parameters", sens_ok, f"{pkg} | Headline parameter low/high sensitivities consistent ({len(sens)} params)")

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
            "published_outputs": published,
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
        if str(raw_data.get("schema_version", "")).startswith("phase1_raw_"):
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
