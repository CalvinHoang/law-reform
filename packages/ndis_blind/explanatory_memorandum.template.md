# Explanatory Memorandum — National Disability Insurance Scheme Amendment (Rules, Not Gatekeepers) Bill 2027

> Every figure in this memorandum is filled from `packages/ndis_blind/results.json`, the single results file written by `packages/ndis_blind/model.py`. Budget figures are nominal Commonwealth dollars over the ten-year horizon; GNI figures are real present values for existing residents at the Office of Impact Analysis discount rates.

## General outline

The Bill replaces three discretionary gatekeeping arrangements in the *National Disability Insurance Scheme Act 2013* with rules:

- **Schedule 1** limits mandatory provider registration and prior third-party audit to supports involving regulated restrictive practices. Agency-managed participants may use any provider who notifies the Commissioner (new section 73BA), and every notified provider stays under the Code of Conduct, worker screening, banning orders and price limits.
- **Schedule 2** designates the statutory budget method (section 32K) and replacement assessments (new subsection 32L(7B)) for automated decisions under section 59B, limits replacement assessments to {{p:replacement_assessments_per_plan|int}} per plan on the participant's request, and confines internal review of formula amounts to whether the method was correctly applied (new subsection 100(5C)).
- **Schedule 3** requires the budget method to fund supported independent living by level of need at shared-support levels (new subsection 32K(7)), with value for money assessed against that amount (new subsection 34(3)).
- **Schedules 4, 5 and 6** are severable modules, off by default, each with its own cost shown below.

## Financial impact

### Ledger A — Budget (Commonwealth cash)

| Measure | Ten-year total |
| --- | --- |
| Commonwealth saving (gross) | {{r:budget_impact.central.commonwealth_ten_year_nom_b|b2}} |
| Cost shifted to State and Territory services | {{r:budget_impact.central.state_ten_year_cost_nom_b|b2}} |
| Net saving to government as a whole | {{r:budget_impact.central.ten_year_net_nom_b|b2}} |

Commonwealth saving reaches {{r:budget_impact.central.commonwealth_nom_saving_b.-1|b2}} a year at full effect.

### Ledger B — Economic (real GNI per existing resident)

| Measure | Value |
| --- | --- |
| GNI present value, ten years, OIA central rate | {{r:economic_impact.central.npv_real_7pct_b|sb2}} |
| GNI present value, OIA low rate | {{r:economic_impact.central.npv_real_3pct_b|sb2}} |
| GNI present value, OIA high rate | {{r:economic_impact.central.npv_real_10pct_b|sb2}} |
| Joint Monte Carlo low decile / median / high decile (central rate) | {{r:economic_impact.gni_npv_7pct_mc.p10|sb2}} / {{r:economic_impact.gni_npv_7pct_mc.p50|sb2}} / {{r:economic_impact.gni_npv_7pct_mc.p90|sb2}} |
| GNI per existing resident at full effect, a year | {{r:economic_impact.central.gni_per_existing_resident_aud.-1|aud2}} |

The GNI gain is much smaller than the Budget saving because care is in GDP at cost: a dollar of care not bought removes a dollar of measured output. The gain comes from the excess burden of tax avoided on the net saving, and from released workers producing elsewhere, less transition losses and family carers drawn out of paid work. At full effect the excess-burden channel is worth {{r:diagnostics.meb_gni_b.-1|sb3}} a year and market output changes by {{r:micro_diagnostics.market_output_delta_steady_b|sb3}} a year, with informal carer output changing by {{r:micro_diagnostics.informal_carer_output_delta_steady_b|sb3}} a year.

The low decile lies close to zero and moves either side of it across Monte Carlo seeds (low decile in the seed checks {{r:economic_impact.seed_stability.0.p10|sb2}} and {{r:economic_impact.seed_stability.1.p10|sb2}}). The package is positive at central values, but a bad draw on worker reallocation and the excess burden of tax could make it roughly neutral.

### Main uncertainties

| Input | GNI at low | GNI at high | Share of variance |
| --- | --- | --- | --- |
| {{r:economic_impact.uncertainty_by_input.0.input|raw}} | {{r:economic_impact.uncertainty_by_input.0.npv7_at_low_b|sb2}} | {{r:economic_impact.uncertainty_by_input.0.npv7_at_high_b|sb2}} | {{r:economic_impact.uncertainty_by_input.0.variance_share_pct|pct2}} |
| {{r:economic_impact.uncertainty_by_input.1.input|raw}} | {{r:economic_impact.uncertainty_by_input.1.npv7_at_low_b|sb2}} | {{r:economic_impact.uncertainty_by_input.1.npv7_at_high_b|sb2}} | {{r:economic_impact.uncertainty_by_input.1.variance_share_pct|pct2}} |
| {{r:economic_impact.uncertainty_by_input.2.input|raw}} | {{r:economic_impact.uncertainty_by_input.2.npv7_at_low_b|sb2}} | {{r:economic_impact.uncertainty_by_input.2.npv7_at_high_b|sb2}} | {{r:economic_impact.uncertainty_by_input.2.variance_share_pct|pct2}} |
| {{r:economic_impact.uncertainty_by_input.3.input|raw}} | {{r:economic_impact.uncertainty_by_input.3.npv7_at_low_b|sb2}} | {{r:economic_impact.uncertainty_by_input.3.npv7_at_high_b|sb2}} | {{r:economic_impact.uncertainty_by_input.3.variance_share_pct|pct2}} |

## Per-schedule results (leave one out)

| Schedule | Budget, ten years | GNI, central rate | GNI low decile | GNI high decile |
| --- | --- | --- | --- | --- |
| {{r:per_clause.0.clause_unit|raw}} | {{r:per_clause.0.budget_10yr_net_nom_b|sb2}} | {{r:per_clause.0.gni_npv_7pct_central_b|sb2}} | {{r:per_clause.0.gni_npv_7pct_mc.p10|sb2}} | {{r:per_clause.0.gni_npv_7pct_mc.p90|sb2}} |
| {{r:per_clause.1.clause_unit|raw}} | {{r:per_clause.1.budget_10yr_net_nom_b|sb2}} | {{r:per_clause.1.gni_npv_7pct_central_b|sb2}} | {{r:per_clause.1.gni_npv_7pct_mc.p10|sb2}} | {{r:per_clause.1.gni_npv_7pct_mc.p90|sb2}} |
| {{r:per_clause.2.clause_unit|raw}} | {{r:per_clause.2.budget_10yr_net_nom_b|sb2}} | {{r:per_clause.2.gni_npv_7pct_central_b|sb2}} | {{r:per_clause.2.gni_npv_7pct_mc.p10|sb2}} | {{r:per_clause.2.gni_npv_7pct_mc.p90|sb2}} |

Interaction residual (whole package less the sum of schedules): {{r:per_clause_interaction_residual_gni_b|sb3}}.

## Who loses

**Schedule 1.** {{r:per_clause.0.losers.0.group|raw}}: {{r:per_clause.0.losers.0.mechanism|raw}}. {{r:per_clause.0.losers.1.group|raw}}: {{r:per_clause.0.losers.1.mechanism|raw}}. {{r:per_clause.0.losers.2.group|raw}}: {{r:per_clause.0.losers.2.mechanism|raw}}.

**Schedule 2.** {{r:per_clause.1.losers.0.group|raw}}: {{r:per_clause.1.losers.0.mechanism|raw}}. {{r:per_clause.1.losers.1.group|raw}}: {{r:per_clause.1.losers.1.mechanism|raw}}.

**Schedule 3.** {{r:per_clause.2.losers.0.group|raw}}: {{r:per_clause.2.losers.0.mechanism|raw}}. {{r:per_clause.2.losers.1.group|raw}}: {{r:per_clause.2.losers.1.mechanism|raw}}. {{r:per_clause.2.losers.2.group|raw}}: {{r:per_clause.2.losers.2.mechanism|raw}}. {{r:per_clause.2.losers.3.group|raw}}: {{r:per_clause.2.losers.3.mechanism|raw}}.

Schedule 3 releases about {{r:micro_diagnostics.s3_workers_released_steady|int}} support-worker jobs at full effect; with normal turnover, the model finds {{r:micro_diagnostics.s3_displaced_workers_total|int}} workers displaced above turnover.

### Outcomes not valued in GNI

- {{r:non_market_outcomes_c2.0|raw}}
- {{r:non_market_outcomes_c2.1|raw}}
- {{r:non_market_outcomes_c2.2|raw}}
- {{r:non_market_outcomes_c2.3|raw}}

## Severable modules

Each module is off by default. Its effect is shown against the default package.

| Module | Risk addressed | Change in GNI, central rate | Change in Budget, ten years |
| --- | --- | --- | --- |
| {{r:module_ledger.0.label|raw}} (Schedule 4) | {{r:module_ledger.0.risk_addressed|raw}} | {{r:module_ledger.0.gni_npv_7pct_change_b|sb3}} | {{r:module_ledger.0.budget_10yr_change_b|sb3}} |
| {{r:module_ledger.1.label|raw}} (Schedule 5) | {{r:module_ledger.1.risk_addressed|raw}} | {{r:module_ledger.1.gni_npv_7pct_change_b|sb3}} | {{r:module_ledger.1.budget_10yr_change_b|sb3}} |
| {{r:module_ledger.2.label|raw}} (Schedule 6) | {{r:module_ledger.2.risk_addressed|raw}} | {{r:module_ledger.2.gni_npv_7pct_change_b|sb3}} | {{r:module_ledger.2.budget_10yr_change_b|sb3}} |

## Results that cut against the rationale

- **The cash budget option lowers GNI.** It was designed as a saving that also gives choice and control, and it does save Commonwealth money ({{r:module_ledger.2.budget_10yr_change_b|sb2}} over ten years). But each elector's measured purchases fall by {{r:module_ledger.2.micro_diagnostics_with_module.module_c_measured_purchase_cut_per_elector_aud|aud0}} a year against a fiscal saving of {{r:module_ledger.2.micro_diagnostics_with_module.module_c_fiscal_saving_per_elector_aud|aud0}}, and part of the cash pays family carers who leave paid work. It is therefore Schedule 6, off by default, and not recommended.
- **Schedule 2 saves far more Budget than GNI.** Most of its saving is Agency staff time, and released staff are re-employed at close to their current productivity, so the GNI gain is mostly the excess burden of tax avoided.
- **Keeping registration for shared living (Module A) costs GNI and Budget.** If Parliament judges the abuse risk in shared living to justify prior audit, Schedule 4 buys it at the cost shown.

## Collision audit with uncommenced amendments

The Bill was audited against the *National Disability Insurance Scheme Amendment (Securing the NDIS for Future Generations) Act 2026* (C2026A00066). It makes no textual amendment of section 33 (amended by Schedule 1 Parts 5, 6 and 8 of that Act): new section 73BA operates despite subsections 32D(7) and 33(6). New subsection 73E(1B) sits apart from the subsections 73E(2A) and 73E(2B) inserted by Schedule 2 Part 6 of that Act. New subsection 32K(7) and subsection 34(3) follow the text inserted by Schedule 1 Part 6 of that Act, and Schedule 3 of this Bill commences after it. Details are in `packages/ndis_blind/clause_map.json`.

## Constitutional basis

The amendments rely on the same heads of power as the principal Act: the external affairs power, giving effect to the Convention on the Rights of Persons with Disabilities (section 3 of the principal Act), and the alternative constitutional basis in section 206 of the principal Act.

## Notes on modelling

- Fiscal closure: net savings retire Commonwealth debt ({{p:fiscal_closure_debt_repay_share|pct0}} of the net saving).
- The package hand-coded small arithmetic helpers and added one general block (`service_reallocation`); see `hand_coded_report` and `missing_blocks` in the results file.
- The statutory review in section 4 of the Bill starts within {{p:review_after_years|int}} years.
