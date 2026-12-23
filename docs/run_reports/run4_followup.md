# Run 4 follow-up — the three open modelling items (`docs/run_reports/run4_followup.md`)

**Scope:** Calvin asked to fix the open items from `run4_single_source.md` rather than leave them for a decision: (A) `flows_to_gni` defaults, (B) Schedule 3 attribution, (C) deriving the Tier-1 LMT-exempt share from the 1.25× AWOTE threshold. A and B are done. C is not, because the data it needs is not in `sources/` and cannot be fetched from this environment (see the last section).

Start `217feae`: 132 passed. End: **139 passed, 0 failed**; every CI step passes locally; every commit passes `check_test_governance.py` and `check_param_diff.py` against its parent.

## What changed

**A. `flows_to_gni` has no economic defaults.** `real_borrowing_rate`, `offshore_debt_share`, `debt_deferral_years`, `cpi`, `meb_rate`, `fiscal_closure` and `discount_rates` are required; the closure must name all three shares. A package that leaves one out now fails instead of getting a silent figure. Callers updated: `packages/migration/model.py` (already passed everything) and `scripts/reconcile_migration.py` (step E1 now passes the package's own values). Legacy NDIS does not call the block. `tests/test_flows_to_gni.py` is now in `FROZEN_TEST_FILES` (closes old open item 7). Migration results did not change.

**B. Schedule 3 models the s 85A throttle itself.**
- Before: Schedule 3 was credited with the congestion relief from Schedule 2's composition change and did not model its own throttle.
- Now: Schedule 3 removes the excess of migration over dwelling capacity left after the other enabled schedules, through a new general block, `capacity_cap`. The share of the excess it removes is a `policy()` value: `capacity_trigger_excess_removed_share` = 1.0, the whole excess, as the Bill says. The removed temporary arrivals are a cohort in `population_flows` with their own fiscal flows.
- Housing congestion is now computed once, from the package's total population change, whichever schedule causes it, so leave-one-out attributes it instead of the package assigning it by hand.
- I did not move the relief into Schedule 2 and leave Schedule 3 at zero. That would have shown the trigger as doing nothing when it binds.

Results (central, ten-year):

| | Before (`217feae`) | After |
|---|---:|---:|
| Budget, Ledger A | +$14.80B | +$15.79B |
| GNI NPV 7%, Ledger B | +$9.85B | +$13.58B (P10–P90 $8.26B–$20.10B) |
| Schedule 2 GNI (leave-one-out) | +$3.46B | +$3.20B |
| Schedule 3 GNI (leave-one-out) | +$5.93B | +$3.73B |
| Interaction residual | ≈ 0 | +$6.19B |

- The throttle removes 18,660 temporary arrivals a year by year ten.
- The large residual is real: both schedules act on the same excess, so each looks smaller when the other is already in force.
- The EM finding flipped. More skilled intake now raises GNI, because extra skilled arrivals displace throttled temporary arrivals. Schedule 2's assumed cut in temporary arrivals barely matters ($13.58B to $13.61B across its range), because the trigger would have made most of it anyway. The EM paragraph is rewritten, with every figure still rendered from `results.json`.

**Double count settled (second follow-up, below):** the assumed 85,000 cut is removed; s 85A is the only source of the cut.

## Tests and their seeded failures

New frozen tests in `tests/test_blocks_run4.py`, each written before its implementation and committed test-only (`B 1/4`). All use synthetic, non-migration cases:

| Test | Synthetic case | Seeded mutation that must fail it |
|---|---|---|
| `test_population_flows_persons_path_cohort` | school-enrolment cap | applying the ramp to a `persons_path` a second time |
| `test_capacity_congestion_demand_change_path` | hospital beds given as a path | using the final-year change for every year |
| `test_capacity_cap_known_answer_threshold_and_share` | school places | removing demand below capacity; ignoring the removed share |

`test_flows_to_gni_missing_value_fails_instead_of_defaulting` (A 2/3) drops each required input in turn and checks that the call fails, including a closure that names only one share. `BLOCK_INVENTORY` lists `compute_capacity_cap`.

## Any change to `core/` with its reason

- `core/blocks/flows_to_gni.py`: the defaults are removed (A).
- `core/blocks/capacity_cap.py` (new): any rule that removes a share of demand above a capacity. Its first user is s 85A; other possible users are enrolment caps above school places and licences withheld above a water allocation.
- `core/blocks/population_flows.py`: a cohort may give `persons_path` instead of `persons`. This is needed because a capped cohort does not follow the ramp linearly.
- `core/blocks/capacity_congestion.py`: may take `demand_change_path` instead of `demand_change` plus `ramp_path`. The old form gives the same answer, and the frozen test checks this.
- `core/blocks/__init__.py`: block `InputSpec`s may declare the source type `policy`, matching the existing `policy()` data-entry call.

Nothing in `core/` names migration.

## Every way these checks could be passed without doing the work

- **Missing-input test:** it checks that leaving a value out fails. It does not check that the value a package passes is sensible. A package could pass `offshore_debt_share=0.0` from a convention and the gate would accept it, as long as the convention is declared.
- **Throttle fiscal value:** the throttled arrivals reuse `net_fiscal_cost_saved_per_reduced_temp_aud`, a per-person figure for non-skilled temporary arrivals. Section 85A throttles all non-humanitarian temporary grants, a broader group, and no test checks that the per-person figure fits that group.
- **Annual comparison:** the trigger compares each year's demand with capacity. The Bill's four-quarter measurement lag is not modelled, so the throttle acts one window earlier than it would in law.
- **EM prose:** it is still not checked. The new sentences ("more skilled intake raises GNI", "the trigger binds") would stay even if a later run flipped them. Only the figures are rendered.
- **Mutations:** they cover the specific errors named above. An error of another kind, such as wrong-sign fiscal flows on a path cohort, would pass the block tests and show up only in the package results.
- **Removed share:** `capacity_trigger_excess_removed_share` = 1.0 is declared as policy, so it carries no band. If the Bill allowed partial throttling, this would understate the uncertainty.

## C — not done: why, and what is needed

`tier1_lmt_exempt_share` (central 0.50) should be the share of temporary skilled nominations whose salary is at or above 1.25 × AWOTE. Deriving it honestly needs two sourced, hashed inputs. Neither is in `sources/raw`, and their hosts are blocked by this environment's network policy (requests to `abs.gov.au`, `data.gov.au` and `homeaffairs.gov.au` are refused):

1. **AWOTE level:** ABS *Average Weekly Earnings, Australia* (6302.0), full-time adult ordinary time earnings, latest release.
2. **Salary distribution of temporary skilled nominations:** Home Affairs *Temporary resident (skilled) report*, quarterly (homeaffairs.gov.au research-and-stats), or the data.gov.au *visa-temporary-work-skilled* dataset. Either one needs grants or nominations by base-salary band.

The data already hashed does not answer the question. ABS EEH cube 4 gives averages by occupation, not a distribution. MSODC01 gives medians for permanent streams. Estimating the share from those would be a new guess presented as a derivation, so the assumption stays as is, with its `no_source_reason`.

**To close it:** either allow those three hosts in the environment's network settings, or upload the two files. Then `law_tools.fetch_and_hash_source` plus a `derive()` from the salary bands will replace the assumption.

## Second follow-up — the 85,000 cut and the trigger

**What the Bill says.** Schedule 2 sets two skilled wage tiers and the parent contribution, and no item in it cuts non-skilled temporary arrivals. The archived Bill's s 85A is a "non-skilled temporary visa capacity allocation", so the only legal mechanism for the cut is the trigger. The 85,000 was therefore an assumed outcome with no provision behind it.

**Treatment.** I dropped `nonskilled_temp_reduction_persons` and its correlation, with the reason recorded in `DROPPED_LEGACY_PARAMETERS`. `capacity_cap` now computes the cut as whatever excess over capacity remains after the other schedules. The Bill's s 85A now says it throttles non-skilled temporary grants (students, working holiday makers and similar streams) and leaves skilled, family, parent and humanitarian grants alone. The losers from fewer temporary workers moved from Schedule 2 to Schedule 3, which causes that loss.

**Result.** The headline is unchanged: Budget +$15.79B and GNI NPV +$13.58B. While the trigger binds it holds migration at capacity, so the total cut is the same either way: 99,410 a year by year ten, compared with 80,750 from the old assumption plus 18,660 from the throttle. So the earlier version did not double count the total. It mislabelled who did the cutting. Attribution now changes:

| | Before | After |
|---|---:|---:|
| Schedule 2 GNI | +$3.20B | +$3.20B |
| Schedule 3 GNI | +$3.73B | +$15.43B |
| Interaction residual | +$6.19B | −$5.51B |

The residual is negative because Schedule 2 adds skilled arrivals that the trigger offsets. Without the trigger, the whole package is −$1.85B, because the extra skilled arrivals push migration further above capacity.

**Does the +$9.85B to +$13.58B jump hold up?** Mechanically, yes. The jump is the throttle removing the 18,660 excess the old model left in place, at a congestion cost of $22,000 per excess person a year plus $4,500 of net fiscal cost. Economically, it is an upper estimate, for three reasons:

1. Almost all of the package's value comes from the trigger, valued at an unsourced $22,000 per excess person. Across that assumption's band, GNI ranges from $10.13B to $17.90B.
2. Fewer students and working holiday makers cost existing residents nothing in the model except their net fiscal cost. University fee margins and their work for resident employers are omitted, so the trigger's gain is overstated. This is the next modelling item. It needs a sourced value, for example the ABS education-export figures, not a guess.
3. Congestion is zero at or below capacity and linear above it. Above capacity, every removed arrival is worth the full congestion cost.

The reversed finding (more skilled intake raises GNI) holds only while the trigger binds. The EM now says that, and states the caveats above.

**Test change:** `tests/test_migration_package_run3.py` (not frozen) required at least two declared correlations. One was dropped with its parameter, because that correlation is now produced inside the model. The test now requires at least one, and checks that every declared pair names inputs that are actually sampled. This was committed test-only before the model change.

**Check gap found:** `check_param_diff.py` reported "0 assumption changes" when two assumptions were removed, so it does not notice removals. This is reported here, not fixed.
