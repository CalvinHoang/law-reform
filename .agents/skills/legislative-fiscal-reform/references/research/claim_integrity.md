# Next engineering task — reconcile economic claims

**Deliverable:** make an incorrect monetary scale, omitted premise or meaningless total fail on the actual [CCA reassessment](../../../../../research/competition_cca_reassessment/). Preserve [the frozen benchmark](../../../../../research/competition_cca/) and its reproducibility check. This brief describes work to implement. Do not claim these protections already exist.

## Start with a failing test

At `d9cb474` the reassessment passes its schema and standalone checker. Run this control from the repository root before editing. Use temporary copies for negative cases. This deliberately reproduces an invalid sum. Never publish it.

```python
import json
from pathlib import Path
from scripts.research_claims import check_research_assessment, summarize_claims_safely

folder = Path("research/competition_cca_reassessment")
record = json.loads((folder / "claims.json").read_text(encoding="utf-8"))
print(check_research_assessment(folder))
print(summarize_claims_safely(record["claims"]))
```

The current helper adds a filing fee, annual industry value added and a switching share to obtain 134.5916328. This is a latent defect in a helper used by tests. The published report withholds the total. Correct the helper and replace the test expectation that encourages indiscriminate addition.

## 1. Make the calculation authoritative

Use the existing claims schema and `derive()` provenance. For each quantified claim record a resolvable dataset or model reference, input IDs, transformation, scale, unit, period, price basis and population as applicable. Bind the assessment to a specific benchmark revision and content digest. Resolve references relative to the supplied repository root. A missing local `results.json` must never silently disable validation of a quantified claim. Allow standalone qualitative findings without a numerical model.

- Compute the value once. Generate JSON and displayed amounts from that value. Check unit dimensions before conversion. Keep the unrounded value for arithmetic and apply declared display rounding last.
- Resolve named transformations against a small registry of existing blocks or explicit conversions. Compare the actual leaves with declared IDs, including assumptions, shares and denominators. Separate evidence cited for context from calculation inputs. Reject missing, unknown and cyclic dependencies. Do not interpret arbitrary Python.
- Preserve the difference between a measured input and a conditional result. A fully reproducible scenario can still be unsupported empirically. Flag a mismatch between the claim's permitted use and its weakest decisive premise for review.

### Required cases from the real data

| Case | Correction and test |
|---|---|
| `CCA_S1_FEES` | The source records 0.0000568 **billion AUD per event**. With one event per filing this is 56,800 AUD per filing. Record the conversion. Reject the old value paired with AUD, a value of 999, an hours unit and a nonexistent input ID as separate mutations. Test a valid conversion too. Keep Phase 2 separate. Removing a fee reduces receipts and relieves payers before behavioural effects. |
| `CCA_S2_BREAKEVEN` | Declare `gva_transport_b`, `ncc_total_resourcing_b`, `ncc_part_iiia_share` and `type2_access_harm_b`. Dropping either assumption must fail. Classify the threshold as conditional. A GVA share is not a per-capita GNI amount. |
| Cross-ledger conversion | The old illustration subtracts a budget saving from an economic harm. Establish the incremental real resource benefit or a documented fiscal-to-income bridge first. If unavailable, leave that term symbolic. Do not add the same labour saving through both channels. |

For the historical arithmetic alone, 0.003254 × 0.75 = 0.0024405 billion AUD. Treating that as a one-for-one benefit gives (0.08 − 0.0024405) / 134.591 ≈ 0.0576%. This explicitly hypothetical result tests arithmetic only. For a defensible decision use max(0, H − D) / B with compatible real annual harm H, incremental benefit D and supported positive exposure B. Keep the dollar gap if B is unknown. Do not imply that all transport GVA is exposed.

## 2. Make summaries safe

Return IDs and counts by status by default. Require an explicit additive group for a subtotal. Reject mixed outcomes, options, counterfactuals, units, price bases, time windows, populations, overlapping effects and alternative scenarios. Never add rates, thresholds, baselines or leave-one-out effects by default. Prove compatibility before summing. Test two disjoint compatible flows, a known zero, an unknown harm and the three incompatible CCA values. Preserve missing components and suppress unsupported lower-bound wording.

## 3. Correct the sensitivity description

The five largest normalised squared one-at-a-time swings sum to 90.0% at the benchmark's displayed precision. They do not establish a share of Monte Carlo variance. Use “share of squared sensitivity swings” in the reassessment, validator messages and site. For new results use a descriptive field such as `normalised_squared_sensitivity_share_pct`. Read the legacy field for frozen outputs. Test both formats, zero total swing, rounding and existing materiality cutoffs. Check `core/blocks/monte_carlo.py`, `core/gni_bridge.py`, `core/templates/base.py`, `scripts/policy_validator.py` and `scripts/build_site.py`. Do not substitute zero when a field is unavailable.

## 4. Verify real assessments in CI

Add a standalone command that discovers registered assessments and any new claim records. Validate schema, semantics, resolved dependencies and reproduced values. Require the named CCA reassessment even if its claims file is deleted. Distinguish frozen baselines, work in progress and completed assessments explicitly. Test deletion, stale input hashes, malformed JSON, a changed denominator and a valid qualitative-only case. Keep package checks and benchmark reproduction separate.

Include material premises and calculation references in the neutral critic digest. Test that editing a harm assumption or exposure invalidates the old verdict while editing author preferences leaves the blind packet unchanged. Keep the author's recommendation out of the packet.

**Handoff.** Commit the regression cases, corrections to the live reassessment and verification command. Run the full tests, baseline freshness, standalone assessment check, package checks and site build. Show failures before and passes after, plus any remaining limitations. A passing check verifies consistency. Independent review still determines whether the evidence supports a causal interpretation.
