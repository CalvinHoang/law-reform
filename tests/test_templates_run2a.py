"""
Run 2a-fix Acceptance Tests — Mechanism Templates (NO IMPLEMENTATION YET)
=========================================================================
Written and committed BEFORE Run 2b implementation. Frozen only after Calvin's
review of Run 2a-fix.

Every seeded failure executes the actual template or check function on a bad
or near-miss (~20% error) input — ZERO constant arithmetic.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from core import get
from core.templates import (
    CORE_DISCOUNT_RATES,
    CORE_HORIZON_YEARS,
    ENTRY_BARRIER_INPUT_SPECS,
    ENTRY_BARRIER_MUTATION_SPECS,
    ENTRY_BARRIER_MUTATION_TEST_MAP,
    EVIDENCE_GRADES,
    REQUIRED_OUTPUT_KEYS,
    SPENDING_CHANGE_INPUT_SPECS,
    SPENDING_CHANGE_MUTATION_SPECS,
    SPENDING_CHANGE_MUTATION_TEST_MAP,
    check_cross_template_output_closure,
    check_duplicate_provision_text,
    check_material_evidence_grades,
    check_ndis_regression,
    check_replication_within_range,
    compute_emtr_and_notches,
    compute_long_run_side_line,
    run_entry_barrier,
    run_spending_change,
    validate_config_provenance,
)
from core.templates.base import VALID_SOURCE_TYPES
from scripts.check_test_governance import check_governance
from scripts.policy_validator import compute_oia_declining_npv

ROOT = Path(__file__).resolve().parents[1]
PROP_TOL = 1e-6
REPLICATION_TOL = 0.30
NDIS_REGRESSION_TOL = 0.005


def _synthetic_entry_barrier_config(**overrides) -> dict:
    cfg = {
        "affected_market_size_b": 100.0,
        "price_wedge_pct": 0.10,
        "demand_elasticity_sr": 0.50,
        "demand_elasticity_lr": 1.00,
        "rent_share_of_wedge": 0.60,
        "rent_dissipation_share": 0.50,
        "pass_through_rate": 1.00,
        "capitalised_licence_value_b": 50.0,
        "binding_price_cap_gap_pct": 0.0,
        "rationing_cost_share": 0.35,
        "direct_budget_cost_b": 0.0,
        "meb_rate": 0.34,
    }
    cfg.update(overrides)
    return cfg


def _synthetic_spending_change_config(**overrides) -> dict:
    cfg = {
        "baseline_s0_nom_b": [50.0] * CORE_HORIZON_YEARS,
        "cohort_participants": 100_000.0,
        "cohort_avg_cost_b": 0.0001,  # $100k/person -> $10B cohort spend
        "behavioural_response_sr": 0.05,
        "behavioural_response_lr": 0.10,
        "spillover_ratio": 0.25,
        "meb_rate": 0.34,
        "labour_share": 0.72,
        "old_annual_wage_aud": 60_000.0,
        "normal_turnover_rate": 0.20,
        "baseline_workforce": 500_000.0,
        "new_use_productivity_ratio": 1.02,
        "carer_penalty_rate": 0.28,
        "non_market_care_rate": 0.15,
        "cpi": 0.025,
        "existing_residents": 28_000_000.0,
        "admin_cost_per_assessment_aud": 0.0,
        "annual_assessments_count": 0.0,
        "tribunal_review_volume": 0.0,
        "tribunal_cost_per_case_aud": 0.0,
        "delivery_delay_failure_factor": 0.0,
        "fiscal_closure": {"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0},
    }
    cfg.update(overrides)
    return cfg


def _get_pc_five_industry_gva_2023_24_range_b() -> tuple[float, float]:
    """
    Fetch FY23-24 Current Prices GVA ($m -> $b) matching PC 2024 NCP Study
    Report's 2023-24 dollar base from hashed ABS Cat. 5204.0 Table 5
    (`abs_5204_table5_gva_by_industry.csv`, Row 75 = 2023-24):
      - Construction (E): Col 115
      - Wholesale trade (F): Col 116
      - Transport, postal and warehousing (I): Col 119
      - Professional, scientific and technical services (M): Col 123
      - Education and training (P): Col 126 (PC names "school education" only;
        returned as a range from 50% school-only share to 100% full line)
      - Health care and social assistance (Q): Col 127
    """
    non_educ_cols = (115, 116, 119, 123, 127)
    non_educ_b = 0.0
    for c in non_educ_cols:
        val = get(
            "abs_5204_table5_gva_by_industry",
            {"type": "csv_cell", "row": 75, "col": c, "expected_classification": "ANZSIC"},
            unit="AUD_millions",
        ).central
        non_educ_b += val / 1000.0
    educ_full_b = (
        get(
            "abs_5204_table5_gva_by_industry",
            {"type": "csv_cell", "row": 75, "col": 126, "expected_classification": "ANZSIC"},
            unit="AUD_millions",
        ).central
        / 1000.0
    )
    low_school_only_b = round(non_educ_b + 0.50 * educ_full_b, 3)
    high_full_educ_b = round(non_educ_b + educ_full_b, 3)
    return low_school_only_b, high_full_educ_b


# ============================================================================
# 1. INTERFACE, MUTATION-MAP, GOVERNANCE & PRIMARY-SOURCE CONTRACTS (pass in 2a)
# ============================================================================
def test_interface_specs_declare_source_types_and_core_conventions():
    assert CORE_HORIZON_YEARS == 10
    assert CORE_DISCOUNT_RATES == (0.03, 0.07, 0.10)
    assert set(EVIDENCE_GRADES.keys()) == {"A", "B", "C", "D"}
    for specs in (SPENDING_CHANGE_INPUT_SPECS, ENTRY_BARRIER_INPUT_SPECS):
        assert len(specs) >= 12
        for sp in specs:
            assert sp.name and sp.unit and sp.description
            assert sp.declared_source_type in VALID_SOURCE_TYPES
            assert isinstance(sp.band_required, bool)
    # Delivery cost inputs present on spending_change
    sc_names = {s.name for s in SPENDING_CHANGE_INPUT_SPECS}
    assert {
        "admin_cost_per_assessment_aud",
        "annual_assessments_count",
        "tribunal_review_volume",
        "tribunal_cost_per_case_aud",
        "delivery_delay_failure_factor",
    }.issubset(sc_names)
    # Rent dissipation mutation applies to entry_barrier ONLY, not spending_change
    assert "rent_counted_as_full_gain" in ENTRY_BARRIER_MUTATION_SPECS
    assert not any("rent" in m for m in SPENDING_CHANGE_MUTATION_SPECS)


def test_mutation_harness_maps_every_mutation_to_real_tests():
    """Explicit map contract: every MUTATION_SPECS item maps to existing test(s) in this module."""
    mod_tests = {k for k in globals() if k.startswith("test_")}
    for specs, tmap in (
        (SPENDING_CHANGE_MUTATION_SPECS, SPENDING_CHANGE_MUTATION_TEST_MAP),
        (ENTRY_BARRIER_MUTATION_SPECS, ENTRY_BARRIER_MUTATION_TEST_MAP),
    ):
        assert set(tmap.keys()) == set(specs)
        for mid, target_tests in tmap.items():
            assert len(target_tests) >= 1, f"Mutation {mid} has no target test"
            for tname in target_tests:
                assert tname in mod_tests, f"Mutation {mid} targets non-existent test {tname}"


def test_pc_2024_ncp_quotes_and_abs_5204_five_industry_gva_sourced():
    """Verify PC 2024 NCP L2.1 quotes & ABS 5204.0 2023-24 5-industry GVA range from hashed sources."""
    manifest = json.loads((ROOT / "sources" / "manifest.json").read_text(encoding="utf-8"))
    src = next(s for s in manifest["sources"] if s["id"] == "pc_ncp_modelling_2024")
    txt = (ROOT / src["extracted_path"]).read_text(encoding="utf-8")
    assert "L2 Occupational licensing Yes 5,155 10,332" in txt
    assert "increase in productivity of 0.8%" in txt
    assert "0.39% boost to GDP" in txt

    gva_low_b, gva_high_b = _get_pc_five_industry_gva_2023_24_range_b()
    assert 850.0 < gva_low_b < gva_high_b < 1000.0


def test_ci_test_governance_guards_catch_seeded_violations():
    """Real seeded checks on scripts/check_test_governance.py."""
    # Seeded fail 1: test count drops without `Removed tests:` listing
    errs_drop = check_governance(["tests/test_core_model.py"], "Refactor tests", 30, 28)
    assert any("Test count dropped" in e for e in errs_drop)
    # Passes when removed tests are explicitly listed
    assert check_governance(["tests/test_core_model.py"], "Cleanup\n\nRemoved tests: test_old_a, test_old_b", 30, 28) == []

    # Seeded fail 2: frozen test file modified in the same commit as implementation code
    errs_mix = check_governance(
        ["tests/test_templates_run2a.py", "core/templates/entry_barrier.py"],
        "Implement entry_barrier and tweak test",
        30,
        30,
    )
    assert any("Frozen test file" in e for e in errs_mix)
    # Passes when frozen test file is changed in its own commit
    assert check_governance(["tests/test_templates_run2a.py"], "Freeze Run 2a tests", 30, 35) == []


def test_replication_and_ndis_check_functions_catch_near_miss_seeded_failures():
    """Verify check_replication_within_range & check_ndis_regression catch ~20% near-misses."""
    # PC range [$5.155B, $10.332B], midpoint $7.744B; ±30% around midpoint = [$5.42B, $10.07B]
    assert check_replication_within_range(8.66, 5.155, 10.332, tol=REPLICATION_TOL) == []
    # Near-miss (+35% above midpoint -> $10.45B) fails check_replication_within_range
    assert check_replication_within_range(10.45, 5.155, 10.332, tol=REPLICATION_TOL)
    # Near-miss (-35% below midpoint -> $5.03B) fails check_replication_within_range
    assert check_replication_within_range(5.03, 5.155, 10.332, tol=REPLICATION_TOL)

    # NDIS regression (±0.5%): exact passes; 1% and 20% near-misses fail
    assert check_ndis_regression(5.949, 44.997, 5.949, 44.997, tol=NDIS_REGRESSION_TOL) == []
    assert check_ndis_regression(5.949 * 1.01, 44.997, 5.949, 44.997, tol=NDIS_REGRESSION_TOL)
    assert check_ndis_regression(5.949 * 1.20, 44.997, 5.949, 44.997, tol=NDIS_REGRESSION_TOL)


# ============================================================================
# 2. KNOWN-ANSWER HAND-COMPUTED TESTS (tolerance 1e-6)
# ============================================================================
def test_entry_barrier_known_answer_harberger_and_posner_tullock():
    """
    Hand-computed exact check (M8 + M2):
      Resource saving = $4.000000B, LR Harberger = $0.500000B, SR Harberger = $0.250000B,
      Dissipated rent = $3.000000B (undissipated $3.000000B excluded as transfer).
      Steady-state annual GNI = $7.500000B; Year 1 annual GNI = $7.250000B.
    """
    out = run_entry_barrier(_synthetic_entry_barrier_config())
    for k in REQUIRED_OUTPUT_KEYS:
        assert k in out
    assert out["horizon_years"] == CORE_HORIZON_YEARS
    assert tuple(out["discount_rates"]) == CORE_DISCOUNT_RATES

    flows = out["economic_impact"]["central"]["gni_level_delta_b"]
    assert flows[0] == pytest.approx(7.25, abs=PROP_TOL)
    assert flows[-1] == pytest.approx(7.50, abs=PROP_TOL)
    md = out["micro_diagnostics"]
    assert md["harberger_dwl_lr_b"] == pytest.approx(0.50, abs=PROP_TOL)
    assert md["dissipated_rent_gain_b"] == pytest.approx(3.00, abs=PROP_TOL)
    assert md["undissipated_rent_transfer_b"] == pytest.approx(3.00, abs=PROP_TOL)


def test_spending_change_c1_emtr_and_notches_known_answer():
    schedule = {
        "base_income_tax_mtr": 0.30,
        "taper_start_aud": 100_000,
        "taper_end_aud": 200_000,
        "taper_rate": 0.20,
        "cliff_notches": [{"income_aud": 150_000, "benefit_drop_aud": 2_000}],
    }
    res = compute_emtr_and_notches(schedule)
    assert res["max_continuous_emtr"] == pytest.approx(0.50, abs=PROP_TOL)
    assert 150_000 in res["notch_incomes_aud"]
    assert res["max_notch_drop_aud"] == pytest.approx(2_000.0, abs=PROP_TOL)


# ============================================================================
# 3. PROPERTY TESTS: CONSERVATION, SIGN, LIMITS, STRICT MONOTONICITY, SCALE (1e-6)
# ============================================================================
def test_entry_barrier_property_limits_sign_monotonicity_scale():
    z_wedge = run_entry_barrier(_synthetic_entry_barrier_config(price_wedge_pct=0.0))
    assert z_wedge["micro_diagnostics"]["harberger_dwl_lr_b"] == pytest.approx(0.0, abs=PROP_TOL)
    assert z_wedge["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(0.0, abs=PROP_TOL)

    z_elas = run_entry_barrier(_synthetic_entry_barrier_config(demand_elasticity_sr=0.0, demand_elasticity_lr=0.0))
    assert z_elas["micro_diagnostics"]["delta_quantity_pct_lr"] == pytest.approx(0.0, abs=PROP_TOL)
    assert z_elas["micro_diagnostics"]["harberger_dwl_lr_b"] == pytest.approx(0.0, abs=PROP_TOL)

    base = run_entry_barrier(_synthetic_entry_barrier_config())
    assert all(x >= 0.0 for x in base["economic_impact"]["central"]["gni_level_delta_b"])

    bigger = run_entry_barrier(_synthetic_entry_barrier_config(price_wedge_pct=0.12))
    assert bigger["micro_diagnostics"]["harberger_dwl_lr_b"] > base["micro_diagnostics"]["harberger_dwl_lr_b"]
    assert bigger["economic_impact"]["central"]["npv_real_7pct_b"] > base["economic_impact"]["central"]["npv_real_7pct_b"]

    # Scale at strict 1e-6 tolerance on unrounded flows & NPV
    doubled = run_entry_barrier(_synthetic_entry_barrier_config(affected_market_size_b=200.0))
    assert doubled["economic_impact"]["central"]["gni_level_delta_b"][-1] == pytest.approx(
        2.0 * base["economic_impact"]["central"]["gni_level_delta_b"][-1], abs=PROP_TOL
    )
    assert doubled["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(
        2.0 * base["economic_impact"]["central"]["npv_real_7pct_b"], abs=PROP_TOL
    )


def test_spending_change_property_conservation_limits_sign_monotonicity():
    z_cut = run_spending_change(_synthetic_spending_change_config(behavioural_response_sr=0.0, behavioural_response_lr=0.0))
    assert z_cut["budget_impact"]["central"]["ten_year_net_nom_b"] == pytest.approx(0.0, abs=PROP_TOL)
    assert z_cut["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(0.0, abs=PROP_TOL)

    base = run_spending_change(_synthetic_spending_change_config())
    assert base["closures"]["fiscal_closure_ok"] is True
    assert base["closures"]["resource_closure_ok"] is True
    assert base["closures"]["output_closure_ok"] is True
    assert base["budget_impact"]["central"]["ten_year_net_nom_b"] >= 0.0
    # M2 Le Chatelier: Year 1 SR response strictly <= steady-state LR response
    cth_s = base["budget_impact"]["central"]["cth_nom_saving_b"]
    assert cth_s[0] < cth_s[-1]

    # Seeded fail: SR > LR violates Le Chatelier
    with pytest.raises(ValueError, match="Le Chatelier|short-run|long-run"):
        run_spending_change(_synthetic_spending_change_config(behavioural_response_sr=0.15, behavioural_response_lr=0.10))

    hi_meb = run_spending_change(_synthetic_spending_change_config(meb_rate=0.45))
    assert hi_meb["economic_impact"]["central"]["npv_real_7pct_b"] > base["economic_impact"]["central"]["npv_real_7pct_b"]


# ============================================================================
# 4. MICRO & PRICE-THEORY TESTS + REAL SEEDED FAILURES
# ============================================================================
def test_entry_barrier_m2_m3_m8_m9_and_seeded_failures():
    base = run_entry_barrier(_synthetic_entry_barrier_config())
    assert set(base["micro_diagnostics"]["pass_through_sensitivities"].keys()) == {"0%", "50%", "100%"}

    # M2 seeded fail (SR > LR)
    with pytest.raises(ValueError, match="Le Chatelier|short-run|long-run"):
        run_entry_barrier(_synthetic_entry_barrier_config(demand_elasticity_sr=1.2, demand_elasticity_lr=1.0))

    # M8 seeded fail (extreme: d=1.0; near-miss: d=0.60 moves steady gain by exactly +$0.60B)
    with pytest.raises(ValueError, match="rent_dissipation_share"):
        run_entry_barrier(_synthetic_entry_barrier_config(rent_dissipation_share=1.0))
    nm_rent = run_entry_barrier(_synthetic_entry_barrier_config(rent_dissipation_share=0.60))
    assert nm_rent["economic_impact"]["central"]["gni_level_delta_b"][-1] == pytest.approx(8.10, abs=PROP_TOL)

    # M9 Capitalisation: capitalised value NEVER enters GNI NPV
    cap_zero = run_entry_barrier(_synthetic_entry_barrier_config(capitalised_licence_value_b=0.0))
    cap_50 = run_entry_barrier(_synthetic_entry_barrier_config(capitalised_licence_value_b=50.0))
    assert cap_zero["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(
        cap_50["economic_impact"]["central"]["npv_real_7pct_b"], abs=PROP_TOL
    )
    assert cap_50["micro_diagnostics"]["capitalised_loser_buyout_b"] == pytest.approx(50.0, abs=PROP_TOL)

    # M9 Price caps & rationing: binding cap reduces GNI via rationing DWL; 0 rationing cost raises ValueError
    cap_out = run_entry_barrier(_synthetic_entry_barrier_config(binding_price_cap_gap_pct=0.10, rationing_cost_share=0.35))
    assert cap_out["micro_diagnostics"]["price_cap_rationing_dwl_b"] > 0.0
    assert cap_out["economic_impact"]["central"]["npv_real_7pct_b"] < base["economic_impact"]["central"]["npv_real_7pct_b"]
    with pytest.raises(ValueError, match="rationing"):
        run_entry_barrier(_synthetic_entry_barrier_config(binding_price_cap_gap_pct=0.10, rationing_cost_share=0.0))


# ============================================================================
# 5. PC 2024 NCP L2.1 SCALE/IDENTITY REPLICATION (FROM HASHED ABS 5204.0 GVA)
# ============================================================================
def test_pc_2024_ncp_l2_1_scale_identity_replication_from_abs_gva():
    """
    Scale/identity check using hashed ABS 5204.0 Table 5 2023-24 GVA (matching
    PC's 2023-24 dollar base) for PC's 5 named industries with Education bounded
    from 50% school-only share ($895.1B) to 100% full line ($957.0B), and PC's
    0.8% productivity shock (L1304-1308). Checked against PC's published range
    [$5.155B, $10.332B] (±30%); CGE upper headline ($10.332B) is diagnostic only.
    """
    gva_low_b, gva_high_b = _get_pc_five_industry_gva_2023_24_range_b()
    for gva_b in (gva_low_b, gva_high_b):
        pc_cfg = _synthetic_entry_barrier_config(
            affected_market_size_b=gva_b,
            price_wedge_pct=0.008,
            demand_elasticity_sr=0.30,
            demand_elasticity_lr=0.60,
            rent_share_of_wedge=0.0,
            rent_dissipation_share=0.50,
            capitalised_licence_value_b=0.0,
            direct_budget_cost_b=0.0,
        )
        out = run_entry_barrier(pc_cfg)
        direct_gni_b = out["economic_impact"]["central"]["gni_level_delta_b"][-1]
        assert check_replication_within_range(direct_gni_b, 5.155, 10.332, tol=REPLICATION_TOL) == []

    # Real near-miss seeded fail: run template with 1.25% shock -> ~$12.0B fails check
    bad_out = run_entry_barrier(
        _synthetic_entry_barrier_config(
            affected_market_size_b=gva_high_b,
            price_wedge_pct=0.0125,
            demand_elasticity_sr=0.30,
            demand_elasticity_lr=0.60,
            rent_share_of_wedge=0.0,
            rent_dissipation_share=0.50,
            capitalised_licence_value_b=0.0,
            direct_budget_cost_b=0.0,
        )
    )
    assert check_replication_within_range(
        bad_out["economic_impact"]["central"]["gni_level_delta_b"][-1], 5.155, 10.332, tol=REPLICATION_TOL
    )


# ============================================================================
# 6. TWO-STEP NDIS REGRESSION + DELIVERY KNOWN-ANSWER + PER-CLAUSE + CORR
# ============================================================================
def test_delivery_costs_known_answer():
    """
    Hand-computed delivery cost check (1e-6):
      10,000 assessments/yr * $1,000 = $0.010B/yr
      500 tribunal reviews/yr * $10,000 = $0.005B/yr
      Direct admin+tribunal cost = $0.015B/yr ($0.150B over 10 years).
      With 0% delay/failure factor, 10-yr net Budget saving drops by exactly $0.150B.
    """
    no_deliv = run_spending_change(_synthetic_spending_change_config())
    with_deliv = run_spending_change(
        _synthetic_spending_change_config(
            admin_cost_per_assessment_aud=1_000.0,
            annual_assessments_count=10_000.0,
            tribunal_review_volume=500.0,
            tribunal_cost_per_case_aud=10_000.0,
            delivery_delay_failure_factor=0.0,
        )
    )
    assert with_deliv["micro_diagnostics"]["delivery_costs_10yr_nom_b"] == pytest.approx(0.150, abs=PROP_TOL)
    diff_budget = (
        no_deliv["budget_impact"]["central"]["ten_year_net_nom_b"]
        - with_deliv["budget_impact"]["central"]["ten_year_net_nom_b"]
    )
    assert diff_budget == pytest.approx(0.150, abs=PROP_TOL)


def test_ndis_two_step_regression_with_delivery_costs():
    """
    Step (i): NDIS on `spending_change` WITHOUT delivery costs reproduces
              Run 1.9e ($5.949B GNI / $44.997B Budget) within 0.5%.
    Step (ii): Adding delivery costs reduces net Budget & GNI headline and
               emits a named cumulative reconciliation step with |residual| <= 5%.
    """
    ref = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    ref_base = ref.get("without_delivery_costs", ref)
    ref_gni = ref_base["economic_impact"]["gni_npv_7pct_mc"]["central"]
    ref_budget = ref_base["budget_impact"]["central"]["ten_year_net_nom_b"]

    from packages.ndis.config import build_ndis_spending_change_config

    out_no_deliv = run_spending_change(build_ndis_spending_change_config(include_delivery_costs=False))
    errs = check_ndis_regression(
        out_no_deliv["economic_impact"]["gni_npv_7pct_mc"]["central"],
        out_no_deliv["budget_impact"]["central"]["ten_year_net_nom_b"],
        ref_gni,
        ref_budget,
        tol=NDIS_REGRESSION_TOL,
    )
    assert errs == [], errs

    out_with_deliv = run_spending_change(build_ndis_spending_change_config(include_delivery_costs=True))
    assert out_with_deliv["budget_impact"]["central"]["ten_year_net_nom_b"] < ref_budget
    assert out_with_deliv["economic_impact"]["gni_npv_7pct_mc"]["central"] < ref_gni
    step = out_with_deliv["micro_diagnostics"]["delivery_reconciliation_step"]
    assert step["step"] == "delivery_costs_admin_tribunal_delay"
    actual_delta = out_with_deliv["economic_impact"]["gni_npv_7pct_mc"]["central"] - out_no_deliv["economic_impact"]["gni_npv_7pct_mc"]["central"]
    assert abs(step["residual_b"]) <= 0.05 * abs(actual_delta)


def test_per_clause_leave_one_out_and_interaction_residual():
    """
    Independently re-run the package with Schedule 3 switched off and assert
    Schedule 3's reported per-clause GNI equals (total - run_without_Schedule_3).
    """
    from packages.ndis.config import build_ndis_spending_change_config

    full_out = run_spending_change(build_ndis_spending_change_config(include_delivery_costs=False))
    without_s3 = run_spending_change(
        build_ndis_spending_change_config(include_delivery_costs=False, disabled_clauses=["Schedule 3"])
    )
    pc = full_out["per_clause"]
    assert "clauses" in pc and "interaction_residual_gni_b" in pc
    s3_row = next(c for c in pc["clauses"] if c["clause_unit"] == "Schedule 3")
    expected_s3_gni = round(
        full_out["economic_impact"]["gni_npv_7pct_mc"]["central"]
        - without_s3["economic_impact"]["gni_npv_7pct_mc"]["central"],
        3,
    )
    assert s3_row["gni_npv_7pct_central_b"] == pytest.approx(expected_s3_gni, abs=1e-3)
    for c in pc["clauses"]:
        assert {"clause_unit", "budget_10yr_net_nom_b", "gni_npv_7pct_mc", "losers"}.issubset(c.keys())


def test_p10_p90_with_and_without_declared_correlations():
    """Correlated P10-P90 must be STRICTLY WIDER than uncorrelated (spillover & carer exits move together)."""
    from packages.ndis.config import build_ndis_spending_change_config

    out = run_spending_change(build_ndis_spending_change_config(include_delivery_costs=False))
    ei = out["economic_impact"]
    mc_uncorr = ei["gni_npv_7pct_mc_uncorrelated"]
    mc_corr = ei["gni_npv_7pct_mc_correlated"]
    assert mc_uncorr["p10"] < mc_uncorr["p50"] < mc_uncorr["p90"]
    assert mc_corr["p10"] < mc_corr["p50"] < mc_corr["p90"]
    assert (mc_corr["p90"] - mc_corr["p10"]) > (mc_uncorr["p90"] - mc_uncorr["p10"])


# ============================================================================
# 7. EVIDENCE GRADES (B.2), LONG-RUN SIDE LINE (B.3) & GOVERNANCE CONTRACTS
# ============================================================================
def test_material_evidence_grades_rubric_flag_only():
    """Sourced input >10% variance missing grade or basis is flagged; graded passes."""
    ungraded = {
        "economic_impact": {
            "uncertainty_by_input": [{"input": "meb_rate", "kind": "sourced_range", "variance_share_pct": 53.2}]
        },
        "inputs": {"sourced": {"meb_rate": {"provenance": {}}}},
    }
    flags = check_material_evidence_grades(ungraded)
    assert any("meb_rate" in f for f in flags)

    graded = {
        "economic_impact": {
            "uncertainty_by_input": [{"input": "meb_rate", "kind": "sourced_range", "variance_share_pct": 53.2}]
        },
        "inputs": {
            "sourced": {
                "meb_rate": {
                    "provenance": {
                        "evidence_grade": "B",
                        "evidence_basis": "Calibrated dynamic OLG (Tran & Wende 2017) and 278-industry CGE (Murphy 2025).",
                    }
                }
            }
        },
    }
    assert check_material_evidence_grades(graded) == []


def test_long_run_side_line_early_intervention_only_and_known_answer():
    """
    1. Untagged provision returns None.
    2. Hand-computed 40-year known-answer: 10,000 people * $10,000/yr * +0.10 effect
       = $0.010B/yr for 40 years -> exact PV == compute_oia_declining_npv([0.010]*40).
    3. Zero-spanning grade-D effect -> labelled 'sign unknown'.
    4. Varying long-run inputs leaves the 10-year headline unchanged (1e-6).
    """
    assert compute_long_run_side_line({"clause_unit": "Schedule 3", "tags": ["casemix_sil"]}) is None

    known = compute_long_run_side_line(
        {
            "clause_unit": "Schedule 1",
            "tags": ["early_intervention"],
            "cohort_size": 10_000,
            "lifetime_horizon_years": 40,
            "annual_lifetime_cost_per_person_aud": 10_000.0,
            "effect_size_low": 0.05,
            "effect_size_central": 0.10,
            "effect_size_high": 0.15,
            "evidence_grade": "C",
        }
    )
    expected_pv = compute_oia_declining_npv([0.010] * 40)
    assert known["npv_oia_declining_central_b"] == pytest.approx(expected_pv, abs=PROP_TOL)
    assert known["included_in_10yr_headline"] is False

    zero_span = compute_long_run_side_line(
        {
            "clause_unit": "Schedule 1",
            "tags": ["early_intervention"],
            "cohort_size": 72_775,
            "lifetime_horizon_years": 50,
            "annual_lifetime_cost_per_person_aud": 21_322.0,
            "effect_size_low": -0.10,
            "effect_size_central": 0.0,
            "effect_size_high": 0.15,
            "evidence_grade": "D",
        }
    )
    assert zero_span["discount_schedule"] == "OIA_declining_over_30y"
    assert zero_span["sign_label"] == "sign unknown"
    assert zero_span["included_in_10yr_headline"] is False

    # Varying long-run inputs must leave 10-year headline unchanged to 1e-6
    h1 = run_spending_change(_synthetic_spending_change_config(long_run_effect_size_central=0.0))
    h2 = run_spending_change(_synthetic_spending_change_config(long_run_effect_size_central=0.25))
    assert h1["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(
        h2["economic_impact"]["central"]["npv_real_7pct_b"], abs=PROP_TOL
    )


# Source patches (mutation_id -> (rel_path, old_snippet, new_snippet)) are added
# in a separate Calvin-approved commit AFTER Run 2b implementation lands.
MUTATION_SOURCE_PATCHES: dict[str, tuple[str, str, str]] = {}


def _run_source_patch_mutation(rel_path: str, old_snippet: str, new_snippet: str, mapped_tests: list[str]) -> int:
    """Copy core/ to a temp directory, apply exact source patch, run mapped tests in a subprocess."""
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        shutil.copytree(ROOT / "core", td_path / "core")
        target = td_path / rel_path
        src = target.read_text(encoding="utf-8")
        assert old_snippet in src, f"Patch target not found in {rel_path}: {old_snippet!r}"
        target.write_text(src.replace(old_snippet, new_snippet, 1), encoding="utf-8")
        env = dict(os.environ)
        env["PYTHONPATH"] = f"{td_path}{os.pathsep}{ROOT}"
        expr = " or ".join(mapped_tests)
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", str(ROOT / "tests" / "test_templates_run2a.py"), "-k", expr],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
        )
        return proc.returncode


def test_mutation_application_harness_turns_mapped_tests_red():
    """
    Subprocess source-patch mutation harness (zero test hooks in core/).
    - Verifies `_debug_mutation` never appears under `core/`.
    - For every patch in MUTATION_SOURCE_PATCHES (populated after Run 2b in a
      separate approved commit), copies `core/` to a tempdir, applies the patch,
      runs its mapped tests in a subprocess, and asserts returncode != 0.
    """
    for p in (ROOT / "core").rglob("*.py"):
        assert "_debug_mutation" not in p.read_text(encoding="utf-8", errors="ignore"), f"Test hook found in {p}"

    full_map = {**ENTRY_BARRIER_MUTATION_TEST_MAP, **SPENDING_CHANGE_MUTATION_TEST_MAP}
    for mut_id, (rel_path, old_snip, new_snip) in MUTATION_SOURCE_PATCHES.items():
        assert mut_id in full_map, f"Unknown mutation id {mut_id}"
        rc = _run_source_patch_mutation(rel_path, old_snip, new_snip, full_map[mut_id])
        assert rc != 0, f"Mutation {mut_id} was NOT caught by mapped tests {full_map[mut_id]}!"


def test_config_provenance_cross_template_closure_and_duplicate_prose():
    assert validate_config_provenance({"price_wedge_pct": 0.10})
    assert check_cross_template_output_closure(
        [
            {"template_id": "spending_change", "flow_ids": ["ndis_sch1", "ndis_sch2"]},
            {"template_id": "entry_barrier", "flow_ids": ["ndis_sch2", "licensing_l2"]},
        ]
    )
    boilerplate = "Market failure is information asymmetry and state failure capture risk is low."
    assert check_duplicate_provision_text(
        [
            {"provision": "s 24", "m1_assessment": boilerplate},
            {"provision": "s 32K", "m1_assessment": boilerplate},
        ]
    )
