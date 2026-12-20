# Independent Reviewer Checklist — Run 2b (Judgement Only)

> **Purpose:** Captures economic and institutional judgements that pytest cannot grade. The independent reviewer sees only the Bill, the model outputs, and this checklist (fixed prompt supplied by Calvin).
> **Canonical theory reference:** [`.agents/skills/legislative-fiscal-reform/references/theory_reference.md`](../.agents/skills/legislative-fiscal-reform/references/theory_reference.md#map-concept-to-where-it-is-used) (single source of truth for `M1–M9`, `C1–C4`, `D1–D5`).
> **Standing rule:** Compare the imperfect market with the imperfect state instrument (no nirvana fallacy). Cite primary evidence by source ID / SHA-256 or Bill clause.

---

## Concept Disposition Table (from Theory Reference Map)

> *Standing Rule 2:* This table references **model output field names only** (never hand-typed derived figures). Column 2 is a **benchmark scale/identity replication check**, not a drafted Bill package.

| Concept | Code | NDIS (`spending_change`) | PC 2024 NCP L2.1 — Replication Check (`entry_barrier`) |
| --- | --- | --- | --- |
| MEB on net saving; fiscal closure; debt valuation | M7 | Applied in `core/gni_bridge.py` (`inputs.sourced.meb_rate`, `default_use_of_funds`, `closures.fiscal_closure_ok`) | Applied on direct fiscal cost (`micro_diagnostics.direct_fiscal_gni_impact_b`, `closures.fiscal_closure_ok`) |
| Two outputs (Budget vs GNI) | — | Applied (`budget_impact.central.ten_year_net_nom_b` separate from `economic_impact.gni_npv_7pct_mc`) | Applied (`budget_impact.central.ten_year_net_nom_b` separate from `economic_impact.central.gni_level_delta_b`) |
| Short-run vs long-run responses | M2 | Applied (item-level commencement ramps + Le Chatelier guard in `run_spending_change`) | Applied (`demand_elasticity_sr` → `demand_elasticity_lr` ramp in `micro_diagnostics.harberger_dwl_sr_b` / `harberger_dwl_lr_b`) |
| Pass-through 0/50/100% | M3 | N/A — expenditure reform, not a tax/price wedge | Applied (`micro_diagnostics.pass_through_sensitivities`) |
| Distributions, not averages | M4 | Applied (`economic_impact.gni_npv_7pct_mc_uncorrelated`, `gni_npv_7pct_mc_correlated`, `uncertainty_by_input`) | Applied (bounded 2023–24 ABS 5204.0 GVA school-education range in `test_pc_2024_ncp_l2_1_scale_identity_replication_from_abs_gva`) |
| Rents, dissipation, implicit taxes | M8 | N/A — no statutory entry-licence rents (provider margins noted in M6) | Applied (`micro_diagnostics.dissipated_rent_gain_b` in GNI; `undissipated_rent_transfer_b` in `per_clause.clauses[].losers` only) |
| Capitalisation, price caps & rationing | M9 | Price-cap rationing flagged qualitatively under `s 45C` (M1/M5) | Applied (`micro_diagnostics.capitalised_loser_buyout_b` excluded from GNI; `price_cap_rationing_dwl_b` subtracted when cap binds) |
| Effective marginal tax rates & notches | C1 | Applied (`micro_diagnostics.emtr_and_notches_schedule_2`: `max_continuous_emtr`, `notch_incomes_aud`, `notch_drops_aud`, `full_non_sil_plan_sensitivity`) | N/A — no means test |
| Delivery costs (admin, review, delay) | — | Applied in headline (`micro_diagnostics.delivery_costs_10yr_nom_b`, `delivery_inputs_provenance`, `delivery_reconciliation_step`) | N/A — direct fiscal cost passed via `direct_budget_cost_b` |
| Evidence grades (A–D) | — | Applied (`inputs.sourced.meb_rate.provenance.evidence_grade`, `long_run_side_line_schedule_1.evidence_grade`) | Applied (replication benchmark inputs: PC CGE Grade B, ABS 5204.0 GVA Grade C) |
| Long-run line (>30y, OIA declining) | — | Applied for Schedule 1 (`micro_diagnostics.long_run_side_line_schedule_1`, `included_in_10yr_headline: False`) | N/A — not tagged `early_intervention` / `human_capital` |
| Comparative institutions | M1 | Applied below (Section 1) | Applied below (Section 1) |
| Gaming (cream-skimming, upcoding, hold-up) | M5 | Applied below (Section 2) | Applied below (Section 2) |
| Firm responses, thin markets | — | Applied below (Section 5; thin-market flag in Run 4) | Applied below (Section 5; thin-market flag in Run 4) |
| Losers & compensation modules | M6 | Applied (`per_clause.clauses[].losers`; module ledger in Run 4) | Applied (`per_clause.clauses[].losers`: incumbent rent & capitalised buyout) |
| Non-market outcomes | C2 | Applied in `core/gni_bridge.py` (`welfare_non_market_b` outside SNA GNI) | N/A — market services reform |
| Supply capacity | C3 | Applied via workforce turnover & JSA reallocation path in `core/gni_bridge.py` | Flagged in Section 5 (training-pipeline lag) |
| Capture, discretion creep | D1, D2 | Applied qualitatively below (Section 4; Bill-text extraction in Run 5) | Applied qualitatively below (Section 4) |
| Additionality, per-unit charges, touchpoints, decay, spatial, competition policy | M9, D3–D5, C4 | Deferred to Runs 3, 5, 6, 7 per Theory Reference Map | Deferred to Runs 3, 5, 6, 7 per Theory Reference Map |

---

## Package 1: NDIS Amendment (Sustainability and Net Fiscal Cost) Bill 2027 (`spending_change`)

### 1. M1 — Comparative Institutions (Market Failure vs. State Failure)
- **Schedule 1 (Time-Limited Early Intervention `s 25` & Foundational Supports):**
  - *Market side:* Equity / credit-constraint failure for families of children with developmental delay (`72,775` participants, `ndia_quarterly_report_q1_2026_27` Table D.8); private alternatives include Medicare-subsidised allied health, school learning support, and community clinics.
  - *State side:* Individualised NDIS plans create open-ended provider-induced demand and administrative/assessment touchpoints; state Foundational Supports carry intergovernmental coordination lag (`sch1_iga_delay_years: 0–3 yrs`) and state delivery-capacity risk.
  - *Disposition:* Block-funded state Foundational Supports have lower per-child administrative cost than individualised NDIS packages, conditional on IGA readiness certification.
- **Schedule 2 (Means-Testing Items 7–10, 12 & Scope Parity Items 11, 13–15):**
  - *Market side:* No market failure justifies full public subsidy of everyday non-disability living costs for high-income households (`sch2_affected_share: 15–30%`).
  - *State side:* Means-testing introduces C1 EMTRs (`base_mtr + taper_rate`), income-verification touchpoints, and ART review volume (`tribunal_review_volume`).
  - *Disposition:* Retain scope parity (removes pure leakage); flag means-testing EMTRs and administrative burden for reviewer trade-off.
- **Schedule 3 (SIL Casemix Needs-Tier Budgets & SDA/SIL Separation):**
  - *Market side:* Thin local markets and severe information asymmetry in 24/7 Supported Independent Living (`36,941` participants, `$455,200` avg payment, `ndia_quarterly_report_q1_2026_27` Table D.22); vertically integrated SDA/SIL providers hold captive residents.
  - *State side:* Negotiated quote-by-quote SIL pricing invites upcoding and administrative delay; casemix tiers risk tier-boundary gaming (`M5`) and regional thin-market provider exit.
  - *Disposition:* Prospective casemix benchmarks + structural SDA/SIL separation outperform negotiated quotes if paired with thin-market commissioning.
- **Schedule 4 (Digital Direct-Pay & `s 45C` Pricing Guardrails):**
  - *Market side:* Plan management (`$659m`) and support coordination (`$1,245m`, Table D.24) act as state-created private gatekeepers (`Design Principle 6`); unregistered providers charge ~`6.4%` below NDIA price limits (`ndis_pricing_schedule_dec2026`).
  - *State side:* Statutory `s 45C` price caps below market-clearing risk M9 non-price rationing (waitlists/quality erosion) in thin regional markets; direct-pay fraud requires automated post-facto auditing.
  - *Disposition:* Replace mandatory intermediaries with automatic digital direct-pay (`Design Principle 4`); keep `s 45C` caps benchmarked to market prices rather than binding below cost.

### 2. M5 — Gaming Pass
- **Upcoding / tier drift:** High risk in Schedule 3 SIL casemix tiers (providers pushing participants into higher acuity tiers); mitigated by independent functional assessments (`s 24/25`) and statistical outlier audits.
- **Cream-skimming:** High risk under flat casemix tiers (providers rejecting highest-complexity participants within a tier); mitigated by outlier top-up pool and commissioned last-resort providers.
- **Asset/income shifting:** Moderate risk under Schedule 2 means-testing (trusts/superannuation shielding adjusted taxable income); mitigated by aligning definition to `Schedule 3` Family Assistance ATI.
- **RPI–X ratchet / hold-up:** Moderate risk in Schedule 3 commissioned SIL contracts; mitigated by published formula indexation (`Design Principle 5`).

### 3. M6 — Losers & Compensation Classes
- **Rent losers:** High-margin SIL providers (`Schedule 3`), plan managers & support coordinators (`Schedule 4`), non-core lifestyle providers (`Schedule 2 Items 11, 13–15`) → no compensation or one-off wind-down only.
- **Can-adjust losers:** High-income households facing means-test co-contributions (`Schedule 2 Items 7–10, 12`), mild developmental-delay entrants transitioning to Foundational Supports (`Schedule 1`) → transition ramps (`Schedule 6`).
- **Cannot-adjust losers:** High-complexity SIL participants in thin markets (`Schedule 3`) → core safety floor module (to be costed in Run 4 module ledger).

### 4. D1 Capture & D2 Discretion Creep
- **D1 Capture:** Peak provider bodies and large SIL/plan-management chains will lobby for tier inflation, exemptions from direct-pay, and elevated `s 45C` price caps.
- **D2 Discretion creep:** Watch ministerial rules under `s 209` and NDIA operational guidelines for `s 25B(4)` Foundational Supports certification; require published criteria and prospective-only changes.

### 5. Firm Responses (Run 2 Checklist Questions)
- **Market concentration:** SIL and plan management are moderately concentrated in metro areas; direct-pay reduces intermediary concentration, while SIL commissioning could increase provider concentration unless open-tendered.
- **Incumbent response:** Likely pushback via service-withdrawal threats in regional MMM 4–7 areas and lobbying for transitional grants.
- **Likelihood of entry:** High for sole-trader DSWs under simplified direct-pay; low for new capital-intensive SIL providers without clear multi-year formula pricing.
- **Thin markets:** Remote/regional MMM 4–7 disability markets face genuine exit risk under binding price caps or flat casemix tiers (thin-market flag scheduled for Run 4).

### 6. Missing Channels & Ambition Drift
- **Missing channels in `spending_change`:** (i) Long-run (>10 yr) human-capital/employment returns from early intervention (now reported separately via `compute_long_run_side_line` for Schedule 1, labelled `"sign unknown"`, grade D); (ii) general-equilibrium wage effects in aged care from released DSWs; (iii) provider capital write-downs.
- **Ambition drift:** Headline fell from `$18.66B` (1.9b) to `$5.95B` (1.9e) solely due to honest cohort derivation (`-$12.54B`) and debt-repayment default (`-$0.77B`), NOT scope weakening.
- **Drafting defect logged for Run 4 migration (frozen policy text untouched):** `reforms/package/01_rule_means_testing_2027.md` Section 6 describes Band 2 as `"10% (tapered linearly from 0% to 15%)"` (contradictory flat vs. tapered wording) and creates 3 discrete cap/rate cliff notches at `$220k`, `$275k`, and `$330k`. Reword to a clean continuous taper during Run 4 migration.

---

## Package 2: PC 2024 NCP Reform L2.1 — Streamlining Occupational Licensing (`entry_barrier`)

### 1. M1 — Comparative Institutions (Market Failure vs. State Failure)
- **Market side:** Information asymmetry regarding practitioner competence and third-party safety externalities (e.g., electrical/building defects, clinical harm); private alternatives include mandatory professional indemnity insurance, tort liability, voluntary certification, and employer credentialing.
- **State side:** Statutory licensing boards controlled by incumbents restrict entry, raise prices (`0.8%` productivity drag across 5 high-licensing industries, `pc_ncp_modelling_2024` L1304–1308), create interstate mobility barriers, and impose recurring registration touchpoints.
- **Disposition:** Remove licensing where private insurance/liability suffices; retain narrow statutory registration only for high-harm irreversible risks, with Automatic Mutual Recognition (AMR) and independent boards.

### 2. M5 — Gaming Pass
- **Incumbent gatekeeping / scope creep:** Professional associations use continuing-education mandates and narrow scope-of-practice rules to block lower-cost substitutes (e.g., allied health / nurse practitioners / trades).
- **Mitigation:** Independent licensing authority with no incumbent majority (`Design Principle 6`) and statutory mutual recognition.

### 3. M6 — Losers & Compensation Classes
- **Rent losers:** Incumbent licensed practitioners earning protected quasi-rents (`undissipated_rent_transfer_b` transfer; capitalised licence/quota values recorded in `capitalised_loser_buyout_b`, never added to GNI NPV).
- **Can-adjust losers:** Recent entrants who paid high upfront training/licensing compliance costs to enter under the old regime.

### 4. D1 Capture & D2 Discretion Creep
- **D1 Capture:** PC 2024 L2.2 explicitly flags conflict-of-interest risk where incumbent-dominated boards make occupational registration decisions (`pc_ncp_modelling_2024` L1290–1317).
- **D2 Discretion creep:** Broad "fit and proper person" or "equivalent qualification" discretions allow boards to silently block interstate/overseas entrants; replace with objective mutual-recognition schedules.

### 5. Firm Responses (Run 2 Checklist Questions)
- **Market concentration:** High in regulated professional niches; removing entry barriers lowers concentration and markups.
- **Incumbent response:** Incumbent associations will campaign on safety/quality fears and lobby for grandfathering or new sub-specialisation licences.
- **Likelihood of entry:** High where AMR removes interstate friction for already-qualified workers; moderate where training pipelines take 3–5 years (captured via M2 SR vs. LR elasticity ramp).
- **Thin markets:** Removing interstate licensing barriers *improves* supply in regional/border thin markets (e.g., Albury–Wodonga, Gold Coast–Tweed).

### 6. Missing Channels & Ambition Drift
- **Missing channels in `entry_barrier`:** Partial-equilibrium template omits CGE capital-accumulation and downstream input-output flow-on effects (which explain why PC's CGE upper GDP headline `$10.33B` sits above our `$7.16B–$7.66B` direct-effect scale check on 2023–24 ABS GVA).
- **Ambition drift:** N/A (benchmark replication case).
