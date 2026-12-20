# Run 3 Step 4 Report (`docs/run_reports/run3_step4.md`)

**Step:** Step 4 — general `flows_to_gni` block (`core/blocks/flows_to_gni.py`), test-first.

## What Changed

1. `3c55667` (test-only): Added `tests/test_flows_to_gni.py` (known-answer synthetic tests including population change, subprocess seeded failure dividing by total population instead of existing residents, and parity checks for frozen PC `entry_barrier` and `spending_change` synthetic cases) and registered `compute_flows_to_gni` in frozen `BLOCK_INVENTORY` in `tests/test_governance_run3.py`. Verified all 4 tests failed red before implementation.
2. `1e29514`: Implemented `compute_flows_to_gni` in `core/blocks/flows_to_gni.py` converting any reform's annual flows (`fiscal_saving_nom_b`, `existing_resident_output_delta_b`, `labour_supply_delta_b`, `population_delta`, optional `newcomer_own_income_b`) into real GNI per existing resident with `budget_impact` and `economic_impact` kept strictly separate.

## Tests and Seeded Failures

- `tests/test_flows_to_gni.py`: **4 passed, 0 failed**:
  - `test_flows_to_gni_known_answer_pure_output_and_fiscal` — verifies pure output gain NPV and pure fiscal saving MEB gain with Budget and Economic outputs strictly separated.
  - `test_flows_to_gni_population_change_uses_existing_residents_denominator` — verifies `+2.8M` population delta with `$20B` newcomer own income excludes newcomer income from existing-resident GNI and divides strictly by `28,000,000` existing residents (not `30,800,000`).
  - `test_flows_to_gni_seeded_failure_total_population_denominator` — subprocess mutation replacing `n_existing` with `n_existing + pop_t` fails the population-change known-answer test (`rc=1`).
  - `test_flows_to_gni_parity_with_pc_replication_and_spending_change` — verifies `entry_barrier` PC-style case and `spending_change` synthetic case remain unchanged when passed through `compute_flows_to_gni`.
- `tests/test_governance_run3.py`: `test_block_inventory_is_complete` and `test_core_location_recipe_rule` both **PASS**.

## Changes to `core/` and Reasons

- `core/blocks/flows_to_gni.py`: New general GNI accounting block (test-first, inventoried in `BLOCK_INVENTORY`) required to handle reforms with population changes (such as migration) as well as spending, tax, transfer, and entry-barrier reforms without special-casing any law.

## Every Way These Checks Could Be Passed Without Doing the Work

- **`test_flows_to_gni_parity_with_pc_replication_and_spending_change`:** Passes the already-computed `gni_level_delta_b` series from `entry_barrier` and `spending_change` into `existing_resident_output_delta_b` with `fiscal_saving_nom_b = [0.0] * 10`, which checks discounting and per-resident division parity rather than re-deriving `spending_change`'s internal labour-reallocation bridge from raw fiscal cuts.
- **`test_flows_to_gni_population_change_uses_existing_residents_denominator`:** Relies on the caller passing newcomer income in `newcomer_own_income_b` and existing-resident gains in `existing_resident_output_delta_b`; if a caller mistakenly lumps newcomer wages into `existing_resident_output_delta_b`, `flows_to_gni` cannot detect that misattribution on its own — packages must separate newcomer income from existing-resident surplus upstream.
- **`test_flows_to_gni_seeded_failure_total_population_denominator`:** Targets the exact denominator expression `(gni_t * 1e9) / n_existing`; if the denominator were refactored onto a differently named variable without updating the test snippet, the seeded-failure test would fail with an assertion error rather than silently passing.
