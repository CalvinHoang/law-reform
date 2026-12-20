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
    from test_templates_run2a import _synthetic_spending_change_config

    pkg_names = sorted(
        p.name
        for p in (ROOT / "packages").iterdir()
        if p.is_dir() and not p.name.startswith("_")
    )
    assert "migration" in pkg_names
    core_sources = {
        str(p.relative_to(ROOT)): p.read_text(encoding="utf-8")
        for p in sorted((ROOT / "core").rglob("*.py"))
    }
    violations = _check_core_law_agnostic(core_sources, pkg_names)
    assert not violations, f"Law/package-specific coupling found in core/: {violations}"

    # Seeded failures (SKILL.md rule 3): a second package leaked into core/ must fail
    seeded_import = _check_core_law_agnostic(
        {"core/templates/bad_tpl.py": "from packages.epbc_energy import cfg\n"},
        ["migration", "epbc_energy"],
    )
    assert seeded_import, "Seeded package import in core/ was not caught"
    seeded_name = _check_core_law_agnostic(
        {"core/templates/bad_tpl.py": "if pkg == 'epbc_energy':\n    pass\n"},
        ["migration", "epbc_energy"],
    )
    assert seeded_name, "Seeded second-package name in core/ was not caught"

    # Seeded failure: precomputed `base_payload` back door must be rejected
    cfg_bad = _synthetic_spending_change_config()
    cfg_bad["base_payload"] = {"budget_impact": {}, "economic_impact": {}}
    with pytest.raises(ValueError, match="base_payload"):
        run_spending_change(cfg_bad)


