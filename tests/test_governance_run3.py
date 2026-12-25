"""
Run 3 Governance, Block Inventory & Location-Based Recipe Rule Tests (`tests/test_governance_run3.py`)
=====================================================================================================
Frozen test suite enforcing Run 3 (revised) working rules:
  1. Frozen `BLOCK_INVENTORY` (function -> block module -> frozen test(s)) + `test_block_inventory_is_complete`
     with a seeded failure for an untested public block function.
  2. Location-based Recipe Rule over EVERY file under `core/` except:
       - `core/blocks/*.py` (governed by `BLOCK_INVENTORY`),
       - `INFRASTRUCTURE_EXEMPTIONS` (`core/band.py` only â€” operator overloading for `core.derive()`),
       - `LEGACY_EXEMPTIONS` (`core/templates/spending_change.py`, `core/gni_bridge.py`).
  3. Frozen unit tests for all existing 3b public helpers in `core/blocks/` so every inventoried
     public block function has a frozen test calling it.
  4. Run-report checker (`scripts/check_run_reports.py`) tests + seeded failures.
"""

from __future__ import annotations

import ast
import fnmatch
from pathlib import Path

import pytest

from core.band import Band
from core.blocks import (
    check_non_negative,
    check_share_unit,
    compliance_cost,
    discount,
    extract_central,
    harberger_dwl,
    per_clause,
    to_band,
)
from core.blocks.recipe_rule import check_recipe_rule
from scripts.check_run_reports import check_run_reports, validate_run_report_text
from tests.test_blocks_run3a import LEGACY_EXEMPTIONS

ROOT = Path(__file__).resolve().parents[1]

FROZEN_TEST_PATHS = (
    ROOT / "tests" / "test_blocks_run3a.py",
    ROOT / "tests" / "test_templates_run2a.py",
    ROOT / "tests" / "test_governance_run3.py",
    ROOT / "tests" / "test_flows_to_gni.py",
    ROOT / "tests" / "test_blocks_run4.py",
    ROOT / "tests" / "test_breakeven_and_options.py",
)

# Infrastructure exemption approved by Calvin (Run 3 revised, Step 1).
INFRASTRUCTURE_EXEMPTIONS: dict[str, str] = {
    "core/band.py": "Operator overloading on Band is the infrastructure that powers core.derive().",
}

# Frozen BLOCK_INVENTORY: public_func_name -> (block_rel_path, (frozen_test_names, ...))
# Every public function under `core/blocks/` must appear here and be called by its listed frozen test(s).
BLOCK_INVENTORY: dict[str, tuple[str, tuple[str, ...]]] = {
    # core/blocks/__init__.py shared block utilities
    "extract_central": ("core/blocks/__init__.py", ("test_block_shared_utilities",)),
    "to_band": ("core/blocks/__init__.py", ("test_block_shared_utilities",)),
    "check_share_unit": ("core/blocks/__init__.py", ("test_block_shared_utilities",)),
    "check_non_negative": ("core/blocks/__init__.py", ("test_block_shared_utilities",)),
    # core/blocks/recipe_rule.py
    "check_recipe_rule": ("core/blocks/recipe_rule.py", ("test_recipe_rule_ast_check_and_seeded_failures",)),
    # core/blocks/harberger_dwl.py
    "compute_harberger_dwl": ("core/blocks/harberger_dwl.py", ("test_block_harberger_dwl_known_answer_properties_and_units",)),
    "compute_quantity_change_pct": ("core/blocks/harberger_dwl.py", ("test_block_harberger_helpers_quantity_and_fiscal_meb",)),
    "compute_fiscal_meb_cost": ("core/blocks/harberger_dwl.py", ("test_block_harberger_helpers_quantity_and_fiscal_meb",)),
    # core/blocks/rent_split.py
    "compute_rent_split": ("core/blocks/rent_split.py", ("test_block_rent_split_known_answer_properties_and_seeded",)),
    # core/blocks/rationing_cost.py
    "compute_rationing_cost": ("core/blocks/rationing_cost.py", ("test_block_rationing_and_capitalised_value",)),
    "compute_capitalised_value": ("core/blocks/rationing_cost.py", ("test_block_rationing_and_capitalised_value",)),
    # core/blocks/pass_through.py
    "compute_pass_through": ("core/blocks/pass_through.py", ("test_block_pass_through_conservation_and_implied_incidence",)),
    # core/blocks/behavioural_ramp.py
    "compute_behavioural_ramp": ("core/blocks/behavioural_ramp.py", ("test_block_behavioural_ramp_le_chatelier_and_default_path",)),
    # core/blocks/compliance_cost.py
    "compute_compliance_cost": ("core/blocks/compliance_cost.py", ("test_block_compliance_cost_case_and_time_modes_and_d3",)),
    "compute_delivery_cost_path": ("core/blocks/compliance_cost.py", ("test_block_delivery_cost_path_and_sampler_helpers",)),
    "compute_single_clause_delivery_path": ("core/blocks/compliance_cost.py", ("test_block_delivery_cost_path_and_sampler_helpers",)),
    "make_delivery_path_sampler": ("core/blocks/compliance_cost.py", ("test_block_delivery_cost_path_and_sampler_helpers",)),
    # core/blocks/emtr_and_notches.py
    "compute_emtr_and_notches": ("core/blocks/emtr_and_notches.py", ("test_block_emtr_and_notches_direct_and_copayment_modes",)),
    # core/blocks/discount.py
    "compute_present_value": ("core/blocks/discount.py", ("test_block_discount_flat_declining_and_validator_agreement",)),
    "compute_long_run_side_line": ("core/blocks/discount.py", ("test_long_run_side_line_early_intervention_only_and_known_answer",)),
    "compute_delivery_reconciliation_step": ("core/blocks/discount.py", ("test_block_delivery_reconciliation_step_helper",)),
    # core/blocks/monte_carlo.py
    "run_monte_carlo": ("core/blocks/monte_carlo.py", ("test_block_monte_carlo_psd_oat_coverage_and_seed_stability",)),
    # core/blocks/per_clause.py
    "run_per_clause_loo": ("core/blocks/per_clause.py", ("test_block_per_clause_loo_and_interaction_residual",)),
    "run_per_clause_loo_cached": ("core/blocks/per_clause.py", ("test_block_per_clause_loo_cached_helper",)),
    # core/blocks/additionality.py
    "compute_additionality": ("core/blocks/additionality.py", ("test_block_additionality_known_answer_and_inframarginal_meb",)),
    # core/blocks/flows_to_gni.py (Step 4, test-first)
    "compute_flows_to_gni": (
        "core/blocks/flows_to_gni.py",
        ("test_flows_to_gni_known_answer_pure_output_and_fiscal", "test_flows_to_gni_population_change_uses_existing_residents_denominator"),
    ),
    # Run 4 item 7 (test-first): general cohort-flow and capacity-threshold blocks
    "compute_population_flows": ("core/blocks/population_flows.py", ("test_population_flows_known_answer_and_properties",)),
    "compute_capacity_congestion": ("core/blocks/capacity_congestion.py", ("test_capacity_congestion_known_answer_threshold_and_sign",)),
    "combine_clause_flows": ("core/blocks/clause_flows.py", ("test_combine_clause_flows_sums_enabled_clauses",)),
    # Run 4 follow-up (test-first): rule-based cap on demand above capacity
    "compute_capacity_cap": ("core/blocks/capacity_cap.py", ("test_capacity_cap_known_answer_threshold_and_share",)),
    # Blind NDIS review fixes (test-first): commencement-aware timeline and nominal growth
    "compute_in_force_path": ("core/blocks/timeline.py", ("test_timeline_in_force_path_from_commencement",)),
    "compute_commencement_ramp": ("core/blocks/timeline.py", ("test_timeline_commencement_ramp_growth_and_scale",)),
    "compute_growth_index": ("core/blocks/timeline.py", ("test_timeline_commencement_ramp_growth_and_scale",)),
    "scale_series": ("core/blocks/timeline.py", ("test_timeline_commencement_ramp_growth_and_scale",)),
    # Big structural levers (test-first): growth cap, scheme boundary, price setting
    "compute_growth_cap": ("core/blocks/structural_levers.py", ("test_structural_growth_cap_known_answer",)),
    "compute_boundary_shift": ("core/blocks/structural_levers.py", ("test_structural_boundary_shift_known_answer",)),
    "compute_price_setting": ("core/blocks/structural_levers.py", ("test_structural_price_setting_known_answer",)),
    # Two-tier breakeven block (Commit 2)
    "compute_breakeven": ("core/blocks/breakeven.py", ("test_breakeven_known_answer_and_properties",)),
    "compute_breakeven_band": ("core/blocks/breakeven.py", ("test_breakeven_known_answer_and_properties",)),
    # Cohort exit by tier and destination (test-first)
    "compute_service_reallocation": ("core/blocks/service_reallocation.py", ("test_service_reallocation_known_answer_and_flow_rule",)),
    "compute_cohort_exit": ("core/blocks/cohort_exit.py", ("test_cohort_exit_known_answer_and_destinations",)),
}


def _collect_frozen_test_calls(test_paths: tuple[Path, ...]) -> dict[str, set[str]]:
    """Map test_name -> set of function names called inside that test function across frozen test files."""
    out: dict[str, set[str]] = {}
    for p in test_paths:
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                called: set[str] = set()
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Call):
                        if isinstance(sub.func, ast.Name):
                            called.add(sub.func.id)
                        elif isinstance(sub.func, ast.Attribute):
                            called.add(sub.func.attr)
                out[node.name] = called
    return out


def audit_block_inventory(
    blocks_dir: Path,
    inventory: dict[str, tuple[str, tuple[str, ...]]],
    frozen_test_paths: tuple[Path, ...] = FROZEN_TEST_PATHS,
) -> list[str]:
    """
    Verify that every public function in `blocks_dir/*.py` is listed in `inventory`
    at the right module path AND has at least one frozen test actually calling it.
    """
    errors: list[str] = []
    test_calls = _collect_frozen_test_calls(frozen_test_paths)

    discovered: dict[str, str] = {}
    for p in sorted(blocks_dir.glob("*.py")):
        rel = f"core/blocks/{p.name}"
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and not node.name.startswith("_"):
                if node.name in discovered:
                    errors.append(f"Duplicate public block function '{node.name}' in {rel} and {discovered[node.name]}")
                discovered[node.name] = rel

    for fn_name, rel in sorted(discovered.items()):
        if fn_name not in inventory:
            errors.append(f"Public block function '{fn_name}' in {rel} is missing from BLOCK_INVENTORY")
            continue
        inv_rel, inv_tests = inventory[fn_name]
        if inv_rel != rel:
            errors.append(f"BLOCK_INVENTORY path mismatch for '{fn_name}': listed {inv_rel}, actual {rel}")
        if not inv_tests:
            errors.append(f"BLOCK_INVENTORY entry for '{fn_name}' lists no frozen tests")
            continue
        found_call = False
        for tname in inv_tests:
            if tname not in test_calls:
                errors.append(f"BLOCK_INVENTORY test '{tname}' for '{fn_name}' not found in frozen test files")
            elif fn_name in test_calls[tname]:
                found_call = True
        if not found_call:
            errors.append(
                f"Public block function '{fn_name}' ({rel}) is not called by any listed frozen test {inv_tests}"
            )

    for fn_name in sorted(set(inventory.keys()) - set(discovered.keys())):
        errors.append(f"Stale BLOCK_INVENTORY entry '{fn_name}' does not exist under core/blocks/")

    return errors


def test_block_inventory_is_complete():
    """Fails if any public function in core/blocks/ is missing from BLOCK_INVENTORY or lacks a frozen test."""
    errs = audit_block_inventory(ROOT / "core" / "blocks", BLOCK_INVENTORY)
    assert not errs, "BLOCK_INVENTORY audit failed:\n" + "\n".join(errs)


def test_block_inventory_seeded_failure_untested_public_function(tmp_path: Path):
    """Seeded failure: adding a new public function to core/blocks/ with no inventory/test must fail."""
    fake_blocks = tmp_path / "blocks"
    fake_blocks.mkdir()
    for p in (ROOT / "core" / "blocks").glob("*.py"):
        (fake_blocks / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    (fake_blocks / "sneaky_block.py").write_text(
        "def compute_sneaky_untested(x: float) -> float:\n    return x * 2.0\n",
        encoding="utf-8",
    )
    errs = audit_block_inventory(fake_blocks, BLOCK_INVENTORY)
    assert any("compute_sneaky_untested" in e for e in errs), f"Seeded untested block escaped audit: {errs}"


def test_infrastructure_exemptions_exact_one():
    """Guard: infrastructure exemptions may contain ONLY core/band.py."""
    assert set(INFRASTRUCTURE_EXEMPTIONS.keys()) == {"core/band.py"}


def test_core_location_recipe_rule():
    """
    Location-based Recipe Rule over EVERY `.py` file under `core/`, except:
      - `core/blocks/*.py` (governed by frozen `BLOCK_INVENTORY`),
      - `INFRASTRUCTURE_EXEMPTIONS` (`core/band.py`),
      - `LEGACY_EXEMPTIONS` (`core/templates/spending_change.py`, `core/gni_bridge.py`).
    """
    for path in sorted((ROOT / "core").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith("core/blocks/"):
            continue
        if rel in INFRASTRUCTURE_EXEMPTIONS:
            continue
        if any(fnmatch.fnmatch(rel, pat) for pat in LEGACY_EXEMPTIONS):
            continue
        if path.name == "__init__.py":
            tree = ast.parse(path.read_text(encoding="utf-8"))
            funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
            assert not funcs, f"{rel} defines functions outside core/blocks/: {funcs}"
            continue

        src = path.read_text(encoding="utf-8")
        if rel.startswith("core/templates/") and path.name != "base.py":
            viols = check_recipe_rule(src, kind="recipe")
        else:
            viols = check_recipe_rule(src, kind="core")
        assert not viols, f"{rel} violates location-based core/ Recipe Rule: {viols}"


# ============================================================================
# FROZEN TESTS FOR EXISTING 3b PUBLIC BLOCK HELPERS
# ============================================================================
def test_block_shared_utilities():
    b = Band(low=1.0, central=2.0, high=3.0, unit="AUD")
    assert extract_central(b) == pytest.approx(2.0)
    assert extract_central(2.5) == pytest.approx(2.5)
    b2 = to_band(4.0, unit="rate")
    assert b2.central == pytest.approx(4.0) and b2.unit == "rate"
    assert to_band(b) is b
    assert check_share_unit(0.25, "s") == pytest.approx(0.25)
    with pytest.raises(ValueError):
        check_share_unit(1.5, "s")
    assert check_non_negative(0.0, "x") == pytest.approx(0.0)
    with pytest.raises(ValueError):
        check_non_negative(-0.1, "x")


def test_block_harberger_helpers_quantity_and_fiscal_meb():
    assert harberger_dwl.compute_quantity_change_pct(0.5, 0.10) == pytest.approx(0.05)
    assert harberger_dwl.compute_fiscal_meb_cost(2.0, 0.34) == pytest.approx(2.68)


def test_block_delivery_cost_path_and_sampler_helpers():
    clauses = [{"id": "c1", "clause_unit": "Schedule 1", "annual_nom_saving_b": [1.0, 1.0, 1.0]}]
    res = compliance_cost.compute_delivery_cost_path(
        clauses,
        set(),
        horizon=3,
        with_delivery=True,
        annual_admin_trib_b=0.1,
        delay_failure_share=0.1,
        spillover_ratio=0.2,
    )
    assert len(res["gross_path"]) == 3
    assert res["gross_path"][0] == pytest.approx(1.0)
    assert res["delivery_path"][0] == pytest.approx(0.2)
    assert res["net_cth_path"][0] == pytest.approx(0.8)

    sc = compliance_cost.compute_single_clause_delivery_path(
        10_000.0,
        0.0001,
        [0.5, 1.0],
        annual_admin_trib_b=0.1,
        delay_failure_share=0.0,
        spillover_ratio=0.2,
    )
    assert sc["gross_path"] == [pytest.approx(0.5), pytest.approx(1.0)]
    assert sc["net_cth_path"] == [pytest.approx(0.4), pytest.approx(0.9)]

    sampler = compliance_cost.make_delivery_path_sampler(
        [10.0, 10.0, 10.0],
        clauses,
        set(),
        horizon=3,
        with_delivery=True,
        annual_admin_trib_b=0.1,
        delay_failure_share=0.1,
        spillover_key="spill",
    )
    s1_path, spill_path = sampler({"spill": 0.2, "cohort_response_multiplier": 1.0})
    assert len(s1_path) == 3 and len(spill_path) == 3


def test_block_delivery_reconciliation_step_helper():
    step = discount.compute_delivery_reconciliation_step(
        base_gni_b=5.0,
        cur_gni_b=4.2,
        deliv_path_nom_b=[0.1, 0.1, 0.1],
        cpi=0.025,
        meb_rate=0.34,
        real_borrowing_rate=0.02,
        offshore_debt_share=0.35,
        debt_deferral_years=10.0,
        discount_rate=0.07,
    )
    assert step["delta_b"] == pytest.approx(-0.8)
    assert step["independent_direct_fiscal_pv_b"] < 0.0


def test_block_per_clause_loo_cached_helper():
    clauses = [{"id": "a", "clause_unit": "Clause A"}, {"id": "b", "clause_unit": "Clause B"}]
    def _eval(disabled: set[str]):
        val = (0.0 if "Clause A" in disabled else 3.0) + (0.0 if "Clause B" in disabled else 2.0)
        return val, val * 0.5, None
    out = per_clause.run_per_clause_loo_cached(clauses, _eval)
    assert len(out["clauses"]) == 2
    assert out["interaction_residual_gni_b"] == pytest.approx(0.0)


# ============================================================================
# RUN-REPORT CHECKER TESTS & SEEDED FAILURES
# ============================================================================
def test_check_run_reports_and_seeded_failures(tmp_path: Path):
    valid = (
        "# Run 3 Step X Report\n\n"
        "## What changed\n- Added X.\n\n"
        "## Tests and Seeded Failures\n- `test_x` + seeded failure.\n\n"
        "## Changes to `core/` and Reasons\n- None.\n\n"
        "## Every Way These Checks Could Be Passed Without Doing the Work\n"
        "- A check on file naming could be bypassed by placing code in an unmonitored directory.\n"
    )
    assert validate_run_report_text(valid, label="valid.md") == []

    # Seeded failure 1: missing required report file
    errs_missing = check_run_reports(tmp_path, required_steps=["step1"])
    assert any("missing" in e.lower() for e in errs_missing)

    # Seeded failure 2: empty bypass section
    empty_bypass = valid.replace(
        "- A check on file naming could be bypassed by placing code in an unmonitored directory.\n",
        "",
    )
    assert validate_run_report_text(empty_bypass, label="empty.md")

    # Seeded failure 3: "None" answer in bypass section
    none_bypass = valid.replace(
        "- A check on file naming could be bypassed by placing code in an unmonitored directory.\n",
        "None\n",
    )
    assert validate_run_report_text(none_bypass, label="none.md")

    # Seeded failure 4: "N/A" answer in bypass section
    na_bypass = valid.replace(
        "- A check on file naming could be bypassed by placing code in an unmonitored directory.\n",
        "- N/A\n",
    )
    assert validate_run_report_text(na_bypass, label="na.md")


# ============================================================================
# STEP 2 RECIPE MUTATION PATCHES (tax_change, compliance_burden, transfer_change)
# ============================================================================
RECIPE_3C_MUTATION_SOURCE_PATCHES: dict[str, tuple[str, str, str, str]] = {
    "tax_change_drops_harberger_dwl": (
        "core/templates/tax_change.py",
        "harberger_dwl_lr_b = dwl_change_path[-1]",
        "harberger_dwl_lr_b = 0.0",
        "test_recipe_tax_change_known_answer_properties_and_replication",
    ),
    "tax_change_counts_inframarginal_concession_as_gain": (
        "core/templates/tax_change.py",
        "inframarginal_meb_cost_b = add[\"inframarginal_meb_cost\"]",
        "inframarginal_meb_cost_b = -add[\"inframarginal_transfer\"]",
        "test_recipe_tax_change_known_answer_properties_and_replication",
    ),
    "compliance_burden_flips_saving_sign": (
        "core/templates/compliance_burden.py",
        'private_saving_b = (comp_before["direct_cost_aud"] - comp_after["direct_cost_aud"]) / AUD_PER_BILLION',
        'private_saving_b = (comp_after["direct_cost_aud"] - comp_before["direct_cost_aud"]) / AUD_PER_BILLION',
        "test_recipe_compliance_burden_known_answer_properties_and_oia_replication",
    ),
    "compliance_burden_drops_touchpoints_delta": (
        "core/templates/compliance_burden.py",
        '"touchpoints_delta": comp_before["touchpoints_delta"],',
        '"touchpoints_delta": 0.0,',
        "test_recipe_compliance_burden_known_answer_properties_and_oia_replication",
    ),
    "transfer_change_counts_transfer_as_gni_gain": (
        "core/templates/transfer_change.py",
        "gni_series.append(labour_output_b - transfer_meb_cost_b - admin_social_cost_b)",
        "gni_series.append(gross_transfer_b + labour_output_b - admin_social_cost_b)",
        "test_recipe_transfer_change_known_answer_properties_and_sa_replication",
    ),
    "transfer_change_skips_emtr_computation": (
        "core/templates/transfer_change.py",
        '"implied_income_cutoff_aud": emtr_out.get("implied_income_cutoff_aud"),',
        '"implied_income_cutoff_aud": 0.0,',
        "test_recipe_transfer_change_known_answer_properties_and_sa_replication",
    ),
}


def test_step2_additionality_and_3c_recipe_mutations_kill_mapped_tests():
    """Verify additionality (2) and Stage 3c recipe (6) mutation patches kill their mapped frozen tests."""
    import shutil
    import subprocess
    import sys
    import tempfile
    from tests.test_blocks_run3a import BLOCK_MUTATION_SOURCE_PATCHES

    checks: list[tuple[str, str, str, str, str]] = [
        (
            "additionality_counts_inframarginal_as_gain",
            *BLOCK_MUTATION_SOURCE_PATCHES["additionality_counts_inframarginal_as_gain"],
            "test_block_additionality_known_answer_and_inframarginal_meb",
        ),
        (
            "additionality_drops_inframarginal_meb_cost",
            *BLOCK_MUTATION_SOURCE_PATCHES["additionality_drops_inframarginal_meb_cost"],
            "test_block_additionality_known_answer_and_inframarginal_meb",
        ),
    ]
    for mut_name, (rel_path, before, after, tname) in RECIPE_3C_MUTATION_SOURCE_PATCHES.items():
        checks.append((mut_name, rel_path, before, after, tname))

    for mut_name, rel_path, before, after, tname in checks:
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp) / "repo"
            shutil.copytree(
                ROOT,
                dst,
                ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "projects"),
            )
            target = dst / rel_path
            src = target.read_text(encoding="utf-8")
            assert before in src, f"Snippet for {mut_name} not found in {rel_path}"
            target.write_text(src.replace(before, after, 1), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "tests/test_blocks_run3a.py", "-k", tname],
                cwd=str(dst),
                capture_output=True,
                text=True,
                timeout=60,
            )
            assert proc.returncode == 1 and "failed" in proc.stdout.lower(), (
                f"Mutation '{mut_name}' did not fail '{tname}' (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
            )
