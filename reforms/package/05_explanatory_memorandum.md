# Explanatory Memorandum: *National Disability Insurance Scheme Amendment (Optimal Sustainability and Net Taxpayer Cost) Bill 2027*

> **Circulated by authority of:** Exposure Draft Legislative Package (Scenario `S3`)  
> **Benchmarked Against:** Official Australian Parliamentary EM & ES Standards (*NDIS Amendment (Securing the NDIS for Future Generations) Bill 2026* EM & PJCHR Report No. 9 of 2026; *NDIS (Pricing Arrangements) Determination 2026* Explanatory Statement [`f2026l01268_es.txt`](../../sources/extracted/f2026l01268_es.txt)).  
> **Companion Instruments Tabled Concurrently:**
> 1. [`02_s3_optimal_frontier_amendment_bill.md`](../02_s3_optimal_frontier_amendment_bill.md) (Primary Bill — Clauses 1–4, 6 Schedules, 28 Items)
> 2. [`01_rule_means_testing_2027.md`](01_rule_means_testing_2027.md) (*Means-Testing and Co-Payment Rules 2027*)
> 3. [`02_rule_shared_living_benchmark_2027.md`](02_rule_shared_living_benchmark_2027.md) (*Shared and Technology-Enabled Living Benchmark Rules 2027*)
> 4. [`03_rule_core_scope_outcome_gates_2027.md`](03_rule_core_scope_outcome_gates_2027.md) (*Core Scope, Outcome Gates and Basic Community Access Rules 2027*)
> 5. [`04_iga_foundational_supports_compact.md`](04_iga_foundational_supports_compact.md) (*National Foundational Supports Compact — Constitution s 96 Term Sheet*)

---

## Abbreviations

| Abbreviation | Full Term |
| :--- | :--- |
| **ART** | Administrative Review Tribunal |
| **AGS** | Australian Government Solicitor |
| **ATO** | Australian Taxation Office |
| **CRC** | *Convention on the Rights of the Child* |
| **CRPD** | *Convention on the Rights of Persons with Disabilities* |
| **DSW** | Disability Support Worker |
| **ICCPR** | *International Covenant on Civil and Political Rights* |
| **ICESCR** | *International Covenant on Economic, Social and Cultural Rights* |
| **IGA** | Intergovernmental Agreement (*National Foundational Supports Compact*) |
| **IHACPA** | Independent Health and Aged Care Pricing Authority |
| **LEOMR** | *Legislation (Exemptions and Other Matters) Regulation 2015* |
| **MEHI** | Median Equivalised Household Income |
| **NDIA / Agency** | National Disability Insurance Agency |
| **NDIS Act** | *National Disability Insurance Scheme Act 2013* (Cth) (Compilation No. 30, `C2026C00517`) |
| **PBO** | Parliamentary Budget Office |
| **PJCHR** | Parliamentary Joint Committee on Human Rights |
| **SCHADS Award** | *Social, Community, Home Care and Disability Services Industry Award 2010* `[MA000100]` |
| **SIL** | Supported Independent Living |

---

## 1. General Outline & Policy Rationale

In FY 2025–26, National Disability Insurance Scheme (NDIS) participant payments reached **\$51.48 billion** across **782,013 active participants** (NDIA Q4 2025–26 Quarterly Report), following **\$41.82 billion** (FY 2023–24) and **\$46.35 billion** (FY 2024–25). While the 2024 (*Getting the NDIS Back on Track No. 1*) and 2026 (*Securing the NDIS for Future Generations*) Acts moderated annual growth from ~22% toward ~8%–10%, absolute expenditure continues to rise by \$4B–\$5B per year and cumulative 10-year net taxpayer outlays remain on track for **\$801 billion**.

First-principles spend decomposition ([`scripts/scenario_model.py`](../../scripts/scenario_model.py)) establishes three empirical findings:
1. **Incremental pricing/admin reform alone (`S1`) hits a hard ~17% ceiling** because 72% of the \$73.58/hr standard disability support cap (\$52.95/hr) is mandatory Fair Work SCHADS Award direct wages and statutory on-costs ([`ndis_dsw_cost_model_2026_27.txt`](../../sources/extracted/ndis_dsw_cost_model_2026_27.txt)).
2. **Blunt legal-only 10× (`S4`) or 100× (`S6`) cuts fail on net taxpayer cost:** Because **36,874 SIL participants (4.7%)** consume **\$16.60 billion (32.3%)** of total outlays, cutting their 24/7 care without shared-living/technology substitution bounces **\$15.6B–\$20.7B/yr** back into public hospital beds (IHACPA subacute ~\$1,531/day = \$559k/yr), aged care, and carer workforce exit (\$50.2k/yr).
3. **Scenario `S3` is the mathematical optimum for Net Total Taxpayer Cost using today's proven technology:** It addresses all five structural dimensions omitted from the 2024–26 Acts (default shared/tech SIL benchmark, progressive household means-testing, 24-month early intervention expiry + 6-month clinical outcome gates, milestone-gated Foundational Supports swap, and Digital Direct-Pay + `s 45C` guardrails).

---

## 2. Financial Impact Statement (10-Year Net Taxpayer Cost)

*(All figures in \$ Billions AUD, derived deterministically from [`data/ndis_scenario_model.json`](../../data/ndis_scenario_model.json))*

| Fiscal Metric | Status Quo (`S0`) | **Stress-Tested Realistic (`S3-Realistic`)** | **Un-Diluted Ceiling (`S3-Ceiling`)** |
| :--- | :---: | :---: | :---: |
| **Year 1 Steady-State NDIS Spend** | \$51.48B | **\$23.57B** (-54.2% / 2.2×) | **\$13.48B** (-73.8% / 3.8×) |
| **Year 1 Spillover / Foundational Offset** | \$0.00B | **+\$3.98B** (up to \$6.5B state grant) | **+\$3.61B** |
| **Year 1 Net Total Taxpayer Cost** | \$51.48B | **\$27.55B** (**-46.5% / 1.9× net**) | **\$17.09B** (**-66.8% / 3.0× net**) |
| **Steady-State Annual NDIS Growth (CAGR)** | 9.5% | **5.0%** | **4.0%** |
| **10-Year Cumulative Net Taxpayer Spend** | \$801B | **\$346B** (**~\$455B saved**) | **\$207B** (**~\$594B saved**) |

> **PBO / Scheme Actuary Costing Note:** Final Budget-night estimates must be scored using participant-level microdata for household income/asset distributions (`s 32EA`) and SIL clinical risk tiers (`s 32HA`).

---

## 3. Regulation Impact, Consultation & Post-Implementation Monitoring

### Regulation Impact Summary
- **Providers:** Agency Digital Direct-Pay phases out routine Plan Management (\$0.65B/yr) and Support Coordination (\$1.24B/yr) fees, while **Schedule 4 Item 19 (`s 45C(9A)`)** protects compliant direct-care employers from the unviable -20% (\$58.86/hr) unregistered cliff in Community Participation via a statutory **Modern-Award Direct Cost Floor**.
- **Participants:** Low-income households and DSP recipients pay **\$0 co-payment** (`s 32EA(2)`). Profound/severe SIL participants retain safe 24/7 support via 1:3/1:4 clustered living, smart-home sensors, and mandatory 1:1 clinical risk exceptions (`s 32HA(2)(c)`).

### Consultation Protocol (Pre-Introduction Requirement)
Consistent with the consultation standard in `f2026l01268_es.txt` (lines 49–69), this Exposure Draft Package is designed for formal 8-week public consultation with: (a) disability representative organisations and participants; (b) State and Territory Disability & Health Ministers (via National Cabinet on the `s 96` IGA); (c) the Pricing Interdepartmental Committee (DHDA, Treasury, Finance, PM&C, NDIS Commission); and (d) the NDIA Pricing Arrangement Reference Group.

### Post-Implementation Monitoring, Thin Markets & Evaluation (Senate Community Affairs Standard)
Addressing the Senate Community Affairs Legislation Committee requirements applied to `C2026A00066`, the NDIA and Inspector-General of the NDIS must publish **quarterly public dashboards** and an **independent 24-month statutory review** tabled in Parliament tracking:
1. Public hospital delayed-discharge / bed-block rates for NDIS-eligible cohorts (early-warning check against SIL spillover);
2. Regional and remote thin-market provider availability (MMM 4–7 under Rule 2, s 3(2));
3. Wait times and geographic coverage of state Foundational Supports hubs (enforcing the 85% / <60-day milestone gate in the `s 96` IGA); and
4. Functional outcome trajectories for participants exiting `s 25` early intervention.

---

## 4. Senate Scrutiny of Bills & Constitutional Compliance

### Senate Standing Committee for the Scrutiny of Bills Checklist
1. **Delegation of Legislative Power & Concurrent Tabling (Improvement over 2026 Act):** Unlike `F2026L01268` (a 38-line shell incorporating website documents *from time to time*), this Bill narrows `s 45C(11)` ambulatory incorporation for price cuts >2% (`s 45C(11A)`) **and** tables all three companion NDIS Rules (`01_rule_means_testing_2027.md`, `02_rule_shared_living_benchmark_2027.md`, `03_rule_core_scope_outcome_gates_2027.md`) concurrently with the Primary Bill.
2. **Sunsetting & Parliamentary Disallowance:** All three companion Rules are disallowable legislative instruments under s 42 of the *Legislation Act 2003* and subject to mandatory 5-yearly statutory review (mitigating the blanket sunsetting exemption under LEOMR item 42AC).
3. **Merits Review & Objective Statutory Bounds (`ss 99, 103(2)`):** Every new adverse decision (`s 25(4)`, `s 32EA`, `s 32HA(2)(c)`, `s 43(1B)`) is expressly wired into `s 99(1)` internal review (`s 100`) and ART merits review (`s 103`). Binding the ART under `s 103(2)` to objective Means-Test Thresholds and clinical risk criteria preserves independent merits review of factual/clinical error while preventing ad-hoc erosion of the statutory `s 34AA` sustainability envelope.

### Constitutional Footing & AGS Pre-Introduction Clearance Flags
- **Heads of Power:** Anchored on **s 51(xxiiiA)** (*invalid pensions / sickness & hospital benefits*), **s 51(xx)** (*trading corporations*), and **s 96** (*tied state grants*), reducing reliance on **s 51(xxix)** (*external affairs*).
- **Mandatory AGS Sign-Off Items Prior to Introduction:** (1) Confirm `s 32HA` worker ratios and `s 45C` caps regulate Commonwealth funding conditions rather than imposing *"civil conscription"* under `s 51(xxiiiA)`; (2) Confirm `s 103(2)` complies with Chapter III and administrative law principles.

---

## 5. Statement of Compatibility with Human Rights

*Prepared in accordance with Part 3 of the Human Rights (Parliamentary Scrutiny) Act 2011 (addressing PJCHR Report No. 9 of 2026 standards).*

### Human Rights Engaged
1. **Right to live independently and be included in the community** — CRPD Article 19;
2. **Right to social security and an adequate standard of living** — CRPD Article 28; ICESCR Articles 9 and 11;
3. **Right to equality and non-discrimination** — CRPD Articles 3, 4 and 5; ICCPR Articles 2 and 26;
4. **Best interests of the child** — CRC Article 3; CRPD Article 7 (engaged by repealing `s 25(1)(a)(iii)` individualised developmental-delay plans and transitioning children to universal school/early-childhood Foundational Supports);
5. **Right to privacy and protection from unlawful interference** — ICCPR Article 17; CRPD Article 22 (engaged by **ATO/Services Australia income & asset data-matching** under Schedule 5 Items 22–23 and **ambient overnight home sensors** under `s 32HA(2)(b)`).

### Proportionality & Safeguards Assessment
- **Legitimate Objective:** Preserving the long-term fiscal sustainability of the NDIS so Australians with severe and profound permanent disability retain guaranteed, high-quality support across generations.
- **Privacy Safeguards (ICCPR Art. 17 / CRPD Art. 22):**
  - *ATO/Services Australia data-matching (`Schedule 5 Items 22–23`):* Strictly purpose-limited to verifying `s 32EA` co-payment thresholds, governed by *Privacy Act 1988* Australian Privacy Principles, with automated yes/band-only verification rather than bulk tax-file retention.
  - *Ambient overnight monitoring (`s 32HA(2)(b)`):* Expressly prohibits continuous video/audio surveillance in bedrooms or bathrooms; restricts default monitoring to non-visual, privacy-preserving fall-detection, bed-exit, and vital-sign telemetry with encrypted local processing.
- **Children's Rights Safeguards (CRC Art. 3 / CRPD Art. 7):** No child with developmental delay exits individualised NDIS support until their State/Territory school and early-childhood Foundational Supports hub is independently certified at ≥85% coverage and <60-day intake wait (`IGA Section 3` & `Schedule 6 Item 26`), eliminating diagnosis-gating barriers.
- **Equality & Adequacy Safeguards (CRPD Arts. 5, 19, 28):** 100% DSP and low-income (<150% MEHI) co-payment exemption (`s 32EA(2)`), objective clinical risk exemptions for 1:1/2:1 SIL (`s 32HA(2)(c)`), 100% means-test exemption for safety/ROI capital AT, and full ART review (`s 99`).
- **Conclusion:** To the extent the Bill limits rights under CRPD Articles 19, 22 and 28, ICCPR Article 17, and CRC Article 3, those limitations are reasonable, necessary, and proportionate. The Bill is compatible with human rights.

---

## 6. Notes on Clauses (Formal Bill Structure & Item-by-Item Notes)

### Preliminary Clauses of the Bill
- **Clause 1 (Short Title):** *National Disability Insurance Scheme Amendment (Optimal Sustainability and Net Taxpayer Cost) Act 2027*.
- **Clause 2 (Commencement Table):**
  - *Clauses 1–3 & Schedule 6 (Transitionals):* Day of Royal Assent.
  - *Schedule 4 (`s 43` Digital Direct-Pay, `s 45C` pricing) & Schedule 2 Items 11, 13–15 (`s 34` scope/outcome gates, `s 34A/34AA` envelope):* **1 July 2027** (after `C2026A00066` Sch 1 Pts 5–6 commence on 1 Feb 2027).
  - *Schedule 2 Items 7–10, 12 (`s 32EA` means-testing, `ss 32K–32L` parity), Schedule 3 (`s 32HA` Shared SIL) & Schedule 5 (`s 99`, ATO/Services Australia, `s 209`):* **1 January 2028** (aligned with `C2026A00066` Sch 1 Pts 8–9).
  - *Schedule 1 (`ss 24–25, 25B, 29` Eligibility Reset):* **1 July 2028**, subject to jurisdiction-by-jurisdiction certification under Section 3 of the `s 96` Foundational Supports Compact.
- **Clause 3 (Schedules):** Gives legal effect to Schedules 1 to 6.
- **Clause 4 (Review of amendments and quarterly monitoring):** Mirrors section 4 of `C2026A00066` — mandates quarterly public monitoring dashboards (hospital bed-block, MMM 4–7 thin markets, state Foundational wait times, `s 25` exits) and an independent 24-month review tabled in both Houses within 15 sitting days.

### Schedule-by-Schedule & Cross-Reference Notes (Reconciled with `data/bill_collision_audit.json`)
- **Schedule 1 (Items 1–6 — `ss 24, 25, 25B, 29`):** Tightens `s 24(1)(c)` to verified severe/profound impairment; repeals `s 25(1)(a)(iii)` and `s 25(2)`; inserts 24-month expiry (`s 25(3)–(4)`) and exit (`s 29(1)(ca)`); activates `s 25B(4)` for Foundational Supports. Flows cleanly through existing cross-references in `ss 21, 27, 30, 30A, 47B, 48A`.
- **Schedule 2 (Items 7–15 — `ss 9, 32EA, 32K(3F), 32L(6)(aa), 34, 34A, 34AA`):** Defines household income/assets (`s 9`); inserts progressive means-test (`s 32EA`); achieves full parity across New Framework (`ss 32D, 32E, 32K, 32L`) and Old Framework (`ss 33, 34, 34A`) plans; inserts 4.0% steady-state sustainability envelope (`s 34AA`). Cleanly numbered after `C2026A00066` Sch 1 Pt 6 (`s 34(1)(g)`, `s 34(1A)–(1K)`).
- **Schedule 3 (Item 16 — `s 32HA`):** Establishes 1:3/1:4 shared SIL + ambient overnight monitoring benchmark, independent clinical risk panel exceptions (`s 32HA(2)(c)`), and 2.0× 24-month Capital AT ROI rule (`s 32HA(3)`). Harmonises with `s 33(2EA)(c)`, `s 32K(3F)(a)`, and `s 47A`.
- **Schedule 4 (Items 17–19 — `ss 43, 45C`):** Defaults standard plans to zero-fee Agency Digital Direct-Pay (`s 43(1A)`) enforced via `s 59C(1)(d)`; preserves `s 73EA` deeds for complex-needs plan managers (`s 43(1B)`); embeds verified `s 45C` pricing guardrails (Reference Prices, self-managed disclosure, Modern-Award Direct Cost Floor, subdelegation cap). Preserves `ss 44, 46, 182`.
- **Schedule 5 (Items 20–25 — `ss 99, 103, 209`, Tax/Social Security Acts, `s 96` Grant):** Adds `s 99(1)` Table Items `3B, 4B, 4C, 4D` and `s 103(2)`; inserts ATO (`TAA 1953 Sch 1 s 355-65(8)`) and Services Australia (`SSAA 1999 s 202(2)`) data-matching hooks; moves operational budget rules to `s 209` Category C; appropriates the `s 96` Foundational Supports Tied Grant.
- **Schedule 6 (Items 26–28 — Transitional & Savings):** Guarantees 18-month plan continuity, 90-day notice + confirmed handover/smart-home installation before transition, preservation of accrued `s 182` debts and in-flight `ss 100/103` reviews, and 30-day penalty-free provider contract variation.
