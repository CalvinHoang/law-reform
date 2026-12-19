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
    OIA / UK Green Book-aligned declining long-term real discount rate schedule
    for long-lived environmental impacts:
      Years 1-30:  3.5%
      Years 31-75: 3.0%
      Years 76+:   2.5%
    """
    npv = 0.0
    cum_df = 1.0
    for idx, cf in enumerate(annual_flows_real):
        yr = idx + 1
        r = 0.035 if yr <= 30 else (0.030 if yr <= 75 else 0.025)
        cum_df /= (1.0 + r)
        npv += cf * cum_df
    return round(npv, 3)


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


PACKAGE_REGISTRY = [
    (
        "ndis",
        ROOT / "data" / "ndis_scenario_model.json",
        ROOT / "reforms" / "02_s3_sustainability_amendment_bill.md",
        ROOT / "reforms",
    ),
    (
        "epbc-energy",
        ROOT / "projects" / "epbc-energy" / "data" / "epbc_scenario_model.json",
        ROOT / "projects" / "epbc-energy" / "reforms" / "01_epbc_energy_permitting_bill.md",
        ROOT / "projects" / "epbc-energy" / "reforms",
    ),
    (
        "migration",
        ROOT / "projects" / "migration" / "data" / "migration_scenario_model.json",
        ROOT / "projects" / "migration" / "reforms" / "01_migration_skill_reform_bill.md",
        ROOT / "projects" / "migration" / "reforms",
    ),
    (
        "tax-capital",
        ROOT / "projects" / "tax-capital" / "data" / "tax_scenario_model.json",
        ROOT / "projects" / "tax-capital" / "reforms" / "01_tax_capital_allocation_bill.md",
        ROOT / "projects" / "tax-capital" / "reforms",
    ),
    (
        "regulation-awards",
        ROOT / "projects" / "regulation-awards" / "data" / "regulation_scenario_model.json",
        ROOT / "projects" / "regulation-awards" / "reforms" / "01_regulation_awards_reform_bill.md",
        ROOT / "projects" / "regulation-awards" / "reforms",
    ),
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
    for name, jpath, bpath, dpath in targets:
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
