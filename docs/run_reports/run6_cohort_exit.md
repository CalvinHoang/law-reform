# Run 6: who leaves a program, and showing material guesses

## Why

An audit of how the engine values removing people from a program found that the legacy NDIS
model charges one flat cost-shift rate (25% of every Commonwealth dollar saved, range 18–35%)
and a carer-loss rate on top (28c per dollar shifted, range 15–45c). Both are unsourced
"generic priors". Over ten years they move $15.0B to states and take $3.65B off GNI, against a
headline of about $5.44B. The workflow did not tell the agent to assume this. It named the
channels without sizes, its blocks offered only per-dollar rates, and a labelled guess passed
every check. A flat rate also cannot tell removing people who no longer need support apart
from cutting care for people with severe needs.

## What changed

- **`core/blocks/cohort_exit.py` (new, general).** Leavers are split into tiers (by need, age,
  income, ...). Each tier's leavers go to four destinations that must add up to one: no further
  need, funded alternative, family care, unmet. Each destination has its own per-person costs.
  Outputs: program saving, alternative cost, Commonwealth net saving, state cost, change in
  measured services, carer output lost (pass it to `flows_to_gni` as labour supply), and unmet
  need welfare (non-market, reported only). Every share may be zero. A destination that is used
  must give its per-person figure; a missing figure is an error, not a silent zero.
- **`core/blocks/neutral_case.py` (new).** Re-runs a package's point evaluation with one input
  at its neutral value (the value that switches its effect off), all else central.
- **`core/data_entry.assumption()`** takes `neutral=` or `no_neutral_reason=` (one, not both;
  a reason must be at least 20 characters).
- **Gate 18 (`scripts/evidence_gate.py`, wired into `check_package.py`).** An unsourced
  assumption carrying more than 10% of headline variance must declare `neutral` and appear in
  `economic_impact.neutral_cases` at that value, or declare `no_neutral_reason`.
  `why_not_derived` alone no longer passes.
- **Migration package:** `dwelling_capacity_nom` (73.7% of variance) is a capacity threshold
  with no off value, so it gets a `no_neutral_reason`. Headline unchanged (Budget +$10.57B,
  GNI NPV7 +$2.61B); `results.json` regenerated for the new provenance field.
- **Workflow text:** SKILL.md, `explorer.md` and `theory_reference.md` route every
  removal-from-program idea through `cohort_exit`, forbid flat per-dollar cost-shift or carer
  rates, and say the legacy spillover ratio is a known simplification.
- `tests/test_evidence_gate.py` added to `FROZEN_TEST_FILES`.

## Tests and their seeded failures

Committed first, in a test-only commit.

- `test_cohort_exit_known_answer_and_destinations`: two-tier hand-worked answer (low need:
  60% no further need; high need: 20% unmet), zero-cost case when no one needs the service,
  persons_path not ramped twice, and errors for shares not adding to one, missing per-person
  costs and unknown keys.
- `test_cohort_exit_seeded_mutations_fail_known_answer`: (1) carer loss charged per dollar
  saved, (2) Commonwealth share of the alternative ignored, (3) unmet need counted as market
  output. Each must fail the known-answer test.
- `test_neutral_case_known_answer` plus a mutation that reports the central case as neutral.
- `tests/test_evidence_gate.py`: the gate fails on a labelled guess with no neutral value,
  fails when the neutral case is missing or at the wrong value, passes with a matching row or
  a reason, ignores sourced or immaterial inputs; `assumption()` rejects both fields or a thin reason.
- The block inventory (`tests/test_governance_run3.py`) lists both new functions.

## Changes to core/ and why

- `core/blocks/cohort_exit.py` and `core/blocks/neutral_case.py`: new general blocks, above.
- `core/data_entry.py`: two optional keyword arguments on `assumption()`, recorded in
  provenance. Existing calls are unchanged.
- The legacy NDIS model (`packages/ndis`, `core/gni_bridge.py`, `core/templates/spending_change.py`)
  is not touched. It is legacy and exempt from `check_package`, so it still uses the flat rates.

## Every way these checks could be passed without doing the work

- **Gate 18, `no_neutral_reason`:** an agent can write a plausible reason for any input. The
  reason is printed in the results file next to the input's variance share, so a reviewer sees
  it, but no check can judge whether it is true.
- **Gate 18, neutral value:** an agent could declare a "neutral" that doesn't switch the effect
  off (e.g. the low end of the band). The gate checks only that the row matches the declared
  value. Reviewers should check that the neutral for a cost-shift or carer rate is 0.
- **Gate 18, variance share:** an input stays below 10% if its band is drawn narrow. Band width
  is still unchecked against evidence.
- **`cohort_exit` destination shares:** they must add up to one, but nothing checks their
  values. An agent can still put 90% in family care with no source. Those shares are now
  assumptions in their own right, so Gate 18 applies to them when they are material.
- **Routing:** nothing mechanically stops a package from using `compute_boundary_shift` or a
  hand-made per-dollar rate for an eligibility cut instead of `cohort_exit`. Only the workflow
  text says not to. A follow-up gate could require mechanisms tagged `eligibility_boundary`
  to name `cohort_exit`.
