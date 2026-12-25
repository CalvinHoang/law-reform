# Run 6: who leaves a program

## Why

An audit of how the engine values removing people from a program found that the legacy NDIS
model charges one flat cost-shift rate (25% of every Commonwealth dollar saved, range 18–35%)
and a carer-loss rate on top (28c per dollar shifted, range 15–45c). Both are unsourced
"generic priors". Over ten years they move $15.0B to states and take $3.65B off GNI, against a
headline of about $5.44B. The workflow did not tell the agent to assume this. It named the
channels without sizes, its blocks offered only per-dollar rates, and nothing asked who is removed. A flat rate also cannot tell removing people who no longer need support apart
from cutting care for people with severe needs.

## What changed

- **`core/blocks/cohort_exit.py` (new, general).** Leavers are split into tiers (by need, age,
  income, ...). Each tier's leavers go to four destinations that must add up to one: no further
  need, funded alternative, family care, unmet. Each destination has its own per-person costs.
  Outputs: program saving, alternative cost, Commonwealth net saving, state cost, change in
  measured services, carer output lost (pass it to `flows_to_gni` as labour supply), and unmet
  need welfare (non-market, reported only). Every share may be zero. A destination that is used
  must give its per-person figure; a missing figure is an error, not a silent zero.
- **Workflow text:** SKILL.md, `explorer.md` and `theory_reference.md` route every
  removal-from-program idea through `cohort_exit`, forbid flat per-dollar cost-shift or carer
  rates, and say the legacy spillover ratio is a known simplification.
- **CI test governance on pull requests** now checks each commit in the PR separately (`check_test_governance.py --range`). It used to diff the whole PR as one commit, so a test-first PR (test-only commit, then implementation) could never pass.
- A material-guess gate (Gate 18) was tried and then removed at Calvin's request: material assumptions are already flagged by the existing >10%-of-variance rule and the evidence grades.

## Tests and their seeded failures

Committed first, in a test-only commit.

- `test_cohort_exit_known_answer_and_destinations`: two-tier hand-worked answer (low need:
  60% no further need; high need: 20% unmet), zero-cost case when no one needs the service,
  persons_path not ramped twice, and errors for shares not adding to one, missing per-person
  costs and unknown keys.
- `test_cohort_exit_seeded_mutations_fail_known_answer`: (1) carer loss charged per dollar
  saved, (2) Commonwealth share of the alternative ignored, (3) unmet need counted as market
  output. Each must fail the known-answer test.
- The block inventory (`tests/test_governance_run3.py`) lists `compute_cohort_exit`.

## Changes to core/ and why

- `core/blocks/cohort_exit.py`: new general block, above. Nothing else in `core/` changed.
- The legacy NDIS model (`packages/ndis`, `core/gni_bridge.py`, `core/templates/spending_change.py`)
  is not touched. It is legacy and exempt from `check_package`, so it still uses the flat rates.

## Every way these checks could be passed without doing the work

- **`cohort_exit` destination shares:** they must add up to one, but nothing checks their
  values. An agent can still put 90% in family care with no source. Those shares are
  assumptions in their own right, so the existing material-assumption rule flags them when
  they carry more than 10% of headline variance.
- **Per-commit governance:** a commit message can still list removed tests to pass the
  count rule; the list is visible in history but not checked for a reason.
- **Routing:** nothing mechanically stops a package from using `compute_boundary_shift` or a
  hand-made per-dollar rate for an eligibility cut instead of `cohort_exit`. Only the workflow
  text says not to. A follow-up gate could require mechanisms tagged `eligibility_boundary`
  to name `cohort_exit`.
