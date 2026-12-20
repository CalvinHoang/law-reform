"""
Run 4 item 7 — test-first suite for two general blocks (`tests/test_blocks_run4.py`)
====================================================================================
Frozen once committed (scripts/check_test_governance.py FROZEN_TEST_FILES).

Why each block is general (rule 5), not a migration helper:
  - `population_flows`: any reform that changes how many people or entities are in a
    cohort and attaches per-person flows to them — payment or pension eligibility,
    university or school intakes, licence caps, visa streams. The synthetic cases below
    are a pension-age change and a licence cap; nothing in the block knows about visas.
  - `capacity_congestion`: any capacity-constrained service with a congestion cost above
    a threshold — hospital beds, road or rail capacity, school places, housing. The
    synthetic cases are hospital beds and a road corridor.
  - `combine_clause_flows`: any package that switches clauses off for leave-one-out
    attribution (`per_clause`); disabled clauses are absent, so no package writes zero
    series by hand.

Each block also has seeded source mutations that must make its known-answer test fail.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-12


def _mutation_fails_test(rel_path: str, before: str, after: str, test_name: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "repo"
        shutil.copytree(
            ROOT,
            dst,
            ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "projects", "sources"),
        )
        target = dst / rel_path
        src = target.read_text(encoding="utf-8")
        assert before in src, f"mutation snippet not found in {rel_path}: {before!r}"
        target.write_text(src.replace(before, after, 1), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "tests/test_blocks_run4.py", "-k", test_name],
            cwd=str(dst),
            capture_output=True,
            text=True,
            timeout=120,
        )
        return proc.returncode == 1 and "failed" in proc.stdout.lower(), proc.stdout + proc.stderr


# ============================================================================
# population_flows
# ============================================================================
def test_population_flows_known_answer_and_properties():
    from core.blocks.population_flows import compute_population_flows

    # Synthetic pension-age change: 1,000 people stay in work (pay tax, complement
    # existing workers, earn their own wage); 2,000 fewer people draw a payment
    # (negative persons x negative per-person balance = fiscal gain); and 100 people pay
    # a charge on an existing flow without changing the population.
    cohorts = [
        {"name": "stay_in_work", "persons": 1000.0, "net_fiscal_per_person_aud": 2000.0,
         "resident_spillover_per_person_aud": 500.0, "own_income_per_person_aud": 50000.0, "adds_to_population": True},
        {"name": "fewer_recipients", "persons": -2000.0, "net_fiscal_per_person_aud": -1000.0, "adds_to_population": True},
        {"name": "charge_payers", "persons": 100.0, "net_fiscal_per_person_aud": 10000.0, "adds_to_population": False},
    ]
    out = compute_population_flows(cohorts=cohorts, ramp_path=[0.5, 1.0, 1.0])
    # steady fiscal = (1000*2000 + (-2000)(-1000) + 100*10000) / 1e9 = 0.005
    assert out["fiscal_nom_b"] == pytest.approx([0.0025, 0.005, 0.005], abs=TOL)
    assert out["resident_spillover_b"] == pytest.approx([0.00025, 0.0005, 0.0005], abs=TOL)
    assert out["own_income_b"] == pytest.approx([0.025, 0.05, 0.05], abs=TOL)
    # charge payers do not change the population: 1000 - 2000 = -1000
    assert out["population_delta"] == pytest.approx([-500.0, -1000.0, -1000.0], abs=TOL)
    rec = {c["name"]: c for c in out["by_cohort"]}
    assert rec["fewer_recipients"]["channels_declared"] == ["net_fiscal_per_person_aud"]
    assert rec["charge_payers"]["adds_to_population"] is False

    # Own income never leaks into the resident spillover channel
    only_own = compute_population_flows(
        cohorts=[{"name": "x", "persons": 10.0, "own_income_per_person_aud": 1e8, "adds_to_population": True}],
        ramp_path=[1.0],
    )
    assert only_own["resident_spillover_b"] == pytest.approx([0.0], abs=TOL)
    assert only_own["own_income_b"] == pytest.approx([1.0], abs=TOL)

    # Linear in persons; empty cohort list gives zero series of the right length
    doubled = compute_population_flows(
        cohorts=[dict(c, persons=2 * c["persons"]) for c in cohorts], ramp_path=[0.5, 1.0, 1.0]
    )
    assert doubled["fiscal_nom_b"] == pytest.approx([2 * x for x in out["fiscal_nom_b"]], abs=TOL)
    empty = compute_population_flows(cohorts=[], ramp_path=[0.5, 1.0])
    assert empty["fiscal_nom_b"] == [0.0, 0.0] and empty["population_delta"] == [0.0, 0.0]

    # Unit and contract checks
    with pytest.raises(ValueError):
        compute_population_flows(cohorts=cohorts, ramp_path=[1.5])  # weight is a share, not a percent
    with pytest.raises(ValueError):
        compute_population_flows(cohorts=[{"name": "x", "persons": 1.0}], ramp_path=[1.0])  # adds_to_population missing
    with pytest.raises(ValueError):
        compute_population_flows(
            cohorts=[{"name": "x", "persons": 1.0, "adds_to_population": True, "net_fiscal_per_persn_aud": 5.0}],
            ramp_path=[1.0],
        )  # misspelt channel must not be silently ignored
    with pytest.raises(ValueError):
        compute_population_flows(cohorts=cohorts, ramp_path=[])


def test_population_flows_seeded_mutations_fail_known_answer():
    rel = "core/blocks/population_flows.py"
    name = "test_population_flows_known_answer_and_properties"
    ok, log = _mutation_fails_test(
        rel,
        '        if c["adds_to_population"]:\n            steady_pop += persons',
        "        steady_pop += persons",
        name,
    )
    assert ok, f"non-resident cohort counted in population escaped:\n{log}"
    ok, log = _mutation_fails_test(rel, "        steady_spill_aud += spill_aud\n", "        steady_spill_aud += spill_aud + own_aud\n", name)
    assert ok, f"own income counted as resident spillover escaped:\n{log}"


# ============================================================================
# capacity_congestion
# ============================================================================
def test_capacity_congestion_known_answer_threshold_and_sign():
    from core.blocks.capacity_congestion import compute_capacity_congestion

    # Synthetic hospital beds: demand 120 vs capacity 100; reform cuts demand by 30;
    # each excess bed-day-equivalent costs $20M a year.
    out = compute_capacity_congestion(
        baseline_demand=120.0, demand_change=-30.0, capacity=100.0, cost_per_excess_unit_aud=2e7, ramp_path=[0.5, 1.0]
    )
    # yr0: demand 105 -> excess 5 -> relief (20-5)*0.02 = 0.3 (not 0.5 * 0.4 = 0.2: threshold is non-linear)
    # yr1: demand 90 -> excess 0 -> relief 20*0.02 = 0.4 (relief stops at the threshold, not 30*0.02)
    assert out["relief_b"] == pytest.approx([0.3, 0.4], abs=TOL)
    assert out["baseline_excess"] == pytest.approx(20.0, abs=TOL)
    assert out["excess_path"] == pytest.approx([5.0, 0.0], abs=TOL)
    assert out["steady_excess_change"] == pytest.approx(-20.0, abs=TOL)

    # Below capacity before and after: no congestion, no relief
    below = compute_capacity_congestion(
        baseline_demand=80.0, demand_change=-10.0, capacity=100.0, cost_per_excess_unit_aud=2e7, ramp_path=[1.0]
    )
    assert below["relief_b"] == pytest.approx([0.0], abs=TOL)

    # Synthetic road corridor: a reform that adds demand above capacity is a COST (negative
    # relief), reported rather than clamped to zero.
    worse = compute_capacity_congestion(
        baseline_demand=120.0, demand_change=10.0, capacity=100.0, cost_per_excess_unit_aud=2e7, ramp_path=[1.0]
    )
    assert worse["relief_b"] == pytest.approx([-0.2], abs=TOL)

    # Linear in cost
    dbl = compute_capacity_congestion(
        baseline_demand=120.0, demand_change=-30.0, capacity=100.0, cost_per_excess_unit_aud=4e7, ramp_path=[0.5, 1.0]
    )
    assert dbl["relief_b"] == pytest.approx([0.6, 0.8], abs=TOL)

    # Unit checks
    with pytest.raises(ValueError):
        compute_capacity_congestion(baseline_demand=120.0, demand_change=-30.0, capacity=-1.0, cost_per_excess_unit_aud=2e7, ramp_path=[1.0])
    with pytest.raises(ValueError):
        compute_capacity_congestion(baseline_demand=120.0, demand_change=-30.0, capacity=100.0, cost_per_excess_unit_aud=-2e7, ramp_path=[1.0])
    with pytest.raises(ValueError):
        compute_capacity_congestion(baseline_demand=120.0, demand_change=-30.0, capacity=100.0, cost_per_excess_unit_aud=2e7, ramp_path=[50.0])


def test_capacity_congestion_seeded_mutations_fail_known_answer():
    rel = "core/blocks/capacity_congestion.py"
    name = "test_capacity_congestion_known_answer_threshold_and_sign"
    ok, log = _mutation_fails_test(
        rel,
        "        relief_b.append((base_excess - ex_t) * cost / AUD_PER_BILLION)",
        "        relief_b.append(max(0.0, base_excess - ex_t) * cost / AUD_PER_BILLION)",
        name,
    )
    assert ok, f"added congestion clamped to zero escaped:\n{log}"
    ok, log = _mutation_fails_test(rel, "    return max(0.0, demand - capacity)", "    return demand - capacity", name)
    assert ok, f"ignoring the capacity threshold escaped:\n{log}"


# ============================================================================
# combine_clause_flows
# ============================================================================
def test_combine_clause_flows_sums_enabled_clauses():
    from core.blocks.clause_flows import combine_clause_flows

    keys = ["fiscal_nom_b", "output_b"]
    c1 = {"fiscal_nom_b": [1.0, 2.0], "output_b": [0.5, 0.5]}
    c2 = {"fiscal_nom_b": [0.25, 0.25]}  # a clause with no output flow
    tot = combine_clause_flows([c1, c2], keys=keys, horizon=2)
    assert tot["fiscal_nom_b"] == pytest.approx([1.25, 2.25], abs=TOL)
    assert tot["output_b"] == pytest.approx([0.5, 0.5], abs=TOL)
    # All clauses switched off: zero series of the right length
    none = combine_clause_flows([], keys=keys, horizon=3)
    assert none == {"fiscal_nom_b": [0.0, 0.0, 0.0], "output_b": [0.0, 0.0, 0.0]}
    with pytest.raises(ValueError):
        combine_clause_flows([{"fiscal_nom_b": [1.0]}], keys=keys, horizon=2)  # wrong length
    with pytest.raises(ValueError):
        combine_clause_flows([{"fiscal_nmo_b": [1.0, 1.0]}], keys=keys, horizon=2)  # misspelt series name


def test_combine_clause_flows_seeded_mutation_fails():
    ok, log = _mutation_fails_test(
        "core/blocks/clause_flows.py",
        "    for contrib in contributions:\n",
        "    for contrib in contributions[:1]:\n",
        "test_combine_clause_flows_sums_enabled_clauses",
    )
    assert ok, f"dropping later clause contributions escaped:\n{log}"


# ============================================================================
# Run 4 follow-up (test-first): paths for non-linear cohorts, and a general capacity cap
#   - `population_flows` cohorts may give `persons_path` (already phased) instead of `persons`.
#   - `capacity_congestion` may take `demand_change_path` instead of `demand_change` + `ramp_path`.
#   - `capacity_cap` is any rule that removes a share of demand above a capacity
#     (school enrolment caps above places, licences withheld above a water allocation).
# ============================================================================
def test_population_flows_persons_path_cohort():
    from core.blocks.population_flows import compute_population_flows

    # Synthetic school-enrolment cap: removed enrolments follow their own path [-10, -20]
    # (not scaled by the ramp again); each removed place saves $1M a year.
    path_cohort = {"name": "capped_enrolments", "persons_path": [-10.0, -20.0],
                   "net_fiscal_per_person_aud": -1e6, "adds_to_population": True}
    scalar = {"name": "other", "persons": 100.0, "net_fiscal_per_person_aud": 1e6, "adds_to_population": True}
    out = compute_population_flows(cohorts=[path_cohort, scalar], ramp_path=[0.5, 1.0])
    # fiscal: path (-10*-1e6, -20*-1e6)/1e9 = (0.01, 0.02); scalar 0.1 * (0.5, 1.0) = (0.05, 0.1)
    assert out["fiscal_nom_b"] == pytest.approx([0.06, 0.12], abs=TOL)
    assert out["population_delta"] == pytest.approx([40.0, 80.0], abs=TOL)
    rec = {c["name"]: c for c in out["by_cohort"]}
    assert rec["capped_enrolments"]["persons_path"] == [-10.0, -20.0]
    assert rec["capped_enrolments"]["steady_fiscal_nom_b"] == pytest.approx(0.02, abs=TOL)

    # A path cohort that does not add to the population changes no population series
    no_pop = compute_population_flows(cohorts=[dict(path_cohort, adds_to_population=False)], ramp_path=[0.5, 1.0])
    assert no_pop["population_delta"] == [0.0, 0.0]

    with pytest.raises(ValueError):  # both sizes given
        compute_population_flows(cohorts=[dict(path_cohort, persons=1.0)], ramp_path=[0.5, 1.0])
    with pytest.raises(ValueError):  # no size given
        compute_population_flows(cohorts=[{"name": "x", "adds_to_population": True}], ramp_path=[1.0])
    with pytest.raises(ValueError):  # path length differs from the horizon
        compute_population_flows(cohorts=[path_cohort], ramp_path=[1.0, 1.0, 1.0])


def test_population_flows_persons_path_seeded_mutation_fails():
    ok, log = _mutation_fails_test(
        "core/blocks/population_flows.py",
        "                path_fiscal_b[t] += n_t * fiscal_pp / AUD_PER_BILLION",
        "                path_fiscal_b[t] += n_t * fiscal_pp / AUD_PER_BILLION * weights[t]",
        "test_population_flows_persons_path_cohort",
    )
    assert ok, f"ramping a persons_path twice escaped:\n{log}"


def test_capacity_congestion_demand_change_path():
    from core.blocks.capacity_congestion import compute_capacity_congestion

    # Same hospital-bed case as above, given as a path: identical answer to the ramp form
    as_path = compute_capacity_congestion(
        baseline_demand=120.0, demand_change_path=[-15.0, -30.0], capacity=100.0, cost_per_excess_unit_aud=2e7
    )
    as_ramp = compute_capacity_congestion(
        baseline_demand=120.0, demand_change=-30.0, capacity=100.0, cost_per_excess_unit_aud=2e7, ramp_path=[0.5, 1.0]
    )
    assert as_path["relief_b"] == pytest.approx(as_ramp["relief_b"], abs=TOL)
    # A path that is not proportional to a ramp: yr0 -25 -> excess 0 -> relief 0.4; yr1 -5 -> excess 15 -> relief 0.1
    odd = compute_capacity_congestion(
        baseline_demand=120.0, demand_change_path=[-25.0, -5.0], capacity=100.0, cost_per_excess_unit_aud=2e7
    )
    assert odd["relief_b"] == pytest.approx([0.4, 0.1], abs=TOL)

    with pytest.raises(ValueError):  # path and ramp form both given
        compute_capacity_congestion(baseline_demand=120.0, demand_change=-30.0, ramp_path=[1.0],
                                    demand_change_path=[-30.0], capacity=100.0, cost_per_excess_unit_aud=2e7)
    with pytest.raises(ValueError):  # neither form given
        compute_capacity_congestion(baseline_demand=120.0, capacity=100.0, cost_per_excess_unit_aud=2e7)


def test_capacity_congestion_demand_change_path_seeded_mutation_fails():
    ok, log = _mutation_fails_test(
        "core/blocks/capacity_congestion.py",
        "        changes = [extract_central(d) for d in demand_change_path]",
        "        changes = [extract_central(demand_change_path[-1]) for d in demand_change_path]",
        "test_capacity_congestion_demand_change_path",
    )
    assert ok, f"using the steady change for every year escaped:\n{log}"


def test_capacity_cap_known_answer_threshold_and_share():
    from core.blocks.capacity_cap import compute_capacity_cap

    # Synthetic school places: baseline enrolments 120 vs 100 places; other reforms change
    # enrolments by [-5, -30]; the cap removes all of any excess.
    out = compute_capacity_cap(baseline_demand=120.0, demand_change_path=[-5.0, -30.0], capacity=100.0, excess_removed_share=1.0)
    # yr0: 115 -> excess 15 removed; yr1: 90 -> below capacity, nothing removed
    assert out["cap_change_path"] == pytest.approx([-15.0, 0.0], abs=TOL)
    assert out["after_cap_change_path"] == pytest.approx([-20.0, -30.0], abs=TOL)
    assert out["steady_removed"] == pytest.approx(0.0, abs=TOL)

    # Half the excess removed
    half = compute_capacity_cap(baseline_demand=120.0, demand_change_path=[-5.0, -30.0], capacity=100.0, excess_removed_share=0.5)
    assert half["cap_change_path"] == pytest.approx([-7.5, 0.0], abs=TOL)

    # A reform that pushes demand above capacity is capped back to it
    up = compute_capacity_cap(baseline_demand=90.0, demand_change_path=[20.0], capacity=100.0, excess_removed_share=1.0)
    assert up["cap_change_path"] == pytest.approx([-10.0], abs=TOL)
    assert up["after_cap_change_path"] == pytest.approx([10.0], abs=TOL)

    # Below capacity throughout: the cap never removes demand
    below = compute_capacity_cap(baseline_demand=80.0, demand_change_path=[-10.0, 5.0], capacity=100.0, excess_removed_share=1.0)
    assert below["cap_change_path"] == pytest.approx([0.0, 0.0], abs=TOL)

    with pytest.raises(ValueError):
        compute_capacity_cap(baseline_demand=120.0, demand_change_path=[0.0], capacity=100.0, excess_removed_share=50.0)
    with pytest.raises(ValueError):
        compute_capacity_cap(baseline_demand=120.0, demand_change_path=[0.0], capacity=-1.0, excess_removed_share=1.0)
    with pytest.raises(ValueError):
        compute_capacity_cap(baseline_demand=120.0, demand_change_path=[], capacity=100.0, excess_removed_share=1.0)


def test_capacity_cap_seeded_mutations_fail_known_answer():
    rel = "core/blocks/capacity_cap.py"
    name = "test_capacity_cap_known_answer_threshold_and_share"
    ok, log = _mutation_fails_test(rel, "        excess_t = max(0.0, base + d_t - cap)", "        excess_t = base + d_t - cap", name)
    assert ok, f"removing demand below capacity escaped:\n{log}"
    ok, log = _mutation_fails_test(rel, "        removed_t = share * excess_t", "        removed_t = excess_t", name)
    assert ok, f"ignoring the removed share escaped:\n{log}"


# ============================================================================
# NDIS package (test-first): general block `service_reallocation`
#   Any cut (or rise) in public purchases of a labour-intensive service that the
#   national accounts measure at cost: disability care, aged care, childcare, hospital
#   staffing, agency administration. Cutting purchases removes that measured output;
#   the workers it frees move to other jobs (output ratio, non-participation), normal
#   turnover absorbs part of each year's new release (a flow, never the stock), the rest
#   lose output while between jobs, and informal carers who replace paid care by giving
#   up paid work lose market output. Synthetic cases: a hospital staffing cut and an
#   aged-care rise; nothing in the block knows about any one program.
# ============================================================================
def test_service_reallocation_known_answer_and_flow_rule():
    from core.blocks.service_reallocation import compute_service_reallocation

    out = compute_service_reallocation(
        purchase_cut_b=[1.0, 2.0],
        labour_share=0.5,
        annual_wage_aud=50_000.0,
        baseline_workforce=100_000.0,
        normal_turnover_rate=0.05,
        destination_output_ratio=0.9,
        non_participation_share=0.2,
        transition_years_lost=0.5,
        informal_substitution_per_dollar=0.1,
    )
    # labour cut 0.5, 1.0 -> 10,000 then 20,000 workers released; new release 10,000 a year
    assert out["workers_released"] == pytest.approx([10_000.0, 20_000.0], abs=1e-6)
    # turnover absorbs 5% x 100,000 = 5,000 of each year's NEW release (flow, not stock)
    assert out["displaced_workers"] == pytest.approx([5_000.0, 5_000.0], abs=1e-6)
    assert out["transition_loss_b"] == pytest.approx([0.125, 0.125], abs=TOL)
    # output: -cut + non-labour reused (1-L)cut + L cut (1-nilf) ratio - transition
    assert out["output_delta_b"] == pytest.approx([-0.265, -0.405], abs=TOL)
    assert out["informal_carer_output_b"] == pytest.approx([-0.1, -0.2], abs=TOL)
    assert out["measured_service_output_b"] == pytest.approx([-1.0, -2.0], abs=TOL)

    # Pure reallocation (ratio 1, everyone re-employed, no displacement) is output-neutral
    neutral = compute_service_reallocation(
        purchase_cut_b=[1.0, 1.0], labour_share=0.7, annual_wage_aud=50_000.0, baseline_workforce=1e6,
        normal_turnover_rate=0.5, destination_output_ratio=1.0, non_participation_share=0.0,
        transition_years_lost=1.0, informal_substitution_per_dollar=0.0,
    )
    assert neutral["output_delta_b"] == pytest.approx([0.0, 0.0], abs=TOL)

    # A rise in purchases (negative cut) displaces no one; output mirrors the cut case
    rise = compute_service_reallocation(
        purchase_cut_b=[-1.0], labour_share=0.5, annual_wage_aud=50_000.0, baseline_workforce=100.0,
        normal_turnover_rate=0.0, destination_output_ratio=0.9, non_participation_share=0.2,
        transition_years_lost=0.5, informal_substitution_per_dollar=0.1,
    )
    assert rise["displaced_workers"] == [0.0]
    assert rise["output_delta_b"] == pytest.approx([0.14], abs=TOL)
    assert rise["informal_carer_output_b"] == pytest.approx([0.1], abs=TOL)

    with pytest.raises(ValueError):
        compute_service_reallocation(purchase_cut_b=[1.0], labour_share=75.0, annual_wage_aud=1.0, baseline_workforce=1.0,
                                     normal_turnover_rate=0.1, destination_output_ratio=1.0, non_participation_share=0.0,
                                     transition_years_lost=0.0, informal_substitution_per_dollar=0.0)
    with pytest.raises(ValueError):
        compute_service_reallocation(purchase_cut_b=[1.0], labour_share=0.5, annual_wage_aud=0.0, baseline_workforce=1.0,
                                     normal_turnover_rate=0.1, destination_output_ratio=1.0, non_participation_share=0.0,
                                     transition_years_lost=0.0, informal_substitution_per_dollar=0.0)
    with pytest.raises(ValueError):
        compute_service_reallocation(purchase_cut_b=[], labour_share=0.5, annual_wage_aud=1.0, baseline_workforce=1.0,
                                     normal_turnover_rate=0.1, destination_output_ratio=1.0, non_participation_share=0.0,
                                     transition_years_lost=0.0, informal_substitution_per_dollar=0.0)


def test_service_reallocation_seeded_mutations_fail_known_answer():
    rel = "core/blocks/service_reallocation.py"
    name = "test_service_reallocation_known_answer_and_flow_rule"
    ok, log = _mutation_fails_test(rel, "        new_release = released_t - prev_released", "        new_release = released_t", name)
    assert ok, f"displacing the cumulative stock instead of the yearly flow escaped:\n{log}"
    ok, log = _mutation_fails_test(rel, "        absorbed = min(max(new_release, 0.0), turnover_capacity)", "        absorbed = 0.0", name)
    assert ok, f"ignoring normal turnover escaped:\n{log}"
    ok, log = _mutation_fails_test(rel, "        reused_non_labour_b = cut - labour_b", "        reused_non_labour_b = 0.0", name)
    assert ok, f"losing non-labour inputs as well as the service escaped:\n{log}"
