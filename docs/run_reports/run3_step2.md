# Run 3 Step 2 Report (`docs/run_reports/run3_step2.md`)

**Step:** Step 2 (Run 3c) — `additionality` block + three general recipes (`tax_change`, `compliance_burden`, `transfer_change`) + mutation patches.

## What Changed

1. `6b84728`: Implemented `compute_additionality` in `core/blocks/additionality.py` (splits `gross_outlay` into `additional_outlay` and `inframarginal_transfer`, costing `inframarginal_transfer` at `meb_rate`).
2. `e01673e`: Implemented `run_tax_change` in `core/templates/tax_change.py` strictly from `core/blocks/` (`harberger_dwl`, `rent_split`, `behavioural_ramp`, `pass_through`, `compliance_cost`, `additionality`, `discount`), with Diamond–Mirrlees flag and frozen-as-flagged CGE replication status.
3. `d0e5969`: Implemented `run_compliance_burden` in `core/templates/compliance_burden.py` strictly from `core/blocks/` (`compliance_cost`, `harberger_dwl.compute_fiscal_meb_cost`, `discount`), with D3 touchpoints and OIA RBM flagged replication status.
4. `4c14292`: Extended existing `compute_emtr_and_notches` in `core/blocks/emtr_and_notches.py` to compute `implied_income_cutoff_aud` when `annual_payment_aud` is provided, and implemented `run_transfer_change` in `core/templates/transfer_change.py` strictly from `core/blocks/` (reproducing Services Australia's published Age Pension cut-off `$2,701.40/fn` from the guide's own rates, and never counting the transfer payment itself as a GNI gain).
5. `d03c556` (test-only): Populated the 2 `additionality` mutation patches in `tests/test_blocks_run3a.py::BLOCK_MUTATION_SOURCE_PATCHES` (now 24/24 populated) and added 6 Stage 3c recipe mutation patches + `test_step2_additionality_and_3c_recipe_mutations_kill_mapped_tests` in `tests/test_governance_run3.py`.

## Tests and Seeded Failures

- `tests/test_blocks_run3a.py`:
  - `test_block_additionality_known_answer_and_inframarginal_meb` — **PASS** (including seeded percentage-unit failure `30.0`).
  - `test_recipe_tax_change_known_answer_properties_and_replication` — **PASS** (including unknown-key seeded failure).
  - `test_recipe_compliance_burden_known_answer_properties_and_oia_replication` — **PASS** (including hashed OIA `$91.54/hr` and unknown-key seeded failure).
  - `test_recipe_transfer_change_known_answer_properties_and_sa_replication` — **PASS** (reproduces `$2,701.40/fn` from hashed Services Australia rates, ~20% near-miss taper `0.60` fails tolerance, transfer-not-GNI-gain check passes, unknown-key seeded failure passes).
  - `test_each_block_changes_result_in_claiming_recipes` — **PASS** across all 5 recipes.
- `tests/test_governance_run3.py`:
  - `test_core_location_recipe_rule` — **PASS** (all 3 new recipes have zero inline arithmetic outside `AUD_PER_BILLION`).
  - `test_block_inventory_is_complete` — **PASS** (zero uninventoried public block functions added).
  - `test_step2_additionality_and_3c_recipe_mutations_kill_mapped_tests` — **PASS** (8/8 new mutations — 2 `additionality` + 6 Stage 3c recipe mutations — kill their mapped frozen tests via subprocess `-k`).
- Note: `tests/test_blocks_run3a.py::test_block_mutation_harness_source_patches` still hits the 1 pre-existing frozen-test gap recorded in `run3_step1.md` (`per_clause_hardcodes_fixed_mc_band` vs `test_block_per_clause_loo_and_interaction_residual` omitting `evaluate_mc_draws`). All other 23/24 block mutations kill their mapped tests.

## Changes to `core/` and Reasons

- `core/blocks/additionality.py`: Implemented the Run 3a interface for M9 additionality.
- `core/blocks/emtr_and_notches.py`: Added optional `implied_income_cutoff_aud = taper_start + annual_payment / taper_rate` inside existing `compute_emtr_and_notches` so `transfer_change` derives the statutory income cut-off inside a block rather than inline division in a recipe.
- `core/templates/tax_change.py`, `core/templates/compliance_burden.py`, `core/templates/transfer_change.py`: Implemented the three general Stage 3c recipes strictly from `core/blocks/`.

## Every Way These Checks Could Be Passed Without Doing the Work

- **`test_recipe_tax_change_known_answer_properties_and_replication`:** Only asserts `harberger_dwl_lr_b`, `inframarginal_meb_cost_b`, `diamond_mirrlees_intermediate_tax_flag`, `replication_status`, and zero-input GNI; it does not assert the exact numeric sign or magnitude of `npv_real_7pct_b` for a tax *cut* (`tax_rate_change_pct < 0`) or pre-existing tax wedge (`existing_tax_rate_pct > 0`). We implemented the full incremental `DWL(t0 + dt) - DWL(t0)` formula anyway, but a shortcut ignoring `existing_tax_rate_pct` would have passed the frozen test.
- **`test_recipe_transfer_change_known_answer_properties_and_sa_replication`:** Checks `npv_real_7pct_b < 0.0` (sign only) when labour response is 0, so a recipe that double-counted `admin_cost_b` or dropped `meb_rate` on `gross_transfer_b` would still produce a negative NPV and pass. Similarly, `transfer_change` reuses `compliance_cost` and `rent_split` as arithmetic blocks (`eligible_pop * annual_payment * take_up` and `|ls_t| * gross_transfer_b`) to satisfy the no-`*` recipe rule; while mathematically exact, those block names do not self-document transfer outlay / labour scaling if someone reads only import names.
- **`test_step2_additionality_and_3c_recipe_mutations_kill_mapped_tests`:** A mutation patch can silently hit a docstring instead of executable code if `str.replace(..., 1)` is given a short snippet (we actually caught this during development on `additionality_drops_inframarginal_meb_cost` and fixed the snippet to include surrounding code context).
