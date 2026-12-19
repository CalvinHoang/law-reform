# Explanatory Memorandum — Migration Amendment (Productivity, Fiscal Sustainability and Housing Alignment) Bill 2027

*(Circulated by authority of the Minister for Immigration and Citizenship — Exposure Draft)*

---

## 1  Abbreviations

| Abbreviation | Meaning |
|---|---|
| ABS | Australian Bureau of Statistics |
| AGA | Australian Government Actuary |
| AGS | Australian Government Solicitor |
| AMSR | Annual Market Salary Rate |
| ART | Administrative Review Tribunal |
| ATO | Australian Taxation Office |
| AWOTE | Average Weekly Ordinary Time Earnings (full-time adult, ABS) |
| CRC | Convention on the Rights of the Child |
| CRPD | Convention on the Rights of Persons with Disabilities |
| CSIT / SSIT | Core Skills Income Threshold / Specialist Skills Income Threshold |
| ICCPR | International Covenant on Civil and Political Rights |
| ICESCR | International Covenant on Economic, Social and Cultural Rights |
| LMT | Labour Market Testing (`s 140GBA` of the *Migration Act 1958*) |
| MBS | Medicare Benefits Schedule |
| NDIS | National Disability Insurance Scheme |
| NOM | Net Overseas Migration (ABS 12/16-month rule) |
| OAIC | Office of the Australian Information Commissioner |
| PBO | Parliamentary Budget Office |
| STP | Single Touch Payroll (ATO) |

---

## 2  General Outline and Empirical Diagnosis

### Policy Problem (Verified Primary-Source Baseline)
Empirical analysis of SHA-256-verified ABS microdata releases (*Overseas Migration 2025–26*, `34070DO004_202526.xlsx`, released 18 December 2026; *Migrant Settlement Outcomes 2026*, `MSODC01_2026.xlsx`, released 22 September 2026) identifies four structural economic bottlenecks in Australia's migration framework:

1. **Wide Per-Capita Productivity Divergence Across Visa Streams (Verified ABS Data):** In 2023–24 (`MSODC01_2026` Table 3b & Table 3a, Australia), Permanent Skilled migrants recorded median personal income of **\$83,256** (`R060`, **+24.6%** above the Australian population median of **\$66,793** at `R096`), **92.1%** personal income receipt (`R048`), **1.7%** unemployment payment receipt (`R050`, **0.1%** within 5 years), **67.2%** MBS health-service utilisation within 5 years (`Table 5a R205` vs **85.7%** total population at `R1033`), and **15.4%** recent rental stress (`Table 6 R141` vs **30.4%** total population at `R717`). By contrast, Permanent Family migrants recorded median personal income of **\$58,572** overall (`R069`) and **\$47,781** within 5 years (**−28.5%** below the Australian median), while Permanent Humanitarian migrants recorded **\$46,729** overall (`R078`) and **\$30,492** within 5 years with **41.3%** initial unemployment payment receipt (`R140`) and **89.7%** initial MBS utilisation (`R619`).
2. **Low Skilled Share of Aggregate NOM (Verified ABS Data):** In 2025–26 (`34070DO004_202526` Table 4.1), total NOM was **301,480** (`571,360` arrivals minus `269,880` departures), following **429,160** in 2023–24 and **538,340** in 2022–23. Combined Skilled NOM (Permanent Skilled **35,080** + Temporary Skilled **35,720**) was only **70,800** (**23.5%** of total NOM). Meanwhile, non-skilled temporary streams—Students (**+106,230** net), Working Holiday (**+54,480** net), and Visitors staying 12/16 months (**+37,770** net)—generated **198,480** net arrivals (**65.8%** of total NOM).
3. **Metro Housing Congestion Concentration (Verified ABS Data):** In 2025–26 (`34070DO004_202526` Tables 4.2–4.3), New South Wales (**80,100**) and Victoria (**79,090**) absorbed **159,190** of Australia's **301,480** NOM (**52.8%**), intensifying metropolitan housing and infrastructure congestion while regional thin markets faced persistent healthcare and construction shortages.
4. **Binding Statutory Constraints:** Under Part 2 Division 3A of the *Migration Act 1958* (`C2026C00522`), mandatory 4-week Labour Market Testing (`s 140GBA(6AB)`) and rigid occupation lists delay high-wage employer-sponsored visas; `Schedule 6D` (as replaced from 1 July 2027 by `F2026L01742`) omits verified earnings points; `s 85` lacks a statutory housing-capacity scaling trigger; and non-humanitarian parent visas lack an actuarially priced health/welfare fiscal contribution option.

### Microeconomic Instrument-Selection Rationale
In accordance with canonical public-economics principles:
- **Price-Led Selection over Command-and-Control Checklists (Weitzman 1974):** Schedule 1 replaces mandatory LMT advertising (`s 140GBA`) and bureaucratic occupation-list vetting for high-wage roles (≥ 1.25× AWOTE) with a market-clearing wage-tier fast-track (`s 140GBAA`) and a 14-day statutory processing target.
- **Primary Principles vs. Disallowable Parameters (Kaplow 1992):** Durable rights, exemptions, privacy offences, ART review, and governance triggers sit in the Primary Bill; adjustable AWOTE multipliers, smooth earnings-points tables, housing-capacity ratios, and actuarial bond schedules sit in disallowable Companion Regulations.
- **Objective Non-Gameable Verification (Holmstrom-Milgrom):** Schedule 1 (`s 140GBAB`) verifies salary and regional work compliance via ATO Single Touch Payroll (STP) records rather than employer self-attestations, backed by civil penalties for sham salary clawbacks.
- **Smooth Graduated Schedules Without Binary Cliffs (Herd-Moynihan; Ayres-Braithwaite):** Earnings points (`Part 6D.11`), housing-capacity allocation (`reg 2.39A`), and age-graduated actuarial contributions (`reg 2.75B`) all use continuous linear or proportional scaling rather than binary cliffs, with automated notice-and-cure before civil penalties.

---

## 3  Financial Impact Statement (Illustrative Parametric Scenario Ranges)

> **Methodology & Provenance Notice:** All forward fiscal and per-capita GDP figures below are **illustrative parametric scenario estimates** computed deterministically by `scripts/scenario_model.py` (`data/scenario_results.json`) over the identical **10-year calendar window (FY2027–28 to FY2036–37)** with coded commencement phase-in ramps (`RAMP_THEORETICAL` reaching 1.00 by Year 3; `RAMP_REALISTIC` applying a 15% friction haircut for tribunal, grandfathering, and compliance lags). They are **not** official Parliamentary Budget Office (PBO) or Treasury FIONA microdata costings (Treasury's FIONA working paper `p2021-220773` could not be ingested due to portal HTTP 404/WAF blocks, noted transparently in `sources/manifest.json`).

### 10-Year Scenario Comparison vs. Baseline S0 (Central Spillover, FY2027–28 to FY2036–37)

| Scenario | Steady-State NOM | Skilled Share | Net Fiscal / Migrant (AUD/yr) | 10-Yr Net Fiscal Gain vs S0 (Ceiling) | 10-Yr Net Fiscal Gain vs S0 (Realistic) | 10-Yr Per-Capita GDP Level vs S0 (Realistic) | 10-Yr Housing Congestion Relief (Realistic) |
|---|---:|---:|---:|---:|---:|---:|---:|
| S0: Baseline (Status Quo + 2026 Regs) | 265,000 | 27.2% | \$-6,999 | \$+0.00B | \$+0.00B | +0.00% | \$+0.00B |
| S1: Incremental Processing & Admin Tweaks (1.2x) | 267,000 | 30.7% | \$-5,785 | \$+2.90B | \$+2.37B | +0.50% | \$-0.24B |
| **S2: Wage-Tier Productivity Rebalance & Housing Trigger (This Package)** | **220,000** | **50.0%** | **\$10,102** | **\$+38.12B** | **\$+31.19B** | **+3.93%** | **\$+10.05B** |
| S3: Aggressive Volume Cut / Near-Zero NOM Shock (Spillover Breach) | 65,000 | 38.5% | \$-9,724 | \$+11.43B | \$+9.35B | +0.25% | \$+10.05B |
| S4: High-Volume Uncapped Surge (Housing Congestion Breach) | 390,000 | 35.9% | \$-17,236 | \$-45.51B | \$-37.23B | +1.15% | \$-49.45B |

### Sensitivity Band for Package Scenario S2 (Low / Central / High Spillover Coefficients)

| Spillover Regime | 10-Yr Net Fiscal Gain vs S0 (Ceiling) | 10-Yr Net Fiscal Gain vs S0 (Realistic) | Steady-State Net Fiscal / Migrant | 10-Yr Per-Capita GDP Level vs S0 (Realistic) |
|---|---:|---:|---:|---:|
| Low Spillover (0.70x) | \$+34.35B | \$+28.11B | \$10,251 | +3.87% |
| Central Spillover (1.00x) | \$+38.12B | \$+31.19B | \$10,102 | +3.93% |
| High Spillover (1.35x) | \$+42.52B | \$+34.79B | \$9,930 | +4.01% |

### Methodological Reconciliation: Baseline Whole-of-NOM Balance (\$-6,999/yr) vs. Treasury 2021 FIONA Lifetime Estimates
There is **no contradiction** between the S0 annualised whole-of-NOM net balance (`\$-6,999/migrant/yr`, where all incremental delta columns for S0 equal `0.00` by construction) and the Australian Treasury's 2021 FIONA working paper (`p2021-220773`), which projects a net-positive discounted lifetime fiscal impact for Australia's *permanent* migration program (especially the Skill stream):
1. **Cohort Scope (Whole-of-NOM vs. Permanent Program Only):** FIONA models the permanent intake. Inside `scenario_model.py`, a high-wage Skilled migrant (`\$148,000` baseline earnings) generates a strongly positive direct annual fiscal balance of **\$+31,855/yr** (consistent with FIONA). By contrast, S0 averages across the entire 265,000 NOM flow, of which 59.6% (158,000) are lower-earning non-skilled temporary arrivals (Students, WHM, Visitors) and only 27.2% are Skilled.
2. **Spillover Boundary Pricing:** Unlike FIONA's direct tax-less-recurrent-service accounting, S0 explicitly prices marginal **housing and urban infrastructure congestion costs** (`\$28,000` per excess migrant above the 225,000 net dwelling-completion capacity, amplified by 52.8% NSW+VIC concentration) and **annualised unfunded Medicare/welfare/NDIS tail exposure**.
3. **Time Horizon (Cross-Sectional Annual Flow vs. Discounted Lifetime NPV):** Upfront infrastructure and initial settlement costs hit immediately in an annualised cross-sectional balance, whereas FIONA discounts 30–40 years of compounding progressive tax receipts over a permanent migrant's remaining lifetime. Under S2 (rebalancing to 50.0% Skilled inside dwelling capacity), even this conservative cross-sectional whole-of-NOM metric flips to **\$+10,102/migrant/yr**.

**Deliberate Policy Trade-Offs (Stated Candidly):**
- Raising the Core Skilled earnings floor from CSIT (\$79,423 in 2026–27) to 1.00× AWOTE (\$104,000; \$93,600 regional) will exclude lower-wage hospitality, retail, and entry-level roles from employer-sponsored migration. This is a deliberate shift toward higher per-capita productivity, partially mitigated by the 10% regional differential (`reg 2.72AB`) and regional critical-infrastructure exemptions (`s 85A(3)(d)`).
- Linking non-skilled temporary visa grants to net dwelling completions (`s 85A`) will constrain fee-paying international student volume growth in metropolitan universities unless institutions expand purpose-built student accommodation (`reg 2.39A(2)`).

---

## 4  Regulation Impact, Consultation Protocol and Post-Implementation Monitoring

- **Consultation Protocol:** Prior to introduction, targeted 8-week exposure-draft consultation is required with State and Territory Treasuries, the National Housing Supply and Affordability Council, Universities Australia, regional employer bodies, trade unions, the OAIC (on STP data-matching under `s 140GBAB`), and the Australian Government Actuary (on `reg 2.75B` actuarial pricing).
- **Post-Implementation Monitoring:** Enacted directly in **Clause 4** of the Primary Bill (mandatory quarterly public monitoring dashboard within 45 days of quarter-end covering Tier-1 processing times, STP compliance, regional retention, housing-capacity benchmarks, and hospital/welfare spillover early warnings; plus a mandatory independent statutory review 3 years after commencement tabled in both Houses) and **section 85B** (Annual Migration Productivity and Spillover Statement prepared jointly with the Treasurer).

---

## 5  Senate Scrutiny of Bills and Constitutional Flags

### Delegation of Legislative Power & Disallowance
- Adjustable quantitative parameters (AWOTE thresholds, earnings-points ramp, housing-capacity scaling formula, actuarial bond schedule) are delegated to Regulations made under `s 504`, all of which are **disallowable legislative instruments** under section 42 of the *Legislation Act 2003* and subject to 10-year sunsetting. Companion Exposure Draft Regulations (`01_rule_*`, `02_rule_*`, `03_rule_*`) are published alongside this Bill so Parliament scrutinises all load-bearing parameters simultaneously.
- **ART Merits Review:** All adverse nomination refusals (`s 140GBAA`), adverse compliance determinations (`s 140GBAB`), and hardship waiver refusals (`s 140GBAC(4)–(5)`) are expressly prescribed as reviewable migration decisions under `s 338(9)` (`reg 4.02`).

### Constitutional Head-of-Power & AGS / Solicitor-General Sign-Off Flags
- **Primary Heads of Power:** Section 51(xix) (*naturalization and aliens*) and section 51(xxvii) (*immigration and emigration*) of the Constitution provide strong support for Schedules 1, 2, and 3 Part 1.
- **CRITICAL CONSTITUTIONAL RISK — Section 55 (Taxation Separation):** To the extent an actuarial health and welfare fiscal contribution under `s 140GBAC(3)(a)` exceeds strict administrative cost recovery, it may be characterised by the High Court as a **tax** rather than a fee for service. Under **section 55 of the Constitution**, laws imposing taxation shall deal *only* with the imposition of taxation. Accordingly, **Clause 2 (table item 5)** of this Bill makes Schedule 3 Part 2 strictly contingent upon the enactment of a separate companion taxing Act (*Migration (Actuarial Health and Welfare Fiscal Contribution) Imposition Act 2027*), and **formal Solicitor-General / AGS clearance** is flagged as a mandatory pre-introduction gate.
- **Chapter III (Judicial Power):** Civil penalties under `s 140GBAB(4)` are enforceable solely by a court of competent jurisdiction; administrative compliance determinations remain subject to ART merits review and Federal Court judicial review.

---

## 6  Statement of Compatibility with Human Rights

*Prepared in accordance with Part 3 of the Human Rights (Parliamentary Scrutiny) Act 2011.*

1. **Right to Privacy (ICCPR Article 17):** Section `140GBAB` authorises targeted ATO Single Touch Payroll (STP) disclosure to the Secretary. This limitation is lawful, necessary, and proportionate to prevent migrant worker underpayment and sham salary clawbacks, and is subject to binding statutory safeguards enacted in `s 140GBAB(2)–(3)`: strict purpose limitation, mandatory compliance with the Australian Privacy Principles, **mandatory destruction within 90 days** of clean verification records, OAIC auditability, and a criminal offence (2 years imprisonment / 120 penalty units) for unauthorised use or disclosure.
2. **Protection of the Family and Best Interests of the Child (ICCPR Articles 23 & 24; CRC Article 3):** Both the housing-capacity trigger (`s 85A(3)(b)`) and the actuarial fiscal contribution framework (`s 140GBAC(2)(b)`) **statutorily exempt** all spouses, de facto partners, and dependent children covered by `s 87`. Further, `reg 2.75C` mandates a compassionate hardship waiver where an applicant is the sole surviving carer of a minor Australian-citizen child, with full ART merits review (`s 140GBAC(5)`).
3. **Right to Social Security, Health, and Non-Discrimination (ICESCR Articles 9 & 12; CRPD):** Humanitarian and Protection visas are **statutorily exempted** from both `s 85A` (`s 85A(3)(a)`) and `s 140GBAC` (`s 140GBAC(2)(a)`), preserving Australia's *Refugees Convention* non-refoulement obligations and ensuring no disability-based or humanitarian discrimination. For non-humanitarian parent visas, the refundable fiscal bond option (`s 140GBAC(3)(b)`) replaces multi-decade opaque queues with transparent, actuarially priced access while protecting Medicare and NDIS fiscal sustainability.
4. **Conclusion:** The Bill is compatible with human rights because any limitations are reasonable, necessary, and proportionate to legitimate fiscal and housing-sustainability objectives, and are accompanied by binding statutory exemptions, privacy offences, and ART merits review.

---

## 7  Item-by-Item Notes on Clauses

- **Clauses 1–3:** Standard OPC short title, 3-column commencement table (with Proclamation and contingent Taxing-Act commencement for Schedule 3 Part 2), and Schedules clause.
- **Clause 4:** Standalone independent 3-year statutory review and mandatory quarterly monitoring dashboard.
- **Schedule 1 (Items 1–5):** Amends `s 140GB(2)(a)` and Note 1; inserts `s 140GBAA` (Tier-1 LMT exemption ≥ 1.25× AWOTE, 14-day target, Core 1.00× AWOTE floor, 10% regional discount, single-index AWOTE formula); inserts `s 140GBAB` (ATO STP verification, 90-day destruction, privacy offence, civil penalty for underpayment/clawback); wires `s 338(9)` ART review; inserts consequential `TAA 1953` Sch 1 `s 355-65(8)` disclosure item `[TO BE CONFIRMED AGAINST CURRENT COMPILATION]`.
- **Schedule 2 (Item 1):** Inserts `s 85A` (prospective smooth proportional housing-capacity trigger with mandatory exemptions for Protection/Humanitarian, `s 87` family, and Tier-1 skilled visas) and `s 85B` (Annual Migration Productivity and Spillover Statement).
- **Schedule 3 (Items 1–3):** Amends `s 93(1)` and inserts `s 93A` (statutory productivity principles & prohibition on binary earnings cliffs); inserts `s 140GBAC` (actuarial health/welfare contribution or refundable bond for non-humanitarian parent visas, with Protection/spouse/child exemptions and ART-reviewable hardship waiver).
- **Schedule 4 (Items 1–3):** Protects in-flight applications, existing approved nominations, active visas, pending ART reviews, and provides a 12-month transitional grace period for currently enrolled higher-education students.

---

## 8  Stage 7 — Honest Institutional Handoff Ledger

| Complete & Verified Locally (Exposure-Draft Ready) | External Institutional Sign-Offs Required Before a Live Floor Vote |
|---|---|
| 13 SHA-256-verified primary sources ingested and extracted (`sources/manifest.json`), including *Migration Act 1958* Compilation No. 173 (`C2026C00522`), *Migration Regulations 1994* Compilation No. 295 (`F2026C01333`), uncommenced `C2026A00110` and `F2026L01742`, ABS `34070DO001–DO004` (2025–26), ABS `MSODC01_2026`, and Home Affairs 2023–24 & 2024–25 reports. | **PBO / Treasury FIONA Microdata Costing:** Full lifetime microdata costing by Treasury (FIONA) and the Parliamentary Budget Office (PBO) to replace the illustrative parametric ranges in `scenario_model.py` (especially given Treasury `p2021-220773` portal 404/WAF inaccessibility). |
| Full-Act cross-reference and future-law collision audit completed (`scripts/audit_bill_collisions.py`, `data/collision_audit.json`) with 0 numbering collisions across all proposed sections and Regulations. | **Solicitor-General / AGS Constitutional Clearance:** Formal opinion on **s 55 of the Constitution** (confirming separate enactment of the companion *Migration (Actuarial Health and Welfare Fiscal Contribution) Imposition Bill 2027* for Schedule 3 Part 2) and confirmation of the exact next item number in *Taxation Administration Act 1953* Sch 1 `s 355-65(8)`. |
| Complete modular Exposure Draft Package drafted (Primary Bill + 3 Companion Regulations + Formal EM) with zero blank-cheque delegation, single-index AWOTE dimension check (`PASS`), and bi-directional EM ↔ Bill ↔ Rules sync verified programmatically (`scripts/validate_package.py`). | **AGA Actuarial Schedule, OAIC PIA & Intergovernmental Consultation:** Australian Government Actuary certification of `reg 2.75B` age-graduated rates, OAIC Privacy Impact Assessment on ATO STP matching (`s 140GBAB`), and National Cabinet / State-Territory consultation on `s 85A` housing targets and regional designations. |
