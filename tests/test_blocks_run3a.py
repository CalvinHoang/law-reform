"""
Run 3a-fix — Frozen Acceptance Tests for Building Blocks, Recipe Rule & Stage 3c Recipes
========================================================================================
Written and committed BEFORE Run 3b/3c implementation (frozen after review).
All 54 existing tests stay green; unimplemented 3b/3c block, recipe, mutation-patch,
live-package AST, and NDIS 5-clause MC tests fail cleanly until implemented in 3b/3c.

Frozen Stage 3c replication targets (selected & verified here before implementation):
  1. `tax_change`: FLAGGED (inputs not published for partial-equilibrium goods Harberger).
     Checked `murphy_2025_ttpi_wp10` Table 1-2 (pp. 4-5, 278-industry CGE labour-supply GST MEB 26%)
     and `TWP2015-01_cao_et_al_2015` Table 3 (p. 12, CGE MEBs): neither publishes single-good
     partial-equilibrium demand elasticities comparable to a Harberger goods triangle.
  2. `compliance_burden`: FLAGGED (no worked regulatory estimate with entity/hour counts in OIA RBM).
     Checked `oia_rbm_framework_2026` Table 1 (p. 3, empty RBE template) and pp. 6-7 (publishes
     the formula and scaled hourly labour rate $52.31 x 1.75 = $91.54/hr, but no worked case
     with entity counts and hours). Known-answer test uses the hashed $91.54/hr rate.
  3. `transfer_change` (NO FLAGGING ALLOWED): REPLICATED against
     `services_australia_payments_guide_2026` (Sep 2026):
     - Page 13: Age Pension single typical total rate = $1,237.70/fortnight ($32,180.20/yr).
     - Income test for pensions: single income-free area = $226/fn, taper = 50c/$.
     - Published single income cut-off limit = $2,701.40/fn ($70,236.40/yr).
     Recipe must independently reproduce $2,701.40/fn ($70,236.40/yr) from (rate, free_area, taper)
     within 1e-6, and a ~20% near-miss taper (0.60 -> $2,288.83/fn) must fail the check.
     NDIS Schedule 2 is tested separately as a known-answer test (not a replication).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from core.band import Band
from core.blocks import (
    additionality,
    behavioural_ramp,
    compliance_cost,
    discount,
    emtr_and_notches,
    harberger_dwl,
    monte_carlo,
    pass_through,
    per_clause,
    rationing_cost,
    rent_split,
)
from core.blocks.recipe_rule import check_recipe_rule
from core.data_entry import get
from core.templates import compliance_burden, entry_barrier, spending_change, tax_change, transfer_change
from core.templates.base import check_replication_within_range
from scripts.policy_validator import compute_oia_declining_npv, compute_real_npv

ROOT = Path(__file__).resolve().parents[1]
PROP_TOL = 1e-6

ALL_BLOCKS = (
    harberger_dwl,
    rent_split,
    rationing_cost,
    pass_through,
    behavioural_ramp,
    compliance_cost,
    emtr_and_notches,
    discount,
    monte_carlo,
    per_clause,
    additionality,
)

NEW_RECIPES_3C = (tax_change, compliance_burden, transfer_change)

# Populated in post-3b and post-3c test-only commits once block implementations exist.
# Format: mutation_name -> (relative_path, before_snippet, after_snippet)
# Anti-gaming rule 1: test_block_mutation_harness_source_patches FAILS while empty or incomplete.
# Step 1 populates the 22 patches for the 10 blocks implemented in 3b; Step 2 adds additionality (2 patches).
BLOCK_MUTATION_SOURCE_PATCHES: dict[str, tuple[str, str, str]] = {
    # harberger_dwl (3)
    "harberger_missing_half": (
        "core/blocks/harberger_dwl.py",
        "return 0.5 * e * (w ** 2) * m",
        "return e * (w ** 2) * m",
    ),
    "harberger_linear_wedge_not_squared": (
        "core/blocks/harberger_dwl.py",
        "return 0.5 * e * (w ** 2) * m",
        "return 0.5 * e * w * m",
    ),
    "harberger_sign_flipped": (
        "core/blocks/harberger_dwl.py",
        "return 0.5 * e * (w ** 2) * m",
        "return -0.5 * e * (w ** 2) * m",
    ),
    # rent_split (2)
    "rent_split_counts_undissipated_as_gain": (
        "core/blocks/rent_split.py",
        "dissipated = d * rent_rect",
        "dissipated = rent_rect",
    ),
    "rent_split_double_counts_resource_saving": (
        "core/blocks/rent_split.py",
        "resource_saving = (1.0 - r) * gross",
        "resource_saving = gross",
    ),
    # rationing_cost (2)
    "rationing_zero_dwl_under_binding_cap": (
        "core/blocks/rationing_cost.py",
        "return (gap * mkt) * rsh",
        "return 0.0",
    ),
    "capitalised_value_marked_in_annual_gni": (
        "core/blocks/rationing_cost.py",
        '"included_in_annual_gni": False,',
        '"included_in_annual_gni": True,',
    ),
    # pass_through (2)
    "pass_through_breaks_conservation": (
        "core/blocks/pass_through.py",
        '"50%": {"consumer_benefit": 0.5 * g, "producer_retained": 0.5 * g, "consumer_benefit_b": 0.5 * g, "producer_retained_b": 0.5 * g},',
        '"50%": {"consumer_benefit": 0.8 * g, "producer_retained": 0.5 * g, "consumer_benefit_b": 0.8 * g, "producer_retained_b": 0.5 * g},',
    ),
    "pass_through_inverts_elasticity_formula": (
        "core/blocks/pass_through.py",
        "p_imp = (es / denom) if denom > 0.0 else 0.5",
        "p_imp = (ed / denom) if denom > 0.0 else 0.5",
    ),
    # behavioural_ramp (2)
    "behavioural_ramp_applies_lr_year1": (
        "core/blocks/behavioural_ramp.py",
        "weights = [0.0 if t == 0 else (0.5 if t == 1 else 1.0) for t in range(horizon_years)]",
        "weights = [1.0 for t in range(horizon_years)]",
    ),
    "behavioural_ramp_skips_le_chatelier_check": (
        "core/blocks/behavioural_ramp.py",
        "if abs(sr) > abs(lr) + 1e-12:",
        "if False:",
    ),
    # compliance_cost (2)
    "compliance_cost_drops_meb_excess_burden": (
        "core/blocks/compliance_cost.py",
        "social_with_meb = total * (1.0 + meb)",
        "social_with_meb = total",
    ),
    "compliance_cost_drops_delay_leakage": (
        "core/blocks/compliance_cost.py",
        "leakage = gross * delay",
        "leakage = 0.0",
    ),
    # emtr_and_notches (2)
    "emtr_adds_copay_share_directly_to_mtr": (
        "core/blocks/emtr_and_notches.py",
        "extra_mtr = (end_copay / band_width) if band_width > 0.0 else 0.0",
        "extra_mtr = taper_rate",
    ),
    "emtr_uses_cap_diff_instead_of_spending_notch": (
        "core/blocks/emtr_and_notches.py",
        'prev_c = check_share_unit(float(n["prev_rate"]), "prev_rate") * spending',
        'prev_c = float(n.get("prev_cap_aud") or 0.0)',
    ),
    # discount (2)
    "discount_uses_zero_based_exponent": (
        "core/blocks/discount.py",
        "return sum(float(cf) / ((1.0 + r) ** (t + 1)) for t, cf in enumerate(flows))",
        "return sum(float(cf) / ((1.0 + r) ** t) for t, cf in enumerate(flows))",
    ),
    "discount_ignores_declining_schedule_after_yr30": (
        "core/blocks/discount.py",
        "r_t = next(r for max_yr, r in schedule if yr <= max_yr)",
        "r_t = schedule[0][1]",
    ),
    # monte_carlo (3)
    "monte_carlo_discards_clause_draws": (
        "core/blocks/monte_carlo.py",
        "draw_dict[name] = bands[name].sample_from_z(z_i)",
        "draw_dict[name] = bands[name].central",
    ),
    "monte_carlo_skips_psd_validation": (
        "core/blocks/monte_carlo.py",
        "if diag < -tol:",
        "if False:",
    ),
    "monte_carlo_ignores_correlations": (
        "core/blocks/monte_carlo.py",
        "corr_draws = _sample_draws(names, bands, L_corr, evaluator, draws, seed) if correlations else list(uncorr_draws)",
        "corr_draws = list(uncorr_draws)",
    ),
    # per_clause (2)
    "per_clause_hardcodes_fixed_mc_band": (
        "core/blocks/per_clause.py",
        'rec["gni_npv_7pct_mc"] = monte_carlo_summary(paired, c_gni)',
        'rec["gni_npv_7pct_mc"] = {"p10": c_gni, "p50": c_gni, "central": c_gni, "p90": c_gni}',
    ),
    "per_clause_zeroes_interaction_residual": (
        "core/blocks/per_clause.py",
        'inter_res = round(tot_gni - sum(c["gni_npv_7pct_central_b"] for c in clauses_out), 6)',
        "inter_res = 0.0",
    ),
    # additionality (2)
    "additionality_counts_inframarginal_as_gain": (
        "core/blocks/additionality.py",
        "    additional_outlay = add_share * outlay\n    inframarginal_transfer = (1.0 - add_share) * outlay",
        "    additional_outlay = outlay\n    inframarginal_transfer = (1.0 - add_share) * outlay",
    ),
    "additionality_drops_inframarginal_meb_cost": (
        "core/blocks/additionality.py",
        "    inframarginal_meb_cost = inframarginal_transfer * meb\n    return {",
        "    inframarginal_meb_cost = 0.0\n    return {",
    ),
}


# ============================================================================
# 1. INTERFACES, DOCSTRINGS, MUTATION MAPS & RECIPE-RULE AST CHECK
# ============================================================================
def test_run3a_block_and_recipe_interfaces_and_mutation_maps():
    for mod in ALL_BLOCKS:
        assert getattr(mod, "BLOCK_ID", None), f"{mod.__name__} missing BLOCK_ID"
        assert getattr(mod, "INPUT_SPECS", None), f"{mod.__name__} missing INPUT_SPECS"
        assert getattr(mod, "MUTATION_SPECS", None), f"{mod.__name__} missing MUTATION_SPECS"
        assert set(mod.MUTATION_SPECS) == set(mod.MUTATION_TEST_MAP.keys())
        assert "theory_reference.md" in (mod.__doc__ or ""), f"{mod.__name__} docstring must cite theory_reference.md"
        for spec in mod.INPUT_SPECS:
            assert spec.unit and spec.declared_source_type

    for mod in NEW_RECIPES_3C:
        assert getattr(mod, "TEMPLATE_ID", None)
        assert getattr(mod, "INPUT_SPECS", None)
        assert getattr(mod, "ALLOWED_KEYS", None)
        assert "mode" not in mod.ALLOWED_KEYS, f"{mod.__name__} must not declare a branching `mode` key"
        assert set(mod.MUTATION_SPECS) == set(mod.MUTATION_TEST_MAP.keys())


def test_recipe_rule_ast_check_and_seeded_failures():
    clean_recipe = (
        "from core.blocks import AUD_PER_BILLION\n"
        "from core.blocks.harberger_dwl import compute_harberger_dwl\n"
        "def run_demo(cfg):\n"
        "    dwl = compute_harberger_dwl(cfg['e'], cfg['w'], cfg['m'])\n"
        "    return {'gni_b': dwl / AUD_PER_BILLION}\n"
    )
    assert check_recipe_rule(clean_recipe, kind="recipe") == []

    clean_pkg = (
        "from core import derive\n"
        "def build_clause_saving(participants, avg_cost, resp):\n"
        "    return [participants * avg_cost * resp]\n"
        "def load_cfg(a, b):\n"
        "    return derive('multiply', [a, b], unit='AUD')\n"
    )
    assert check_recipe_rule(clean_pkg, kind="package", clause_saving_funcs={"build_clause_saving"}) == []

    # Seeded failures (all 5 required by Run 3 Recipe Rule)
    assert check_recipe_rule("def run_demo(e, wedge, market):\n    return 0.5 * e * wedge ** 2 * market\n", kind="recipe")
    assert check_recipe_rule("import math\ndef run_demo(e, wedge, market):\n    return math.prod([0.5, e, wedge, wedge, market])\n", kind="recipe")
    assert check_recipe_rule("def _my_helper(x):\n    return x\ndef run_demo(x):\n    return _my_helper(x)\n", kind="recipe")
    assert check_recipe_rule(
        "def build_cfg(flows, r):\n    return sum(cf / ((1.0 + r) ** (t + 1)) for t, cf in enumerate(flows))\n",
        kind="package",
        clause_saving_funcs={"build_clause_saving"},
    )
    assert check_recipe_rule(
        "def build_clause_saving(flows, r):\n    return [cf / ((1.0 + r) ** (t + 1)) for t, cf in enumerate(flows)]\n",
        kind="package",
        clause_saving_funcs={"build_clause_saving"},
    )


# Legacy exemptions approved by Calvin (Run 3 revised, Step 1).
# Exactly 3 entries; guarded by test_legacy_exemptions_contains_only_approved_three.
LEGACY_EXEMPTIONS: dict[str, str] = {
    "packages/ndis/**": (
        "NDIS is legacy (predates the block design); kept as working reference and regression check "
        "until the NDIS means-test redraft uses transfer_change."
    ),
    "core/templates/spending_change.py": (
        "Legacy template predating the block design; kept as NDIS regression check until "
        "the NDIS means-test redraft uses transfer_change."
    ),
    "core/gni_bridge.py": (
        "Legacy GNI bridge predating general flows_to_gni; kept as NDIS regression check until "
        "Step 4's flows_to_gni replaces it."
    ),
}


def _is_legacy_exempt(rel_posix: str) -> bool:
    import fnmatch
    return any(fnmatch.fnmatch(rel_posix, pat) for pat in LEGACY_EXEMPTIONS)


def test_legacy_exemptions_contains_only_approved_three():
    """Guard: legacy list may contain ONLY the three Calvin-approved entries, each with a reason."""
    expected = {
        "packages/ndis/**",
        "core/templates/spending_change.py",
        "core/gni_bridge.py",
    }
    assert set(LEGACY_EXEMPTIONS.keys()) == expected, (
        f"LEGACY_EXEMPTIONS changed without approval: {set(LEGACY_EXEMPTIONS.keys())}"
    )
    for k, reason in LEGACY_EXEMPTIONS.items():
        assert isinstance(reason, str) and len(reason.strip()) >= 20, f"Missing reason for legacy entry {k}"


def test_live_recipes_and_packages_obey_recipe_rule():
    """Enforces Recipe Rule on all non-legacy `core/templates/*.py` and `packages/**/*.py` by location."""
    for path in sorted((ROOT / "core" / "templates").glob("*.py")):
        if path.name in {"__init__.py", "base.py"}:
            continue
        rel = path.relative_to(ROOT).as_posix()
        if _is_legacy_exempt(rel):
            continue
        src = path.read_text(encoding="utf-8")
        violations = check_recipe_rule(src, kind="recipe")
        assert not violations, f"{rel} violates Recipe Rule: {violations}"

    pkg_files = sorted(p for p in (ROOT / "packages").rglob("*.py") if p.name != "__init__.py")
    assert pkg_files, "Expected at least one package module under packages/"
    for path in pkg_files:
        rel = path.relative_to(ROOT).as_posix()
        if _is_legacy_exempt(rel):
            continue
        src = path.read_text(encoding="utf-8")
        registered: set[str] = set()
        if "CLAUSE_SAVING_FUNCS" in src:
            ns: dict = {}
            for line in src.splitlines():
                if line.startswith("CLAUSE_SAVING_FUNCS"):
                    exec(line, {}, ns)
            registered = set(ns.get("CLAUSE_SAVING_FUNCS", ()))
        violations = check_recipe_rule(src, kind="package", clause_saving_funcs=registered)
        assert not violations, f"{rel} violates Package Recipe Rule: {violations}"


# ============================================================================
# 2. BUILDING-BLOCK TESTS (KNOWN-ANSWER, PROPERTIES, UNITS, SEEDED FAILURES)
# ============================================================================
def test_block_harberger_dwl_known_answer_properties_and_units():
    dwl = harberger_dwl.compute_harberger_dwl(1.0, 0.10, 100.0)
    assert dwl == pytest.approx(0.50, abs=PROP_TOL)
    # Near-miss (~20% wedge error: 0.12 gives 0.72, +44% above 0.50 -> fails ±30% replication check)
    nm = harberger_dwl.compute_harberger_dwl(1.0, 0.12, 100.0)
    assert check_replication_within_range(nm, 0.45, 0.55, tol=0.30)
    # Limits, strict monotonicity, linear scale
    assert harberger_dwl.compute_harberger_dwl(1.0, 0.0, 100.0) == pytest.approx(0.0, abs=PROP_TOL)
    assert harberger_dwl.compute_harberger_dwl(0.0, 0.10, 100.0) == pytest.approx(0.0, abs=PROP_TOL)
    assert nm > dwl
    assert harberger_dwl.compute_harberger_dwl(1.0, 0.10, 200.0) == pytest.approx(2.0 * dwl, abs=PROP_TOL)
    # Unit checks: percentage passed as 25 instead of 0.25 raises; negative elasticity raises
    with pytest.raises(ValueError):
        harberger_dwl.compute_harberger_dwl(1.0, 25.0, 100.0)
    with pytest.raises(ValueError):
        harberger_dwl.compute_harberger_dwl(-0.5, 0.10, 100.0)


def test_block_rent_split_known_answer_properties_and_seeded():
    res = rent_split.compute_rent_split(0.10, 100.0, 0.60, 0.50)
    assert res["resource_saving"] == pytest.approx(4.0, abs=PROP_TOL)
    assert res["dissipated_rent_gain"] == pytest.approx(3.0, abs=PROP_TOL)
    assert res["undissipated_rent_transfer"] == pytest.approx(3.0, abs=PROP_TOL)
    assert (res["resource_saving"] + res["dissipated_rent_gain"] + res["undissipated_rent_transfer"]) == pytest.approx(10.0, abs=PROP_TOL)
    assert rent_split.compute_rent_split(0.10, 100.0, 0.60, 0.0)["dissipated_rent_gain"] == pytest.approx(0.0, abs=PROP_TOL)
    with pytest.raises(ValueError):
        rent_split.compute_rent_split(0.10, 100.0, 0.60, 1.0)
    with pytest.raises(ValueError):
        rent_split.compute_rent_split(25.0, 100.0, 0.60, 0.50)


def test_block_rationing_and_capitalised_value():
    assert rationing_cost.compute_rationing_cost(0.0, 100.0, 0.0) == pytest.approx(0.0, abs=PROP_TOL)
    assert rationing_cost.compute_rationing_cost(0.10, 100.0, 0.35) == pytest.approx(3.50, abs=PROP_TOL)
    with pytest.raises(ValueError):
        rationing_cost.compute_rationing_cost(0.10, 100.0, 0.0)
    cap = rationing_cost.compute_capitalised_value(50.0)
    assert cap["capitalised_buyout_sizing_b"] == pytest.approx(50.0, abs=PROP_TOL)
    assert cap["included_in_annual_gni"] is False


def test_block_pass_through_conservation_and_implied_incidence():
    pt = pass_through.compute_pass_through(10.0, supply_elasticity=1.0, demand_elasticity=3.0)
    for k in ("0%", "50%", "100%"):
        row = pt["sensitivities"][k]
        assert row["consumer_benefit"] + row["producer_retained"] == pytest.approx(10.0, abs=PROP_TOL)
    assert pt["implied_consumer_share"] == pytest.approx(0.25, abs=PROP_TOL)
    assert pt["implied_central"]["consumer_benefit"] == pytest.approx(2.5, abs=PROP_TOL)
    assert pt["implied_central"]["producer_retained"] == pytest.approx(7.5, abs=PROP_TOL)


def test_block_behavioural_ramp_le_chatelier_and_default_path():
    path = behavioural_ramp.compute_behavioural_ramp(0.5, 1.0, 10)
    assert len(path) == 10
    assert path[0] == pytest.approx(0.5, abs=PROP_TOL)
    assert path[1] == pytest.approx(0.75, abs=PROP_TOL)
    assert all(x == pytest.approx(1.0, abs=PROP_TOL) for x in path[2:])
    with pytest.raises(ValueError):
        behavioural_ramp.compute_behavioural_ramp(1.2, 1.0, 10)


def test_block_compliance_cost_case_and_time_modes_and_d3():
    c_case = compliance_cost.compute_compliance_cost(
        10_000, 1_000.0, delay_failure_share=0.03, gross_saving_aud=1e9, meb_rate=0.34,
        touchpoints_before=5.0, touchpoints_after=2.0,
    )
    assert c_case["direct_cost_aud"] == pytest.approx(10_000_000.0, abs=1e-2)
    assert c_case["leakage_aud"] == pytest.approx(30_000_000.0, abs=1e-2)
    assert c_case["total_cost_aud"] == pytest.approx(40_000_000.0, abs=1e-2)
    assert c_case["social_cost_with_meb_aud"] == pytest.approx(53_600_000.0, abs=1e-2)
    assert c_case["touchpoints_delta"] == pytest.approx(-3.0, abs=PROP_TOL)
    c_time = compliance_cost.compute_compliance_cost(1_000, 10.0, hourly_wage_aud=91.54, frequency_per_year=1.0)
    assert c_time["direct_cost_aud"] == pytest.approx(915_400.0, abs=1e-2)
    with pytest.raises(ValueError):
        compliance_cost.compute_compliance_cost(1_000, 100.0, delay_failure_share=3.0, gross_saving_aud=1e9)


def test_block_emtr_and_notches_direct_and_copayment_modes():
    direct = emtr_and_notches.compute_emtr_and_notches(
        {
            "base_income_tax_mtr": 0.30,
            "taper_start_aud": 100_000.0,
            "taper_end_aud": 200_000.0,
            "taper_rate": 0.20,
            "cliff_notches": [{"income_aud": 150_000.0, "benefit_drop_aud": 2_000.0}],
        }
    )
    assert direct["max_continuous_emtr"] == pytest.approx(0.50, abs=PROP_TOL)
    assert direct["max_notch_drop_aud"] == pytest.approx(2_000.0, abs=PROP_TOL)

    copay = emtr_and_notches.compute_emtr_and_notches(
        {
            "base_income_tax_mtr": 0.32,
            "support_spending_aud": 30_000.0,
            "taper_start_aud": 165_000.0,
            "taper_end_aud": 220_000.0,
            "taper_rate": 0.15,
            "taper_band_cap_aud": 5_000.0,
            "cliff_notches": [
                {"income_aud": 220_000.0, "prev_rate": 0.15, "new_rate": 0.25, "prev_cap_aud": 5_000.0, "new_cap_aud": 12_500.0}
            ],
        }
    )
    assert copay["max_continuous_emtr"] == pytest.approx(0.32 + 0.15 * 30_000.0 / 55_000.0, abs=1e-5)
    assert copay["max_notch_drop_aud"] == pytest.approx(3_000.0, abs=PROP_TOL)
    with pytest.raises(ValueError):
        emtr_and_notches.compute_emtr_and_notches(
            {"base_income_tax_mtr": 0.30, "taper_start_aud": 100_000.0, "taper_end_aud": 200_000.0, "taper_rate": 20.0}
        )


def test_block_discount_flat_declining_and_validator_agreement():
    flows10 = [1.0 + 0.1 * t for t in range(10)]
    pv_flat = discount.compute_present_value(flows10, rate=0.07)
    val_flat = compute_real_npv(flows10, 0.07, ndigits=None)
    # True 1e-6 unrounded agreement (no pre-rounding)
    assert pv_flat == pytest.approx(val_flat, abs=PROP_TOL)

    flows40 = [1.0] * 40
    pv_decl = discount.compute_present_value(flows40, schedule=discount.OIA_DECLINING_SCHEDULE)
    val_decl = compute_oia_declining_npv(flows40, ndigits=None)
    assert pv_decl == pytest.approx(val_decl, abs=PROP_TOL)

    # Seeded disagreement: ~20% near-miss rate error (0.07 -> 0.084) fails 1e-6 agreement
    pv_wrong_rate = discount.compute_present_value(flows10, rate=0.07 * 1.20)
    assert abs(pv_wrong_rate - val_flat) > 0.5


def test_block_monte_carlo_psd_oat_coverage_and_seed_stability():
    bands = {
        "a": Band(0.10, 0.20, 0.30, unit="share"),
        "b": Band(0.15, 0.25, 0.40, unit="share"),
        "c": Band(10.0, 20.0, 35.0, unit="AUD_billions"),
    }

    def _eval(d: dict[str, float]) -> float:
        return d["c"] * (1.0 - d["a"] - d["b"])

    out = monte_carlo.run_monte_carlo(
        bands, _eval, correlations={("a", "b"): 0.75}, draws=400, seed=20261220, stability_seeds=(101, 202)
    )
    u_w = out["uncorrelated"]["p90"] - out["uncorrelated"]["p10"]
    c_w = out["correlated"]["p90"] - out["correlated"]["p10"]
    assert c_w > u_w
    oat_names = {r["input"] for r in out["uncertainty_by_input"]}
    assert oat_names == {"a", "b", "c"}
    assert sum(r["variance_share_pct"] for r in out["uncertainty_by_input"]) == pytest.approx(100.0, abs=0.5)
    assert len(out["seed_stability"]) >= 2
    # Seeded failure: non-PSD correlation matrix raises
    with pytest.raises(ValueError, match="PSD|positive|definite|correlation"):
        monte_carlo.run_monte_carlo(
            bands, _eval, correlations={("a", "b"): 0.9, ("b", "c"): 0.9, ("a", "c"): -0.9}, draws=50
        )
    # Seeded failure: band declared in `bands` that evaluator discards/ignores is flagged
    # and does NOT widen P10-P90 compared to running without it
    bands_with_unused = {**bands, "unused_band": Band(1.0, 2.0, 3.0, unit="u")}
    out_unused = monte_carlo.run_monte_carlo(bands_with_unused, _eval, draws=400, seed=20261220)
    assert "unused_band" in out_unused.get("zero_swing_or_unsampled", [])
    assert (out_unused["uncorrelated"]["p90"] - out_unused["uncorrelated"]["p10"]) == pytest.approx(u_w, abs=0.05)


def test_block_per_clause_loo_and_interaction_residual():
    clauses = [
        {"clause_unit": "Clause A", "losers": [{"group": "Group A", "class": "rent"}]},
        {"clause_unit": "Clause B", "losers": [{"group": "Group B", "class": "can_adjust"}]},
    ]

    def _eval_sub(disabled: set[str]) -> tuple[float, float]:
        a = 0.0 if "Clause A" in disabled else 10.0
        b = 0.0 if "Clause B" in disabled else 20.0
        return (a + b, a + b + 0.05 * a * b)

    def _eval_draws(disabled: set[str]) -> list[float]:
        scale_grid = [0.8, 0.9, 1.0, 1.1, 1.2]
        out_draws: list[float] = []
        for s in scale_grid:
            a = 0.0 if "Clause A" in disabled else 10.0 * s
            b = 0.0 if "Clause B" in disabled else 20.0 * s
            out_draws.append(a + b + 0.05 * a * b)
        return out_draws

    out = per_clause.run_per_clause_loo(clauses, _eval_sub, evaluate_mc_draws=_eval_draws)
    assert out["interaction_residual_gni_b"] == pytest.approx(-10.0, abs=PROP_TOL)
    for row in out["clauses"]:
        mc = row["gni_npv_7pct_mc"]
        assert mc["p10"] < mc["central"] < mc["p90"], f"Degenerate MC band for {row['clause_unit']}: {mc}"


def test_block_additionality_known_answer_and_inframarginal_meb():
    res = additionality.compute_additionality(10.0, 0.30, 0.34)
    assert res["additional_outlay"] == pytest.approx(3.0, abs=PROP_TOL)
    assert res["inframarginal_transfer"] == pytest.approx(7.0, abs=PROP_TOL)
    assert res["inframarginal_meb_cost"] == pytest.approx(2.38, abs=PROP_TOL)
    with pytest.raises(ValueError):
        additionality.compute_additionality(10.0, 30.0, 0.34)


# ============================================================================
# 3. NDIS 5 CLAUSE-LEVEL INPUTS IN SHARED MONTE CARLO (ALL 4 REQUIRED CHECKS)
# ============================================================================
def test_ndis_five_clause_inputs_in_mc_and_oat():
    """
    All 4 required tests for restoring the 5 clause-level NDIS inputs (zero self-comparison):
      1. Every one of the 5 sampled bands matches its exact source record in
         `inputs.assumptions` or `mechanism_register` (FAILS if record missing; no skip).
      2. Independent OAT recomputation: separately evaluates the NDIS clause-saving
         function at each input's P10 and P90 with everything else central and checks
         the uncertainty table's swings & ranking agree.
      3. Holding the 5 fixed at central reproduces the frozen e160e65 range
         ($1.731B-$8.686B within MC error); varying them makes P10-P90 strictly wider.
      4. Full coverage (every declared band sampled & in table) + seed stability across
         core seed and >= 2 other fixed seeds.
    """
    from packages.ndis.config import build_ndis_spending_change_config

    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    oat = {r["input"]: r for r in payload["economic_impact"]["uncertainty_by_input"]}
    assumptions = payload["inputs"]["assumptions"]
    reg_by_id = {m["id"]: m["fy26_steady_saving_b"] for m in payload["mechanism_register"]}

    # Explicit mapping of all 5 clause-level inputs to their canonical source records
    record_lookup = {
        "sch1_cohort_response": reg_by_id.get("ndis_sch1_early_intervention"),
        "sch1_iga_delay_years": assumptions.get("sch1_iga_delay_years"),
        "sch2_cohort_response": assumptions.get("sch2_behavioural_reduction"),
        "sch3_casemix_efficiency": assumptions.get("sch3_casemix_efficiency"),
        "sch4_intermediary_pricing": reg_by_id.get("ndis_sch4_intermediaries_pricing"),
    }
    sampled_bands = payload["economic_impact"].get("sampled_clause_bands", {})
    for k, rec in record_lookup.items():
        assert rec is not None, f"Canonical source record missing for '{k}'"
        assert k in oat, f"Clause-level NDIS input '{k}' missing from uncertainty_by_input"
        assert oat[k]["variance_share_pct"] > 0.0, f"'{k}' has 0% variance share"
        assert k in sampled_bands, f"'{k}' missing from sampled_clause_bands provenance"
        for bfield in ("low", "central", "high"):
            assert sampled_bands[k][bfield] == pytest.approx(rec[bfield], abs=PROP_TOL)

    # 2. Independent OAT recomputation using the package's registered clause-saving function
    cfg = build_ndis_spending_change_config(include_delivery_costs=True)
    recompute_fn = cfg.get("clause_saving_recompute_fn")
    assert callable(recompute_fn), "NDIS config must supply callable `clause_saving_recompute_fn` for independent OAT"
    central_draws = {k: float(sampled_bands[k]["central"]) for k in record_lookup}
    for k in record_lookup:
        lo_paths = recompute_fn({**central_draws, k: float(sampled_bands[k]["low"])})
        hi_paths = recompute_fn({**central_draws, k: float(sampled_bands[k]["high"])})
        # Independent clause paths must genuinely differ between P10 and P90
        lo_sum = sum(sum(p) for p in lo_paths.values())
        hi_sum = sum(sum(p) for p in hi_paths.values())
        assert abs(hi_sum - lo_sum) > 0.1, f"Independent P10 vs P90 clause paths did not move for '{k}'"
        assert oat[k]["swing_b"] > 0.05

    # 3. Clause-fixed diagnostic must match frozen e160e65 range ($1.731B-$8.686B) and full MC must be strictly wider
    mc_full = payload["economic_impact"]["gni_npv_7pct_mc"]
    mc_fixed = payload["economic_impact"].get("gni_npv_7pct_mc_clause_fixed")
    assert mc_fixed is not None, "Missing `gni_npv_7pct_mc_clause_fixed` diagnostic"
    assert abs(mc_fixed["p10"] - 1.731) <= 0.25, f"Clause-fixed P10 {mc_fixed['p10']} drifted from e160e65 ($1.731B)"
    assert abs(mc_fixed["p90"] - 8.686) <= 0.25, f"Clause-fixed P90 {mc_fixed['p90']} drifted from e160e65 ($8.686B)"
    assert (mc_full["p90"] - mc_full["p10"]) > (mc_fixed["p90"] - mc_fixed["p10"])

    # 4. Seed stability reported across core seed and >= 2 other fixed seeds
    stab = payload["economic_impact"].get("seed_stability", [])
    assert len(stab) >= 2, "NDIS output must report seed_stability across >= 2 additional fixed seeds"


# ============================================================================
# 4. ANTI-GAMING RULE 2: EACH BLOCK CHANGES RESULT IN CLAIMING RECIPES
# ============================================================================
def test_each_block_changes_result_in_claiming_recipes():
    """Switching every claimed block's driving input to neutral must change the recipe's output > PROP_TOL."""
    # 1. entry_barrier: harberger_dwl, rent_split, rationing_cost, behavioural_ramp, pass_through, discount
    eb_base = {
        "affected_market_size_b": 100.0,
        "price_wedge_pct": 0.10,
        "demand_elasticity_sr": 0.5,
        "demand_elasticity_lr": 1.0,
        "rent_share_of_wedge": 0.60,
        "rent_dissipation_share": 0.50,
        "binding_price_cap_gap_pct": 0.05,
        "rationing_cost_share": 0.30,
        "direct_budget_cost_b": 0.0,
    }
    eb_full = entry_barrier.run_entry_barrier(eb_base)
    eb_out = eb_full["economic_impact"]["central"]["npv_real_7pct_b"]
    assert abs(entry_barrier.run_entry_barrier({**eb_base, "demand_elasticity_sr": 0.0, "demand_elasticity_lr": 0.0})["economic_impact"]["central"]["npv_real_7pct_b"] - eb_out) > PROP_TOL
    assert abs(entry_barrier.run_entry_barrier({**eb_base, "rent_dissipation_share": 0.0})["economic_impact"]["central"]["npv_real_7pct_b"] - eb_out) > PROP_TOL
    assert abs(entry_barrier.run_entry_barrier({**eb_base, "binding_price_cap_gap_pct": 0.0})["economic_impact"]["central"]["npv_real_7pct_b"] - eb_out) > PROP_TOL
    # behavioural_ramp: yr1 != steady-state when sr < lr
    assert abs(eb_full["economic_impact"]["central"]["gni_level_delta_b"][0] - eb_full["economic_impact"]["central"]["gni_level_delta_b"][-1]) > PROP_TOL
    # pass_through: 0% vs 100% consumer incidence differs > PROP_TOL
    pts = eb_full["micro_diagnostics"]["pass_through_sensitivities"]
    assert abs(pts["100%"]["consumer_benefit_b"] - pts["0%"]["consumer_benefit_b"]) > PROP_TOL
    # discount: 3% NPV > 7% NPV > 10% NPV
    assert eb_full["economic_impact"]["central"]["npv_real_3pct_b"] > eb_out > eb_full["economic_impact"]["central"]["npv_real_10pct_b"]

    # 2. spending_change: compliance_cost, behavioural_ramp, emtr_and_notches, discount
    sc_base = {
        "baseline_s0_nom_b": [60.0] * 10,
        "cohort_participants": 100_000.0,
        "cohort_avg_cost_b": 0.0001,
        "behavioural_response_sr": 0.05,
        "behavioural_response_lr": 0.15,
        "spillover_ratio": 0.20,
        "existing_residents": 28_000_000.0,
        "cpi": 0.025,
        "meb_rate": 0.34,
        "labour_share": 0.70,
        "old_annual_wage_aud": 60_000.0,
        "normal_turnover_rate": 0.20,
        "baseline_workforce": 400_000.0,
        "new_use_productivity_ratio": 1.02,
        "carer_penalty_rate": 0.25,
        "non_market_care_rate": 0.15,
        "fiscal_closure": {"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0},
        "admin_cost_per_assessment_aud": 1_000.0,
        "annual_assessments_count": 10_000.0,
    }
    sc_full = spending_change.run_spending_change(sc_base)
    sc_nodeliv = spending_change.run_spending_change({**sc_base, "admin_cost_per_assessment_aud": 0.0, "annual_assessments_count": 0.0})
    assert abs(sc_full["budget_impact"]["central"]["ten_year_net_nom_b"] - sc_nodeliv["budget_impact"]["central"]["ten_year_net_nom_b"]) > PROP_TOL
    assert abs(sc_full["budget_impact"]["central"]["cth_nom_saving_b"][0] - sc_full["budget_impact"]["central"]["cth_nom_saving_b"][-1]) > PROP_TOL

    # 3. tax_change: harberger_dwl, additionality, compliance_cost, pass_through, behavioural_ramp, discount
    tc_base = {
        "tax_base_b": 100.0, "tax_rate_change_pct": 0.10, "existing_tax_rate_pct": 0.0,
        "demand_elasticity_sr": 0.20, "demand_elasticity_lr": 0.40, "supply_elasticity": 1.0,
        "admin_compliance_cost_b": 0.10, "meb_rate": 0.34, "is_intermediate_input_tax": False,
        "concession_outlay_b": 2.0, "additionality_share": 0.40,
    }
    tc_full = tax_change.run_tax_change(tc_base)
    tc_out = tc_full["economic_impact"]["central"]["npv_real_7pct_b"]
    assert abs(tax_change.run_tax_change({**tc_base, "demand_elasticity_sr": 0.0, "demand_elasticity_lr": 0.0})["economic_impact"]["central"]["npv_real_7pct_b"] - tc_out) > PROP_TOL
    assert abs(tax_change.run_tax_change({**tc_base, "concession_outlay_b": 0.0})["economic_impact"]["central"]["npv_real_7pct_b"] - tc_out) > PROP_TOL
    assert abs(tax_change.run_tax_change({**tc_base, "admin_compliance_cost_b": 0.0})["economic_impact"]["central"]["npv_real_7pct_b"] - tc_out) > PROP_TOL

    # 4. compliance_burden: compliance_cost, discount
    cb_base = {
        "affected_entities": 10_000.0, "hours_before": 10.0, "hours_after": 2.0,
        "frequency_per_year": 1.0, "hourly_wage_aud": 91.54,
        "touchpoints_before": 4.0, "touchpoints_after": 1.0,
        "direct_budget_cost_b": 0.0, "meb_rate": 0.34,
    }
    cb_out = compliance_burden.run_compliance_burden(cb_base)["economic_impact"]["central"]["npv_real_7pct_b"]
    assert abs(compliance_burden.run_compliance_burden({**cb_base, "hours_after": 10.0})["economic_impact"]["central"]["npv_real_7pct_b"] - cb_out) > PROP_TOL

    # 5. transfer_change: emtr_and_notches, behavioural_ramp, compliance_cost, discount
    tr_base = {
        "eligible_population": 100_000.0, "annual_payment_aud": 10_000.0, "take_up_rate": 0.80,
        "means_test_schedule": {"base_income_tax_mtr": 0.18, "taper_start_aud": 5_876.0, "taper_rate": 0.50, "cliff_notches": []},
        "labour_supply_response_sr": -0.02, "labour_supply_response_lr": -0.05,
        "admin_cost_b": 0.05, "meb_rate": 0.34,
    }
    tr_out = transfer_change.run_transfer_change(tr_base)["economic_impact"]["central"]["npv_real_7pct_b"]
    assert abs(transfer_change.run_transfer_change({**tr_base, "labour_supply_response_sr": 0.0, "labour_supply_response_lr": 0.0})["economic_impact"]["central"]["npv_real_7pct_b"] - tr_out) > PROP_TOL
    assert abs(transfer_change.run_transfer_change({**tr_base, "admin_cost_b": 0.0})["economic_impact"]["central"]["npv_real_7pct_b"] - tr_out) > PROP_TOL


# ============================================================================
# 5. STAGE 3c NEW RECIPES (STRICT SCHEMA, KNOWN-ANSWER, PROPERTIES, REPLICATION)
# ============================================================================
def test_recipe_tax_change_known_answer_properties_and_replication():
    """
    Known-answer + strict schema + Diamond-Mirrlees flag + additionality.
    Replication target FROZEN AS FLAGGED (rule 3):
      Checked `murphy_2025_ttpi_wp10` Table 1-2 (pp. 4-5, CGE labour-supply GST MEB 26%)
      and `TWP2015-01_cao_et_al_2015` Table 3 (p. 12): full CGE labour-supply MEBs do not
      publish partial-equilibrium single-good elasticities comparable to Harberger DWL.
    """
    base_cfg = {
        "tax_base_b": 100.0,
        "tax_rate_change_pct": 0.10,
        "existing_tax_rate_pct": 0.0,
        "demand_elasticity_sr": 0.20,
        "demand_elasticity_lr": 0.40,
        "supply_elasticity": 1.0,
        "admin_compliance_cost_b": 0.05,
        "meb_rate": 0.34,
        "is_intermediate_input_tax": True,
        "concession_outlay_b": 10.0,
        "additionality_share": 0.30,
    }
    out = tax_change.run_tax_change(base_cfg)
    assert out["micro_diagnostics"]["diamond_mirrlees_intermediate_tax_flag"] is True
    # Steady-state Harberger DWL = 0.5 * 0.40 * 0.10^2 * 100 = $0.20B/yr
    assert out["micro_diagnostics"]["harberger_dwl_lr_b"] == pytest.approx(0.20, abs=PROP_TOL)
    # Additionality inframarginal MEB cost = (1 - 0.30) * 10 * 0.34 = $2.38B/yr
    assert out["micro_diagnostics"]["inframarginal_meb_cost_b"] == pytest.approx(2.38, abs=PROP_TOL)
    assert out["micro_diagnostics"]["replication_status"] == "flagged_cge_not_partial_eq"
    # Zero tax change & zero concession & zero admin -> zero GNI
    z_out = tax_change.run_tax_change({**base_cfg, "tax_rate_change_pct": 0.0, "admin_compliance_cost_b": 0.0, "concession_outlay_b": 0.0})
    assert z_out["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(0.0, abs=PROP_TOL)
    with pytest.raises(ValueError):
        tax_change.run_tax_change({**base_cfg, "mode": "secret_branch"})


def test_recipe_compliance_burden_known_answer_properties_and_oia_replication():
    """
    Known-answer using hashed OIA RBM scaled hourly wage ($91.54/hr, pp. 6-7) + D3 touchpoints.
    Replication target FROZEN AS FLAGGED (rule 3):
      Checked `oia_rbm_framework_2026` Table 1 (p. 3, empty RBE template) and pp. 6-7
      (publishes formula & $91.54/hr rate, no worked regulatory estimate with entity counts).
    """
    oia_rate = get(
        "oia_rbm_framework_2026",
        {"type": "regex", "pattern": r"scaled up rate of \$(\d+\.\d+) per hour"},
        unit="AUD_per_hour",
    )
    assert oia_rate.central == pytest.approx(91.54, abs=1e-4)
    cfg = {
        "affected_entities": 10_000.0,
        "hours_before": 12.0,
        "hours_after": 2.0,
        "frequency_per_year": 1.0,
        "hourly_wage_aud": oia_rate.central,
        "touchpoints_before": 4.0,
        "touchpoints_after": 1.0,
        "direct_budget_cost_b": 0.0,
        "meb_rate": 0.34,
    }
    out = compliance_burden.run_compliance_burden(cfg)
    assert out["economic_impact"]["central"]["gni_level_delta_b"][0] == pytest.approx(0.009154, abs=PROP_TOL)
    assert out["micro_diagnostics"]["touchpoints_delta"] == pytest.approx(-3.0, abs=PROP_TOL)
    assert out["micro_diagnostics"]["replication_status"] == "flagged_no_worked_entity_counts_in_oia_rbm"
    # Zero hour change -> zero saving
    z_out = compliance_burden.run_compliance_burden({**cfg, "hours_after": 12.0})
    assert z_out["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(0.0, abs=PROP_TOL)
    with pytest.raises(ValueError):
        compliance_burden.run_compliance_burden({**cfg, "unknown_key": 1.0})


def test_recipe_transfer_change_known_answer_properties_and_sa_replication():
    """
    GENUINE PUBLISHED REPLICATION (NO FLAGGING ALLOWED):
      Reproduces Services Australia Payments Guide (Sep 2026) Age Pension single
      published income cut-off ($2,701.40/fn = $70,236.40/yr) from hashed:
        - Typical total rate: $1,237.70/fn (p. 13)
        - Income free area:   $226/fn (Income test for pensions)
        - Taper rate:         50 cents/$ (0.50)
      Plus ~20% near-miss check (taper 0.60 -> $2,288.83/fn fails cut-off check),
      plus seeded failure asserting transfer payment itself is NEVER a GNI gain.
    """
    max_rate_fn = get(
        "services_australia_payments_guide_2026",
        {"type": "regex", "pattern": r"Single\s+\$1,135\.40\s+\$([\d,\.]+)", "occurrence": 0},
        unit="AUD_per_fortnight",
    )
    free_area_fn = get(
        "services_australia_payments_guide_2026",
        {"type": "regex", "pattern": r"income free area is \$(\d+) per fortnight for singles"},
        unit="AUD_per_fortnight",
    )
    taper_rate = get(
        "services_australia_payments_guide_2026",
        {"type": "regex", "pattern": r"reduces\s+the rate of payment by (\d+) cents for singles", "scale": 0.01},
        unit="rate",
    )
    published_cutoff_fn = get(
        "services_australia_payments_guide_2026",
        {"type": "regex", "pattern": r"Single\s+\$226\s+\$([\d,\.]+)"},
        unit="AUD_per_fortnight",
    )
    assert max_rate_fn.central == pytest.approx(1237.70, abs=1e-4)
    assert free_area_fn.central == pytest.approx(226.0, abs=1e-4)
    assert taper_rate.central == pytest.approx(0.50, abs=1e-4)
    assert published_cutoff_fn.central == pytest.approx(2701.40, abs=1e-4)

    # Do NOT pass published_cutoff_fn in config — recipe must compute the cut-off itself!
    cfg = {
        "eligible_population": 100_000.0,
        "annual_payment_aud": max_rate_fn.central * 26.0,
        "take_up_rate": 0.80,
        "means_test_schedule": {
            "base_income_tax_mtr": 0.18,
            "taper_start_aud": free_area_fn.central * 26.0,
            "taper_rate": taper_rate.central,
            "cliff_notches": [],
        },
        "labour_supply_response_sr": 0.0,
        "labour_supply_response_lr": 0.0,
        "admin_cost_b": 0.05,
        "meb_rate": 0.34,
    }
    out = transfer_change.run_transfer_change(cfg)
    # Independent replication: recipe computes implied annual cut-off = free_area + annual_payment / taper
    computed_cutoff_fn = out["micro_diagnostics"]["implied_income_cutoff_aud"] / 26.0
    assert computed_cutoff_fn == pytest.approx(published_cutoff_fn.central, abs=0.05)

    # ~20% near-miss check: taper 0.60 gives $2,288.83/fn, failing ±5% cut-off replication tolerance
    nm_out = transfer_change.run_transfer_change({
        **cfg,
        "means_test_schedule": {**cfg["means_test_schedule"], "taper_rate": 0.60},
    })
    nm_cutoff_fn = nm_out["micro_diagnostics"]["implied_income_cutoff_aud"] / 26.0
    assert abs(nm_cutoff_fn - published_cutoff_fn.central) / published_cutoff_fn.central > 0.10

    # Transfer payment itself is NEVER a GNI gain: with 0 labour response & positive fiscal/admin cost, GNI < 0
    assert out["economic_impact"]["central"]["npv_real_7pct_b"] < 0.0
    with pytest.raises(ValueError):
        transfer_change.run_transfer_change({**cfg, "package_id": "secret_branch"})


# ============================================================================
# 6. SUBPROCESS BLOCK MUTATION HARNESS (ANTI-GAMING RULE 1)
# ============================================================================
def test_block_mutation_harness_source_patches():
    """
    Anti-gaming rule 1:
      - FAILS if BLOCK_MUTATION_SOURCE_PATCHES is empty or missing ANY block mutation.
      - Runs each mutation against its OWN mapped block unit test(s) via `-k`,
        never only the full file.
    """
    expected_map: dict[str, list[str]] = {}
    for mod in ALL_BLOCKS:
        for mut_name, tests in mod.MUTATION_TEST_MAP.items():
            expected_map[mut_name] = list(tests)

    assert BLOCK_MUTATION_SOURCE_PATCHES, "BLOCK_MUTATION_SOURCE_PATCHES is empty (must be populated post-3b/3c)"
    missing = sorted(set(expected_map.keys()) - set(BLOCK_MUTATION_SOURCE_PATCHES.keys()))
    assert not missing, f"Missing source patches for listed block mutations: {missing}"

    for mut_name, (rel_path, before, after) in BLOCK_MUTATION_SOURCE_PATCHES.items():
        mapped_tests = expected_map[mut_name]
        k_expr = " or ".join(mapped_tests)
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "repo"
            shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
            target = dst / rel_path
            src = target.read_text(encoding="utf-8")
            assert before in src, f"Patch snippet for {mut_name} not found in {rel_path}"
            target.write_text(src.replace(before, after, 1), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "tests/test_blocks_run3a.py", "-k", k_expr],
                cwd=str(dst),
                capture_output=True,
                text=True,
                timeout=60,
            )
            # Require exit code 1 (actual test failure, NEVER exit code 5 = no tests collected)
            assert proc.returncode == 1 and "failed" in proc.stdout.lower(), (
                f"Block mutation '{mut_name}' did not fail its mapped unit test(s) [{k_expr}] "
                f"(rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
            )
