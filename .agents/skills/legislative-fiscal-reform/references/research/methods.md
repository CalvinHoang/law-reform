# Choosing an economic method

Select the simplest design that can answer the specific question. A more complex model cannot repair an unidentified input. Record a rival explanation and a test capable of changing the decision.

| Question | Candidate method | What can defeat the claim |
|---|---|---|
| Which obligations disappear? | Administrative counts × incremental resource cost | Exemptions, replacement activity, voluntary compliance, transfers or duplicated time |
| Who pays under a new rule? | Microsimulation on representative records, reconciled to published totals | Missing eligibility variables, weights, avoidance or unstable take-up |
| Did a staggered reform change outcomes? | Difference-in-differences with appropriate untreated comparisons by cohort and time | Anticipation, spillovers, differential trends or already-treated controls. Inspect pre-periods and placebo dates |
| Did an eligibility cutoff change behaviour? | Regression discontinuity around the threshold | Sorting, simultaneous thresholds or sensitivity to bandwidth. Limit inference to the local margin |
| Did a single jurisdiction change trajectory? | Synthetic control with credible donor jurisdictions | Weak pre-fit, common shocks, donor contamination. Run donor exclusions and placebo reforms |
| Does an instrument isolate a response? | Instrumental variables | Weak first stage, direct effects or invalid exclusion. State whose response is identified |
| What changes after prices and quantities adjust? | Partial equilibrium, then economy-wide modelling for significant spillovers | Unsupported elasticities, missing substitution, resource constraints or closure choices driving results |
| How large must an unknown benefit be? | Threshold, joint bounds or switching values | Unsupported exposure base, inconsistent units or other missing terms hiding the trade-off |

For microdata record access, sampling, exclusions, missingness, codebook and filters. Use inference appropriate to treatment assignment and dependence, including few-cluster limitations. With restricted data supply a variable list, access path, estimation plan and runnable specification where feasible. Label unexecuted analyses.

## Outcome accounting

Use reform minus the same dated baseline. Compare flows at matching dates, prices and geographic scope. State discount rates and whether values are real or nominal. Keep these outcomes separate.

| Outcome | Calculation and guardrail |
|---|---|
| Budget | Incremental receipts less outlays by government and year. Reconcile displaced fees, administration and existing measures |
| Real GDP level | Additional domestic value added accounting for displaced inputs and imports. Turnover, jobs and capital spending cannot stand in for GDP |
| GDP per capita | Compare each path's real GDP divided by its own population |
| Labour productivity | Compare output per hour on both paths. Account for hours, composition and sectors. Report real output and hours separately |
| Multifactor productivity | Require output, labour and capital services on consistent coverage and justified weights. Investigate utilisation and residual measurement error |
| GNI and resident incidence | Reconcile primary income across borders. Separately identify the incumbent cohort, denominator and allocation assumptions for the repository's narrower measure |
| Sustainable growth | Compare growth rates after transition. A one-time level jump can temporarily raise growth. Require a persistent mechanism, evidence of duration and a fade-out alternative |
| Welfare and distribution | Separate real costs, transfers, surplus, non-market quality, risk and incidence. Include who loses and what the law protected |

Never sum these rows. Report outcomes as unresolved or immaterial with reasons when appropriate. A percentage difference in levels is distinct from a percentage-point change in growth.

## Decision under uncertainty

For annual real flows in the same units let D be supported net direct benefit, H additional harm, B exposed value added and r the fraction of B accruing as extra net benefit to the same population. Then net effect = D − H + rB. For B positive the minimum non-negative r is max(0, (H − D)/B). A productivity uplift translating to incumbent benefit at less than one-for-one needs a separate transmission term. If H is unknown, report the switching curve, without choosing a centre. If B is also unknown report the dollar gap as a function of H.

Use `core/blocks/breakeven.py` for compatible annual GNI flows. Its output is a fraction. For varying flows solve the discounted sum across dates with lags and duration. If the mechanism is nonlinear, check multiple crossings and feasible ranges. Never divide a budget flow by a GDP base and call it a welfare threshold.

Separate sampling error, transfer risk, model structure and implementation. Defend distributions, bounds and correlations individually. Use named scenarios for deep uncertainty. Label Monte Carlo percentiles as conditional on those inputs. One-at-a-time swings are sensitivity diagnostics. Compare joint downside cases and at least one rival specification. Record what reverses the ranking, including a failure of implementation.
