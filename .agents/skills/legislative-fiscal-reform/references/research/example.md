# Worked decisions for a research agent

## Case 1 — Can the proposed trigger deliver the modelled migration change?

This is a targeted audit of one historical package at revision `3fb07f1`. It is neither a new forecast nor a completed literature review.

**Question.** Holding Schedules 1 and 2 fixed, what is the annual change in net overseas migration caused by adding the proposed Schedule 3? Compare against the same baseline without that trigger. Repeat separately against current policy for the whole package. Never add the two comparisons.

| Claim | Evidence inspected | Decision |
|---|---|---|
| C1. The proposed rule responds to the latest four quarters and changes grants | [Bill, Schedule 3](https://github.com/CalvinHoang/law-reform/blob/3fb07f1/packages/migration/bill.md) | Documented policy intention. No complete allocation formula or people-per-dwelling conversion is specified |
| C2. Annual sustainable capacity is 225,000 people | [Configuration](https://github.com/CalvinHoang/law-reform/blob/3fb07f1/packages/migration/config.py#L441-L460) | `unsupported` for the level. The centre and range are assumptions. Dwelling counts alone do not identify population capacity |
| C3. Reducing grants removes the same number of migrants in the model year | [Model](https://github.com/CalvinHoang/law-reform/blob/3fb07f1/packages/migration/model.py#L167-L205) and [ABS methodology](https://www.abs.gov.au/methodologies/overseas-migration-methodology/2025-26) | `unsupported` causal link. The code caps modelled demand and passes changes to arrival cohorts. ABS uses residence over time. Grant decisions, journeys and measured residence differ |
| C4. Avoiding one excess person saves $22,000 per year | Same configuration, `housing_congestion_cost_per_excess_aud` | `unsupported`. No independent marginal resource cost established. Check rent transfers, construction response, public investment and displaced output |

**Publishable finding.** The proposal would restrict specified visa grants in response to a lagged indicator. Its effect on measured migration and net resident income remains unresolved. Withhold the central congestion benefit and any claim that the full package total is an established lower bound. This finding does not establish that repeal, retention or a cap wins.

**What could resolve it?** Obtain cohort-level grant, arrival, departure and status-change records with dates, stream and geography, subject to access. Reconstruct information available at each decision date, including data revisions. Compare predicted residence transitions against withheld cohorts. Estimate substitution into other streams separately. Prediction alone cannot establish the causal effect of restricting grants. Look for exogenous eligibility changes and test for anticipation, concurrent policy changes and spillovers into controls. Without credible variation keep the response conditional.

Separately model net additions to housing stock, vacancies, household size, domestic demand and location. Test whether a lagged trigger overshoots after a construction recovery. Estimate marginal real costs separately from changes in who receives rent. Reconsider the ranking if substitution eliminates the expected relief or lost output outweighs it.

## Case 2 — A defensible threshold without a forecast

Synthetic teaching fixture only. Never use these quantities as policy inputs. Suppose annual real direct incumbent gains are $2m, separate harms are $5m in a stress case, and exposed annual value added is $1.5bn. Define the unknown share as the additional net gain to those incumbents divided by exposed value added.

Run from the repository root. Inputs use billions of dollars per year.

```python
from math import isclose
from core.blocks.breakeven import compute_breakeven

case = compute_breakeven(0.002, 0.005, 1.5)
assert isclose(case["net_gap_to_cover_b"], 0.003)
assert isclose(case["breakeven_wedge_pct"], 0.002)
assert isclose(100 * case["breakeven_wedge_pct"], 0.2)
assert compute_breakeven(0.002, 0.001, 1.5)["breakeven_wedge_pct"] == 0
```

The stress case needs $3m of additional annual net benefit, equivalent to 0.2% of the base. This measures the required share. It provides no evidence that the reform will achieve it. If harm is unknown, show required dollars as max(0, harm − $2m) across feasible harms. Without a supported base, omit the percentage.
