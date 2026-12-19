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


NON_SNA_CATEGORY_KEYWORDS = (
    "congestion",
    "externality",
    "non_market",
    "qaly",
    "daly",
    "amenity",
    "welfare_only",
)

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


def _build_valid_number_universe(data: dict, computed_scenarios: dict[str, dict]) -> list[float]:
    """Collect every legitimate dollar-billion figure recomputed from raw inputs."""
    meta = data.get("metadata", {})
    vals: list[float] = []

    for k in ("fy26_actual_total_b", "post_securing_act_real_baseline_b", "post_securing_sil_b"):
        if isinstance(meta.get(k), (int, float)):
            vals.append(float(meta[k]))
    for arr_k in ("casemix_sil_totals_b", "budget_forward_estimates_fy27_fy30_b"):
        for v in meta.get(arr_k, []):
            if isinstance(v, (int, float)):
                vals.append(float(v))

    fe_total_4yr = sum(float(m.get("booked_4yr_b", 0.0)) for m in data.get("budget_fe_measures", []))
    if fe_total_4yr > 0:
        vals.append(round(fe_total_4yr, 3))

    ss_ndis_list: list[float] = []
    ss_net_cen_list: list[float] = []
    sav10_list: list[float] = []

    for sc in data.get("scenarios", []):
        sid = sc["id"]
        c = computed_scenarios.get(sid, {})
        for mk in (
            "gni_npv_3pct_b",
            "gni_npv_7pct_b",
            "gni_npv_10pct_b",
            "long_run_debt_cost_b",
            "gni_npv_7pct_incl_debt_b",
            "cumulative_10y_net_nominal_b",
            "cumulative_10y_saving_nominal_b",
        ):
            if isinstance(c.get(mk), (int, float)):
                vals.append(abs(float(c[mk])))
        if isinstance(c.get("cumulative_10y_saving_nominal_b"), (int, float)):
            sav10_list.append(float(c["cumulative_10y_saving_nominal_b"]))

        buckets = sc.get("steady_state_buckets_b", {})
        if buckets:
            ss_ndis = round(sum(float(v) for v in buckets.values()), 2)
            vals.append(ss_ndis)
            ss_ndis_list.append(ss_ndis)
            sp = sc.get("steady_state_spillover_low_cen_hi_b", [])
            if len(sp) == 3:
                for sp_v in sp:
                    vals.append(abs(float(sp_v)))
                    vals.append(round(ss_ndis + float(sp_v), 2))
                ss_net_cen_list.append(round(ss_ndis + float(sp[1]), 2))

    # Include only explicit marginal schedule deltas (S3R-S2, S3D-S2, S3C-S4) — never arbitrary O(N^2) pairs
    ss_ndis_by_id = {
        sc["id"]: round(sum(float(v) for v in sc.get("steady_state_buckets_b", {}).values()), 2)
        for sc in data.get("scenarios", [])
        if sc.get("steady_state_buckets_b")
    }
    ss_net_by_id = {
        sc["id"]: round(ss_ndis_by_id[sc["id"]] + float(sc["steady_state_spillover_low_cen_hi_b"][1]), 2)
        for sc in data.get("scenarios", [])
        if sc["id"] in ss_ndis_by_id and len(sc.get("steady_state_spillover_low_cen_hi_b", [])) == 3
    }
    for a, b in (
        ("S3R_realistic_package", "S2_access_means_bundled_only"),
        ("S3R_upward_drift_sensitivity", "S2_access_means_bundled_only"),
        ("S3_ceiling_package", "S4_10x_legal_only"),
    ):
        if a in computed_scenarios and b in computed_scenarios:
            vals.append(round(abs(computed_scenarios[a]["cumulative_10y_saving_nominal_b"] - computed_scenarios[b]["cumulative_10y_saving_nominal_b"]), 2))
        if a in ss_ndis_by_id and b in ss_ndis_by_id:
            vals.append(round(abs(ss_ndis_by_id[a] - ss_ndis_by_id[b]), 2))
        if a in ss_net_by_id and b in ss_net_by_id:
            vals.append(round(abs(ss_net_by_id[a] - ss_net_by_id[b]), 2))

    return vals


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
            # "A is more expensive than B" => A has higher 10-yr net cost than B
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
    Phase 1.6 Pure Computed Validator (Zero Self-Declared Booleans):
    Reads raw annual arrays & calculation components from `model_output.json`,
    recomputes every derived metric, and verifies all prose numbers & rankings.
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
    # GATE: OVERLAP (Set intersection of Budget FE measures vs incremental measures)
    # ------------------------------------------------------------------
    fe_measures = data.get("budget_fe_measures", [])
    inc_measures = data.get("incremental_measures", [])
    fe_ids = {m["measure_id"] for m in fe_measures if isinstance(m, dict) and m.get("measure_id")}
    inc_ids = {m["measure_id"] for m in inc_measures if isinstance(m, dict) and m.get("measure_id")}
    fe_hashed = bool(fe_measures) and all(
        str(m.get("source_sha256", "")).strip() in src_index for m in fe_measures
    )
    overlap_ids = sorted(fe_ids & inc_ids)
    check(
        "overlap",
        fe_hashed and len(overlap_ids) == 0,
        f"{pkg} | Zero overlap between hashed Budget FE measures and incremental measures",
        f"overlap={overlap_ids}, fe_hashed={fe_hashed}",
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
    # GATE: HARBERGER (Recompute 0.5 * MEB * delta_revenue_b vs reported_dwl_b)
    # ------------------------------------------------------------------
    hc = data.get("harberger_components", {})
    if isinstance(hc, dict) and {"delta_revenue_b", "meb_rate", "reported_dwl_b"} <= set(hc.keys()):
        expected_dwl = 0.5 * float(hc["meb_rate"]) * float(hc["delta_revenue_b"])
        reported_dwl = float(hc["reported_dwl_b"])
        dwl_ok = abs(reported_dwl - expected_dwl) <= max(0.01, abs(expected_dwl) * 0.01)
    else:
        expected_dwl, reported_dwl, dwl_ok = 0.0, -1.0, False
    check(
        "harberger",
        dwl_ok,
        f"{pkg} | Harberger DWL matches 0.5 * MEB * delta_R ({reported_dwl:.4f} vs {expected_dwl:.4f})",
        f"reported={reported_dwl}, expected={expected_dwl}",
    )

    # ------------------------------------------------------------------
    # GATE: UNITS (Recompute GNI per existing resident from total GNI / existing_residents)
    # ------------------------------------------------------------------
    mu = data.get("macro_unit_components", {})
    if isinstance(mu, dict) and {"gni_delta_total_b", "existing_residents_m", "reported_gni_per_existing_resident_aud"} <= set(mu.keys()) and float(mu["existing_residents_m"]) > 0:
        expected_per_res = (float(mu["gni_delta_total_b"]) * 1e9) / (float(mu["existing_residents_m"]) * 1e6)
        reported_per_res = float(mu["reported_gni_per_existing_resident_aud"])
        units_ok = abs(reported_per_res - expected_per_res) <= max(1.0, abs(expected_per_res) * 0.01)
    else:
        expected_per_res, reported_per_res, units_ok = 0.0, -1.0, False
    check(
        "units",
        units_ok,
        f"{pkg} | GNI per existing resident matches GNI/existing_residents ({reported_per_res:.2f} vs {expected_per_res:.2f})",
        f"reported={reported_per_res}, expected={expected_per_res}",
    )

    # ------------------------------------------------------------------
    # GATE: DOUBLE COUNTING (Lineage graph check + arithmetic sum)
    # ------------------------------------------------------------------
    bc = data.get("benefit_components", {})
    comps = {c["id"]: c for c in bc.get("components", []) if isinstance(c, dict) and "id" in c}
    summed_ids = set(bc.get("summed_component_ids", []))
    lineage_violations = []
    for cid in summed_ids:
        cur_parent = comps.get(cid, {}).get("derived_from")
        seen = {cid}
        while cur_parent and cur_parent not in seen:
            if cur_parent in summed_ids:
                lineage_violations.append((cid, cur_parent))
                break
            seen.add(cur_parent)
            cur_parent = comps.get(cur_parent, {}).get("derived_from")
    recomputed_total = round(sum(float(comps[cid]["value_b"]) for cid in summed_ids if cid in comps), 3)
    reported_total = float(bc.get("reported_total_benefit_b", -999999.0))
    dc_ok = bool(summed_ids) and not lineage_violations and abs(recomputed_total - reported_total) <= 0.01
    check(
        "double_counting",
        dc_ok,
        f"{pkg} | Benefit components have zero ancestor-descendant double counting & sum matches ({reported_total} vs {recomputed_total})",
        f"lineage_violations={lineage_violations}, sum={recomputed_total} vs reported={reported_total}",
    )

    # ------------------------------------------------------------------
    # GATE: SNA BOUNDARY (Recompute GNI from SNA items only; exclude non-market externalities)
    # ------------------------------------------------------------------
    na = data.get("national_accounts_components", {})
    sna_items = na.get("sna_items", [])
    bad_sna_items = [
        item["id"]
        for item in sna_items
        if any(kw in str(item.get("category", "")).lower() or kw in str(item.get("id", "")).lower() for kw in NON_SNA_CATEGORY_KEYWORDS)
    ]
    recomputed_sna = round(
        sum(float(item["value_b"]) for item in sna_items if item["id"] not in bad_sna_items),
        3,
    )
    reported_sna = float(na.get("reported_sna_gni_delta_b", -999999.0))
    sna_ok = bool(sna_items) and not bad_sna_items and abs(recomputed_sna - reported_sna) <= 0.01
    check(
        "sna_boundary",
        sna_ok,
        f"{pkg} | SNA GNI sums SNA-only items ({reported_sna} vs {recomputed_sna})",
        f"non_sna_in_sna={bad_sna_items}, recomputed_sna={recomputed_sna}, reported={reported_sna}",
    )

    # ------------------------------------------------------------------
    # GATE: STOCK-FLOW (Recompute stock from arrivals & sourced departure rate)
    # ------------------------------------------------------------------
    sf = data.get("stock_flow_components", {})
    arr = sf.get("annual_arrivals", [])
    dep = sf.get("annual_departures", [])
    dep_rate = float(sf.get("sourced_departure_rate", 0.0))
    if arr and len(arr) == len(dep) and dep_rate > 0 and str(sf.get("source_sha256", "")).strip() in src_index:
        st = float(sf["initial_stock"])
        dep_mismatch = False
        for a, d_rep in zip(arr, dep):
            d_exp = st * dep_rate
            if abs(float(d_rep) - d_exp) > max(1.0, abs(d_exp) * 0.10):
                dep_mismatch = True
            st = st + float(a) - d_exp
        rep_term = float(sf.get("reported_terminal_stock", -1.0))
        term_ok = abs(rep_term - st) <= max(10.0, abs(st) * 0.01)
        sf_ok = (not dep_mismatch) and term_ok
    else:
        st, rep_term, sf_ok = 0.0, -1.0, False
    check(
        "stock_flow",
        sf_ok,
        f"{pkg} | Stock-flow departures & terminal stock match sourced departure rate ({rep_term:.1f} vs {st:.1f})",
        f"reported_terminal={rep_term:.1f}, recomputed={st:.1f}",
    )

    # ------------------------------------------------------------------
    # GATE: DISCOUNTING (Detected purely from numeric rates used, never labels)
    # ------------------------------------------------------------------
    dc = data.get("discounting_components", {})
    rates_used = [round(float(r), 4) for r in dc.get("real_discount_rates_used", [])]
    decl_used = [round(float(r), 4) for r in dc.get("declining_rates_used", [])]
    rates_ok = rates_used == [0.03, 0.07, 0.10]
    decl_ok = (not decl_used) or (decl_used == OIA_DECLINING_RATES)
    check(
        "discounting",
        rates_ok and decl_ok,
        f"{pkg} | Real discount rates match OIA [0.03, 0.07, 0.10] and declining rates match OIA schedule",
        f"real_rates={rates_used}, declining_rates={decl_used}",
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
    # GATE: PROVENANCE & CLAIM-TABLE (Scan ALL $...B numbers & prose rankings in verified_docs)
    # ------------------------------------------------------------------
    valid_nums = _build_valid_number_universe(data, computed_scenarios)
    num_rx = re.compile(r"\\?\$(\d+(?:\.\d+)?)B")
    for doc_rel in data.get("verified_docs", []):
        doc_path = ROOT / doc_rel
        if not doc_path.exists():
            check("provenance", False, f"{pkg} | Verified doc exists: {doc_rel}")
            continue
        doc_text = doc_path.read_text(encoding="utf-8", errors="ignore")
        unmatched: list[str] = []
        for lineno, line in enumerate(doc_text.splitlines(), 1):
            if "[ESTIMATE]" in line:
                continue
            for m in num_rx.finditer(line):
                tok = m.group(1)
                val = float(tok)
                is_int = "." not in tok
                tol_floor = 0.55 if is_int else 0.02
                if not any(abs(val - u) <= max(tol_floor, abs(u) * 0.005) for u in valid_nums):
                    unmatched.append(f"L{lineno}:${tok}B")
        check(
            "provenance",
            len(unmatched) == 0,
            f"{pkg} | All $...B figures in {doc_rel} trace to recomputed model values or [ESTIMATE]",
            f"untraced={unmatched[:10]}",
        )

        # Extract ranking claims directly from prose (no self-written list)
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
