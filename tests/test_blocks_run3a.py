"""
Run 3a — Frozen Acceptance Tests for Building Blocks, Recipe Rule & Stage 3c Recipes
====================================================================================
Written and committed BEFORE Run 3b/3c implementation (test-only commit).
Existing 54 tests remain green; block/recipe execution tests fail on
`NotImplementedError` until implemented in 3b and 3c.

Frozen Stage 3c replication targets (selected here before implementation):
  1. `tax_change`: Murphy (2025) `murphy_2025_ttpi_wp10`, GST MEB = 26% (factor-of-2
     order-of-magnitude check for CGE vs partial-equilibrium Harberger, flagged).
  2. `compliance_burden`: OIA RBM Framework (June 2026) `oia_rbm_framework_2026`,
     scaled business hourly labour rate $91.54/hr ($52.31 x 1.75) in OIA formula
     `hours x rate x frequency x entities` (exact match).
  3. `transfer_change`: Services Australia Payments Guide (Sep 2026)
     `services_australia_payments_guide_2026`, Age Pension single income test
     ($226/fn free area, 50c/$ taper + 18% base MTR = 68% EMTR; no flagging allowed).
     NDIS Schedule 2 is the known-answer test (not a replication).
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
from core.templates import compliance_burden, tax_change, transfer_change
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
BLOCK_MUTATION_SOURCE_PATCHES: dict[str, tuple[str, str, str]] = {}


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
    # Clean recipe using core/blocks + named unit conversion PASSES
    clean_recipe = (
        "from core.blocks import AUD_PER_BILLION\n"
        "from core.blocks.harberger_dwl import compute_harberger_dwl\n"
        "def run_demo(cfg):\n"
        "    dwl = compute_harberger_dwl(cfg['e'], cfg['w'], cfg['m'])\n"
        "    return {'gni_b': dwl / AUD_PER_BILLION}\n"
    )
    assert check_recipe_rule(clean_recipe, kind="recipe") == []

    # Clean package using core.derive() + registered clause-saving function PASSES
    clean_pkg = (
        "from core import derive\n"
        "def build_clause_saving(participants, avg_cost, resp):\n"
        "    return [participants * avg_cost * resp]\n"
        "def load_cfg(a, b):\n"
        "    return derive('multiply', [a, b], unit='AUD')\n"
    )
    assert check_recipe_rule(clean_pkg, kind="package", clause_saving_funcs={"build_clause_saving"}) == []

    # Seeded failure 1: inline Harberger arithmetic in recipe
    bad_inline = "def run_demo(e, wedge, market):\n    return 0.5 * e * wedge ** 2 * market\n"
    assert check_recipe_rule(bad_inline, kind="recipe")

    # Seeded failure 2: workaround via math.prod
    bad_prod = "import math\ndef run_demo(e, wedge, market):\n    return math.prod([0.5, e, wedge, wedge, market])\n"
    assert check_recipe_rule(bad_prod, kind="recipe")

    # Seeded failure 3: recipe calling a local helper defined in its own module
    bad_helper = "def _my_helper(x):\n    return x\ndef run_demo(x):\n    return _my_helper(x)\n"
    assert check_recipe_rule(bad_helper, kind="recipe")

    # Seeded failure 4: package module with an NPV loop outside a clause-saving function
    bad_pkg_npv = (
        "def build_cfg(flows, r):\n"
        "    return sum(cf / ((1.0 + r) ** (t + 1)) for t, cf in enumerate(flows))\n"
    )
    assert check_recipe_rule(bad_pkg_npv, kind="package", clause_saving_funcs={"build_clause_saving"})

    # Seeded failure 5: registered clause-saving function that discounts
    bad_clause_disc = (
        "def build_clause_saving(flows, r):\n"
        "    return [cf / ((1.0 + r) ** (t + 1)) for t, cf in enumerate(flows)]\n"
    )
    assert check_recipe_rule(bad_clause_disc, kind="package", clause_saving_funcs={"build_clause_saving"})


def test_live_recipes_and_packages_obey_recipe_rule():
    """Enforces Recipe Rule on live `core/templates/*.py` (passes after Run 3b rebuild)."""
    for name in ("entry_barrier.py", "spending_change.py"):
        src = (ROOT / "core" / "templates" / name).read_text(encoding="utf-8")
        violations = check_recipe_rule(src, kind="recipe")
        assert not violations, f"core/templates/{name} violates Recipe Rule: {violations}"


# ============================================================================
# 2. BUILDING-BLOCK TESTS (KNOWN-ANSWER, PROPERTIES, UNITS, SEEDED FAILURES)
# ============================================================================
def test_block_harberger_dwl_known_answer_properties_and_units():
    # Known answer: 0.5 * 1.0 * 0.10**2 * 100.0 = 0.50
    dwl = harberger_dwl.compute_harberger_dwl(1.0, 0.10, 100.0)
    assert dwl == pytest.approx(0.50, abs=PROP_TOL)
    # Near-miss (~20% error) would not match
    assert abs(dwl - 0.60) > 0.05
    # Limits
    assert harberger_dwl.compute_harberger_dwl(1.0, 0.0, 100.0) == pytest.approx(0.0, abs=PROP_TOL)
    assert harberger_dwl.compute_harberger_dwl(0.0, 0.10, 100.0) == pytest.approx(0.0, abs=PROP_TOL)
    # Strict monotonicity & linear scale in market
    assert harberger_dwl.compute_harberger_dwl(1.0, 0.12, 100.0) > dwl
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
    # Conservation: parts sum to wedge * market = 10.0
    assert (res["resource_saving"] + res["dissipated_rent_gain"] + res["undissipated_rent_transfer"]) == pytest.approx(10.0, abs=PROP_TOL)
    # d=0.0 allowed (pure transfer -> 0 rent gain)
    res0 = rent_split.compute_rent_split(0.10, 100.0, 0.60, 0.0)
    assert res0["dissipated_rent_gain"] == pytest.approx(0.0, abs=PROP_TOL)
    # M8 seeded fail: d=1.0 rejected per frozen Run 2a requirement; wedge=25 rejected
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
    # Elasticity-implied consumer incidence: e_s / (e_s + e_d) = 1 / 4 = 0.25
    assert pt["implied_consumer_share"] == pytest.approx(0.25, abs=PROP_TOL)
    assert pt["implied_central"]["consumer_benefit"] == pytest.approx(2.5, abs=PROP_TOL)
    assert pt["implied_central"]["producer_retained"] == pytest.approx(7.5, abs=PROP_TOL)


def test_block_behavioural_ramp_le_chatelier_and_default_path():
    path = behavioural_ramp.compute_behavioural_ramp(0.5, 1.0, 10)
    assert len(path) == 10
    assert path[0] == pytest.approx(0.5, abs=PROP_TOL)
    assert path[1] == pytest.approx(0.75, abs=PROP_TOL)
    assert all(x == pytest.approx(1.0, abs=PROP_TOL) for x in path[2:])
    # Seeded failure: SR > LR violates Le Chatelier (M2)
    with pytest.raises(ValueError):
        behavioural_ramp.compute_behavioural_ramp(1.2, 1.0, 10)


def test_block_compliance_cost_case_and_time_modes_and_d3():
    # Mode A (case-based): 10,000 * $1,000 + 3% * $1B = $40m; MEB 0.34 -> $53.6m social cost
    c_case = compliance_cost.compute_compliance_cost(
        10_000, 1_000.0, delay_failure_share=0.03, gross_saving_aud=1e9, meb_rate=0.34,
        touchpoints_before=5.0, touchpoints_after=2.0,
    )
    assert c_case["direct_cost_aud"] == pytest.approx(10_000_000.0, abs=1e-2)
    assert c_case["leakage_aud"] == pytest.approx(30_000_000.0, abs=1e-2)
    assert c_case["total_cost_aud"] == pytest.approx(40_000_000.0, abs=1e-2)
    assert c_case["social_cost_with_meb_aud"] == pytest.approx(53_600_000.0, abs=1e-2)
    assert c_case["touchpoints_delta"] == pytest.approx(-3.0, abs=PROP_TOL)
    # Mode B (OIA RBM time-based): 1,000 firms * 10 hrs * $91.54/hr * 1/yr = $915,400
    c_time = compliance_cost.compute_compliance_cost(1_000, 10.0, hourly_wage_aud=91.54, frequency_per_year=1.0)
    assert c_time["direct_cost_aud"] == pytest.approx(915_400.0, abs=1e-2)
    # Unit check: delay_failure_share = 3.0 (>1) raises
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
    expected_flat = sum(cf / ((1.07) ** (t + 1)) for t, cf in enumerate(flows10))
    assert pv_flat == pytest.approx(expected_flat, abs=PROP_TOL)
    # Agreement with independent policy_validator.compute_real_npv (validator rounds to 3dp)
    assert round(pv_flat, 3) == pytest.approx(compute_real_npv(flows10, 0.07), abs=PROP_TOL)
    # OIA declining schedule (40 yrs) agreement with independent validator
    flows40 = [1.0] * 40
    pv_decl = discount.compute_present_value(flows40, schedule=discount.OIA_DECLINING_SCHEDULE)
    assert round(pv_decl, 3) == pytest.approx(compute_oia_declining_npv(flows40), abs=PROP_TOL)
    # Seeded disagreement (~20% perturbed flow does NOT match)
    assert abs(round(discount.compute_present_value([1.2 * x for x in flows10], rate=0.07), 3) - compute_real_npv(flows10, 0.07)) > 1.0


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
    # Correlated range strictly wider than uncorrelated (a & b both reduce output and move together)
    u_w = out["uncorrelated"]["p90"] - out["uncorrelated"]["p10"]
    c_w = out["correlated"]["p90"] - out["correlated"]["p10"]
    assert c_w > u_w
    # Every declared band appears in OAT uncertainty table & sums to ~100%
    oat_names = {r["input"] for r in out["uncertainty_by_input"]}
    assert oat_names == {"a", "b", "c"}
    assert sum(r["variance_share_pct"] for r in out["uncertainty_by_input"]) == pytest.approx(100.0, abs=0.5)
    # Seed stability reported for core + 2 fixed seeds
    assert len(out["seed_stability"]) >= 2
    # Seeded failure: non-PSD correlation matrix raises ValueError
    with pytest.raises(ValueError, match="PSD|positive|definite|correlation"):
        monte_carlo.run_monte_carlo(
            bands, _eval, correlations={("a", "b"): 0.9, ("b", "c"): 0.9, ("a", "c"): -0.9}, draws=50
        )


def test_block_per_clause_loo_and_interaction_residual():
    clauses = [
        {"clause_unit": "Clause A", "losers": [{"group": "Group A", "class": "rent"}]},
        {"clause_unit": "Clause B", "losers": [{"group": "Group B", "class": "can_adjust"}]},
    ]

    def _eval_sub(disabled: set[str]) -> tuple[float, float]:
        a = 0.0 if "Clause A" in disabled else 10.0
        b = 0.0 if "Clause B" in disabled else 20.0
        # Non-linear interaction term 0.05 * a * b = 10.0 when both on
        return (a + b, a + b + 0.05 * a * b)

    out = per_clause.run_per_clause_loo(clauses, _eval_sub)
    # Total GNI = 40; without A = 20 -> A = 20; without B = 10 -> B = 30; residual = 40 - 50 = -10
    assert out["interaction_residual_gni_b"] == pytest.approx(-10.0, abs=PROP_TOL)


def test_block_additionality_known_answer_and_inframarginal_meb():
    res = additionality.compute_additionality(10.0, 0.30, 0.34)
    assert res["additional_outlay"] == pytest.approx(3.0, abs=PROP_TOL)
    assert res["inframarginal_transfer"] == pytest.approx(7.0, abs=PROP_TOL)
    assert res["inframarginal_meb_cost"] == pytest.approx(2.38, abs=PROP_TOL)
    with pytest.raises(ValueError):
        additionality.compute_additionality(10.0, 30.0, 0.34)


# ============================================================================
# 3. NDIS 5 CLAUSE-LEVEL INPUTS RESTORED IN SHARED MONTE CARLO (RUN 3b)
# ============================================================================
def test_ndis_five_clause_inputs_in_mc_and_oat():
    """All 5 clause-level NDIS inputs must be sampled in MC and appear in uncertainty_by_input."""
    payload = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    oat = {r["input"]: r["variance_share_pct"] for r in payload["economic_impact"]["uncertainty_by_input"]}
    required_five = (
        "sch1_cohort_response",
        "sch1_iga_delay_years",
        "sch2_cohort_response",
        "sch3_casemix_efficiency",
        "sch4_intermediary_pricing",
    )
    for k in required_five:
        assert k in oat, f"Clause-level NDIS input '{k}' missing from uncertainty_by_input"
        assert oat[k] > 0.0, f"Clause-level NDIS input '{k}' has 0% variance share"


# ============================================================================
# 4. STAGE 3c NEW RECIPES (STRICT SCHEMA, KNOWN-ANSWER, PROPERTIES, REPLICATION)
# ============================================================================
def test_recipe_tax_change_known_answer_properties_and_replication():
    # Strict schema: unknown key & undeclared `mode` key must raise ValueError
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
        "concession_outlay_b": 0.0,
        "additionality_share": 0.50,
    }
    out = tax_change.run_tax_change(base_cfg)
    assert out["micro_diagnostics"]["diamond_mirrlees_intermediate_tax_flag"] is True
    with pytest.raises(ValueError):
        tax_change.run_tax_change({**base_cfg, "mode": "secret_branch"})

    # Frozen Stage 3c replication target: Murphy (2025) GST MEB = 26% (factor-of-2 CGE order-of-magnitude check)
    murphy_gst_meb = get("murphy_2025_ttpi_wp10", {"type": "regex", "pattern": r"GST\s+(\d+)%", "scale": 0.01}, unit="meb")
    assert murphy_gst_meb.central == pytest.approx(0.26, abs=1e-4)
    gst_out = tax_change.run_tax_change({**base_cfg, "tax_rate_change_pct": 0.10, "is_intermediate_input_tax": False})
    implied_meb = abs(gst_out["micro_diagnostics"]["implied_partial_eq_meb"])
    assert 0.5 * murphy_gst_meb.central <= implied_meb <= 2.0 * murphy_gst_meb.central


def test_recipe_compliance_burden_known_answer_properties_and_oia_replication():
    # Frozen Stage 3c replication target: OIA RBM Framework (June 2026) scaled hourly rate $91.54/hr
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
    # 10,000 * (12 - 2) * $91.54 = $9,154,000/yr = $0.009154B/yr
    assert out["economic_impact"]["central"]["gni_level_delta_b"][0] == pytest.approx(0.009154, abs=PROP_TOL)
    assert out["micro_diagnostics"]["touchpoints_delta"] == pytest.approx(-3.0, abs=PROP_TOL)
    with pytest.raises(ValueError):
        compliance_burden.run_compliance_burden({**cfg, "unknown_key": 1.0})


def test_recipe_transfer_change_known_answer_properties_and_sa_replication():
    # Frozen Stage 3c replication target (ZERO flagging allowed):
    # Services Australia Payments Guide (Sep 2026): Age Pension single $226/fn free area, 50c/$ taper
    free_area_fn = get(
        "services_australia_payments_guide_2026",
        {"type": "regex", "pattern": r"income free area is \$(\d+) per fortnight for singles"},
        unit="AUD_per_fortnight",
    )
    taper_cents = get(
        "services_australia_payments_guide_2026",
        {"type": "regex", "pattern": r"reduces\s+the rate of payment by (\d+) cents for singles", "scale": 0.01},
        unit="rate",
    )
    assert free_area_fn.central == pytest.approx(226.0, abs=1e-4)
    assert taper_cents.central == pytest.approx(0.50, abs=1e-4)

    cfg = {
        "eligible_population": 100_000.0,
        "annual_payment_aud": 10_000.0,
        "take_up_rate": 0.80,
        "means_test_schedule": {
            "base_income_tax_mtr": 0.18,
            "taper_start_aud": free_area_fn.central * 26.0,
            "taper_end_aud": free_area_fn.central * 26.0 + 50_000.0,
            "taper_rate": taper_cents.central,
            "cliff_notches": [],
        },
        "labour_supply_response_sr": 0.0,
        "labour_supply_response_lr": 0.0,
        "admin_cost_b": 0.05,
        "meb_rate": 0.34,
    }
    out = transfer_change.run_transfer_change(cfg)
    # Age Pension single EMTR in 18% bracket = 0.18 + 0.50 = 0.68
    assert out["micro_diagnostics"]["emtr_and_notches"]["max_continuous_emtr"] == pytest.approx(0.68, abs=PROP_TOL)
    # Transfer itself is NEVER a GNI gain: with zero labour-supply gain & positive fiscal/admin cost, GNI <= 0
    assert out["economic_impact"]["central"]["npv_real_7pct_b"] < 0.0
    with pytest.raises(ValueError):
        transfer_change.run_transfer_change({**cfg, "package_id": "secret_branch"})


# ============================================================================
# 5. SUBPROCESS BLOCK MUTATION HARNESS
# ============================================================================
def test_block_mutation_harness_source_patches():
    """Apply each populated patch in BLOCK_MUTATION_SOURCE_PATCHES in an isolated copy and assert mapped tests fail."""
    if not BLOCK_MUTATION_SOURCE_PATCHES:
        return
    for mut_name, (rel_path, before, after) in BLOCK_MUTATION_SOURCE_PATCHES.items():
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "repo"
            shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
            target = dst / rel_path
            src = target.read_text(encoding="utf-8")
            assert before in src, f"Patch snippet for {mut_name} not found in {rel_path}"
            target.write_text(src.replace(before, after, 1), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "tests/test_blocks_run3a.py"],
                cwd=str(dst),
                capture_output=True,
                text=True,
                timeout=60,
            )
            assert proc.returncode != 0, f"Block mutation '{mut_name}' survived test_blocks_run3a.py!"
