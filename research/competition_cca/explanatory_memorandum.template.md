> **Archived research draft.** See [benchmark limitations](README.md). Estimates are conditional and the current package checks have not been satisfied.

# Explanatory Memorandum — Competition and Consumer Amendment (Dynamic Markets and Deregulation) Bill 2026

Every figure below is filled mechanically from [`research/competition_cca/results.json`](./results.json), which only `research/competition_cca/model.py` writes. Policy parameters enter from `research/competition_cca/config.py` through the same file.

## General outline and Layer one strategy summary

The *Competition and Consumer Amendment (Dynamic Markets and Deregulation) Bill 2026* implements a Delete-first Federal deregulation of three ex ante administrative gatekeeping regimes in the *Competition and Consumer Act 2010* (Cth) (`C2026C00486`):
- **Schedule 1** repeals Part IVA mandatory suspensory merger control (sections 51ABA to 51ABZZU), Division 1A of Part IV (sections 45AV to 45AZB), consequential Part VI and Part IX provisions (sections 76(4AA), 77D, 77E, 80AD, 81B, and Divisions 1A and 1B of Part IX), and subsections 50(5B), 50A(7A), 88(1A) and 90(16), restoring ex post judicial merger enforcement under sections 50 and 50A alongside operable voluntary Part VII authorisation under sections 88 and 90.
- **Schedule 2** repeals the National Access Regime divisions of Part IIIA (section 44AA and Divisions 2 to 7, including sections 44G and 44H) and cleans up obsolete National Competition Council reporting in section 29O, while explicitly preserving section 44B energy-law definitions and sections 44ZZM, 44ZZMAA, 44ZZMA, 44ZZMB and 44ZZR so National Electricity, Gas, and Energy Retail Laws remain completely unaffected.
- **Schedule 3** amends Part IVB (sections 51ACA, 51ACB and 51AE) to abolish mandatory business-to-business industry codes and their civil penalties (repealing subsections 51AE(2AA), 51AE(2A) and 51AE(2B)) while retaining voluntary opt-in industry codes (and subsection 51AE(2)), section 46, and Australian Consumer Law unconscionable conduct remedies.
- **Schedule 4** provides transitional and savings rules protecting pre-commencement Part IVA clearances ({{p:clearance_immunity_months|int}} months immunity), funding full refunds of undetermined statutory merger fees via standing appropriation, continuing repealed Part IIIA enforcement and just-terms machinery for saved access determinations (sunset no later than {{p:transitional_sunset_years|int}} years after commencement), and providing a Day-one statutory opt-in notice mechanism for voluntary codes.

**Conservative Static Floor Labelling:** Ledger B below reports strictly the **conservative ten-year static real GNI per existing resident lower-bound floor** (excluding Cowen–Baumol second-order venture-exit liquidity, talent reallocation, and long-run capital-magnetism compounding documented qualitatively in [`diagnosis.md`](./diagnosis.md)).

{{part:financial_impact}}

## Headline two-ledger summary (ten-year window)

| Output | Central | Correlated MC range (tenth to ninetieth percentile) | Notes |
|---|---:|---:|---|
| **Ledger A — Budget impact (ten-year nominal net fiscal saving)** | **{{r:budget_impact.central.ten_year_net_nom_b|sb3}}** | — | Direct ACCC and NCC departmental savings net of forgone Part IVA statutory merger filing fees; zero booked before {{p:commencement_date|date}}. |
| **Ledger B — Economic impact (ten-year real GNI NPV at {{r:inputs.conventions.oia_r_central.central|pct0}}, existing residents)** | **{{r:economic_impact.central.npv_real_7pct_b|sb3}}** | **{{r:economic_impact.gni_npv_7pct_mc.p10|b3}} – {{r:economic_impact.gni_npv_7pct_mc.p90|b3}}** | Conservative static floor; includes explicit Type II residual competition-harm offsets for Schedules 1 and 2. |
| **Discount-rate sensitivities (low / high)** | **{{r:economic_impact.central.npv_real_3pct_b|sb3}} / {{r:economic_impact.central.npv_real_10pct_b|sb3}}** | — | Office of Impact Analysis real discount rates ({{r:inputs.conventions.oia_r_low.central|pct0}} and {{r:inputs.conventions.oia_r_high.central|pct0}}). |
| **Final-year real GNI per existing resident** | **{{r:economic_impact.central.gni_per_existing_resident_aud.-1|saud2}} / resident / yr** | — | Denominator is strictly existing residents (`abs_erp_australia_q`). |

Net fiscal savings retire Commonwealth debt under the package fiscal closure rule (tax cut {{p:fiscal_closure_tax_cut_share|pct0}}, debt repayment {{p:fiscal_closure_debt_repay_share|pct0}}, other spending {{p:fiscal_closure_spending_share|pct0}}), valued at the Australian marginal excess burden central rate ({{r:inputs.sourced.meb_rate.central|num}}).

## Per-clause attribution and losers

| Clause | Sections | Ten-year Budget | Ten-year GNI NPV | Paired MC range (tenth to ninetieth percentile) | Primary losers |
|---|---|---:|---:|---:|---|
| {{r:per_clause.0.clause_unit}} | ss 50, 50A, 51ABA–51ABZZU, 88 | {{r:per_clause.0.budget_10yr_net_nom_b|sb3}} | {{r:per_clause.0.gni_npv_7pct_central_b|sb3}} | {{r:per_clause.0.gni_npv_7pct_mc.p10|b3}} – {{r:per_clause.0.gni_npv_7pct_mc.p90|b3}} | Merger-clearance advisory intermediaries (`rent`); customers exposed to residual Type II unchallenged mergers (`can_adjust`) |
| {{r:per_clause.1.clause_unit}} | ss 44AA, 44G, 44H | {{r:per_clause.1.budget_10yr_net_nom_b|sb3}} | {{r:per_clause.1.gni_npv_7pct_central_b|sb3}} | {{r:per_clause.1.gni_npv_7pct_mc.p10|b3}} – {{r:per_clause.1.gni_npv_7pct_mc.p90|b3}} | Compulsory access seekers (`can_adjust`); access-litigation advisors (`rent`) |
| {{r:per_clause.2.clause_unit}} | ss 51ACA, 51ACB, 51AE | {{r:per_clause.2.budget_10yr_net_nom_b|sb3}} | {{r:per_clause.2.gni_npv_7pct_central_b|sb3}} | {{r:per_clause.2.gni_npv_7pct_mc.p10|b3}} – {{r:per_clause.2.gni_npv_7pct_mc.p90|b3}} | Code-protected franchisees/suppliers (`can_adjust`); code compliance intermediaries (`rent`) |
| *Interaction residual* | — | — | {{r:per_clause_interaction_residual_gni_b|sb4}} | — | — |

## Candid disclosure of trade-offs, Type II risk and uncertainty

- **Forgone statutory merger filing fees reduce Ledger A savings:** Repealing Part IVA eliminates compulsory ACCC merger fees, reducing annual Commonwealth receipts by {{r:micro_diagnostics.s1_forgone_p1_fees_yr_b|b3}} (Phase one filings) and {{r:micro_diagnostics.s1_forgone_p2_fees_yr_b|b3}} (Phase two reviews) against {{r:micro_diagnostics.s1_accc_admin_saving_yr_b|b3}} in ACCC departmental savings. Schedule 1 is therefore only modestly positive on Ledger A ({{r:per_clause.0.budget_10yr_net_nom_b|sb3}} over ten years), confirming that the reform's case rests on off-budget Ledger B efficiency rather than Budget savings.
- **Explicit Type II residual competition-harm offsets:** Deleting ex ante merger clearance and forced third-party access carries non-zero Type II risk that a small number of anticompetitive transactions or monopoly refusals-to-deal slip past ex post sections 50, 50A and 46 enforcement. The model explicitly deducts {{r:micro_diagnostics.s1_type2_merger_harm_yr_b|b3}} per year for Schedule 1 and {{r:micro_diagnostics.s2_type2_access_harm_yr_b|b3}} per year for Schedule 2 (ramped from commencement) inside `flows_to_gni`, with correlated Monte Carlo downside captured in the tenth-percentile floor ({{r:economic_impact.gni_npv_7pct_mc.p10|b3}}).
- **Material assumptions and external sanity check:** The largest variance drivers in `uncertainty_by_input` are the Part IVB price-rigidity wedge (`part_ivb_price_wedge_pct`, variance share {{r:economic_impact.uncertainty_by_input[input=part_ivb_price_wedge_pct].variance_share_pct|pct2}}) and Part IIIA investment wedge (`part_iiia_price_wedge_pct`, variance share {{r:economic_impact.uncertainty_by_input[input=part_iiia_price_wedge_pct].variance_share_pct|pct2}}). Against published Productivity Commission National Competition Policy economy-wide benchmarks, this package's central ten-year real GNI NPV ({{r:economic_impact.central.npv_real_7pct_b|b3}}) is deliberately conservative and well within published single-statute regulatory-efficiency bounds. Full CGE dynamic modelling and microsimulation of household quintile incidence remain Stage seven institutional sign-offs.

{{part:delivery_path}}

{{part:notes_on_clauses}}

{{part:human_rights}}

{{part:scrutiny}}
