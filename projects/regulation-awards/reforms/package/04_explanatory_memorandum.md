# Explanatory Memorandum — Exposure Draft

**THE PARLIAMENT OF THE COMMONWEALTH OF AUSTRALIA**  
**HOUSE OF REPRESENTATIVES / SENATE**

## *Regulatory Efficiency and Workplace Productivity Legislation Amendment Bill 2026*

*(Circulated by authority of the Attorney-General and the Minister for Employment and Workplace Relations — Exposure Draft Package)*

---

## 1. Abbreviations

| Abbreviation | Meaning |
|---|---|
| ABS | Australian Bureau of Statistics |
| AGS | Australian Government Solicitor |
| ART | Administrative Review Tribunal |
| BOOT | Better Off Overall Test (Part 2-4, *Fair Work Act 2009*) |
| CPI | Consumer Price Index (ABS) |
| EBA | Enterprise Agreement (Collective Agreement) |
| FFA | Federation Funding Agreement |
| FRL | Federal Register of Legislation |
| FWA | *Fair Work Act 2009* (Cth) |
| FWC | Fair Work Commission |
| FWO | Fair Work Ombudsman |
| GVA | Gross Value Added (Chain Volume Measure) |
| LEOMR 2015 | *Legislation (Exemptions and Other Matters) Regulation 2015* (Cth) |
| MFP | Multifactor Productivity |
| NES | National Employment Standards |
| OPC | Office of Parliamentary Counsel |
| PC | Productivity Commission |
| PJCHR | Parliamentary Joint Committee on Human Rights |
| WHS | Work Health and Safety |
| WPI | Wage Price Index (ABS) |

---

## 2. General Outline & Empirical Diagnosis

### 2.1 Policy Objective & Verified Empirical Problem
This Bill amends the *Legislation Act 2003* (Cth) and the *Fair Work Act 2009* (Cth) to lift Australian services and public-sector labour productivity growth ($g$) by minimising regulatory and industrial-compliance overhead per productive hour worked, subject to an explicit, non-derogable statutory wage-floor and worker-safety boundary (zero reduction in real minimum take-home pay for low-wage workers).

All macro baselines cited in this Explanatory Memorandum are verified deterministically from **15 SHA-256-hashed official primary sources** (`sources/manifest.json`):
- **Compilation Freshness Verification (FRL Live API):** *Legislation Act 2003* Compilation No. 39 (`C2019C00084`, effective `2019-02-24`) was verified live against `api.prod.legislation.gov.au/v1/versions` as `isCurrent=true`, `isLatest=true`, `isInForce=true`, and `hasCommencedUnincorporatedAmendments=false`—confirming it is the current authoritative FRL compilation rather than a stale fetch.
- **Stagnant Labour Productivity (ABS 5206.0 Sep 2026 & ABS 5260.0.55.002 2024-25):** Australia's GDP per hour worked (seasonally adjusted) recorded a 5-year CAGR of **-0.506%/yr** (Sep 2021 to Sep 2026) and a 10-year CAGR of **+0.230%/yr** (Sep 2016 to Sep 2026). Across the 16 market-sector industries (quality-adjusted hours basis), labour productivity grew at **-0.32%/yr** over 5 years and **+0.01%/yr** over 10 years.
- **Services & Public-Sector Economic Weight (ABS 5206.0 Sep 2026):** Annualised real GDP is **\$2,866.95 billion** (CVM, 4 quarters to Sep 2026). Services industries (ANZSIC Divisions G–S) generate **\$1,576.94 billion** (**65.00%** of total GVA), and Non-Market Public & Care Services (Divisions O Public Administration, P Education, and Q Health Care & Social Assistance) alone generate **\$538.80 billion** (**22.21%** of total GVA).
- **Industrial-Framework Coverage & Low-Wage Floor (ABS 6306.0 May 2025):** Of 13.16 million Australian employees, **2,994.5 thousand (22.75%)** are paid strictly under a Modern Award (average weekly total cash earnings **\$922.20**), and **4,560.8 thousand (34.65%)** are covered by Collective/Enterprise Agreements benchmarked against Modern Awards—meaning **57.40%** of the workforce is directly governed by the Modern Award and EBA compliance architecture.
- **Unreviewed Subordinate Regulatory Stock (FRL Live API & LEOMR 2015 `F2026C01317`):** There are **24,206** in-force Commonwealth legislative instruments (alongside **4,802** in-force Acts). Under *LEOMR 2015*, **7** broad classes (`s 11`) and **106** particular/Act-wide table items (`s 12`) are permanently exempt from 10-year sunsetting under Part 4 of Chapter 3 of the *Legislation Act 2003* (in addition to **4** classes and **30** items exempt from disallowance under `ss 9–10`).

### 2.2 Microeconomic Instrument-Selection Architecture (Stage 3.5 Gate)
The legislative design reflects canonical public and regulatory economics principles:
1. **Computable Outcome-Based Floors over Prescriptive Input Rules (Weitzman 1974):** Schedule 1 (`s 15JA(2)(b)`) requires high-impact rule-makers to test whether outcome-based/performance-based standards can replace prescriptive input rules, and Schedule 2 (`s 160A(1)(b)`, `s 535A`) replaces ambiguous overlapping award-interpretation text with clean, computable minimum wage and entitlement floors.
2. **Rules vs. Standards Separation (Kaplow 1992):** Durable statutory principles, sunsetting architecture, wage-floor boundaries (`s 134A`), and ART review rights (`s 682A(6)`) are enacted in the Primary Bill; operational review tranches, monetary thresholds, test-vector tolerances, and statutory interest rates sit in disallowable Companion Regulations/Rules (`01_rule_...` and `02_rule_...`).
3. **Anti-Goodhart & Anti-Quality-Shading Safeguards (Holmstrom-Milgrom; Hart-Shleifer-Vishny):** Rather than relying on self-reported compliance paperwork, the Payroll Engine Certification Scheme (`s 682A`) enforces **100.00% deterministic pass rates** against synthetic FWC test vectors (`02_rule_...` r 5), pairs civil-penalty safe-harbour (`s 557D`) with mandatory **100% full worker restitution + statutory interest (RBA Cash Rate + 4.00 pp) within 28 days**, and includes an anti-splitting rule (`s 15JA(2A)`) preventing agencies from fragmenting high-impact regulations below the reporting threshold.
4. **Responsive Regulation Without Binary Cliffs (Herd-Moynihan; Ayres-Braithwaite):** Failure to lodge a digital compliance statement triggers parliamentary committee notification rather than an invalidation cliff (`s 15JA(4)`), and `s 557D` creates a clear responsive enforcement pyramid (good-faith certified calculation + 28-day full restitution → compliance notice under `s 716` → full civil penalties for reckless or serious contraventions under `s 557A`) without high-burden discretionary exception panels.

---

## 3. Financial & Productivity Impact Statement (Parametric Scenario Ranges)

> **Provenance & Accounting-Identity Notice:** Empirical base aggregates above are **verified primary statistics**. The compliance-overhead drag $\theta_0$, dynamic TFP elasticities, and spillover drag coefficients below are **illustrative parametric scenario estimates** computed deterministically by `scripts/scenario_model.py` (`data/scenario_results.json`, V2) over a single same-window 10-year ramped calendar (**FY2026-27 to FY2035-36**). To prevent double-counting compliance cost savings and GVA lift, total gross economic benefit is computed as a single production-function measure $\Delta Y_t = Y_t^{\text{ref}} - Y_t^{\text{base}}$, where $Y_t = (1 - \theta_t) Y_t^{\text{pot}}$. Static compliance-hour reallocation ($(\theta_0 - \theta_t) Y_t^{\text{pot,base}}$) and orthogonal incremental dynamic TFP lift ($(1 - \theta_t)(Y_t^{\text{pot,ref}} - Y_t^{\text{pot,base}})$) are reported strictly as non-overlapping memo decompositions summing identically to $\Delta Y_t$. Status Quo (`S0_baseline`) is programmatically asserted equal to **\$0.0B** across all incremental columns.

### 3.1 Same-Window 10-Year Scenario Frontier (FY2026-27 to FY2035-36)

| Scenario | Effective Compliance Reduction | 10-Yr Avg Services $g$ Lift | Wage-Floor Boundary | 10-Yr Gross Real GVA Lift (Static / Dynamic Memo) | 10-Yr Net Benefit (Central Spillover) | 10-Yr Net Benefit (High Spillover) | 10-Yr Cth Fiscal Impact (Central) |
|---|---:|---:|---|---:|---:|---:|---:|
| S0: Status Quo Baseline (No Reform) | 0.0% | +0.00 pp/yr | Preserved (0.0%) | \$0.0B (\$0.0B / \$0.0B) | \$0.0B | \$0.0B | \$0.0B |
| S1: Incremental Administrative Tweaks (1.2x) | 5.5% | +0.03 pp/yr | Preserved (0.0%) | \$36.1B (\$25.3B / \$10.8B) | \$34.1B | \$33.0B | \$12.3B |
| S2A: Exposure Draft Package — Theoretical Ceiling (Targeted Statutory + RegTech) | 42.2% | +0.25 pp/yr | Preserved (0.0%) | \$283.4B (\$193.2B / \$90.2B) | \$260.1B | \$246.5B | \$93.0B |
| S2B: Exposure Draft Package — Friction-Adjusted Realistic (Recommended Floor Target) | 28.7% | +0.17 pp/yr | Preserved (0.0%) | \$192.4B (\$131.4B / \$61.0B) | \$168.7B | \$154.8B | \$60.2B |
| S3: Full Rules-as-Code + Real-Time STP/Award API Frontier (10x Tech-Enabled) | 44.6% | +0.27 pp/yr | Preserved (0.0%) | \$289.9B (\$195.6B / \$94.3B) | \$247.9B | \$223.5B | \$87.5B |
| S4: Deep Deregulation (Repeal BOOT & Penalty Floors — Crosses Spillover Inflection) | 53.7% | +0.23 pp/yr | BREACH (-6.5%) | \$287.1B (\$245.8B / \$41.3B) | \$34.0B | \$-117.5B | \$13.5B |
| S5: Extreme 100x Wholesale Award & Regulation Abolition (Stress Test) | 69.3% | +0.24 pp/yr | BREACH (-14.0%) | \$331.9B (\$317.3B / \$14.6B) | \$-149.7B | \$-438.4B | \$-64.8B |

### 3.2 Recommended Exposure Draft Package — Ceiling (`S2A`) vs. Friction-Adjusted Realistic (`S2B`)
- **Friction-Adjusted Realistic (`S2B`, Recommended Floor Target):** Cuts effective services/public-sector compliance overhead by **28.7%**, lifts 10-year average services labour productivity growth by **+0.17 percentage points/year** (total-economy equivalent: **+0.11 pp/yr**), and generates **\$192.4 billion** in non-double-counted 10-year Gross Real GVA Lift (decomposed into **\$131.4B** static compliance-hour reallocation memo + **\$61.0B** orthogonal dynamic TFP memo). After spillover drag and implementation costs, 10-year Net Economic Benefit is **\$168.7 billion** (Central spillover; High-spillover downside: **\$154.8 billion**) and 10-year Commonwealth fiscal/public-capacity impact is **\$60.2 billion**, with **0.0%** real minimum wage loss.
- **Theoretical Ceiling (`S2A`):** Assuming zero tribunal/agency adoption friction, 10-year Gross Real GVA Lift reaches **\$283.4 billion** (**\$193.2B** static / **\$90.2B** dynamic), with **\$260.1 billion** Net Benefit (Central) and **\$93.0 billion** fiscal impact.
- **Spillover Inflection Point (`S4` & `S5`):** Deregulatory scenarios that repeal the BOOT or cut penalty/overtime floors (`S4`: -6.5% real minimum wage loss; `S5`: -14.0% loss) cross the spillover inflection point: under High spillover (industrial disputes, turnover, underpayment enforcement, and welfare bounce-back), 10-year Net Economic Benefit collapses to **\$-117.5 billion** (`S4`) and **\$-438.4 billion** (`S5`). This empirically justifies the hard statutory wage-floor boundary in `s 134A`.
- **Direct Commonwealth Implementation Cost:** Estimated at **\$0.65 billion** over 10 years (including the fixed 4-year **\$240.0 million** FFA Public-Sector Productivity Schedule ceiling, FWC `s 535A` schema engineering, and FWO `s 682A` certification infrastructure).

### 3.3 Coded 10-Year Commencement Phase-In Ramp (`S2B` Realistic vs. `S2A` Ceiling)

| Financial Year | Coded Ramp | S2B Static Realloc Memo | S2B Dynamic TFP Memo | S2B Gross GVA Lift | S2B Net Benefit (Central) | S2B Fiscal Impact (Central) | S2A Ceiling Net Benefit |
|---|---:|---:|---:|---:|---:|---:|---:|
| FY2026-27 | 10% | \$1.52B | \$0.15B | \$1.67B | \$1.40B | \$0.54B | \$2.19B |
| FY2027-28 | 35% | \$5.40B | \$0.69B | \$6.09B | \$5.29B | \$2.15B | \$8.17B |
| FY2028-29 | 65% | \$10.18B | \$1.71B | \$11.90B | \$10.40B | \$4.18B | \$16.04B |
| FY2029-30 | 85% | \$13.52B | \$3.09B | \$16.61B | \$14.56B | \$5.70B | \$22.43B |
| FY2030-31 | 100% | \$16.16B | \$4.76B | \$20.91B | \$18.34B | \$6.99B | \$28.26B |
| FY2031-32 | 100% | \$16.41B | \$6.47B | \$22.88B | \$20.07B | \$7.35B | \$30.93B |
| FY2032-33 | 100% | \$16.66B | \$8.24B | \$24.90B | \$21.85B | \$7.73B | \$33.69B |
| FY2033-34 | 100% | \$16.92B | \$10.07B | \$26.98B | \$23.68B | \$8.11B | \$36.52B |
| FY2034-35 | 100% | \$17.18B | \$11.95B | \$29.13B | \$25.57B | \$8.51B | \$39.43B |
| FY2035-36 | 100% | \$17.45B | \$13.88B | \$31.33B | \$27.50B | \$8.91B | \$42.43B |

### 3.4 Dimension Verification of Statutory Indexation Formula
In Companion Regulation 1 (`01_rule_leomr_sunsetting_amendment_2026.md`, `s 12B(3)`), the \$2,000,000 high-impact threshold is indexed annually by a weighted compliance-cost basket $F_t = 1 + (0.70 \times \Delta \text{WPI}_{t-1} + 0.30 \times \Delta \text{CPI}_{t-1})$. Weights sum strictly to **1.0** (never adding WPI and CPI together). At sample inputs ($\Delta\text{WPI} = 3.5\%$, $\Delta\text{CPI} = 2.8\%$), the composite indexation factor is **+3.290%**.

---

## 4. Regulation Impact, Consultation Protocol & Post-Implementation Monitoring
- **Consultation:** Draft determinations under `s 160A` require a mandatory 28-day public consultation window (`s 160A(2)`). The 2027 statutory sunsetting review (`s 60` of the *Legislation Act 2003*) provides formal public consultation across all 106 `s 12` and 7 `s 11` LEOMR exemptions.
- **Post-Implementation Monitoring (`Clause 4`):** Mandates a **Productivity Commission independent review** commencing within 3 years of Schedule 2 Part 3 commencement (tabled within 15 sitting days) plus a **public quarterly monitoring dashboard** (`Clause 4(4)`) tracking services/public-sector labour productivity, real minimum take-home pay for award-reliant workers, median EBA approval days, certified payroll uptake, 28-day restitution compliance, and sunsetting-exempt instrument counts.

---

## 5. Senate Scrutiny of Bills & Constitutional Flags

### 5.1 Senate Scrutiny of Bills Checklist
- **Delegation of Legislative Power:** All delegated thresholds (`s 15JA` monetary threshold, `s 50A` 5-year review tranches, `s 682A(7)` certification test-vector rules and statutory interest formula) are published alongside this Bill in full Companion Regulations/Rules (`01_rule_...`, `02_rule_...`) and are fully **disallowable** under section 42 of the *Legislation Act 2003* and subject to 10-year sunsetting.
- **Merits Review (ART & FWC Full Bench):** Adverse FWC award-variation determinations under `s 160A` carry Full Bench appeal rights under `s 604` (`s 160A(4)`). Adverse FWO decisions refusing, suspending, or revoking payroll engine certification or refusing a binding classification ruling carry full **Administrative Review Tribunal** merits review (`s 682A(6)`).
- **Safe-Harbour Scope & Reconciliation with `s 327B` (*Voluntary Small Business Wage Compliance Code*):** Existing `s 327B` protects small business employers solely from FWO criminal-prosecution referrals under `s 327A(1)`, while `s 327B(4)` expressly preserves civil proceedings, `s 715` undertakings, and `s 716` compliance notices. New `s 557D` fills the civil-penalty compliance gap for **all employers** using certified payroll engines with accurate inputs and **100% worker restitution + statutory interest + superannuation within 28 days**. New `s 557D(4)` expressly clarifies that `s 557D` operates alongside `s 327B`, deems satisfaction of `s 557D(1)` conclusive evidence of Code compliance for `s 327B(2)` (avoiding duplicative paperwork for small businesses), and preserves `s 716` compliance notices where 28-day restitution is not met. Serious contraventions (`s 557A`) and deliberate input manipulation are expressly excluded (`s 557D(3)(b)`).

### 5.2 Constitutional Head-of-Power & AGS / Solicitor-General Sign-Off Flags
- **Heads of Power:** Primary reliance on `s 51(xx)` (trading and financial corporations), `s 51(xxxvii)` (State workplace-relations referrals underpinning the *Fair Work Act 2009*), `s 51(xxxix)` (incidental power for the *Legislation Act 2003*), and `s 96` (financial assistance to States under the FFA Schedule).
- **AGS / Solicitor-General Risks Requiring Formal Clearance Before Introduction:**
  1. **Chapter III Judicial Power Boundary (`s 682A(4)` Binding Classification Rulings):** Conferring power on the FWO (an executive officer) to issue "binding" award-classification rulings must be drafted strictly as creating a statutory safe-harbour from executive/civil penalties (`s 557D`) without purporting to conclusively adjudicate private legal rights or oust Chapter III courts' jurisdiction to determine an employee's statutory wage entitlement. Formal Solicitor-General clearance is required to confirm `s 682A(4)` and `s 557D(3)(a)` fully satisfy Chapter III.
  2. **State Referral Scope (`s 51(xxxvii)`):** Extending `s 682A(4)` binding classification rulings to "public-sector entities" applies constitutionally only to Commonwealth public-sector entities and State/Territory public-sector employers within the scope of existing State referrals (excluding non-referred core State public-service employees); State-level rollout relies on the voluntary bilateral FFA Schedule (`s 96`).

---

## 6. Statement of Compatibility with Human Rights
*Prepared in accordance with Part 3 of the Human Rights (Parliamentary Scrutiny) Act 2011 (Cth).*

This Bill is **compatible** with the human rights and freedoms recognised or declared in the international instruments listed in section 3 of the *Human Rights (Parliamentary Scrutiny) Act 2011*:
- **Right to Work and Just and Favourable Conditions of Work (ICESCR Articles 6 & 7):** Positively engaged and protected. Section `134A` enacts an explicit statutory prohibition against any reduction in minimum wages, penalty rates, overtime rates (`s 135A`), NES entitlements, or WHS standards. Section `557D(1)(d)` strengthens timely worker restitution by requiring 100% back-pay plus statutory interest (`RBA Cash Rate + 4.00 pp`) within 28 days as a strict condition of civil-penalty safe-harbour.
- **Right to Privacy (ICCPR Article 17):** Engaged by payroll certification audits and binding classification rulings under `s 682A`. Proportionately safeguarded by **operative statutory privacy restrictions in `s 682A(5)`** prohibiting routine bulk disclosure of identifiable employee personal information, mandating synthetic/de-identified test vectors for certification, applying the *Privacy Act 1988*, and mandating destruction of audit samples once verification is complete.
- **Right to a Fair Hearing (ICCPR Article 14):** Protected through Full Bench FWC appeal rights (`s 160A(4)` → `s 604`), ART merits review (`s 682A(6)`), and full preservation of employees' access to courts to recover unpaid entitlements (`s 557D(3)(a)`).
- **Rights of Women and Persons with Disabilities (CEDAW & CRPD):** Preserved in full; `s 134(1)(ab)` (gender equality) and `s 161` (AHRC anti-discrimination referrals) remain untouched, and `s 160A` simplification reduces payroll underpayment errors that disproportionately affect casual and part-time care, retail, and hospitality workers.

---

## 7. Item-by-Item Notes on Clauses

### Preliminary Clauses (Clauses 1–4)
- **Clause 1 (Short title):** Names the Act.
- **Clause 2 (Commencement):** Staggered commencement (Schedule 1 at +3 months; Schedule 2 Parts 1–2 at +6 months; Schedule 2 Part 3 by Proclamation up to 18 months to guarantee FWC `s 535A` schema readiness; Schedule 3 immediately after Schedule 1).
- **Clause 3 (Schedules):** Gives operative effect to Schedules 1–3.
- **Clause 4 (Independent review & quarterly monitoring):** Mandates the 3-year Productivity Commission review and public quarterly dashboard.

### Schedule 1 — Amendments of the *Legislation Act 2003* (Items 1–6)
- **Item 1 (`s 15J(2)(fa)`):** Requires a Regulatory Compliance Burden and Digital-Readiness Statement in explanatory statements for high-impact instruments.
- **Item 2 (`s 15JA`):** Defines high-impact instruments (threshold in Companion Regulation 1), requires outcome-based vs prescriptive-input assessment, enacts an anti-splitting rule (`s 15JA(2A)`), mandates structured machine-readable publication, and triggers 14-day Senate Scrutiny Committee notification on non-compliance without invalidating the instrument.
- **Item 3 (`s 50A`):** Mandates 5-yearly productivity and compliance-burden reviews of all `s 54(2)(b)` sunsetting-exempt instruments, tabled within 15 sitting days, with automatic cessation of the exemption if overdue by >6 months (subject to a single disallowable 12-month deferral).
- **Items 4–5 (`s 54(2)(b)`, `s 54A`):** Requires every new regulatory sunsetting exemption to carry a mandatory 5-year review date and requires the Attorney-General to table an Annual Register of Sunsetting-Exempt Instruments.
- **Item 6 (`s 60(3)`):** Integrates the LEOMR 2015 ss 11–12 compliance-burden audit into the statutory 2027 sunsetting review.

### Schedule 2 — Amendments of the *Fair Work Act 2009* (Items 1–9)
- **Item 1 (`s 134(1)(g)`):** Adds minimising payroll-interpretation and compliance overhead per hour worked to the modern awards objective.
- **Item 2 (`s 134A`):** Enacts the non-derogable wage-floor and worker-safety preservation boundary, explicitly preserving `s 135`, `s 135A`, NES, and WHS standards.
- **Item 3 (`s 160A`):** Empowers the FWC (subject to 28-day public consultation, `s 134A`/`s 135A`/`s 163`, and Full Bench appeal under `s 604`) to eliminate overlapping classifications and replace duplicative prescriptive rules with clean computable wage floors.
- **Item 4 (`s 190(2A)`):** Directs the FWC to invite standardised model undertakings within 10 business days for minor technical/hypothetical BOOT concerns where a `s 193A(4)` common view supports approval.
- **Item 5 (`s 193B`):** Requires the FWC to publish Full-Bench-certified productivity model clauses with a rebuttable BOOT presumption and 21-business-day approval target, while preserving `s 227A` reconsideration.
- **Item 6 (`s 535A`):** Establishes the FWC's open, royalty-free Authoritative Award Schema and deterministic compliance test vectors.
- **Item 7 (`s 557D`):** Enacts the Certified Payroll Engine Safe-Harbour from civil penalties and `s 557C` reverse-onus presumptions, strictly conditioned on accurate inputs and 100% full worker restitution + statutory interest + superannuation within 28 days, with `s 557D(4)` reconciling interaction with `s 327B` (*Voluntary Small Business Wage Compliance Code*) and `s 716` compliance notices.
- **Items 8–9 (`s 682(1)(fa)`, `s 682A`):** Confers FWO administration of the Payroll Engine Certification Scheme and 21-business-day binding classification rulings, with statutory privacy safeguards (`s 682A(5)`) and ART merits review (`s 682A(6)`).

### Schedule 3 — Transitional, Application and Savings Provisions (Items 1–6)
- **Items 1–6:** Ensures prospective operation, preserves all existing awards, EBAs, accrued worker recovery rights, and in-flight court/FWC/ART proceedings, and stages existing LEOMR exemptions smoothly across Tranches 1–4.

---

## 8. Stage 7 — Honest Institutional Handoff Ledger

| Complete & Verified Locally (Exposure-Draft Ready) | External Institutional Sign-Offs Required Before Live Floor Vote |
|---|---|
| 15 SHA-256-verified primary sources ingested (`Legislation Act 2003` C39 verified `isCurrent=true` via FRL API, `LEOMR 2015` C25, `Fair Work Act 2009` C73 Vols 1–4, uncommenced `C2026A00062`, ABS 5206.0 Sep 2026, ABS 5260.0.55.002 2024-25, ABS 6306.0 May 2025, PC Inquiry Factsheet 6, FRL live API snapshot). | **Parliamentary Budget Office (PBO) / Treasury Microdata Costing:** Unit-record ATO Single Touch Payroll (STP) + ABS BLADE microdata costing of exact compliance-hour savings and Commonwealth tax receipts (replacing parametric elasticities). |
| Full-Act cross-reference and future-law collision audit (`scripts/audit_bill_collisions.py`) reconciling uncommenced `C2026A00062` items 10–18 (commencing 1 Jan 2027), `s 135A` (2025 Act), existing `s 327B` (*Voluntary Small Business Wage Compliance Code*), and avoiding `s 156A` / `LEOMR s 12A` collisions. | **AGS / Solicitor-General Constitutional Clearance:** Formal legal opinion on Chapter III judicial-power boundaries for FWO binding classification rulings (`s 682A(4)`) and State referral scope (`s 51(xxxvii)`) for public-sector entities. |
| Complete 4-part Exposure Draft Package (Primary Bill in OPC format, 2 Companion Subordinate Instruments with zero blank-cheque delegation, FFA Public-Sector Schedule, Formal EM with PJCHR & Scrutiny checklists). | **Office of Parliamentary Counsel (OPC) Drafting Settlement & Agency Technical Sign-Off:** Final OPC drafting settle, FWC/FWO technical architecture sign-off for `s 535A` schema engineering, and OAIC Privacy Impact Assessment for `s 682A`. |
| Deterministic Python V2 non-double-counted 10-year ramped scenario simulator (`scripts/scenario_model.py`, `S0 == 0.0` asserted), dimension-checked indexation formula, and automated cross-file validator (`scripts/validate_package.py`). | **Intergovernmental & Tripartite Political Sign-Off:** Bilateral execution of the \$240.0M FFA Schedule by State/Territory Treasurers and formal NWRCC / peak union & employer consultation. |
