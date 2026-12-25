# Deciding which claims survive

## Define the effect first

Specify who is affected, the enforceable change, comparator, outcome unit and period. Distinguish eligibility, participation and enforcement. Identify who controls the constraint, including other jurisdictions. Consider administrative alternatives.

Date the baseline. Separate enacted future changes, funded measures, announcements and speculation. Model disputed paths separately. Use consistent populations and prices. Account for transition, anticipation and existing measures already credited in forecasts.

Trace each provision through regulator behaviour, private decisions, resources, output and incidence. Give uncertain links separate claim IDs. Include harm prevented by current law and costs of preserving it. A count of eligible firms establishes exposure alone.

## Search symmetrically

Predefine databases, queries, dates, designs and inclusion rules. Search Australian administrative data and evaluations, then comparable foreign reforms. Search separately for null results, substitution, harms and replication failures. Follow citations in both directions for decisive studies. Save exclusions and inaccessible texts. Describe a limited search as targeted.

Check original pages, tables, columns, samples, units, uncertainty and identifying assumptions. Group studies sharing samples or reforms. Do not count working papers and journal versions twice. Retain conflicting results. Pool only comparable effects, accounting for dependence and heterogeneity.

## Classify evidence for each use

Use `evidence_class` for the support behind each claim in context. Keep [input grades](../theory_reference.md) in `evidence_grade` (A–D). A source can establish a measured count while leaving a causal response unsupported. Never convert between fields or average them into a score.

| `evidence_class` | Support | Maximum use after review |
|---|---|---|
| `measured` | Verified count, price, legal rate or identity | Baseline or mechanical component at explicit quantities |
| `local_causal` | Credible local causal design | Effect for supported population, margin and period |
| `transferred_causal` | Causal evidence transferred across settings | Conditional estimate with justified transfer |
| `structural` | Calibrated or estimated structural relationship | Conditional model with independent validation and explicit restrictions |
| `descriptive` | Descriptive association, analogy or theory | Mechanism, or direction if competing channels permit |
| `unsupported` | Unsupported judgment | Unknown in a threshold or research question |

A legislated price is a policy choice. Its actuarial adequacy, collection, demand response and incremental receipts are separate claims. A convention supplies no behavioural evidence.

For transfer compare treatment intensity, baseline law, enforcement, industry, affected margin, selection, time, geography and market structure. Explain what remains invariant. Show the evidence behind any rescaling. Withhold a transferred central estimate if material differences cannot be resolved. Apply this test to old Australian studies too.

## Set the publication limit

Choose one result type per effect.

- **Measured component** — specify observations and quantities held fixed.
- **Causal estimate** — state design, population, uncertainty and strongest threat.
- **Conditional model result** — put conditions in the headline and distinguish calibration from measurement.
- **Threshold or bound** — solve for the missing effect or defend each endpoint.
- **Qualitative or unresolved** — give competing mechanisms and the observation that could distinguish them.

Trace dependencies including denominators, interactions and omitted costs. When a necessary link fails, retain upstream findings and narrow the downstream claim. Missing effects remain unknown. A positive direction also requires evidence about countervailing effects.

A partial net effect is a lower bound only if the combined omitted contribution cannot be negative under the stated conditions. Demonstrate this with signs or joint bounds. Otherwise call it a partial estimate, including when stored under `identified_floor`. Never add a scenario to a component it already includes.
