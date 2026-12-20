"""
Step 4 Test-First Suite for General `flows_to_gni` Block (`tests/test_flows_to_gni.py`)
=======================================================================================
Generality rationale:
  `compute_flows_to_gni` is the single general GNI accounting block turning any
  reform's annual flows (fiscal, direct output, labour supply, population change)
  into real GNI per existing resident with Budget and Economic outputs kept
  strictly separate. It is used across spending, tax, transfer, entry-barrier,
  and population/migration reforms — never specific to one law.

Tests:
  1. Known-answer synthetic cases:
     - Pure fiscal saving (zero population change).
     - Pure direct output gain (zero fiscal / population change).
     - Population change (positive `population_delta` + newcomer own income):
       verifies newcomer income is excluded from existing-resident GNI and the
       denominator is strictly `existing_residents`, NOT `existing_residents + population_delta`.
  2. Seeded failure: mutating the denominator from `existing_residents` to
     `existing_residents + population_delta` MUST fail the known-answer test.
  3. Frozen PC 2024 NCP replication and `spending_change` synthetic case remain
     unchanged when their flows are passed through `compute_flows_to_gni`.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from core.blocks import discount
from core.templates import entry_barrier, spending_change

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6

# Synthetic test values, passed explicitly: compute_flows_to_gni has no numeric defaults
# (Run 4 follow-up), so a caller that omits one fails instead of getting a silent figure.
SYNTH_DEBT_AND_DISCOUNT = {
    "real_borrowing_rate": 0.02,
    "offshore_debt_share": 0.35,
    "debt_deferral_years": 10.0,
    "discount_rates": (0.03, 0.07, 0.10),
}
SYNTH_DEBT_REPAY = {"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0}


def test_flows_to_gni_known_answer_pure_output_and_fiscal():
    from core.blocks.flows_to_gni import compute_flows_to_gni

    # Case A: pure real output gain of $1.0B/yr for 10 years, zero fiscal, zero pop change
    out_a = compute_flows_to_gni(
        fiscal_saving_nom_b=[0.0] * 10,
        existing_resident_output_delta_b=[1.0] * 10,
        labour_supply_delta_b=[0.0] * 10,
        population_delta=[0.0] * 10,
        existing_residents=28_000_000.0,
        cpi=0.0,
        meb_rate=0.34,
        fiscal_closure=SYNTH_DEBT_REPAY,
        **SYNTH_DEBT_AND_DISCOUNT,
    )
    expected_npv7 = discount.compute_present_value([1.0] * 10, rate=0.07)
    assert out_a["budget_impact"]["central"]["ten_year_net_nom_b"] == pytest.approx(0.0, abs=TOL)
    assert out_a["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(expected_npv7, abs=TOL)
    assert out_a["economic_impact"]["central"]["gni_per_existing_resident_aud"][0] == pytest.approx(
        1e9 / 28_000_000.0, abs=1e-4
    )

    # Case B: pure fiscal saving of $1.0B/yr (tax_cut_share=1.0 -> immediate MEB gain = 0.34B/yr)
    out_b = compute_flows_to_gni(
        fiscal_saving_nom_b=[1.0] * 10,
        existing_resident_output_delta_b=[0.0] * 10,
        labour_supply_delta_b=[0.0] * 10,
        population_delta=[0.0] * 10,
        existing_residents=28_000_000.0,
        cpi=0.0,
        meb_rate=0.34,
        **SYNTH_DEBT_AND_DISCOUNT,
        fiscal_closure={"tax_cut_share": 1.0, "debt_repay_share": 0.0, "spending_share": 0.0},
    )
    expected_b_npv7 = discount.compute_present_value([0.34] * 10, rate=0.07)
    assert out_b["budget_impact"]["central"]["ten_year_net_nom_b"] == pytest.approx(10.0, abs=TOL)
    assert out_b["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(expected_b_npv7, abs=TOL)
    # Budget and Economic outputs are kept separate (fiscal saving != GNI gain)
    assert out_b["budget_impact"]["central"]["ten_year_net_nom_b"] != pytest.approx(
        out_b["economic_impact"]["central"]["npv_real_7pct_b"]
    )


def test_flows_to_gni_population_change_uses_existing_residents_denominator():
    from core.blocks.flows_to_gni import compute_flows_to_gni

    # Population increases by +2,800,000 (10% jump) so total-pop vs existing-resident denominator differs by 10%
    existing_n = 28_000_000.0
    pop_delta = [2_800_000.0] * 10
    # Newcomers earn $20B/yr (excluded from existing-resident GNI), while existing residents gain $0.5B/yr
    # plus $0.5B/yr labour complementarity and $1.0B/yr net fiscal surplus (tax_cut_share=1.0 -> $0.34B MEB)
    out = compute_flows_to_gni(
        fiscal_saving_nom_b=[1.0] * 10,
        existing_resident_output_delta_b=[0.5] * 10,
        labour_supply_delta_b=[0.5] * 10,
        population_delta=pop_delta,
        existing_residents=existing_n,
        newcomer_own_income_b=[20.0] * 10,
        cpi=0.0,
        meb_rate=0.34,
        **SYNTH_DEBT_AND_DISCOUNT,
        fiscal_closure={"tax_cut_share": 1.0, "debt_repay_share": 0.0, "spending_share": 0.0},
    )
    # Existing-resident annual GNI delta = 0.5 + 0.5 + 0.34 = $1.34B/yr (NOT $21.34B/yr!)
    expected_annual_gni_b = 1.34
    expected_per_existing = (expected_annual_gni_b * 1e9) / existing_n  # $47.8571/resident
    wrong_per_total = (expected_annual_gni_b * 1e9) / (existing_n + 2_800_000.0)  # $43.5065/resident

    assert out["economic_impact"]["central"]["gni_level_delta_b"][0] == pytest.approx(expected_annual_gni_b, abs=TOL)
    assert out["economic_impact"]["central"]["gni_per_existing_resident_aud"][0] == pytest.approx(
        expected_per_existing, abs=1e-4
    )
    assert abs(out["economic_impact"]["central"]["gni_per_existing_resident_aud"][0] - wrong_per_total) > 4.0
    # Aggregate diagnostic includes newcomer income separately, never mixed into headline
    assert out["diagnostics"]["aggregate_gni_delta_b"][0] == pytest.approx(21.34, abs=TOL)


def test_flows_to_gni_seeded_failure_total_population_denominator():
    """Seeded failure: dividing by total population (existing + delta) instead of existing residents MUST fail."""
    target_rel = "core/blocks/flows_to_gni.py"
    before = "per_existing_aud.append((gni_t * 1e9) / n_existing)"
    after = "per_existing_aud.append((gni_t * 1e9) / (n_existing + pop_t))"

    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "repo"
        shutil.copytree(
            ROOT,
            dst,
            ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "projects", "sources"),
        )
        target = dst / target_rel
        assert target.exists(), "core/blocks/flows_to_gni.py not implemented yet"
        src = target.read_text(encoding="utf-8")
        assert before in src, f"Expected denominator line not found in {target_rel}"
        target.write_text(src.replace(before, after, 1), encoding="utf-8")
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "tests/test_flows_to_gni.py",
                "-k",
                "test_flows_to_gni_population_change_uses_existing_residents_denominator",
            ],
            cwd=str(dst),
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 1 and "failed" in proc.stdout.lower(), (
            f"Seeded total-population denominator mutation did not fail test (rc={proc.returncode}):\n"
            f"{proc.stdout}\n{proc.stderr}"
        )


def test_flows_to_gni_missing_value_fails_instead_of_defaulting():
    """Every economic input must be passed: omitting one raises rather than using a typed default."""
    from core.blocks.flows_to_gni import compute_flows_to_gni

    full = dict(
        fiscal_saving_nom_b=[1.0] * 3,
        existing_resident_output_delta_b=[0.0] * 3,
        labour_supply_delta_b=[0.0] * 3,
        population_delta=[0.0] * 3,
        existing_residents=28_000_000.0,
        cpi=0.0,
        meb_rate=0.34,
        fiscal_closure=SYNTH_DEBT_REPAY,
        **SYNTH_DEBT_AND_DISCOUNT,
    )
    compute_flows_to_gni(**full)
    for key in ("cpi", "meb_rate", "real_borrowing_rate", "offshore_debt_share", "debt_deferral_years", "fiscal_closure", "discount_rates"):
        partial = {k: v for k, v in full.items() if k != key}
        with pytest.raises(TypeError):
            compute_flows_to_gni(**partial)
    # A closure missing a share also fails (no silent 0.0 for the missing key)
    with pytest.raises(ValueError):
        compute_flows_to_gni(**{**full, "fiscal_closure": {"debt_repay_share": 1.0}})


def test_flows_to_gni_parity_with_pc_replication_and_spending_change():
    """Frozen PC entry_barrier case and spending_change synthetic case stay unchanged through flows_to_gni."""
    from core.blocks.flows_to_gni import compute_flows_to_gni

    # 1. entry_barrier PC-style case
    eb_cfg = {
        "affected_market_size_b": 100.0,
        "price_wedge_pct": 0.10,
        "demand_elasticity_sr": 0.5,
        "demand_elasticity_lr": 1.0,
        "rent_share_of_wedge": 0.60,
        "rent_dissipation_share": 0.50,
        "direct_budget_cost_b": 0.0,
    }
    eb_out = entry_barrier.run_entry_barrier(eb_cfg)
    eb_gni_series = eb_out["economic_impact"]["central"]["gni_level_delta_b"]
    ftg_eb = compute_flows_to_gni(
        fiscal_saving_nom_b=[0.0] * 10,
        existing_resident_output_delta_b=eb_gni_series,
        labour_supply_delta_b=[0.0] * 10,
        population_delta=[0.0] * 10,
        existing_residents=28_000_000.0,
        cpi=0.0,
        meb_rate=0.34,
        fiscal_closure=SYNTH_DEBT_REPAY,
        **SYNTH_DEBT_AND_DISCOUNT,
    )
    assert ftg_eb["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(
        eb_out["economic_impact"]["central"]["npv_real_7pct_b"], abs=TOL
    )

    # 2. spending_change synthetic case (verify flows_to_gni preserves real NPV & per-resident GNI)
    sc_cfg = {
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
    }
    sc_out = spending_change.run_spending_change(sc_cfg)
    sc_gni_series = sc_out["economic_impact"]["central"]["gni_level_delta_b"]
    ftg_sc = compute_flows_to_gni(
        fiscal_saving_nom_b=[0.0] * 10,
        existing_resident_output_delta_b=sc_gni_series,
        labour_supply_delta_b=[0.0] * 10,
        population_delta=[0.0] * 10,
        existing_residents=28_000_000.0,
        cpi=0.0,
        meb_rate=0.34,
        fiscal_closure=SYNTH_DEBT_REPAY,
        **SYNTH_DEBT_AND_DISCOUNT,
    )
    assert ftg_sc["economic_impact"]["central"]["npv_real_7pct_b"] == pytest.approx(
        sc_out["economic_impact"]["central"]["npv_real_7pct_b"], abs=1e-2
    )
    assert ftg_sc["economic_impact"]["central"]["gni_per_existing_resident_aud"][0] == pytest.approx(
        sc_out["economic_impact"]["central"]["gni_per_existing_resident_aud"][0], abs=0.5
    )
