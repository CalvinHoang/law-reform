# Run 5 — complete Bill packages, engine fixes, big ideas (`docs/run_reports/run5_complete_bills.md`)

**Scope:** three asks from Calvin, all in the general engine so every law gets them: (A) generated Bill packages are complete (notes on clauses, human rights statement, scrutiny, delivery path and IGA, financial impact statement); (B) the engine fixes proposed by the blind NDIS review; (C) the workflow must try big structural ideas instead of steering to red tape. GNI per existing resident stays the only objective; the Budget effect is reported beside it.

Start `a92423c`/`66dfcf7`: 139 passed. End: **204 passed, 0 failed** on main; every CI step passes locally except the pinned-pypdf version check, which differs only in this sandbox (CI installs the pinned version). Every commit passes `check_test_governance.py` against its parent.

## What changed

**A. Bill parts (Gate 10, `scripts/bill_parts.py`).** The EM template carries five generated parts. The machine finds what must be answered, the package answers it in `bill_parts.json`, and the gate fails on gaps:
- *Notes on clauses:* one note per Bill section and Schedule item; current law comes from `clause_map.json`, the note says what changes and why (theory code required).
- *Statement of Compatibility with Human Rights:* `scripts/legal/rights_catalogue.json` (19 rights, treaty articles, trigger patterns) finds rights engaged on each schedule's face; each is promoted, limited (objective, connection, proportionality, alternatives) or not engaged with a reason. A schedule with a vulnerable or capped loser must limit at least one right.
- *Scrutiny:* `scripts/legal/scrutiny_catalogue.json` (12 matters: delegated legislation, review rights, strict liability, retrospectivity, fees, ...) and a review-rights table per schedule.
- *Delivery path:* every Act in the clause map is scanned for provisions needing State/Territory agreement (unanimous, majority, affected jurisdiction, consultation). A Bill sentence putting requirements on an instrument made under a governed provision makes the schedule contingent whatever the package says; indirect hits need a disposition naming the consent section. Contingent savings are split out and a draft IGA is generated.
- *Financial impact statement:* filled from `results.json` (years, forward estimates, contingent vs unconditional).

**B. Engine fixes (`core/blocks/timeline.py`, `scripts/engine_gates.py`, `core/data_entry.py`).**
- Gate 11: `policy_date()` for costing and commencement dates; `compute_in_force_path` books nothing in elapsed or pre-commencement time; `compute_commencement_ramp`; `compute_growth_index` grows per-unit amounts from a sourced rate.
- Gate 12: every mechanism declares additionality against booked Budget measures; its search terms are run on the Budget text and a "none" must engage any hit by line.
- Gate 13: no idea card disappears; a drop needs an earlier logged redesign.
- Gates 1b and 4b: `derive(x - x)` and `derive(x / x)` fail (use `structural(0|1, reason)`); registered clause functions hold one operation and call nothing.

**C. Big ideas (`core/blocks/structural_levers.py`, `scripts/ambition.py`, SKILL.md step 2a, explorer.md).**
- Gate 14: `cost_driver_map.json` before ideation (annual spend, at least three drivers and the booked measures, each quoted from a hashed source line); every lever (eligibility boundary, pricing and tendering, growth cap, delivery model, red tape) covered by a card or ruled out with a reason; cards carry a ten-year Budget range.
- Gate 15: no drop for lack of a source; a mechanism below its card's low end needs a fidelity note.
- Gate 16: a stated reason when the Budget effect is under 5% of ten years of program spend. A flag, not a target.
- Gate 17: a fresh `shortlist.md` (every idea by lever with GNI and Budget ranges) for review before drafting.
- Blocks: growth cap with trigger, scheme-boundary shift with lower-tier offset (Commonwealth/State split, measured-services change for the GNI bridge), price setting by formula or tender (provider transfer vs supply withdrawn).

**Migration results moved** (central, ten-year), because the package is now costed from its 1 July 2027 commencement, with wage growth, and against the Budget's own net overseas migration forecast:

| | Before (`66dfcf7`) | After (`0c581ce`) |
|---|---:|---:|
| Budget | +$15.79B | +$10.57B |
| GNI NPV 7% | +$13.58B | +$2.61B (P10–P90 $1.64B–$7.33B) |
| Schedule 1 / 2 / 3 GNI (leave-one-out) | | +$0.40B / +$2.21B / +$3.33B |
| Contingent on State agreement | n/a | $0 |

The fall is mostly Schedule 3: the Budget already forecasts migration falling to about dwelling capacity, so the trigger now only offsets Schedule 2's added arrivals. Migration has no explorer run, so Gates 13-17 skip it with a visible warning (`exploration_status.json`).

**blind-ndis branch.** The engine (tests, code, SKILL.md, explorer prompt, migration) is on blind-ndis with neutral fixture wording and commit messages. The earlier blind package was removed from the tip (kept at `eef8a78`) rather than rebuilt: passing Gates 13-17 needs a new explorer run, which is what the rerun is for, and editing it here would carry the review's findings into the clean room. Run on that package, the new delivery-path scan flags Schedule 3 ($13.41B of its $16.8B) as contingent on every State agreeing, through the s 32K(1) method and s 209(4) Category A rules.

## Tests and their seeded failures

- `tests/test_bill_parts.py` (25): a synthetic Act with Category A/D rules and a complete synthetic package; seeded failures for a missing EM marker or parts file, a missing or boilerplate clause note, a note naming no provision or citing no theory code, an unassessed right, a vulnerable loser with no limited right, a limitation without proportionality, an inconsistent conclusion, an unanswered scrutiny matter, a review table claiming no decision where the text makes one, a direct consent hit dismissed, an indirect hit with no disposition, a contingent schedule with no IGA, a State cost shift with no dependency, typed figures, a stale delivery path.
- `tests/test_engine_fixes.py` (19): aliased self-cancelling derives, a multi-operation clause function, savings before commencement, commencement in the past, missing additionality, "none" while terms hit the Budget text, full overlap, partial without a netting input, a non-Budget source, a vanished idea, a drop without a redesign.
- `tests/test_big_ideas.py` (14): missing or misquoted cost-driver map, too few drivers, uncovered lever (and a too-short reason), card without lever or Budget range, drop for lack of evidence, mechanism below its card, small package without a note, stale shortlist; a large package passes with no note.
- `tests/test_blocks_run4.py` (frozen, additions only): known answers and seeded mutations for the timeline and structural-lever blocks.

## Changes to core/ and why

- `core/blocks/timeline.py`, `core/blocks/structural_levers.py`: new general blocks (BLOCK_INVENTORY entries added test-only).
- `core/data_entry.py`, `core/__init__.py`: `policy_date()` and `structural()`, so dates and exact 0/1 enter with provenance instead of literals or `x - x`.

## Every way these checks could be passed without doing the work

- **Trigger patterns (rights, scrutiny, consent):** they are regexes over the Bill text. A Bill that limits a right in words the catalogue does not know engages nothing, and the gate is satisfied. The catalogue is Commonwealth-only and English-pattern based; a reviewer must still read the Bill against the rights list.
- **Plausible but wrong answers:** the gate checks length, theory codes, non-repetition and consistency, not truth. An agent can write a fluent proportionality argument that is wrong. Stage 6.5 review is still required.
- **Residual consent categories:** an instrument caught only by "all other rules" wording (for example a residual Category A) is detected only where the Act lists sections; a governed provision described only by subject matter can be missed.
- **Indirect hits dismissed:** an agent can mark an indirect hit `engaged: false` with a reason naming the section; the gate checks the form of the reason, not whether it is right. Direct hits cannot be dismissed.
- **Additionality search terms:** the agent picks the terms. Narrow or unusual terms can miss a booked measure and let "none" pass.
- **Derive aliasing:** Gate 1b resolves simple aliases in one file; a value passed through a function or another module and subtracted from itself is not found.
- **Cost-driver map:** figures must be quoted from a hashed line, but the agent chooses which lines; a map of small drivers would pass. Lever "not applicable" reasons are length-checked only.
- **Card sizing:** an agent can size its own cards low so the fidelity check never fires, or high so the ambition flag never fires on the Budget side. The shortlist puts both in front of a reviewer, which is the real check.
- **Ambition note:** a 30-word note silences Gate 16; it records the reason but does not judge it.

## Open items

- The blind NDIS rerun should start from a single-commit copy of the blind-ndis tip, since that branch's history still holds the earlier attempt.
- Migration has no explorer run; Gates 13-17 skip it until one is done.
