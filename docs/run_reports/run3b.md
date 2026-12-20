# Run 3b Closure Report (`docs/run_reports/run3b.md`)

**Status:** Closed as **partial** (per Run 3 revised Step 1). NDIS (`packages/ndis/**`), `core/templates/spending_change.py`, and `core/gni_bridge.py` are declared legacy and kept as working reference / regression checks without further restructuring in Run 3.

## What changed in Run 3b

- Implemented 10 building blocks under `core/blocks/` (`harberger_dwl`, `rent_split`, `rationing_cost`, `pass_through`, `behavioural_ramp`, `compliance_cost`, `emtr_and_notches`, `discount`, `monte_carlo`, `per_clause`) and refactored `core/templates/entry_barrier.py` and `core/templates/spending_change.py` onto them (`92453d3`).
- Restored the 5 NDIS clause-level inputs into the shared Monte Carlo sampler and removed recipe logic from `core/gni_bridge.py` (`eaaba2c`).
- Left `additionality`, the three Stage 3c recipes (`tax_change`, `compliance_burden`, `transfer_change`), and `BLOCK_MUTATION_SOURCE_PATCHES` for Run 3 (revised) Steps 1–2.

## Open Debt Recorded (Do Not Fix Now)

1. **NDIS breakup onto blocks:** `packages/ndis/` and `core/templates/spending_change.py` still predate the clean general block design; they will be moved onto blocks only when the NDIS means-test redraft uses `transfer_change`.
2. **Three-step reconciliation not run against real earlier code:** `scripts/reconcile_run3b.py` was not executed against actual historical pre-3b git commits/code to verify step-by-step continuity from the original NDIS baseline.
3. **Unexplained P10 shift:** The NDIS P10 shift (`$1.731B -> $1.574B -> $0.684B`) across runs has not yet been decomposed or explained.

## Tests and Seeded Failures

- `pytest -q` at Run 3b closure (`eaaba2c`): **68 passed, 6 failed** (all 6 failures are unimplemented Run 3c items: `additionality`, `tax_change`, `compliance_burden`, `transfer_change`, combined `test_each_block_changes_result_in_claiming_recipes`, and empty `BLOCK_MUTATION_SOURCE_PATCHES`).
- Seeded failures verified in `tests/test_blocks_run3a.py`: recipe-rule AST seeded failures (inline arithmetic, `math.prod`, local helper, package arithmetic outside `derive()`), block-level seeded failures (rent conservation, pass-through conservation, EMTR cliff detection, MC PSD/OAT coverage), and NDIS 5-clause OAT recomputation.

## Changes to `core/` and Reasons

- No `core/` files were modified in this closure report commit. Prior Run 3b commits (`92453d3`, `eaaba2c`) implemented the 10 blocks under `core/blocks/` and updated `core/gni_bridge.py` and `core/templates/` to compose them.

## Every Way These Checks Could Be Passed Without Doing the Work

- **`test_live_recipes_and_packages_obey_recipe_rule` (pre-Step 1):** Checked only `entry_barrier.py` and `spending_change.py` by filename, so inline economic formulas could be hidden in `core/gni_bridge.py`, `core/templates/base.py`, or a new module under `core/` without triggering a failure. Addressed in Step 1 by enforcing the recipe rule across all `core/` files by location and restricting exemptions to a guarded 3-entry legacy list plus `core/band.py`.
- **Untested public functions in `core/blocks/`:** Adding helper functions inside `core/blocks/*.py` bypassed the recipe rule even when no frozen test exercised them. Addressed in Step 1 by introducing frozen `BLOCK_INVENTORY` and `test_block_inventory_is_complete`.
- **`BLOCK_MUTATION_SOURCE_PATCHES`:** While empty, `test_block_mutation_harness_source_patches` did not verify that each block's unit tests actually catch its documented mutations. Addressed in Step 1 (for the 10 implemented blocks) and Step 2 (for `additionality` and the 3c recipes).
- **Reconciliation script (`scripts/reconcile_run3b.py`):** Could report low residuals by comparing synthetic variants of the current model rather than running against real earlier commits. Recorded explicitly as open debt above rather than claiming reconciliation is complete.
