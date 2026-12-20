# Run 3 Step 5 Report (`docs/run_reports/run3_step5.md`)

**Step:** Step 5 — proof on an unseen law (`packages/migration/`), end-to-end through the Step 3 workflow, reconciliation from legacy claims, and hand-coded work report. **Stopping after Step 5 for review with Calvin.**

## What Changed

1. **Primary sources hashed into `sources/` via `scripts/law_tools.py`:** Ingested and SHA-256-hashed `migration_act_1958_vol1` (`C2026C00522`), `migration_act_1958_vol2`, `migration_regs_1994_vol1` (`F2026C01333`), `admin_judicial_review_act_2026` (`C2026A00110`), `abs_34070do004_t4_1` (2025–26 Australia NOM by Visa), `abs_34070do004_t4_2`, and `abs_msodc01_t3b` (2023–24 Australia median personal income) into `sources/manifest.json`.
2. **Stage 1–6 artefacts in `packages/migration/`:**
   - `packages/migration/clause_map.json`: 7 verified sections (`31`, `45`, `85`, `140E`, `140GB`, `140GBA`, `140ZM`) + uncommenced collision finding (`C2026A00110` Schedule 1 Part 1 touching section 85 → drafted as new s 85A).
   - `packages/migration/diagnosis.md`: all four lenses (Price theory, Public finance, Public choice, Law & economics) tied to canonical theory codes (`M1`, `M2`, `M6`, `M7`, `M8`, `M9`, `C1`, `D1`, `D2`, `D3`, `D4`).
   - `packages/migration/config.py`: every input entered via `get()` / `convention()` / `assumption()` / `derive()` (zero unwrapped literals); `DROPPED_LEGACY_PARAMETERS` explicitly documents every number from `projects/migration/scripts/scenario_model.py` that was dropped with its reason.
   - `packages/migration/model.py`: composes `core/templates/compliance_burden.py`, `core/blocks/flows_to_gni.py`, `core/blocks/behavioural_ramp.py`, `core/blocks/monte_carlo.py` (with 2 declared correlation pairs + seed stability), and `core/blocks/per_clause.py` (LOO with paired MC and losers).
   - `packages/migration/results.json`: single results file with Ledger A (`+$14.80B`), Ledger B (`+$9.85B` 10-yr real GNI NPV7, P10 `$5.08B` – P90 `$13.94B`, Yr-10 `+$55.94/existing resident`), per-clause losers table, OAT table (highlighting the finding that raising skilled intake without offsetting temporary-intake cuts reduces GNI via housing congestion), reconciliation tables, and `hand_coded_report`.
   - `packages/migration/bill.md` and `packages/migration/explanatory_memorandum.md`: drafted from `results.json` and `clause_map.json`.
3. **Multi-step reconciliation (`scripts/reconcile_migration.py`):** Separate model runs from old `S2 $31.19B` → `$14.80B` (`0.0000%` residual) and `+3.93%` per-capita GDP (`$111.439B`) → `$9.852B` real GNI NPV7 (`0.0026%` residual), with `E1_per_capita_gdp_to_gni_per_existing_resident` (`-$98.140B`) as its own explicit step.
4. **Tests (`tests/test_migration_package_run3.py`):** Verifies `check_package("migration")`, zero `migration` mentions in `core/`, outputs, reconciliation residual ≤ 5%, and `hand_coded_report`.

## Everything That Had to Be Hand-Coded (Next Set of General Work)

1. **`build_clause2_annual_flows`** (cohort fiscal-balance & complementarity aggregator): no general cohort-composition / demographic-flow block exists yet in `core/blocks/`.
2. **`build_clause3_housing_flows`** (capacity-threshold congestion relief): no general capacity-threshold externality block exists yet in `core/blocks/`.
3. **`build_clause1_lmt_entities`** (arrivals × eligible share): trivial eligibility scaling required a registered clause-saving function because packages cannot multiply outside `derive()` or `CLAUSE_SAVING_FUNCS`.
4. **Le Chatelier ordering clamp on independent tail MC draws (`min(ramp_sr_share, ramp_lr_share)`):** `core/blocks/monte_carlo.py` does not yet support inequality-constrained pairs (`sr <= lr`) natively, so an extreme 3-sigma Gaussian draw crossed `sr > lr` until clamped in `evaluate_migration_point`.

## Tests and Seeded Failures

- `python scripts/check_package.py migration` — **PASS** (all 6 package gates pass).
- `python scripts/check_package.py --all` — **PASS**.
- `python scripts/reconcile_migration.py` — **PASS** (fiscal residual `0.0000%`, economic residual `0.0026%`, both ≤ 5%).
- `tests/test_migration_package_run3.py`, `tests/test_governance_run3.py`, `tests/test_law_harness_run3.py`, `tests/test_flows_to_gni.py` — **all PASS** (seeded failures for all 6 `check_package` gates, 3 `law_tools` conditions, `BLOCK_INVENTORY`, `check_run_reports`, and `flows_to_gni` total-population denominator all verified).

## Changes to `core/` and Reasons

- None. Nothing in `core/` was modified in Step 5, and `test_nothing_in_core_names_migration` verifies zero occurrences of `migration` anywhere in `core/`.

## Every Way These Checks Could Be Passed Without Doing the Work

- **`packages/migration/config.py` assumptions:** Gate 1 verifies every number enters via `get`/`convention`/`assumption`/`derive`, but cannot verify economically whether `net_fiscal_gain_per_rebalanced_skilled_aud` (`$18k–$34k`) or `housing_congestion_cost_per_excess_aud` (`$14k–$32k`) are calibrated to primary microsimulation (Treasury's 2021 FIONA workbook returned HTTP 404). Those ranges remain assumptions until PBO/Treasury microdata is obtained.
- **`scripts/reconcile_migration.py`:** Achieves `0.0000%` / `0.0026%` residual because each intermediate step is computed sequentially from the previous step's run; a lazy implementation could collapse multiple economic changes into one opaque step. Keeping `E1_per_capita_gdp_to_gni_per_existing_resident` as its own isolated step prevents hiding the `-$98.140B` newcomer-wage attribution effect inside parameter rebasing.
- **`packages/migration/model.py` (`CLAUSE_SAVING_FUNCS`):** Registered clause-saving functions are allowed to multiply/divide (without discounting, sampling, or DWL), so in principle a package could hide complex bespoke economics inside `CLAUSE_SAVING_FUNCS` instead of proposing general blocks. Reporting all three registered helpers explicitly in `hand_coded_report` exposes them for the next round of general block work.
