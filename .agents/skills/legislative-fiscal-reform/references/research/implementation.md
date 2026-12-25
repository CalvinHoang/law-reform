# Engineering brief for the next repository stage

## Assignment

> Make it possible to complete rigorous research on any law even when no credible GDP estimate exists. Preserve meaningful numeric checks for quantified claims. Start with the fixtures below. Deliver one end-to-end example before extending the modelling library.

This is a proposed development sequence. The Markdown record works today. The machine checks below are future work. Preserve legacy fixtures and the current ranking objective unless explicitly changed.

### 1. Represent missing evidence honestly

Inspect `schemas/options.schema.json`, `scripts/engine_gates.py` (18–20), `scripts/evaluate_options.py`, `scripts/check_package.py` and both renderers. Design a versioned claim record joining provision, option, baseline, outcome, units, horizon, source locators, evidence class, permitted result, limitations, reversal test and reviewer decision. Keep evidence class distinct from result type.

Allow measured components, causal estimates, conditional models, thresholds and qualitative findings. For each define required and forbidden fields. Distinguish a proven zero from unknown, immaterial and unavailable. Require reasons and a next test for missing effects. Do not let missing values enter sums, ranks, percentiles or default displays as zero. Preserve a partial subtotal with a scope label. A complete research assessment and verified legislative package must have distinct statuses.

### 2. Establish lineage and challenge

Trace actual dependencies through `core/data_entry.py`, transformations, recipes and option calculations. Compare recorded dependencies to observed ones. Test branches, policy values, conversions and hidden denominators. Require explicit review of unsupported transformations that software cannot inspect. A hash or automated classifier cannot certify identification.

Keep selection prose out of `scripts/critic_packet.py`. If adding neutral empirical extracts, include their content in the digest and test stale verdict rejection. Retain separate critic and author ownership. Recheck disclosures in the memorandum and citizen site.

### 3. Acceptance fixtures

| Seeded case | Expected behaviour |
|---|---|
| No credible quantitative effect for any option | Research report succeeds with explicit gaps. No synthetic floor or forced numeric winner |
| Verified zero incremental fee versus unknown uptake | Preserve zero for the fee change and unknown for uptake |
| Official exposure count × unsupported response omitted from declared inputs | Reject the downstream central claim and preserve the count |
| Unsupported adverse effect excluded from a sourced subtotal | Reject lower-bound wording. Keep the subtotal labelled partial |
| Valid foreign study applied to a different treatment | Require transfer review or downgrade to a scenario |
| Budget transfer counted as output, or duplicated clause benefit | Require reconciliation before publishing the affected total |
| 0.002 breakeven share | Render 0.2% and never forecast it |
| Temporary level gain repeated as permanent growth | Withhold persistent-growth claim pending evidence |
| Changed evidence after review | Invalidate impacted verdicts and regenerate affected outputs |

### 4. Demonstrate readiness

Restore coverage lost in the Bill test rewrite, run strict package checks in CI and report any existing failures separately. Test one data-rich mechanism and one evidence-poor mechanism in the same package, then a different regime. Use [the historical review](review.md) before claiming predictive accuracy. Retain negative findings.

Run the repository's pytest suite, strict package checks, source verification, explorer isolation and site build. Inspect generated pages for misleading fallbacks. Record exact commands, skipped checks and reproducibility limits. Avoid new aggregate scores. The success criterion is whether a reader can trace and challenge each published claim.
