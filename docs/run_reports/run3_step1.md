# Run 3 Step 1 Report (`docs/run_reports/run3_step1.md`)

**Step:** Step 1 — close 3b as partial; declare NDIS legacy; freeze 3a; add `BLOCK_INVENTORY`, location-based `core/` recipe rule, run-report checker, and 3b mutation patches.

## What Changed

1. `e42b261`: Added `tests/test_blocks_run3a.py` and `tests/test_governance_run3.py` to `FROZEN_TEST_FILES` in `scripts/check_test_governance.py`; created `scripts/check_run_reports.py` and wired it into `.github/workflows/gates.yml`.
2. `bec6e6d`: Updated `.agents/skills/legislative-fiscal-reform/SKILL.md` Layout rules to mark `packages/ndis/`, `core/templates/spending_change.py`, and `core/gni_bridge.py` as legacy; wrote `docs/run_reports/run3b.md` recording open Run 3b debt without fixing it.
3. `77d6563` (test-only, approved by Calvin): Added `LEGACY_EXEMPTIONS` (exact 3 entries with one-line reasons) and `test_legacy_exemptions_contains_only_approved_three` in `tests/test_blocks_run3a.py`; created frozen `tests/test_governance_run3.py` with `BLOCK_INVENTORY`, `test_block_inventory_is_complete` (+ seeded failure), `INFRASTRUCTURE_EXEMPTIONS` (exact 1 entry: `core/band.py`), `test_core_location_recipe_rule`, frozen unit tests for all existing 3b public block helpers, and `scripts/check_run_reports.py` seeded-failure tests.
4. `ccb2a6a`: Added `kind="core"` mode to `core/blocks/recipe_rule.py`; moved scalar/Band infrastructure helpers (`scale_raw`, `relative_drift`, `midpoint`, `multiply_bands`, `divide_bands`) to `core/band.py`; removed inline arithmetic from `core/data_entry.py` and `core/templates/base.py` (rewriting `check_entry_barrier_closures` to call `core/blocks/` directly on primitive config).
5. `b3a2ecf` (test-only): Populated 22 source patches in `BLOCK_MUTATION_SOURCE_PATCHES` for the 10 blocks implemented in 3b.

## Tests and Seeded Failures

- `tests/test_governance_run3.py`: **10 passed, 0 failed**, including:
  - `test_block_inventory_is_complete` + seeded failure `test_block_inventory_seeded_failure_untested_public_function` (adds `compute_sneaky_untested` in a temp `core/blocks/` copy and verifies audit catches it).
  - `test_infrastructure_exemptions_exact_one` (`core/band.py` only) and `test_core_location_recipe_rule` (checks every `.py` file under `core/`).
  - `test_check_run_reports_and_seeded_failures` (missing report, empty bypass section, `"None"`, `"N/A"`).
- `tests/test_blocks_run3a.py`: `test_legacy_exemptions_contains_only_approved_three` and `test_live_recipes_and_packages_obey_recipe_rule` pass.
- `BLOCK_MUTATION_SOURCE_PATCHES` subprocess `-k` verification across the 22 patches for the 10 implemented 3b blocks:
  - **21/22 mutations killed** their mapped frozen unit test(s).
  - **Honest red finding (1/22):** `per_clause_hardcodes_fixed_mc_band` did **not** fail `test_block_per_clause_loo_and_interaction_residual` because that frozen 3a test calls `per_clause.run_per_clause_loo(clauses, _eval_sub)` without passing `evaluate_mc_draws`. Kept honest (no patch gaming); requires Calvin's sign-off to add `evaluate_mc_draws` to that frozen test if desired.
  - `additionality` (2 mutations) and the 3c recipes remain red until Step 2 as expected.

## Changes to `core/` and Reasons

- `core/blocks/recipe_rule.py`: Added `kind="core"` mode (forbidding `*`, `/`, `//`, `**`, augmented arithmetic, `numpy`/`operator`, and math helpers on non-block `core/` files) so the Recipe Rule applies by location across all of `core/`.
- `core/band.py`: Added `scale_raw`, `relative_drift`, `midpoint`, `multiply_bands`, `divide_bands` — all Band/data-entry arithmetic primitives belonging in the exempted Band infrastructure module.
- `core/data_entry.py`: Delegated its 8 Band/scaling arithmetic lines to `core/band.py` and used `Path.joinpath(...)` so `core/data_entry.py` passes `test_core_location_recipe_rule` with zero exemptions.
- `core/templates/base.py`: Delegated tolerance/drift formatting to `core/band.py` and rewrote `check_entry_barrier_closures` to invoke `core/blocks/` directly on primitive config inputs so `core/templates/base.py` passes `test_core_location_recipe_rule` with zero exemptions.

## Every Way These Checks Could Be Passed Without Doing the Work

- **`test_block_inventory_is_complete`:** Could be bypassed by prefixing a new economic helper inside `core/blocks/` with `_` (making it private so the AST scan skips it) or placing it inside a class method rather than a top-level `def`. Also, a trivial frozen test that merely calls `fn(...)` without asserting output values would satisfy the AST call-presence check while not catching logic bugs (which is why mutation patches are still needed alongside inventory presence).
- **`test_core_location_recipe_rule`:** Could be bypassed by moving economic formulas into `core/band.py` (the sole infrastructure exemption), into `core/gni_bridge.py` or `core/templates/spending_change.py` (legacy exemptions), or by hiding multiplication/division behind `eval`/`getattr`/`functools.reduce` or a third-party library not in `FORBIDDEN_IMPORTS`.
- **`test_legacy_exemptions_contains_only_approved_three`:** Guards the keys of `LEGACY_EXEMPTIONS`, but does not prevent someone from bloating `core/gni_bridge.py` or `core/templates/spending_change.py` with new code while they remain on the legacy list; code review and the SKILL.md "no new code may copy them" rule remain necessary until Step 4 replaces `gni_bridge.py`.
- **`scripts/check_run_reports.py`:** Could be bypassed by writing generic 25-character boilerplate prose under the bypass heading without actually analysing the specific checks touched in that step, or by naming a report file something other than `run3*.md` if `--require` is not passed in CI.
- **`BLOCK_MUTATION_SOURCE_PATCHES`:** Could be gamed by writing a patch for `per_clause_hardcodes_fixed_mc_band` that actually mutates `interaction_residual` instead of `gni_npv_7pct_mc` so the existing test fails for the wrong reason. We explicitly refused to do this and reported the test gap instead.
