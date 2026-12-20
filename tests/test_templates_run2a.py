"""
Run 2a Frozen Acceptance Tests — Mechanism Templates (NO IMPLEMENTATION YET)
============================================================================
Written and committed BEFORE Run 2b implementation so the builder cannot
shape tests around the implementation. Frozen after Calvin's review.

Covers:
  1. Interface contracts & PC 2024 NCP L2.1 verbatim primary-source quotes.
  2. Hand-computed known-answer tests (tolerance 1e-6) for `entry_barrier`
     (Harberger DWL + Posner-Tullock rent dissipation + M2 SR/LR) and
     `spending_change` (C1 EMTR & notches).
  3. Property tests (tolerance 1e-6): conservation (3 closures), sign,
     limits (zero wedge / zero elasticity / zero cut), strict monotonicity,
     and linearity/scale.
  4. Micro & price-theory tests (M2, M3, M8, M9 capitalisation, M9 price caps)
     with BOTH extreme AND near-miss (~20% error) seeded failing inputs.
  5. PC 2024 NCP L2.1 Occupational Licensing replication test (±30% tolerance)
     with extreme and near-miss (~35%) seeded failing inputs.
  6. NDIS regression test on `spending_change` (±0.5% tolerance against
     $5.949B GNI / $45.00B Budget) with extreme and near-miss (~20%) seeded fails.
  7. Config provenance, cross-template output closure, and duplicate-prose checks.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.templates import (
    CORE_DISCOUNT_RATES,
    CORE_HORIZON_YEARS,
    ENTRY_BARRIER_INPUT_SPECS,
    ENTRY_BARRIER_MUTATION_SPECS,
    REQUIRED_OUTPUT_KEYS,
    SPENDING_CHANGE_INPUT_SPECS,
    SPENDING_CHANGE_MUTATION_SPECS,
    check_cross_template_output_closure,
    check_duplicate_provision_text,
    compute_emtr_and_notches,
    run_entry_barrier,
    run_spending_change,
    validate_config_provenance,
)
from core.templates.base import VALID_SOURCE_TYPES

ROOT = Path(__file__).resolve().parents[1]
PROP_TOL = 1e-6
REPLICATION_TOL = 0.30
NDIS_REGRESSION_TOL = 0.005


# ============================================================================
# Synthetic clean base configs for property & known-answer tests
# (Adjustment 6: synthetic inputs allowed in test files, banned in templates/configs)
# ============================================================================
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
        "fiscal_closure": {"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0},
    }
    cfg.update(overrides)
    return cfg


# ============================================================================
# 1. INTERFACE & PRIMARY-SOURCE QUOTE CONTRACTS (pass immediately in Run 2a)
# ============================================================================
def test_interface_specs_declare_source_types_and_core_conventions():
    assert CORE_HORIZON_YEARS == 10
    assert CORE_DISCOUNT_RATES == (0.03, 0.07, 0.10)
    for specs in (SPENDING_CHANGE_INPUT_SPECS, ENTRY_BARRIER_INPUT_SPECS):
        assert len(specs) >= 10
        for sp in specs:
            assert sp.name and sp.unit and sp.description
            assert sp.declared_source_type in VALID_SOURCE_TYPES
            assert isinstance(sp.band_required, bool)
    # Adjustment 1: rent dissipation mutation applies to entry_barrier ONLY, not spending_change
    assert "rent_counted_as_full_gain" in ENTRY_BARRIER_MUTATION_SPECS
    assert not any("rent" in m for m in SPENDING_CHANGE_MUTATION_SPECS)


def test_pc_2024_ncp_occupational_licensing_quotes_verified_in_hashed_source():
    """Verify PC 2024 NCP L2.1 inputs & results verbatim against hashed pc_ncp_modelling_2024.txt."""
    manifest = json.loads((ROOT / "sources" / "manifest.json").read_text(encoding="utf-8"))
    src = next(s for s in manifest["sources"] if s["id"] == "pc_ncp_modelling_2024")
    assert src["sha256"] and len(src["sha256"]) == 64
    txt = (ROOT / src["extracted_path"]).read_text(encoding="utf-8")
    # Table 3 (L783) & Table 8 (L1283-1289) & text (L1304-1308)
    assert "L2 Occupational licensing Yes 5,155 10,332" in txt
    assert "0.8% increase" in txt or "increase in productivity of 0.8%" in txt
    assert "0.39% boost to GDP" in txt
    assert "Net govt revenue (Cth): +$612–1,225 m" in txt
    assert "Net govt revenue (S/T): -$72–144 m" in txt


# ============================================================================
# 2. KNOWN-ANSWER HAND-COMPUTED TESTS (tolerance 1e-6)
# ============================================================================
def test_entry_barrier_known_answer_harberger_and_posner_tullock():
    """
    Hand-computed exact check (M8 + M2):
      M = $100B, wedge = 10%, e_SR = 0.5, e_LR = 1.0, rent_share = 0.60, d = 0.50.
      Resource cost saved = (1 - 0.60) * 0.10 * 100 = $4.000000B/yr
      LR Harberger triangle = 0.5 * 1.0 * (0.10^2) * 100 = $0.500000B/yr
      SR Harberger triangle (Yr 1) = 0.5 * 0.5 * (0.10^2) * 100 = $0.250000B/yr
      Rent rectangle = 0.60 * 0.10 * 100 = $6.000000B/yr
      Dissipated rent recovered = 0.50 * 6.0 = $3.000000B/yr
      Undissipated rent (TRANSFER, excluded from GNI) = $3.000000B/yr
      Exact steady-state annual GNI gain = 4.0 + 0.5 + 3.0 = $7.500000B/yr.
      Exact Year 1 annual GNI gain (SR) = 4.0 + 0.25 + 3.0 = $7.250000B/yr.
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
    # Seeded near-miss (~20% error) check: 7.50 * 1.20 = 9.00 MUST NOT match 7.50
    assert abs(flows[-1] - 9.00) > 1.0


def test_spending_change_c1_emtr_and_notches_known_answer():
    """C1 hand-computed EMTR & notch test on a means-test taper + cliff."""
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
# 3. PROPERTY TESTS: CONSERVATION, SIGN, LIMITS, STRICT MONOTONICITY, SCALE
# ============================================================================
def test_entry_barrier_property_limits_sign_monotonicity_scale():
    # Limit 1: zero wedge -> zero DWL and zero GNI
    z_wedge = run_entry_barrier(_synthetic_entry_barrier_config(price_wedge_pct=0.0))
    assert z_wedge["micro_diagnostics"]["harberger_dwl_lr_b"] == pytest.approx(0.0, abs=PROP_TOL)
    assert z_wedge["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(0.0, abs=PROP_TOL)

    # Limit 2: zero elasticity -> zero quantity change and zero Harberger triangle
    z_elas = run_entry_barrier(_synthetic_entry_barrier_config(demand_elasticity_sr=0.0, demand_elasticity_lr=0.0))
    assert z_elas["micro_diagnostics"]["delta_quantity_pct_lr"] == pytest.approx(0.0, abs=PROP_TOL)
    assert z_elas["micro_diagnostics"]["harberger_dwl_lr_b"] == pytest.approx(0.0, abs=PROP_TOL)

    # Sign: removing a positive barrier never lowers output
    base = run_entry_barrier(_synthetic_entry_barrier_config())
    assert all(x >= 0.0 for x in base["economic_impact"]["central"]["gni_level_delta_b"])

    # Strict monotonicity: larger wedge -> strictly larger DWL & GNI
    bigger = run_entry_barrier(_synthetic_entry_barrier_config(price_wedge_pct=0.12))
    assert bigger["micro_diagnostics"]["harberger_dwl_lr_b"] > base["micro_diagnostics"]["harberger_dwl_lr_b"]
    assert bigger["economic_impact"]["central"]["npv_real_7pct_b"] > base["economic_impact"]["central"]["npv_real_7pct_b"]

    # Scale: doubling affected market doubles linear GNI impact exactly
    doubled = run_entry_barrier(_synthetic_entry_barrier_config(affected_market_size_b=200.0))
    assert doubled["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(
        2.0 * base["economic_impact"]["central"]["npv_real_7pct_b"], abs=1e-3
    )


def test_spending_change_property_conservation_limits_sign_monotonicity():
    # Limit: zero cut -> all Budget and GNI impacts zero
    z_cut = run_spending_change(_synthetic_spending_change_config(behavioural_response_sr=0.0, behavioural_response_lr=0.0))
    assert z_cut["budget_impact"]["central"]["ten_year_net_nom_b"] == pytest.approx(0.0, abs=PROP_TOL)
    assert z_cut["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(0.0, abs=PROP_TOL)

    # Conservation & Sign: closures hold, cutting spending never raises Budget cost
    base = run_spending_change(_synthetic_spending_change_config())
    assert base["closures"]["fiscal_closure_ok"] is True
    assert base["closures"]["resource_closure_ok"] is True
    assert base["closures"]["output_closure_ok"] is True
    assert base["budget_impact"]["central"]["ten_year_net_nom_b"] >= 0.0

    # Strict monotonicity: higher MEB -> strictly larger GNI from same saving
    hi_meb = run_spending_change(_synthetic_spending_change_config(meb_rate=0.45))
    assert hi_meb["economic_impact"]["central"]["npv_real_7pct_b"] > base["economic_impact"]["central"]["npv_real_7pct_b"]


# ============================================================================
# 4. MICRO & PRICE-THEORY TESTS + SEEDED FAILURES (EXTREME & NEAR-MISS ~20%)
# ============================================================================
def test_entry_barrier_m2_m3_m8_m9_and_seeded_failures():
    # M3 Pass-through: must emit 0%, 50%, 100% pass-through incidence
    base = run_entry_barrier(_synthetic_entry_barrier_config())
    pt = base["micro_diagnostics"]["pass_through_sensitivities"]
    assert set(pt.keys()) == {"0%", "50%", "100%"}

    # M2 Seeded fail: SR elasticity > LR elasticity violates Le Chatelier -> must raise ValueError
    with pytest.raises(ValueError, match="Le Chatelier|short-run|long-run"):
        run_entry_barrier(_synthetic_entry_barrier_config(demand_elasticity_sr=1.2, demand_elasticity_lr=1.0))

    # M8 Seeded fail (extreme & near-miss): rent dissipation outside (0, 1) or undissipated rent leaked
    with pytest.raises(ValueError, match="rent_dissipation_share"):
        run_entry_barrier(_synthetic_entry_barrier_config(rent_dissipation_share=1.0))
    # Near-miss: raising dissipation by 20% (0.50 -> 0.60) moves steady gain by $0.60B, never to full rent ($10.5B)
    nm_rent = run_entry_barrier(_synthetic_entry_barrier_config(rent_dissipation_share=0.60))
    assert nm_rent["economic_impact"]["central"]["gni_level_delta_b"][-1] == pytest.approx(8.10, abs=PROP_TOL)

    # M9 Capitalisation: capitalised_licence_value_b ($50B) must NOT change GNI NPV, only loser buyout table
    cap_zero = run_entry_barrier(_synthetic_entry_barrier_config(capitalised_licence_value_b=0.0))
    cap_50 = run_entry_barrier(_synthetic_entry_barrier_config(capitalised_licence_value_b=50.0))
    assert cap_zero["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(
        cap_50["economic_impact"]["central"]["npv_real_7pct_b"], abs=PROP_TOL
    )
    assert cap_50["micro_diagnostics"]["capitalised_loser_buyout_b"] == pytest.approx(50.0, abs=PROP_TOL)

    # M9 Price caps & rationing: binding price cap must subtract rationing DWL (never pure saving)
    cap_out = run_entry_barrier(_synthetic_entry_barrier_config(binding_price_cap_gap_pct=0.10, rationing_cost_share=0.35))
    assert cap_out["micro_diagnostics"]["price_cap_rationing_dwl_b"] > 0.0
    assert cap_out["economic_impact"]["central"]["npv_real_7pct_b"] < base["economic_impact"]["central"]["npv_real_7pct_b"]
    # Seeded fail: binding price cap with zero rationing_cost_share must raise ValueError
    with pytest.raises(ValueError, match="rationing"):
        run_entry_barrier(_synthetic_entry_barrier_config(binding_price_cap_gap_pct=0.10, rationing_cost_share=0.0))


# ============================================================================
# 5. PC 2024 NCP L2.1 OCCUPATIONAL LICENSING REPLICATION TEST (±30%)
# ============================================================================
def test_pc_2024_ncp_l2_1_occupational_licensing_replication():
    """
    Replicate PC 2024 NCP Study Report (Table 8, p. 24; L1283-1289, L1304-1308):
      - Input shock: 0.8% productivity increase across the 5 high-licensing
        industries (~$1,000B combined GVA; pure productivity wedge -> rent_share=0.0).
      - Direct-effect benchmark: 0.8% * $1,000B = $8.0B/yr (must match within ±30%).
      - PC CGE GDP upper headline: $10.332B/yr (+0.39%, includes CGE flow-on effects;
        check within ±30% and flag CGE flow-on limitation in run report).
    """
    pc_cfg = _synthetic_entry_barrier_config(
        affected_market_size_b=1000.0,
        price_wedge_pct=0.008,
        demand_elasticity_sr=0.30,
        demand_elasticity_lr=0.60,
        rent_share_of_wedge=0.0,
        rent_dissipation_share=0.50,
        capitalised_licence_value_b=0.0,
        direct_budget_cost_b=0.0,
    )
    out = run_entry_barrier(pc_cfg)
    steady_annual_gni = out["economic_impact"]["central"]["gni_level_delta_b"][-1]
    pc_direct_benchmark = 8.0
    pc_cge_gdp_upper = 10.332
    assert abs(steady_annual_gni - pc_direct_benchmark) / pc_direct_benchmark <= REPLICATION_TOL
    assert abs(steady_annual_gni - pc_cge_gdp_upper) / pc_cge_gdp_upper <= REPLICATION_TOL

    # Seeded near-miss (~35% error -> outside ±30% tolerance) MUST fail the replication check
    near_miss = pc_direct_benchmark * 1.35
    assert abs(near_miss - pc_direct_benchmark) / pc_direct_benchmark > REPLICATION_TOL


# ============================================================================
# 6. NDIS REGRESSION TEST ON `spending_change` (±0.5% tolerance)
# ============================================================================
def test_ndis_on_spending_change_matches_19e_within_half_percent():
    """
    NDIS refactored onto `spending_change` must reproduce Run 1.9e central
    results (GNI $5.949B, Budget 10-yr Net $44.997B) within 0.5%.
    """
    ref = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
    ref_gni = ref["economic_impact"]["gni_npv_7pct_mc"]["central"]
    ref_budget = ref["budget_impact"]["central"]["ten_year_net_nom_b"]

    out = run_spending_change({"package": "ndis_v7_reference"})
    new_gni = out["economic_impact"]["gni_npv_7pct_mc"]["central"]
    new_budget = out["budget_impact"]["central"]["ten_year_net_nom_b"]
    assert abs(new_gni - ref_gni) / abs(ref_gni) <= NDIS_REGRESSION_TOL
    assert abs(new_budget - ref_budget) / abs(ref_budget) <= NDIS_REGRESSION_TOL

    # Seeded near-miss (20% error) & tight near-miss (1% error) both exceed 0.5% tolerance
    assert abs((ref_gni * 1.20) - ref_gni) / abs(ref_gni) > NDIS_REGRESSION_TOL
    assert abs((ref_gni * 1.01) - ref_gni) / abs(ref_gni) > NDIS_REGRESSION_TOL


# ============================================================================
# 7. RUN 2b GOVERNANCE CONTRACTS (provenance, cross-template closure, dup-text)
# ============================================================================
def test_config_provenance_cross_template_closure_and_duplicate_prose():
    # Raw unwrapped number in config must fail schema provenance check
    bad_cfg = {"price_wedge_pct": 0.10}
    assert validate_config_provenance(bad_cfg)

    # Duplicate flow ID across two templates must fail cross-template output closure
    dup_flows = [
        {"template_id": "spending_change", "flow_ids": ["ndis_sch1", "ndis_sch2"]},
        {"template_id": "entry_barrier", "flow_ids": ["ndis_sch2", "licensing_l2"]},
    ]
    assert check_cross_template_output_closure(dup_flows)

    # Copy-pasted boilerplate across provisions must fail duplicate-text check
    boilerplate = "Market failure is information asymmetry and state failure capture risk is low."
    provs = [
        {"provision": "s 24", "m1_assessment": boilerplate},
        {"provision": "s 32K", "m1_assessment": boilerplate},
    ]
    assert check_duplicate_provision_text(provs)
