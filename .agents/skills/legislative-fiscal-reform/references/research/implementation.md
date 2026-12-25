# Engineering brief for the next repository stage

## Assignment

> Make it possible to complete rigorous research on any law even when no credible GDP estimate exists. Preserve meaningful numeric checks for quantified claims. Start with the fixtures below. Deliver one end-to-end example before extending the modelling library.

**Current handoff after `d9cb474`.** Start with [claim integrity and CI](claim_integrity.md) and [the Part IVA empirical study](merger_study.md). The first claims schema, provenance checks, critic digest, acceptance fixtures and CCA reassessment now exist. The sections below retain the original requirements for regression testing. Preserve legacy fixtures and the current ranking objective unless explicitly changed.

### Primary benchmark — Competition and Consumer Act

Preserve [the original benchmark](../../../../../research/competition_cca/README.md) under `research/competition_cca/`. Run `python research/competition_cca/model.py --check` before and after the work. Keep the reassessment in `research/competition_cca_reassessment/` until it qualifies for a separate package. Never overwrite the baseline or feed its recommendation to isolated explorers.

1. Reassess all 34 entries in `results.json` → `inputs.assumptions`. Link each input to its affected schedules, evidence, sensitivity and permitted use. Include harms, correlations and timing. Prioritise the Part IIIA and IVB price effects and merger delay costs.
2. Reconcile the original $3.91 billion ten-year real GNI NPV at 7% with the revised evidence by schedule. Distinguish supported components, conditional scenarios, switching values and unresolved effects. Explain any unreconciled gap. Withhold a revised total if necessary.
3. Compare keeping, narrowing, repealing and redesigning each regime on a common baseline. Record what would reverse each choice. An unresolved ranking is acceptable. Success means the reasoning is reproducible regardless of which option wins.

For a second regime involving eligibility or purchased care, reuse `core/blocks/cohort_exit.py` for destinations and `core/blocks/service_reallocation.py` for displaced workers and output where applicable. Test that any lost carer output enters only once.

### 1. Represent missing evidence honestly

Inspect `schemas/options.schema.json`, `scripts/engine_gates.py` (18–20), `scripts/evaluate_options.py`, `scripts/check_package.py` and both renderers. Design a versioned claim record joining provision, option, baseline, outcome, units, horizon, source locators, evidence class, permitted result, limitations, reversal test and reviewer decision. Use the six [evidence class](evidence.md) strings as the closed `evidence_class` enum. Reject letter codes here. Preserve the existing A–D `evidence_grade` for inputs and keep result type separate.

Allow measured components, causal estimates, conditional models, thresholds and qualitative findings. For each define required and forbidden fields. Distinguish a proven zero from unknown, immaterial and unavailable. Require reasons and a next test for missing effects. Do not let missing values enter sums, ranks, percentiles or default displays as zero. Preserve a partial subtotal with a scope label. A complete research assessment and verified legislative package must have distinct statuses.

### 2. Establish lineage and challenge

Declare upstream input IDs on claims and derived values. Walk the nested provenance already emitted by `derive()` in `core/data_entry.py`. Resolve leaf IDs and compare their union for each option’s identified component with `inputs_used`. Flag unknown IDs, cycles and mismatches. Retain `core/blocks/recipe_rule.py` for arithmetic restrictions. Avoid runtime taint tracking and general Python dataflow analysis. Review custom code and omissions from both declarations manually. A hash or automated classifier cannot certify identification.

Keep selection prose out of `scripts/critic_packet.py`. If adding neutral empirical extracts, include their content in the digest and test stale verdict rejection. Retain separate critic and author ownership. Recheck disclosures in the memorandum and citizen site.

### 3. Acceptance fixtures

| Seeded case | Expected behaviour |
|---|---|
| No credible quantitative effect for any option | Research report succeeds with explicit gaps. No synthetic floor or forced numeric winner |
| Verified zero incremental fee versus unknown uptake | Preserve zero for the fee change and unknown for uptake |
| Unsupported response present in derived provenance but omitted from `inputs_used` | Reject the downstream central claim and preserve the count |
| Unsupported adverse effect excluded from a sourced subtotal | Reject lower-bound wording. Keep the subtotal labelled partial |
| Valid foreign study applied to a different treatment | Require transfer review or downgrade to a scenario |
| Budget transfer counted as output, or duplicated clause benefit | Require reconciliation before publishing the affected total |
| 0.002 breakeven share | Render 0.2% and never forecast it |
| Temporary level gain repeated as permanent growth | Withhold persistent-growth claim pending evidence |
| Changed evidence after review | Invalidate impacted verdicts and regenerate affected outputs |

### 4. Demonstrate readiness

In `tests/test_bill_checks.py`, compare [the five earlier tests](https://github.com/CalvinHoang/law-reform/blob/a6fc418/tests/test_bill_checks.py) with [the rewrite](https://github.com/CalvinHoang/law-reform/commit/3fb07f1). The missing coverage was restored in `06e6ce7`. Preserve the following behaviours as the API evolves.

- Repealing Chapter 4 Part 2 leaves Chapter 3 Part 2 intact.
- Reject an omit found only outside s 50A and catch a surviving cross-volume reference in s 80 to s 51ABZZU. Check the rendered Part IVA repeal.
- Detect missing disclosures for F2025L00753 and the s 172 general-power code F2019L01610.
- Fail if no DOCX Act volumes load.
- On the original real CCA fixture, check both volumes against their contents tables, expand Part IVA to at least 60 sections including s 51ABZZU and detect at least 10 surviving references. Revalidate counts if the compilation changes.

CI currently runs `check_package.py --all`. Before enforcing `--strict` across all packages, document and resolve the existing migration Bill failures without weakening the checks. Test one data-rich mechanism and one evidence-poor mechanism in the same package, then a different regime. Use [the historical review](review.md) before claiming predictive accuracy. Retain negative findings.

Run the repository's pytest suite, strict package checks, source verification, explorer isolation and site build. Inspect generated pages for misleading fallbacks. Record exact commands, skipped checks and reproducibility limits. Avoid new aggregate scores. The success criterion is whether a reader can trace and challenge each published claim.
