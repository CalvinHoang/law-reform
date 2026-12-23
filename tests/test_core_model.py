"""Core library property tests & two-output validator checks (Run 1.9c)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from core import (
    Band,
    assumption,
    band_from_bounds,
    build_reemployment_path,
    check_no_unwrapped_literals,
    check_refresh_drift,
    check_template_hygiene,
    convention,
    derive,
    get,
    run_gni_bridge,
)
from scripts.policy_validator import compute_oia_declining_npv, validate_model_output

ROOT = Path(__file__).resolve().parents[1]


def test_ndis_model_output_validates_both_headlines():
    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    res = validate_model_output(payload)
    assert res["ok"], f"Validator failed: {res['errors']}"
    assert payload["default_use_of_funds"] == "debt_repayment"
    # Verify two strictly separated outputs exist
    assert "budget_impact" in payload and "economic_impact" in payload
    assert "meb_term_b" not in payload["budget_impact"]["central"]
    assert payload["inputs"]["sourced_count"] >= 20
    assert payload["inputs"]["convention_count"] >= 4
    assert payload["inputs"]["assumption_count"] <= 20
    # Verify single unified on-disk output contains all Run 2b template results
    assert payload["template_id"] == "spending_change"
    assert "gni_npv_7pct_mc_correlated" in payload["economic_impact"]
    assert "gni_npv_7pct_mc_uncorrelated" in payload["economic_impact"]
    assert payload["per_clause"]["clauses"]
    md = payload["micro_diagnostics"]
    assert "emtr_and_notches_schedule_2" in md
    assert "long_run_side_line_schedule_1" in md
    assert "delivery_inputs_provenance" in md
    assert "delivery_reconciliation_step" in md
    assert "without_delivery_costs" in payload
    # Top-level headline includes delivery costs (strictly lower than no-delivery starting point)
    assert payload["budget_impact"]["central"]["ten_year_net_nom_b"] < payload["without_delivery_costs"]["budget_impact"]["central"]["ten_year_net_nom_b"]
    assert payload["economic_impact"]["gni_npv_7pct_mc"]["central"] < payload["without_delivery_costs"]["economic_impact"]["gni_npv_7pct_mc"]["central"]
    # Single writer invariant: packages/ndis/bridge_model.py has no __main__ writer entrypoint
    legacy_src = (ROOT / "packages" / "ndis" / "bridge_model.py").read_text(encoding="utf-8")
    assert 'if __name__ == "__main__"' not in legacy_src


def test_convention_verified_from_oia_pdfs():
    r7 = convention(
        "oia_7pct",
        source_id="oia_cost_benefit_analysis_2023",
        location={"type": "regex", "pattern": r"The discount rates are 3 per\s+cent, (\d+) per\s+cent and 10 per\s+cent", "scale": 0.01},
        unit="annual_real_rate",
        rationale="OIA CBA Guidance Note central rate.",
    )
    assert r7.central == pytest.approx(0.07)
    assert r7.provenance["kind"] == "convention"


def test_meb_cross_check_enforced():
    lo = Band(0.16, 0.16, 0.16, unit="meb")
    cen = Band(0.34, 0.34, 0.34, unit="meb")
    hi = Band(0.48, 0.48, 0.48, unit="meb")
    bad_xcheck = Band(0.35, 0.35, 0.35, unit="meb")
    ok = band_from_bounds(lo, hi, central_band=cen, cross_check_band=Band(0.34, 0.34, 0.34, unit="meb"), unit="meb")
    assert ok.low == 0.16 and ok.central == 0.34 and ok.high == 0.48
    with pytest.raises(ValueError, match="Cross-check failed"):
        band_from_bounds(lo, hi, central_band=cen, cross_check_band=bad_xcheck, unit="meb")


def test_assumption_strict_guards():
    # Expired assumption fails
    with pytest.raises(ValueError, match="Expired assumption"):
        assumption(
            "expired_x", low=0.1, central=0.2, high=0.3, unit="u",
            expires="2001-01-01", rationale="Old prior.", no_source_reason="No public data available.",
            as_of=date(2026, 12, 20),
        )
    # Zero-width low == high fails
    with pytest.raises(ValueError, match="non-zero uncertainty band"):
        assumption(
            "flat_x", low=0.2, central=0.2, high=0.2, unit="u",
            expires="2028-06-30", rationale="Constant.", no_source_reason="No public data available.",
        )
    # Pending-source placeholder fails without unpublished_document
    with pytest.raises(ValueError, match="pending-source placeholder"):
        assumption(
            "pending_x", low=0.1, central=0.2, high=0.3, unit="u",
            expires="2028-06-30", rationale="Pending source fetch.", no_source_reason="Pending download.",
        )


def test_get_rejects_ambiguous_regex_and_classification_drift():
    # Ambiguous pattern matching multiple times fails unless occurrence is explicit
    with pytest.raises(ValueError, match="Ambiguous locator"):
        get("murphy_2025_ttpi_wp10", {"type": "regex", "pattern": r"(\d+) per cent"}, unit="pct")
    # Classification standard mismatch fails (e.g. ANZSCO -> OSCA)
    with pytest.raises(ValueError, match="Classification standard changed"):
        get(
            "abs_eeh_may2025_cube4_occ",
            {"type": "csv_cell", "row": 30, "col": 6, "expected_classification": "OSCA"},
            unit="hours_per_week",
        )


def test_refresh_drift_guard_50pct():
    check_refresh_drift(100.0, 140.0, "ok_move")
    with pytest.raises(ValueError, match="Refresh drift alert"):
        check_refresh_drift(100.0, 160.0, "too_large_move")


def test_whole_file_ast_literal_and_band_ban():
    model_files = list(sorted((ROOT / "scripts").glob("*model*.py"))) + list(
        sorted((ROOT / "packages").rglob("*.py"))
    )
    from scripts.check_package import is_legacy_literal_file

    for path in model_files:
        rel = path.relative_to(ROOT).as_posix()
        violations = check_no_unwrapped_literals(path.read_text(encoding="utf-8"), legacy=is_legacy_literal_file(rel))
        assert not violations, f"{path.relative_to(ROOT)} has unwrapped literals/Band bypasses: {violations}"
    assert check_no_unwrapped_literals("x = Band(1.0, 2.0, 3.0)")
    assert check_no_unwrapped_literals("x = 0.04")


def test_three_closures_and_stock_flow_invariant():
    s0 = [56.0 + t * 3.0 for t in range(10)]
    ref = [s0[t] - (t + 1) * 0.6 for t in range(10)]
    sp = [(s0[t] - ref[t]) * 0.25 for t in range(10)]
    r, u, n = build_reemployment_path(10, 0.65, 0.10)

    # Bad fiscal closure fails
    with pytest.raises(ValueError, match="Fiscal closure violated"):
        run_gni_bridge(
            s0_nom_b=s0, reform_nom_b=ref, spillover_nom_b=sp,
            existing_residents=Band(27e6, 28e6, 29e6, unit="p"),
            cpi=Band(0.02, 0.025, 0.03, unit="r"),
            meb_rate=Band(0.16, 0.34, 0.48, unit="m"),
            labour_share=Band(0.7, 0.72, 0.75, unit="s"),
            old_annual_wage_aud=Band(55000, 60000, 65000, unit="a"),
            normal_turnover_rate=Band(0.16, 0.21, 0.26, unit="r"),
            baseline_workforce=Band(500000, 550000, 600000, unit="w"),
            reemployed_share_by_year=r, unemployed_share_by_year=u, nilf_share_by_year=n,
            new_use_productivity_ratio=Band(0.95, 1.05, 1.15, unit="r"),
            carer_penalty_rate=Band(0.15, 0.28, 0.45, unit="r"),
            non_market_care_rate=Band(0.08, 0.15, 0.25, unit="r"),
            fiscal_closure={"tax_cut_share": 1.0, "debt_repay_share": 1.0, "spending_share": 0.0},
            mc_draws=50,
        )

    # Valid run satisfies stock-flow invariant: cumulative displaced <= cumulative cut
    res = run_gni_bridge(
        s0_nom_b=s0, reform_nom_b=ref, spillover_nom_b=sp,
        existing_residents=Band(27e6, 28e6, 29e6, unit="p"),
        cpi=Band(0.02, 0.025, 0.03, unit="r"),
        meb_rate=Band(0.16, 0.34, 0.48, unit="m"),
        labour_share=Band(0.7, 0.72, 0.75, unit="s"),
        old_annual_wage_aud=Band(55000, 60000, 65000, unit="a"),
        normal_turnover_rate=Band(0.16, 0.21, 0.26, unit="r"),
        baseline_workforce=Band(500000, 550000, 600000, unit="w"),
        reemployed_share_by_year=r, unemployed_share_by_year=u, nilf_share_by_year=n,
        new_use_productivity_ratio=Band(0.95, 1.05, 1.15, unit="r"),
        carer_penalty_rate=Band(0.15, 0.28, 0.45, unit="r"),
        non_market_care_rate=Band(0.08, 0.15, 0.25, unit="r"),
        fiscal_closure={"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0},
        mc_draws=50,
    )
    assert sum(res["central"]["newly_displaced_workers"]) <= sum(res["central"]["delta_headcount_cut"]) + 1e-6


def test_oia_declining_schedule():
    flows = [1.0] * 40
    npv = compute_oia_declining_npv(flows)
    assert npv > 12.0 and npv < 14.5


def test_productivity_ratio_derived_from_jsa_and_no_all_occupations_average():
    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    assert "new_use_productivity_ratio" not in payload["inputs"]["assumptions"]
    pr = payload["inputs"]["sourced"]["new_use_productivity_ratio"]
    assert pr["provenance"]["kind"] == "derived"
    assert 0.95 < pr["low"] < pr["central"] < pr["high"] < 1.12
    # Ensure All occupations row (45) is never referenced in packages/ndis/bridge_model.py
    model_src = (ROOT / "packages" / "ndis" / "bridge_model.py").read_text(encoding="utf-8")
    assert "All occupations" not in model_src


def test_assumption_diff_requires_changed_because():
    from scripts.check_param_diff import diff_assumptions

    old_p = {
        "inputs": {
            "assumptions": {
                "carer_penalty_rate": {
                    "low": 0.15, "central": 0.28, "high": 0.45,
                    "provenance": {"no_source_reason": "Unidentified causal elasticity."},
                }
            }
        }
    }
    # Silent central nudge without changed_because -> FAILS
    silent_nudge = {
        "inputs": {
            "assumptions": {
                "carer_penalty_rate": {
                    "low": 0.15, "central": 0.10, "high": 0.45,
                    "provenance": {"no_source_reason": "Unidentified causal elasticity."},
                }
            }
        }
    }
    res_fail = diff_assumptions(old_p, silent_nudge)
    assert not res_fail["ok"]
    assert any("changed_because" in e for e in res_fail["errors"])

    # With substantive changed_because -> PASSES
    explained = {
        "inputs": {
            "assumptions": {
                "carer_penalty_rate": {
                    "low": 0.15, "central": 0.25, "high": 0.45,
                    "provenance": {
                        "no_source_reason": "Unidentified causal elasticity.",
                        "changed_because": "Updated after blind review of carer labour supply.",
                    },
                }
            }
        }
    }
    res_ok = diff_assumptions(old_p, explained)
    assert res_ok["ok"], res_ok["errors"]


def test_reconciliation_report_cumulative_two_orders_and_residual_cap():
    from scripts.policy_validator import validate_reconciliation_report

    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    rec = json.loads((ROOT / "data" / "ndis_reconciliation.json").read_text(encoding="utf-8"))
    model_end = float(payload["economic_impact"]["gni_npv_7pct_mc"]["central"])
    assert "adds_up_exact" not in rec
    assert rec["independent_end_matches_model"] is True
    assert validate_reconciliation_report(rec, model_end) == []
    assert abs(rec["residual_b"]) <= 0.05 * abs(rec["total_delta_b"])

    # Seeded failure: |residual| > 5% of |total_delta| must fail
    bad_rec = dict(rec, residual_b=2.0)
    errs = validate_reconciliation_report(bad_rec, model_end)
    assert any("exceeds 5%" in e for e in errs)


def test_material_assumption_requires_why_not_derived():
    import copy

    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    # Current payload passes because spillover_ratio_s3r (14.3% > 10%) carries why_not_derived
    assert validate_model_output(payload)["ok"]

    # Removing why_not_derived from a >10% variance assumption must FAIL
    mut = copy.deepcopy(payload)
    mut["inputs"]["assumptions"]["spillover_ratio_s3r"]["provenance"].pop("why_not_derived", None)
    res = validate_model_output(mut)
    assert not res["ok"]
    assert any("why_not_derived" in e and "spillover_ratio_s3r" in e for e in res["errors"])


def test_template_ast_hygiene_ban_on_literals_clamps_and_hardcoded_closures():
    for path in sorted((ROOT / "core" / "templates").glob("*.py")):
        if path.name in {"__init__.py", "base.py"}:
            continue
        violations = check_template_hygiene(path.read_text(encoding="utf-8"))
        assert not violations, f"{path.name} failed template AST hygiene: {violations}"

    # Seeded failures: each pattern must be caught
    assert check_template_hygiene("d = {'fiscal_closure_ok': True}")
    assert check_template_hygiene("d = {'residual_b': 0.0}")
    assert check_template_hygiene("x = max(0.0, gross - deliv)")
    assert check_template_hygiene("x = c_gni * 0.65")


def test_band_sample_calibrates_low_and_high_as_exact_p10_p90():
    import random
    from core.band import monte_carlo_summary

    b = Band(low=10.0, central=20.0, high=35.0, unit="u")
    rng = random.Random(42)
    draws = [b.sample(rng) for _ in range(10_000)]
    s = monte_carlo_summary(draws, b.central)
    assert abs(s["p10"] - 10.0) < 0.5
    assert abs(s["p50"] - 20.0) < 0.5
    assert abs(s["p90"] - 35.0) < 0.5

    # Physical domain bounds: non-negative rates/MEB never go < 0; shares stay in [0, 1]
    rate_b = Band(low=0.16, central=0.34, high=0.48, unit="meb_rate")
    share_b = Band(low=0.15, central=0.30, high=0.90, unit="share_of_cth_saving")
    for z in (-5.0, -3.0, 0.0, 3.0, 5.0):
        assert rate_b.sample_from_z(z) >= 0.0
        sv = share_b.sample_from_z(z)
        assert 0.0 <= sv <= 1.0


def test_run2b_fix_entry_barrier_zero_dissipation_and_fiscal_cost_plus_meb():
    import copy
    from core.templates.base import check_entry_barrier_closures
    from core.templates.entry_barrier import run_entry_barrier

    # 0% rent dissipation is allowed (undissipated rent is pure transfer -> 0 rent gain)
    cfg = {
        "affected_market_size_b": 100.0,
        "price_wedge_pct": 0.10,
        "demand_elasticity_sr": 0.5,
        "demand_elasticity_lr": 1.0,
        "rent_share_of_wedge": 0.60,
        "rent_dissipation_share": 0.0,
        "direct_budget_cost_b": 1.0,
        "meb_rate": 0.34,
    }
    out = run_entry_barrier(cfg)
    assert out["micro_diagnostics"]["dissipated_rent_gain_b"] == pytest.approx(0.0, abs=1e-6)
    # Direct fiscal cost + MEB = -1.0 * (1 + 0.34) = -1.34
    assert out["micro_diagnostics"]["direct_fiscal_gni_impact_b"] == pytest.approx(-1.34, abs=1e-6)
    assert all(out["closures"].values())

    # Seeded failures: independent closure checks MUST fail when emitted outputs are corrupted
    bad_fiscal = copy.deepcopy(out)
    bad_fiscal["budget_impact"]["central"]["ten_year_net_nom_b"] += 0.5
    assert check_entry_barrier_closures(cfg, bad_fiscal)["fiscal_closure_ok"] is False

    bad_res = copy.deepcopy(out)
    bad_res["micro_diagnostics"]["undissipated_rent_transfer_b"] = 0.0
    assert check_entry_barrier_closures(cfg, bad_res)["resource_closure_ok"] is False

    bad_out = copy.deepcopy(out)
    bad_out["economic_impact"]["central"]["npv_real_7pct_b"] += 5.0
    assert check_entry_barrier_closures(cfg, bad_out)["output_closure_ok"] is False

    # Missing meb_rate when direct_budget_cost_b != 0 must raise ValueError
    cfg_no_meb = dict(cfg)
    del cfg_no_meb["meb_rate"]
    with pytest.raises(ValueError, match="meb_rate"):
        run_entry_barrier(cfg_no_meb)


def test_run2b_fix_ndis_delivery_clause_split_mc_and_diagnostics():
    from core.templates.spending_change import compute_emtr_and_notches, run_spending_change

    # Hand-computed known-answer test for co-payment-on-spending EMTR and notches ($30k support spending)
    s30k = compute_emtr_and_notches(
        {
            "base_income_tax_mtr": 0.32,
            "support_spending_aud": 30_000.0,
            "taper_start_aud": 165_000.0,
            "taper_end_aud": 220_000.0,
            "taper_rate": 0.15,
            "taper_band_cap_aud": 5_000.0,
            "cliff_notches": [
                {"income_aud": 220_000.0, "prev_rate": 0.15, "new_rate": 0.25, "prev_cap_aud": 5_000.0, "new_cap_aud": 12_500.0},
            ],
        }
    )
    # 0.15 * $30,000 / $55,000 = 0.081818 -> EMTR = 0.401818 (NOT 0.47)
    assert s30k["extra_emtr_from_taper"] == pytest.approx(0.15 * 30_000.0 / 55_000.0, abs=1e-5)
    assert s30k["max_continuous_emtr"] == pytest.approx(0.32 + 0.15 * 30_000.0 / 55_000.0, abs=1e-5)
    # (0.25 - 0.15) * $30,000 = $3,000 (NOT $7,500 cap difference)
    assert s30k["max_notch_drop_aud"] == pytest.approx(3_000.0, abs=1e-6)

    from packages.ndis.config import build_ndis_spending_change_config

    out = run_spending_change(build_ndis_spending_change_config(include_delivery_costs=True))
    md = out["micro_diagnostics"]
    emtr = md["emtr_and_notches_schedule_2"]
    # Derive expected EMTR and max notch analytically from stated inputs (never copied from output)
    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    non_sil_avg = float(payload["inputs"]["sourced"]["non_sil_avg_payment_aud"]["central"])
    plan_share = float(emtr["non_exempt_plan_share"]["central"])
    assert emtr["non_exempt_plan_share"]["unit"] == "share_of_participant_plan"
    expected_s = non_sil_avg * plan_share
    expected_emtr = 0.32 + min(0.15 * expected_s, 5_000.0) / 55_000.0
    expected_notch_275k = min(0.40 * expected_s, 22_000.0) - min(0.25 * expected_s, 12_500.0)
    assert emtr["max_continuous_emtr"] == pytest.approx(expected_emtr, abs=1e-5)
    assert emtr["notch_incomes_aud"] == [220_000.0, 275_000.0, 330_000.0]
    assert emtr["max_notch_drop_aud"] == pytest.approx(expected_notch_275k, abs=0.05)
    assert "01_rule_means_testing_2027.md" in emtr["rule_source"]
    assert "Schedule 4" in md["delivery_allocation_note"]
    lr1 = md["long_run_side_line_schedule_1"]
    assert lr1["included_in_10yr_headline"] is False
    assert lr1["npv_oia_declining_low_b"] < 0.0 < lr1["npv_oia_declining_high_b"]
    assert md["delivery_reconciliation_step"]["step"] == "delivery_costs_admin_tribunal_delay"
    # Per-clause delivery allocation keeps residual small (near 0, not -$0.295B)
    assert abs(out["per_clause"]["interaction_residual_gni_b"]) < 0.05
    # Per-clause MC P10/P90 must NOT be fixed 0.65 / 1.35 ratios
    for c in out["per_clause"]["clauses"]:
        g = c["gni_npv_7pct_central_b"]
        mc = c["gni_npv_7pct_mc"]
        assert mc["p10"] < mc["p90"]
        assert abs(mc["p10"] / g - 0.65) > 0.01 or abs(mc["p90"] / g - 1.35) > 0.01
    # Declared correlations reflect both pairs
    dc = out["economic_impact"]["declared_correlations_used"]
    assert dc["spillover_carer"] > 0.0 and dc["cohort_spillover"] > 0.0


def _check_core_law_agnostic(core_sources: dict[str, str], package_names: list[str]) -> list[str]:
    """
    Verify no file under `core/` imports from `packages/` or `scripts/`, or
    references any package directory name discovered under `packages/` outside
    legacy test names inside `MUTATION_TEST_MAP`.
    """
    import re

    structural_patterns = [
        r"\bfrom\s+packages\b",
        r"\bimport\s+packages\b",
        r"\bfrom\s+scripts\b",
        r"\bimport\s+scripts\b",
        r"reforms/package/",
    ]
    pkg_patterns = [rf"\b{re.escape(pkg)}\b" for pkg in package_names if pkg]
    violations: list[str] = []
    for rel_path, txt in core_sources.items():
        # Strip MUTATION_TEST_MAP block (which holds frozen Run 2a test function names)
        scrubbed = re.sub(r"MUTATION_TEST_MAP[\s\S]*?\n\}\n", "\n", txt)
        for pat in structural_patterns + pkg_patterns:
            if re.search(pat, scrubbed, flags=re.IGNORECASE):
                violations.append(f"{rel_path} matched forbidden pattern {pat!r}")
    return violations


def test_core_is_law_and_package_agnostic():
    """
    Layout rule: `core/` and `core/templates/` are general. Dynamically checks
    every package name under `packages/` against every file under `core/`, plus
    a seeded failing fixture proving a new package leaked into `core/` is caught.
    """
    from core.templates.spending_change import run_spending_change
    from packages.ndis.config import build_ndis_spending_change_config

    pkg_names = sorted(
        p.name
        for p in (ROOT / "packages").iterdir()
        if p.is_dir() and not p.name.startswith("_")
    )
    assert "ndis" in pkg_names
    core_sources = {
        str(p.relative_to(ROOT)): p.read_text(encoding="utf-8")
        for p in sorted((ROOT / "core").rglob("*.py"))
    }
    violations = _check_core_law_agnostic(core_sources, pkg_names)
    assert not violations, f"Law/package-specific coupling found in core/: {violations}"

    # Seeded failures (SKILL.md rule 3): a second package leaked into core/ must fail
    seeded_import = _check_core_law_agnostic(
        {"core/templates/bad_tpl.py": "from packages.epbc_energy import cfg\n"},
        ["ndis", "epbc_energy"],
    )
    assert seeded_import, "Seeded package import in core/ was not caught"
    seeded_name = _check_core_law_agnostic(
        {"core/templates/bad_tpl.py": "if pkg == 'epbc_energy':\n    pass\n"},
        ["ndis", "epbc_energy"],
    )
    assert seeded_name, "Seeded second-package name in core/ was not caught"

    # Seeded failure: precomputed `base_payload` back door must be rejected
    cfg_bad = build_ndis_spending_change_config(include_delivery_costs=False)
    cfg_bad["base_payload"] = {"budget_impact": {}, "economic_impact": {}}
    with pytest.raises(ValueError, match="base_payload"):
        run_spending_change(cfg_bad)


