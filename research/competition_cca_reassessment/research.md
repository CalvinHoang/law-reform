# Research record — Competition and Consumer Act 2010 (Reassessment of `e4a8fc4` benchmark, as of 2026-12-25)

> **Status:** `research_only` (`preferred_option: unresolved`). The historical `$3.91 billion` 10-year real GNI NPV at 7% in [`research/competition_cca/results.json`](../competition_cca/results.json) is a **conditional scenario where five unsupported assumptions account for 90.0% of the share of squared sensitivity swings**, not an established lower bound or verified forecast. A revised package total is withheld pending empirical identification.

---

## Plan fixed before selecting estimates

- **Owner, date, code revision, data vintage and jurisdiction:** Reassessment run 2026-12-25 on `engine/research-claims` (baseline benchmark frozen at `e4a8fc4` / `6c47bc3`); Commonwealth jurisdiction (*Competition and Consumer Act 2010* (Cth), Compilation `C2026C00486`).
- **Decision and binding constraint:** Whether to `keep`, `narrow`, `repeal`, `whole_scheme_redesign`, or pursue an `administrative` alternative across three CCA regimes: (1) Part IVA mandatory suspensory merger control (`F2025L00753`), (2) Part IIIA National Access Regime, and (3) Part IVB mandatory B2B industry codes (`F2024L01651` and related codes). State access regimes and ex post s 50 / s 46 / contract law remain outside these three Parts.
- **Effect sought:** 10-year real GNI per existing resident (NPV at 7%, AUD billions), Budget impact (nominal 10-year net), real GDP/productivity, and distributional incidence vs. current enacted law as of 2026-12-25.
- **Baseline:** Enacted CCA 2010 including commenced Part IVA mandatory merger control (1 Jan 2026), Part IIIA, and Part IVB mandatory codes; 2026-27 Budget Paper No. 4 ACCC (`$358.27m/yr`) and NCC (`$3.25m/yr`) appropriations held fixed.
- **Primary outcome, competing objectives and affected groups:** Primary ranking metric is GNI per existing resident; competing outcomes tracked separately include Budget, real GDP, labour/multifactor productivity, persistent growth, consumer competition protection, and small-supplier/franchisee incidence.
- **Search scope and stopping rule:** Audited all 13 sourced inputs and all 34 assumption entries in `research/competition_cca/results.json` against `sources/manifest.json` (ABS 5204 Table 5, Budget Paper No. 4, `F2025L00753` ES, `F2024L01651` ES, PC National Access Regime 2013, OIA RBM 2026) without substituting unhashed external figures.
- **Dated departures from plan:** None.

---

## Reassessment of all 34 entries in `results.json` → `inputs.assumptions`

Every assumption in [`research/competition_cca/results.json`](../competition_cca/results.json) is mapped below to its schedule, OAT swing and **share of squared sensitivity swings** (normalised squared OAT swings—not a Monte Carlo variance decomposition), `evidence_class`, `permitted_result`, and role in harms/correlations/timing.

| # | Input ID | Band `[low, cen, high]` | Schedule(s) | OAT swing / squared sensitivity share | `evidence_class` | Permitted result | Notes on harms, timing, correlations & next evidence |
|---:|---|---|---|---|---|---|---|
| 1 | `real_borrowing_rate` | `[0.015, 0.02, 0.03]` | All (debt closure) | — (macro closure) | `structural` | `conditional_model` | Long-run CGS real yield band; cross-check against current AOFM/PBO medium-term assumptions. |
| 2 | `offshore_debt_share` | `[0.45, 0.52, 0.60]` | All (debt closure) | — (macro closure) | `measured` (unhashed) | `conditional_model` | Should be replaced by hashed AOFM/ABS 5302 non-resident CGS share (`get()`). |
| 3 | `debt_deferral_years` | `[5, 10, 15]` | All (debt closure) | — (macro closure) | `structural` | `conditional_model` | Fiscal closure timing convention; test sensitivity across 5–15 yr deferral. |
| 4 | `annual_notified_mergers` | `[300, 400, 550]` | S1 (Part IVA) | `$0.070B` / `0.0%` | `unsupported` | `conditional_model` | Pre-commencement guess; replace with actual 2026-27 ACCC Public Mergers Register count. |
| 5 | `phase2_merger_count` | `[6, 12, 20]` | S1 (Part IVA) | `$0.022B` / `0.0%` | `unsupported` | `conditional_model` | Pre-commencement guess; replace with observed Phase 2 escalations. |
| 6 | `merger_hours_before` | `[450, 750, 1200]` | S1 (Part IVA) | `$0.167B` / `0.2%` | `unsupported` | `conditional_model` | Unverified compliance hours/deal; survey/RIS audit required. |
| 7 | `merger_hours_after` | `[40, 80, 150]` | S1 (Part IVA) | `$0.025B` / `0.0%` | `unsupported` | `conditional_model` | Counterfactual voluntary self-assessment hours unverified. |
| 8 | `merger_touchpoints_before` | `[2.5, 3.5, 5.0]` | S1 (Part IVA) | `$0.000B` / `0.0%` | `descriptive` | `qualitative_or_unresolved` | Diagnostic D3 touchpoint count only (does not enter GNI). |
| 9 | `merger_touchpoints_after` | `[0.1, 0.25, 0.5]` | S1 (Part IVA) | `$0.000B` / `0.0%` | `descriptive` | `qualitative_or_unresolved` | Diagnostic D3 touchpoint count only. |
| 10 | `accc_merger_admin_share` | `[0.08, 0.12, 0.16]` | S1 (Part IVA) | `$0.047B` / `0.0%` | `unsupported` | `conditional_model` | Share of `$358.3m` ACCC budget not verified from ACCC annual report / PBS program splits. |
| 11 | `merger_delay_wedge_b` | `[0.08, 0.18, 0.35]` | S1 (Part IVA) | **`$1.406B` / `11.8%`** | `unsupported` | `qualitative_or_unresolved` | **Priority #3 driver.** No causal Australian estimate of suspensory delay loss; withhold from central GNI. |
| 12 | `type2_merger_harm_b` | `[0.02, 0.06, 0.14]` | S1 (Part IVA) | `$0.625B` / `2.3%` | `unsupported` | `qualitative_or_unresolved` | **Adverse channel.** Unverified Type II anticompetitive merger harm; prevents lower-bound claims. |
| 13 | `part_iiia_exposed_gva_share` | `[0.25, 0.40, 0.55]` | S2 (Part IIIA) | **`$1.309B` / `10.2%`** | `unsupported` | `qualitative_or_unresolved` | **Priority #4 driver.** Broad Transport GVA (`$134.59B`) not mapped to actual Part IIIA-eligible assets. |
| 14 | `part_iiia_price_wedge_pct` | `[0.003, 0.007, 0.012]` | S2 (Part IIIA) | **`$2.250B` / `30.1%`** | `unsupported` | `qualitative_or_unresolved` | **Priority #1 driver.** Assumed 0.70% regulatory wedge lacks econometric identification; withhold. |
| 15 | `part_iiia_elast_sr` | `[0.10, 0.20, 0.35]` | S2 (Part IIIA) | `$0.000B` / `0.0%` | `unsupported` | `conditional_model` | Short-run infrastructure demand elasticity unverified. |
| 16 | `part_iiia_elast_lr` | `[0.35, 0.55, 0.85]` | S2 (Part IIIA) | `$0.003B` / `0.0%` | `unsupported` | `conditional_model` | Long-run elasticity unverified (minor OAT swing because wedge dominates rectangle/triangle). |
| 17 | `part_iiia_rent_share` | `[0.15, 0.25, 0.40]` | S2 (Part IIIA) | `$0.221B` / `0.3%` | `unsupported` | `conditional_model` | Transfer vs. real resource split unverified. |
| 18 | `part_iiia_rent_dissipation` | `[0.35, 0.55, 0.72]` | S2 (Part IIIA) | `$0.182B` / `0.2%` | `unsupported` | `conditional_model` | Posner–Tullock dissipation share unverified. |
| 19 | `part_iiia_pass_through` | `[0.30, 0.50, 0.80]` | S2 (Part IIIA) | `$0.000B` / `0.0%` | `unsupported` | `conditional_model` | Pass-through diagnostic band (0/50/100% sensitivity). |
| 20 | `ncc_part_iiia_share` | `[0.55, 0.75, 0.90]` | S2 (Part IIIA) | `$0.002B` / `0.0%` | `unsupported` | `conditional_model` | Share of `$3.25m` NCC budget; verify from NCC Annual Report workload split. |
| 21 | `type2_access_harm_b` | `[0.03, 0.08, 0.18]` | S2 (Part IIIA) | `$0.781B` / `3.6%` | `unsupported` | `qualitative_or_unresolved` | **Adverse channel.** Unverified monopoly bottleneck refusal-of-access harm; prevents lower-bound claims. |
| 22 | `part_ivb_exposed_gva_share` | `[0.25, 0.35, 0.50]` | S3 (Part IVB) | **`$1.263B` / `9.5%`** | `unsupported` | `qualitative_or_unresolved` | **Priority #5 driver.** Retail+Ag GVA (`$184.38B`) not mapped code-by-code to regulated turnover. |
| 23 | `part_ivb_price_wedge_pct` | `[0.003, 0.0065, 0.011]` | S3 (Part IVB) | **`$2.182B` / `28.4%`** | `unsupported` | `qualitative_or_unresolved` | **Priority #2 driver.** Assumed 0.65% B2B code wedge lacks empirical support; withhold. |
| 24 | `part_ivb_elast_sr` | `[0.15, 0.25, 0.40]` | S3 (Part IVB) | `$0.000B` / `0.0%` | `unsupported` | `conditional_model` | Short-run retail/ag supply-chain elasticity unverified. |
| 25 | `part_ivb_elast_lr` | `[0.40, 0.60, 0.90]` | S3 (Part IVB) | `$0.003B` / `0.0%` | `unsupported` | `conditional_model` | Long-run elasticity unverified. |
| 26 | `part_ivb_rent_share` | `[0.20, 0.35, 0.50]` | S3 (Part IVB) | `$0.360B` / `0.8%` | `unsupported` | `conditional_model` | Critical distinction between bargaining transfer vs. resource cost is unverified. |
| 27 | `part_ivb_rent_dissipation` | `[0.25, 0.45, 0.65]` | S3 (Part IVB) | `$0.306B` / `0.6%` | `unsupported` | `conditional_model` | Lobbying/dispute dissipation share unverified. |
| 28 | `part_ivb_pass_through` | `[0.35, 0.55, 0.85]` | S3 (Part IVB) | `$0.000B` / `0.0%` | `unsupported` | `conditional_model` | Pass-through diagnostic band. |
| 29 | `accc_code_admin_share` | `[0.025, 0.04, 0.06]` | S3 (Part IVB) | `$0.017B` / `0.0%` | `unsupported` | `conditional_model` | Verify from ACCC program expenditure reports. |
| 30 | `unbooked_accc_code_admin_share` | `[0.70, 0.85, 0.95]` | S3 (Part IVB) | `$0.006B` / `0.0%` | `unsupported` | `conditional_model` | Additionality netting share for ACCC code administration. |
| 31 | `ramp_sr_share` | `[0.35, 0.50, 0.65]` | All (timing) | `$0.275B` / `0.4%` | `unsupported` | `conditional_model` | Year-1 transition ramp assumption. |
| 32 | `ramp_lr_share` | `[0.85, 0.95, 1.00]` | All (timing) | `$0.515B` / `1.6%` | `unsupported` | `conditional_model` | Long-run realisation share assumption. |
| 33 | `corr_wedges_iiia_ivb` | `[0.15, 0.35, 0.55]` | S2 & S3 (MC corr) | — (MC correlation) | `unsupported` | `conditional_model` | Assumed correlation widens MC band; conditional on synthetic wedge distributions. |
| 34 | `corr_type2_merger_access` | `[0.20, 0.40, 0.60]` | S1 & S2 (MC corr) | — (MC correlation) | `unsupported` | `conditional_model` | Assumed adverse-harm correlation; Part IVB adverse harm was omitted altogether. |

---

## Reconciliation of the original `$3.91 billion` ten-year real GNI NPV (7%)

| Schedule | Original benchmark GNI NPV7 | Original 10-yr Budget | What is actually verified (`measured`) | What is conditional / unresolved | Revised publishable GNI status |
|---|---:|---:|---|---|---|
| **Schedule 1 — Part IVA Mandatory Merger Control** | `+$0.789B` | `+$0.095B` | Statutory fee rates (`$56.8k` Phase 1, `$952k` Phase 2 from `F2025L00753`), ACCC total resourcing (`$358.3m/yr`), OIA wage (`$91.54/hr`). | Filing volumes, compliance hours, `$180m/yr` delay wedge (`11.8%` var), and `$60m/yr` Type II merger harm (`2.3%` var). | **Unresolved** (conditional scenario only; cannot claim lower bound). |
| **Schedule 2 — Part IIIA National Access Regime** | `+$1.333B` | `+$0.026B` | Broad ABS Transport GVA (`$134.59B/yr`), NCC total resourcing (`$3.25m/yr`). | Exposed asset share (`40%`, `10.2%` var), `0.70%` price wedge (`30.1%` var), rent split, and `$80m/yr` bottleneck access harm (`3.6%` var). | **Unresolved** (illustrative breakeven threshold: `0.06%` on full transport GVA / `0.14%` on 40% base if harm = `$80m/yr`). |
| **Schedule 3 — Part IVB Mandatory B2B Codes** | `+$1.788B` | `+$0.131B` | Broad ABS Retail (`$119.28B`) + Agriculture (`$65.10B`) GVA, ACCC total resourcing. | Exposed GVA share (`35%`, `9.5%` var), `0.65%` price wedge (`28.4%` var), transfer vs. resource split, and omitted supplier/franchisee hold-up harm. | **Unresolved** (conditional scenario only; adverse hold-up harm unmodelled). |
| **Combined total** | **`+$3.910B`** (`P10 $1.95B–P90 $6.17B`) | **`+$0.252B`** | Only unit fee schedules (`$56,800` Phase 1 / `$952,000` Phase 2), agency totals, and macro GVA denominators (`$0` verified net GNI total). | **90.0% share of squared sensitivity swings** comes from 5 unsupported assumptions (`part_iiia_price_wedge_pct`, `part_ivb_price_wedge_pct`, `merger_delay_wedge_b`, `part_iiia_exposed_gva_share`, `part_ivb_exposed_gva_share`). | **Revised total withheld (`research_only`).** |

---

## Compare options under one baseline (Parts IVA, IIIA, IVB)

| Option | Claim IDs & supported components | Protection, cost & losers | Unknowns & reversal condition | Decision & reason |
|---|---|---|---|---|
| **Keep** | `CCA_S1_FEES`, `CCA_S2_BASE` | Preserves mandatory merger screening, federal access backstop, and mandatory code protections; imposes compliance/delay costs on acquirers, asset owners, and large buyers/franchisors. | Unproven that mandatory notification or Part IIIA delivers net GNI gains over lighter alternatives. Reverses if observed delay/compliance costs clearly exceed incremental harm prevented. | **Unresolved** (no free pass for status quo). |
| **Narrow** | `CCA_S1_FEES` (higher thresholds / safe harbours; sunset review on codes; certify state access regimes) | Retains screening for high-concentration deals and core bottlenecks while cutting compliance on benign mid-market deals and low-risk codes. | Incremental delay reduction vs. missed borderline deals unmeasured. Reverses toward `repeal` if remaining regime still chills investment with negligible incremental deterrence, or toward `keep` if thresholds miss serial acquisitions. | **Unresolved** (strongest candidate if empirical harms are material). |
| **Repeal** | `CCA_S1_DELAY`, `CCA_S2_WEDGE`, `CCA_S2_BREAKEVEN`, `CCA_S3_WEDGE` | Eliminates mandatory merger delays, Part IIIA litigation/chill, and mandatory B2B code rigidity; exposes consumers/shippers/suppliers to unquantified Type II harm (`CCA_S1_HARM`, `CCA_S2_HARM`, `CCA_S3_HARM`). | Requires actual delay/wedge gains to exceed foregone competition/access/hold-up protection. Reverses if Type II harms exceed compliance + wedge savings. | **Unresolved** (historical `$3.91B` does not establish a floor). |
| **Whole-scheme redesign** | Cross-regime: court-first ex post s 50/s 46 enforcement + voluntary fast-track clearance + uniform contract unconscionability | Removes overlapping ex ante administrative gates while strengthening rapid judicial injunctions and damages. | Transition litigation risk and court capacity constraints unquantified. Reverses if judicial bottlenecks replicate administrative delay. | **Unresolved** (requires empirical comparison of court vs. ACCC timelines). |
| **Administrative alternative** | Statutory clock-tightening, automatic Phase 1 waiver classes, and ACCC/NCC reporting without repealing Parts | Lower reversal/transition risk and immediate touchpoint reduction within existing statutory powers. | Cannot eliminate statutory mandatory stay or Part IIIA declaration standing. Reverses if administrative streamlining fails to bind agency discretion. | **Unresolved** (feasible near-term test bed). |

---

## Outcome coverage

Use claim IDs in cells. Shared unresolved reasons are listed once below. Never use blank or zero for missing evidence.

| Metric | Keep | Narrow | Repeal | Redesign | Administrative |
|---|---|---|---|---|---|
| Budget | `CCA_S1_FEES` (partial) | `U1` | `CCA_S1_FEES` (partial) | `U1` | `U1` |
| Real GDP level | `CCA_S2_BASE` (envelope) | `U2` | `CCA_S1_DELAY`, `CCA_S2_WEDGE`, `CCA_S3_WEDGE` | `U2` | `U2` |
| GDP per capita | `U2` | `U2` | `U2` | `U2` | `U2` |
| Output per hour | `U2` | `U2` | `U2` | `U2` | `U2` |
| Multifactor productivity | `U2` | `U2` | `U2` | `U2` | `U2` |
| GNI per capita | `U2` | `U2` | `CCA_S1_DELAY`, `CCA_S2_WEDGE`, `CCA_S2_BREAKEVEN`, `CCA_S3_WEDGE` | `U2` | `U2` |
| Incumbent income | `U2` | `U2` | `U2` | `U2` | `U2` |
| Persistent growth | `CCA_GROWTH_WITHHELD` | `CCA_GROWTH_WITHHELD` | `CCA_GROWTH_WITHHELD` | `CCA_GROWTH_WITHHELD` | `CCA_GROWTH_WITHHELD` |
| Welfare | `CCA_S1_HARM`, `CCA_S2_HARM` | `U3` | `CCA_S1_HARM`, `CCA_S2_HARM` | `U3` | `U3` |
| Distribution | `CCA_S3_HARM` | `U3` | `CCA_S3_HARM` | `U3` | `U3` |

- **Shared reasons:**
  - `U1` (Budget across options): Agency program-level expenditure shares (`accc_merger_admin_share`, `ncc_part_iiia_share`, `accc_code_admin_share`) and annual Part IVA filing counts are unverified; next evidence needed: 2026-27 ACCC/NCC annual reports and merger register totals.
  - `U2` (GDP, productivity, GNI, incumbent income): Causal price wedges, exposed asset/turnover shares, and incremental merger delay costs are unquantified; next evidence needed: quasi-experimental post-2026 merger duration audit, facility-level Part IIIA asset inventory, and code-by-code compliance/pass-through evaluation.
  - `U3` (Welfare & distribution): Type II foregone competition/access/hold-up harms are unquantified; next evidence needed: retrospective merger price/entry studies, rail/port access dispute records, and supplier/franchisee hold-up data.

---

## Decision and independent checks

- **Preferred action:** `unresolved` (`assessment_status: research_only`). Do **not** scaffold `packages/competition_cca/` or publish to the citizen website until priority empirical gaps (`CCA_S1_DELAY`, `CCA_S2_WEDGE`, `CCA_S3_WEDGE`, and adverse channels) are resolved.
- **Reproducibility check:** `python research/competition_cca/model.py --check` verifies the historical `$3.91B` scenario reproduces bit-for-bit from `sources/manifest.json` without claiming empirical validity. `check_research_assessment(Path("research/competition_cca_reassessment"))` validates `claims.json` mechanically.
- **Independence note:** This reassessment is an automated audit against the frozen `e4a8fc4` benchmark and shared `sources/manifest.json`; independent human/blind economic review is required before promoting any successor into `packages/`.
- **Release status:** `research_only` — strongest supportable headline is that **five unsupported assumptions account for 90.0% of the share of squared sensitivity swings** in the historical `$3.91B` CCA benchmark, leaving the net GNI ranking across `keep`, `narrow`, `repeal`, and `redesign` unresolved pending empirical data.
