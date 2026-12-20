# Explanatory Memorandum — Migration Amendment (Productivity & Housing Capacity) Bill 2027

Every figure below is filled from [`packages/migration/results.json`](./results.json), which only `packages/migration/model.py` writes (its run includes the legacy-claims reconciliation). Policy parameters come from the package config through the same file.

{{part:financial_impact}}

## Headline two-ledger summary (ten-year window)

| Output | Central | Correlated MC range (tenth to ninetieth percentile) | Notes |
|---|---:|---:|---|
| **Ledger A — Budget impact (ten-year nominal net fiscal saving)** | **{{r:budget_impact.central.ten_year_net_nom_b|sb2}}** | — | Direct Commonwealth cash receipts minus recurrent outlays and LMT IT cost; excludes non-budgetary spillovers. |
| **Ledger B — Economic impact (ten-year real GNI NPV at {{r:inputs.conventions.oia_r_central.central|pct0}}, existing residents)** | **{{r:economic_impact.central.npv_real_7pct_b|sb2}}** | **{{r:economic_impact.gni_npv_7pct_mc.p10|b2}} – {{r:economic_impact.gni_npv_7pct_mc.p90|b2}}** | Real GNI accruing to **existing residents only** (`flows_to_gni`); excludes newcomers' own wages. |
| **Final-year real GNI per existing resident** | **{{r:economic_impact.central.gni_per_existing_resident_aud.-1|saud2}} / resident / yr** | — | Denominator is strictly existing residents (`abs_erp_australia_q`), never the post-reform population. |

Net savings retire Commonwealth debt: the fiscal closure shares are a policy of the package (tax cut {{p:fiscal_closure_tax_cut_share|pct0}}, debt repayment {{p:fiscal_closure_debt_repay_share|pct0}}, other spending {{p:fiscal_closure_spending_share|pct0}}).

## Per-clause attribution and losers

| Clause | Sections | Ten-year Budget | Ten-year GNI NPV | Paired MC range (tenth to ninetieth percentile) | Primary losers |
|---|---|---:|---:|---:|---|
| {{r:per_clause.0.clause_unit}} | ss 140E, 140GB, 140GBA | {{r:per_clause.0.budget_10yr_net_nom_b|sb2}} | {{r:per_clause.0.gni_npv_7pct_central_b|sb3}} | {{r:per_clause.0.gni_npv_7pct_mc.p10|b3}} – {{r:per_clause.0.gni_npv_7pct_mc.p90|b3}} | Migration agents & LMT intermediaries (`rent`) |
| {{r:per_clause.1.clause_unit}} | ss 31, 45, 140ZM | {{r:per_clause.1.budget_10yr_net_nom_b|sb2}} | {{r:per_clause.1.gni_npv_7pct_central_b|sb3}} | {{r:per_clause.1.gni_npv_7pct_mc.p10|b3}} – {{r:per_clause.1.gni_npv_7pct_mc.p90|b3}} | Prospective parent-visa applicants (`vulnerable_or_capped`) |
| {{r:per_clause.2.clause_unit}} | s 85 (new s 85A) | {{r:per_clause.2.budget_10yr_net_nom_b|sb2}} | {{r:per_clause.2.gni_npv_7pct_central_b|sb3}} | {{r:per_clause.2.gni_npv_7pct_mc.p10|b3}} – {{r:per_clause.2.gni_npv_7pct_mc.p90|b3}} | Urban land-rent beneficiaries (`rent`); universities and employers reliant on non-skilled temporary visa holders (`can_adjust`); deferred non-skilled temporary applicants (`can_adjust`) |
| *Interaction residual* | — | — | {{r:per_clause_interaction_residual_gni_b|sb4}} | — | — |

## Finding that contradicts naive intuition (reported, not removed)

The package is costed against the Budget, not against last year's migration. The ABS outcome ({{r:inputs.sourced.nom_total_base.central|int}} net overseas arrivals a year) is well above modelled dwelling capacity ({{r:inputs.assumptions.dwelling_capacity_nom.central|int}} a year), but the Budget already forecasts net overseas migration falling to {{r:inputs.sourced.nom_budget_forecast.central|int}} a year through measures it has booked (planning levels, Working Holiday Maker ballots, student-visa scrutiny). On that path there is no excess for the new s 85A trigger to remove until Schedule 2 adds skilled arrivals. By the final modelled year the trigger throttles {{r:micro_diagnostics.clause3_throttled_persons_steady|int}} non-skilled temporary arrivals a year, which is the skilled intake Schedule 2 adds: the trigger converts Schedule 2 from extra arrivals into a change in their mix.

That is why the per-clause interaction residual ({{r:per_clause_interaction_residual_gni_b|sb3}}) is negative and as large as Schedule 3's own leave-one-out value: Schedule 3 has value only because Schedule 2 exists. In the one-at-a-time sensitivity table (`uncertainty_by_input` in `results.json`), raising `skilled_rebalance_delta_persons` from its low bound ({{r:inputs.assumptions.skilled_rebalance_delta_persons.low|int}} a year) to its high bound ({{r:inputs.assumptions.skilled_rebalance_delta_persons.high|int}} a year) moves ten-year existing-resident GNI from {{r:economic_impact.uncertainty_by_input[input=skilled_rebalance_delta_persons].npv7_at_low_b|b3}} to {{r:economic_impact.uncertainty_by_input[input=skilled_rebalance_delta_persons].npv7_at_high_b|b3}}.

Part of Schedule 2 is booked too: the Budget's Skill-stream allocation and points-test reform already shift selection toward skilled migrants, so only the unbooked share ({{r:inputs.assumptions.unbooked_skill_shift_share.central|pct0}} central) of the rebalance is counted. Savings start at commencement ({{p:commencement_date|date}}); nothing is booked for the current financial year, and per-person fiscal amounts grow with the Budget's wage price index forecast ({{r:inputs.sourced.wpi_growth.central|pct1}} a year) rather than staying flat.

The result still leans on one unsourced number and one missing channel. Moving `housing_congestion_cost_per_excess_aud` across its range ({{r:inputs.assumptions.housing_congestion_cost_per_excess_aud.low|aud0}} to {{r:inputs.assumptions.housing_congestion_cost_per_excess_aud.high|aud0}} per excess person a year) moves GNI from {{r:economic_impact.uncertainty_by_input[input=housing_congestion_cost_per_excess_aud].npv7_at_low_b|b3}} to {{r:economic_impact.uncertainty_by_input[input=housing_congestion_cost_per_excess_aud].npv7_at_high_b|b3}}. And the model counts no loss to existing residents from fewer students and working holiday makers other than their net fiscal cost, so the trigger's value is an upper estimate.

## Reconciliation from archived legacy claims

Each step is a separate model run inside `packages/migration/model.py` (step logic in `scripts/reconcile_migration.py`). Old claims are starting points, not targets.

- **Fiscal bridge ({{r:reconciliation_from_legacy_claims.fiscal_bridge.legacy_claim_b|b2}} → {{r:reconciliation_from_legacy_claims.fiscal_bridge.new_model_b|b2}}, residual {{r:reconciliation_from_legacy_claims.fiscal_bridge.residual_pct|pct4}}):**
  - Legacy scenario (archived `projects/migration/scripts/scenario_model.py`): **{{r:reconciliation_from_legacy_claims.fiscal_bridge.steps[step=F0_legacy_s2_realistic].value_b|sb3}}**.
  - Two-ledger separation (removes non-budgetary housing congestion, the welfare tail and the regional macro-feedback credit from Ledger A): **{{r:reconciliation_from_legacy_claims.fiscal_bridge.steps[step=F1_two_ledger_separation].delta_b|sb3}}** → {{r:reconciliation_from_legacy_claims.fiscal_bridge.steps[step=F1_two_ledger_separation].value_b|sb3}}.
  - Rebase to hashed ABS anchors and explicit assumptions: **{{r:reconciliation_from_legacy_claims.fiscal_bridge.steps[step=F2_rebase_to_hashed_abs_and_assumptions].delta_b|sb3}}** → {{r:reconciliation_from_legacy_claims.fiscal_bridge.steps[step=F2_rebase_to_hashed_abs_and_assumptions].value_b|sb3}}.
  - Behavioural ramp in place of the legacy friction haircut, plus Schedule 1 IT/admin cost: **{{r:reconciliation_from_legacy_claims.fiscal_bridge.steps[step=F3_m2_ramp_and_lmt_it_cost].delta_b|sb3}}** → **{{r:reconciliation_from_legacy_claims.fiscal_bridge.steps[step=F3_m2_ramp_and_lmt_it_cost].value_b|sb3}}**.
- **Economic bridge ({{r:reconciliation_from_legacy_claims.economic_bridge.legacy_claim_per_capita_gdp_pct|spct2}} per-capita GDP, {{r:reconciliation_from_legacy_claims.economic_bridge.legacy_claim_cum_gdp_equiv_b|b3}} → {{r:reconciliation_from_legacy_claims.economic_bridge.new_model_gni_npv7_b|b3}} real GNI NPV, residual {{r:reconciliation_from_legacy_claims.economic_bridge.residual_pct|pct4}}):**
  - Legacy cumulative per-capita GDP level on a {{r:reconciliation_from_legacy_claims.economic_bridge.legacy_gdp_base_b|b1}} base: **{{r:reconciliation_from_legacy_claims.economic_bridge.steps[step=E0_legacy_s2_per_capita_gdp].value_b|sb3}}**.
  - *Own step:* per-capita GDP → GNI per existing resident via `flows_to_gni` (excludes newcomers' own wages; divides only by existing residents): **{{r:reconciliation_from_legacy_claims.economic_bridge.steps[step=E1_per_capita_gdp_to_gni_per_existing_resident].delta_b|sb3}}** → {{r:reconciliation_from_legacy_claims.economic_bridge.steps[step=E1_per_capita_gdp_to_gni_per_existing_resident].value_b|sb3}}.
  - Rebase housing relief and bounded complementarity, behavioural ramp, Schedule 1 compliance saving: **{{r:reconciliation_from_legacy_claims.economic_bridge.steps[step=E2_rebase_existing_resident_flows_and_add_lmt].delta_b|sb3}}** → {{r:reconciliation_from_legacy_claims.economic_bridge.steps[step=E2_rebase_existing_resident_flows_and_add_lmt].value_b|sb3}}.
  - Add MEB on the Ledger A saving (MEB {{r:inputs.sourced.meb_rate.central|num}}) and offshore debt-interest savings: **{{r:reconciliation_from_legacy_claims.economic_bridge.steps[step=E3_add_fiscal_meb_and_offshore_debt_interest].delta_b|sb3}}** → {{r:reconciliation_from_legacy_claims.economic_bridge.steps[step=E3_add_fiscal_meb_and_offshore_debt_interest].value_b|sb3}}.
  - Discount at the OIA {{r:inputs.conventions.oia_r_central.central|pct0}} real rate: **{{r:reconciliation_from_legacy_claims.economic_bridge.steps[step=E4_oia_7pct_real_discounting].delta_b|sb3}}** → **{{r:reconciliation_from_legacy_claims.economic_bridge.steps[step=E4_oia_7pct_real_discounting].value_b|sb3}}**.

{{part:delivery_path}}

{{part:notes_on_clauses}}

{{part:human_rights}}

{{part:scrutiny}}
