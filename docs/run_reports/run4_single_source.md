# Run 4 report — results file as the single source of truth (`docs/run_reports/run4_single_source.md`)

**Scope:** the seven-item plan agreed with Calvin on 2026-12-20 ("can you do these changes and push to main"): fix main, one writer per results file, CI freshness for every package, no bare numbers in packages, Bill/EM from data, clean up stray NDIS copies, and two new general blocks with migration moved onto them. **Stopping after item 7 for review.**

Starting point `2c5a816`: 101 passed, 2 failed (`pytest`), and the CI currency step also red. End: **132 passed, 0 failed**; every CI step passes locally; every commit passes `check_test_governance.py` and `check_param_diff.py` against its parent.

## What changed

**Item 1 — main is green (3 commits).**
- `test_live_recipes_and_packages_obey_recipe_rule` (frozen, not edited): migration's `CLAUSE_SAVING_FUNCS` is now on one line, so the frozen test's line parser reads it. Confirmed the rule now genuinely runs on migration: dropping one registered name makes it fail with `arithmetic operator Mult outside core.derive() or registered clause-saving function`; restored, it passes.
- `test_manifest_has_extractor_versions_and_update_modes`: `law_tools.fetch_and_hash_source` now requires a valid `update_mode` (and `review_by` for `one_off`), and the 7 migration entries are filled.
- Also found red: CI `ingest_sources.py --check-currency` (same root cause; the 7 entries had no currency metadata). `fetch_and_hash_source` now requires `release_cadence`, `reference_period`, `next_expected_release`, `max_age_months`; the 7 entries are filled (values are judgements following the existing entries; listed in the commit).

**Item 2 — one writer per results file.** `scripts/reconcile_migration.py` no longer writes; it exposes a pure `build_reconciliation(payload, inputs)`. `packages/migration/model.py` has `build_results()` (package run + reconciliation) and `--check`, and is the only writer. New Gate 7 in `scripts/check_package.py --all` flags any module that writes to a path built from `results.json` other than `packages/<x>/model.py` (it flags the old reconcile script).

**Item 3 — freshness for every package.** Gate 8 `check_results_freshness(pkg)`: every non-legacy `model.py` must expose `build_results(*, root)`; the gate regenerates and compares value by value with the committed file. Runs for a single package and for `--all` (already a CI step). Seeded: adding 1.0 to the committed migration budget figure makes the gate fail.

**Item 4 — no bare numbers in packages.**
- `core/data_entry.check_no_unwrapped_literals(src, legacy=False)`: no blanket exemption. 0/1 only in non-economic syntax (subscripts, `range()`, `round()` digits, `json.dumps(indent=)`, `enumerate(start=)`, `list.insert` position, an integer exit status returned by `main()`); unit scaling must use named constants. The legacy tolerance applies only to files named in `scripts/check_package.py LEGACY_LITERAL_FILES` = `packages/ndis/**` (pinned by a test; `core/` names no package).
- The untraced figures it would have caught are now entered in config: fiscal closure shares (policy), `lmt_rounds_per_nomination` (assumption, was `frequency_per_year: 1.0`), and `real_borrowing_rate`, `offshore_debt_share`, `debt_deferral_years` (assumptions; were silent defaults inside `flows_to_gni` that migration never passed; centrals equal the old defaults, so results did not move). MC stability seeds now come from `CORE_MC_STABILITY_SEEDS`.
- New data-entry category `policy(name, value, unit, enacted_by, rationale)` for values the Bill itself sets.
- Seeded: the Step 5 migration `model.py` fails with 17 violations, including both `1.0`s; it passed under the old rule.

**Item 5 — Bill and EM from data.** `scripts/render_package_docs.py` renders `bill.md` / `explanatory_memorandum.md` from `*.template.md`. `{{r:<path>|fmt}}` reads `results.json`; `{{p:<name>|fmt}}` reads the config's `policy()` values, which the model writes to `results.json inputs.policy` (the freshness gate keeps that copy equal to the config), so the Bill and the model read one value. Gate 9: Bill/EM without a template fails; any number in a template outside placeholders fails except section/provision references, Act/Bill titles with their year, and register identifiers; stale or hand-edited rendered files fail. Migration's parent contribution is now `policy()` $85,000 (it was a sampled $60k–$110k assumption although the Bill fixes it); AWOTE multiples, rounding amount and trigger window are policy too.

**Item 6 — stray NDIS copies.** Deleted `data/ndis_scenario_model.json` (unread and unwritten since Run 1.9e). `data/ndis_reconciliation.json` is now freshness-checked by `scenario_model.py --check`; `data/ndis_reconciliation_run3b.json` by a new `reconcile_run3b.py --check` CI step. `docs/reviewer_checklist_run2b.md` now names fields instead of typing figures; its typed ambition-drift end point ($5.95B) had already drifted from the reconciliation file (5.443).

**Item 7 — two general blocks, tests first.** Commit order: register the frozen file → test-only suite + `BLOCK_INVENTORY` entries → implementation → migration moved.
- `population_flows.compute_population_flows(cohorts, ramp_path)`: signed cohort changes × per-person fiscal / resident-spillover / own-income channels; population counts only cohorts that add residents; own income is never a resident gain; undeclared channels are visible per cohort; misspelt channels raise. Synthetic tests: pension-age change, a charge on an existing flow.
- `capacity_congestion.compute_capacity_congestion(...)`: congestion above a capacity threshold, computed year by year, signed (extra congestion is a cost, never clamped). Synthetic tests: hospital beds, a road corridor.
- `clause_flows.combine_clause_flows(...)`: totals enabled clauses' series so packages never write zero series.
- Migration: Schedule 2 is three cohorts through `population_flows`; Schedule 3 uses `capacity_congestion`; `build_clause2_annual_flows` and `build_clause3_housing_flows` are deleted. Neither block only makes sense for migration.

**Results (migration).** Central figures unchanged: Budget +$14.80B, GNI NPV7 +$9.85B, final-year +$55.94 per existing resident, reconciliation unchanged. Ranges moved: GNI NPV7 P10–P90 $5.08B–$13.94B → **$5.02B–$14.77B**, mainly because the capacity threshold is now computed year by year (draws that cross capacity during the phase-in get more early relief; Schedule 3 paired P90 $9.99B → $11.01B), and slightly because the parent contribution is no longer sampled.

## Tests and their seeded failures

132 tests (from 103). New: `tests/test_single_source_run4.py` (non-frozen, 21), `tests/test_blocks_run4.py` (frozen, 6), and one extended test in `tests/test_law_harness_run3.py`.

| Check | Seeded failure that must fail it |
|---|---|
| Gate 7 single writer | a second script writing `packages/demo/results.json` via `write_text`; `open(..., "w")` + `json.dump`; the old `reconcile_migration.py` (checked by hand) |
| Gate 8 freshness | committed results stale after an input change; `model.py` without `build_results`; hand-edit of the real migration file |
| Literal ban | closure dict, `frequency_per_year: 1.0`, zero series, `max(0.0, …)`, `/ 1e9`, `* 100`, seed offsets, `return 1` outside `main()`; legacy list pinned to `packages/ndis/**` |
| `policy()` | missing `enacted_by`; missing rationale |
| Gate 9 Bill/EM | typed `$85,000` in a template; hand-edited rendered Bill; EM without template; unresolvable placeholder |
| Data files | restoring `data/ndis_scenario_model.json` (no writer) fails; tampering either NDIS reconciliation file fails its `--check` |
| `population_flows` | counting a non-resident cohort in population; counting own income as resident spillover (source mutations in a temp copy) |
| `capacity_congestion` | clamping added congestion to zero; ignoring the threshold |
| `combine_clause_flows` | dropping all but the first clause |
| `law_tools` | invalid `update_mode`; `one_off` without `review_by`; each currency field missing |

## Any change to `core/` with its reason

- `core/data_entry.py`: stricter `check_no_unwrapped_literals` with a `legacy` flag (item 4: the old exemption let untraced 0/1 and unit-scaling figures through); new `policy()` entry (items 4–5: values the Bill enacts need a category with no band). Exported from `core/__init__.py`.
- `core/blocks/population_flows.py`, `core/blocks/capacity_congestion.py`, `core/blocks/clause_flows.py`: new general blocks (item 7), test-first, in `BLOCK_INVENTORY`. Nothing in `core/` names a law or package.
- Not changed: `core/blocks/flows_to_gni.py` (its numeric defaults remain, see open items), legacy `spending_change.py`, `gni_bridge.py`, `packages/ndis/**`.

## Every way these checks could be passed without doing the work

- **Gate 7 (single writer):** it is an AST heuristic. A write escapes it if the path is built without the literal `results.json` (e.g. `"results" + ".json"`), is built in another module and passed in, or the write goes through `shutil.copy`, `os.replace`, `Path.open()`, a subprocess or a shell step. It also does not stop a CI step or a person from editing the file by hand; Gate 8 catches that afterwards.
- **Gate 8 (freshness):** `build_results` could simply read and return the committed `results.json`, which makes the check a tautology. Nothing checks that `main()` writes what `build_results` returns, or that `build_results` calls the model at all. Only top-level keys are named in the error, so it shows that something differs, not what.
- **Literal ban:** numbers can still enter as strings parsed later (`float("1.0")`), from JSON/CSV files read at run time, as `True` (booleans are skipped), as `len([x])`, or as default arguments of a core function the package calls without passing them (exactly what `flows_to_gni`'s defaults did). An estimate can be declared as `policy()` to avoid giving a band; nothing checks that a policy value actually appears in the Bill.
- **Gate 9 (Bill/EM):** a figure can be written in words ("eighty-five thousand dollars"), smuggled through a free-text config string rendered with `raw` (the clause names contain "Schedule 1 — Tier-1"), or disguised as a provision reference ("item 85000") or register identifier. Prose around placeholders is not checked: the EM's "raising skilled intake reduces GNI" sentence would stay even if the results flipped sign.
- **Data-file writer test:** passes if any script mentions the file name and writes anything, not necessarily that file.
- **NDIS reconciliation freshness:** relies on git history (`git show 4027788`, `e160e65`); a shallow clone would fail it rather than pass it, but a rewritten history could change what "fresh" means.
- **New blocks:** the known answers are synthetic and the mutations are specific; an error of a kind not mutated would pass. Generality is argued with synthetic cases, but today migration is the only real user. Rule 5 asks for Calvin's sign-off for a block used by one recipe; I am relying on his approval of this plan (item 7 named both blocks and the migration move) rather than a separate quoted sign-off. Please confirm.
- **Recipe-rule test (item 1):** the frozen test still parses the registration line by line; a registration written on several lines makes it crash, and one built some other way would not be seen by that test (the package gate's AST parser would still see a plain tuple).

## Open items (not done, reported rather than worked around)

*Follow-up: items 1, 4 and 7 are closed and item 3 is explained in [`run4_followup.md`](./run4_followup.md).*

1. `flows_to_gni` still has numeric defaults in its signature (`cpi=0.025`, `meb_rate=0.34`, `real_borrowing_rate=0.02`, `offshore_debt_share=0.35`, `debt_deferral_years=10.0`). Migration now passes all of them, but any package that omits one gets a silent figure. Removing them touches the frozen `tests/test_flows_to_gni.py` calls, so it needs a test-only commit.
2. The four newly declared assumptions (`lmt_rounds_per_nomination`, `real_borrowing_rate`, `offshore_debt_share`, `debt_deferral_years`) are used at central only, not sampled in the Monte Carlo, and are not yet tied to hashed sources (e.g. AOFM yields and non-resident holdings).
3. `tier1_lmt_exempt_share` is an assumption, not derived from the Bill's AWOTE threshold, so the Bill and the model can still disagree about who is exempt.
4. Schedule 3's congestion relief is driven by Schedule 2's composition change, not by the s 85A trigger's own throttling, so the per-clause table credits Schedule 3 with relief that Schedule 2 causes. This needs a modelling decision.
5. `build_clause1_lmt_entities` (arrivals × share) is still a registered clause-saving function.
6. The reconciliation step logic is still in `scripts/` (outside the package gate) and copies the legacy model's 0.60 housing share and unit scaling; its residual is near zero by construction because the last step is the new model itself.
7. `tests/test_flows_to_gni.py` is in `FROZEN_TEST_PATHS` but not in `check_test_governance.py FROZEN_TEST_FILES`; left unchanged.
8. On push, CI's governance step only checks `HEAD~1`; I ran it for every commit locally.
