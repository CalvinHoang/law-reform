# Explanatory Memorandum

**THE PARLIAMENT OF THE COMMONWEALTH OF AUSTRALIA**

**HOUSE OF REPRESENTATIVES**

# Treasury Laws Amendment (Capital Allocation, Bracket Indexation and Federation Tax Reform) Bill 2027

**EXPLANATORY MEMORANDUM**

*(Circulated by authority of the Treasurer — Exposure Draft)*

---

## Abbreviations

| Abbreviation | Meaning |
|---|---|
| ABS | Australian Bureau of Statistics |
| AGS | Australian Government Solicitor |
| ART | Administrative Review Tribunal |
| BP1 | Commonwealth Budget Paper No. 1 (2026-27) |
| BRE | Base Rate Entity (`s 23AA` ITRA 1986) |
| CGC | Commonwealth Grants Commission |
| CGE | Computable General Equilibrium |
| CGT | Capital Gains Tax |
| CPI | Consumer Price Index (All Groups, Weighted Average of 8 Capital Cities) |
| DWL | Deadweight Loss |
| EMTR | Effective Marginal Tax Rate |
| FFA | Federation Funding Agreement |
| FFRA 2009 | *Federal Financial Relations Act 2009* (Cth) |
| ITAA 1997 | *Income Tax Assessment Act 1997* (Cth) |
| ITRA 1986 | *Income Tax Rates Act 1986* (Cth) |
| MEB | Marginal Excess Burden (welfare loss per marginal dollar of tax revenue raised) |
| MoE | Maintenance of Effort |
| PBO | Parliamentary Budget Office |
| TAA 1953 | *Taxation Administration Act 1953* (Cth) |
| TEIS | Treasury Tax Expenditures and Insights Statement (2024-25) |

---

## Chapter 1: General Outline and Policy Rationale

### 1.1 Context: Building on the Verified December 2026 Statutory Baseline
In December 2026, Parliament enacted the *Treasury Laws Amendment (Tax Reform No. 3) Act 2026* (`C2026A00112`, commencing 1 January 2027) and the *Income Tax Rates Amendment (Minimum Tax on Discretionary Trusts) Act 2026* (`C2026A00113`, commencing 1 January 2027), which reformed the 50% CGT discount (`s 115-100` / `s 115-102`), residential negative gearing (`s 26-159` / `s 960-580`), and discretionary trust minimum taxation (`s 12AB` ITRA 1986).

Despite those enactments, Australia's consolidated federal and state tax system retains **four major structural deadweight-loss bottlenecks** verified in 2024-25 ABS actuals and Budget 2026-27 projections:
1. **State Conveyancing Stamp Duties (`$34.45B`) and Insurance Taxes (`$9.81B`):** Australia's highest-MEB taxes (~80¢ and ~70¢ deadweight loss per marginal dollar), locking households out of job-matching moves and penalising commercial property reallocation.
2. **Corporate Investment Wedge (`Company tax $154.0B` in 2026-27 est., 30% non-BRE rate, no permanent full expensing):** Following expiry of Temporary Full Expensing, business investment faces a high EMTR relative to owner-occupied housing (`$12155.5B` dwelling stock as at September 2026, ABS 643201).
3. **Unindexed Personal Income Tax Brackets (`$382.4B` in 2026-27 est. rising to `$450.3B` in 2029-30 est.):** Absence of statutory CPI indexation in Schedule 7 of ITRA 1986 systematically erodes real after-tax labour returns.
4. **Under-Utilised Immovable & Top-Decile Capital Anchors:** Narrow State land taxes raise only `$20.00B` across an estimated ~$9.0 trillion urban and commercial unimproved land base, while the uncapped Main Residence CGT exemption (`TEIS E7+E8 = $51.5B` in 2024-25, rising to `$65.0B` in 2027-28) and top-decile superannuation concessions (`TEIS C2+C4 = $51.35B` in 2024-25, rising to `$60.65B` in 2027-28) remain uncapped or misaligned with the top personal bracket.

### 1.2 Empirical Deadweight Loss Ranking (Verified 2024-25 Actuals × Harberger Average Excess Burden)
*Note: 2024-25 revenue figures are SHA-256-verified primary actuals; MEB estimates are illustrative parametric CGE ranges calibrated to Cao et al. (2015, Treasury WP 2015-01) and Murphy (2016, ANU TTPI WP 4/2016). Because marginal excess burden measures the deadweight loss of the **last** dollar raised, implied total annual DWL is evaluated on the standard Harberger quadratic triangle ($\text{DWL}_{\text{total}} \approx 0.5 \times \text{MEB} \times \text{Revenue}$).*

| Rank | Tax Instrument | 2024-25 Actual | MEB Low | MEB Central | MEB High | Implied Harberger Total DWL/yr (0.5×MEB) | Primary Source |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | Stamp duties on conveyances (State) | $34.45B | 60¢ | **80¢** | 95¢ | $13.78B | ABS 55060DO001 Table_10 R35 |
| 2 | Taxes on insurance (State) | $9.81B | 55¢ | **70¢** | 85¢ | $3.43B | ABS 55060DO001 Table_10 R32 |
| 3 | Company income tax (Federal) | $138.76B | 35¢ | **50¢** | 65¢ | $34.69B | Budget 2026-27 BP1 s5 t1 |
| 4 | State payroll tax (narrow base) | $41.70B | 18¢ | **26¢** | 36¢ | $5.42B | ABS 55060DO001 Table_10 R07 |
| 5 | Personal income tax (unindexed brackets) | $338.31B | 19¢ | **25¢** | 35¢ | $42.29B | Budget 2026-27 BP1 s5 t1 |
| 6 | Goods and Services Tax (Federal/State) | $90.32B | 12¢ | **18¢** | 22¢ | $8.13B | Budget 2026-27 BP1 s5 t1 |
| 7 | Current narrow State land taxes | $20.00B | -5¢ | **4¢** | 10¢ | $0.40B | ABS 55060DO001 Table_10 R11 |

### 1.3 Microeconomic Instrument-Selection Rationale (Ramsey / Kaplow / Holmstrom-Milgrom)
- **Price-led low-DWL swap:** Replaces immobile-distortion transaction taxes (stamp duty, insurance tax) with an immobile unimproved land base, pairs permanent productive capital expensing (`Subdivision 40-BD`) with a phased 2-percentage-point non-BRE corporate rate reduction (`s 23(2)(b)` ITRA 1986), and ends bracket creep via CPI-only indexation (`s 12AC`).
- **Rules vs. Standards split (Kaplow):** Durable statutory obligations sit in the Principal Acts; adjustable operational asset schedules, CPI rebasing procedures, and valuation safe harbours sit in the disallowable Companion Rules (`01_rule_capital_and_indexation_rules_2027.md`).
- **Zero binary cliffs & zero discretionary hardship panels:** Both `s 118-112` ($3.0m indexed lifetime main-residence gain cap) and `s 293-20` ($190,000 indexed threshold) apply strictly on the *marginal excess* above the threshold. Pensioner land-tax deferral under the FFA Schedule is **as-of-right automatic**.

---

## Chapter 2: Financial Impact Statement & Scenario Comparison

### 2.1 Same-Window 10-Year Consolidated Fiscal & Welfare Comparison (`2027-28` to `2036-37`)
*All figures below are machine-generated by `scripts/scenario_model.py` (`data/scenario_results.json`) over the exact same 10-year window (`2027-28` to `2036-37`, cumulative nominal GDP = `$40,021.0B`). All fiscal balances are **strictly static** (excluding dynamic growth feedback). Welfare gains are computed using the **Harberger quadratic triangle / trapezoid rule** ($\overline{\text{MEB}}(f) = (1 - f/2)\text{MEB}_0$, so a 100% repeal is evaluated at $0.5 \times \text{MEB}_0$ rather than marginal MEB, and partial cuts use the trapezoid average of pre- and post-cut MEB).*

> **[!IMPORTANT] Constitutional & Federation Conditionality of State Tax Repeal:** A Commonwealth Bill can **only** authorise and fund voluntary transition grants under Part 3D of the *Federal Financial Relations Act 2009* and section 96 of the Constitution. Actual repeal of State conveyancing stamp duties and insurance taxes requires voluntary enactment of legislation by each State and Territory Parliament. Accordingly, 100% national repeal (`S3_Integrated_Ceiling`) is a **conditional ceiling**, not a unilateral Commonwealth certainty; `S3_Integrated_Realistic` (80% effective participation) models partial/lagged State opt-in.

| Scenario | Stamp + Ins Repealed | Corp Exp/Rate + PIT Relief | FFA Grants | Cth Static Net | State Static Net | Consolidated Static Net (% GDP) | Illustrative 10-Yr Harberger Welfare Gain (Low / Central / High) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **S0_Baseline** | $0.0B | $0.0B | $0.0B | $+0.0B | $+0.0B | $+0.0B (+0.000%) | $0.0B / **$0.0B** / $0.0B |
| **S1_Federal_Only** | $0.0B | $255.9B | $0.0B | $+1.4B | $+0.0B | $+1.4B (+0.004%) | $98.6B / **$100.9B** / $109.7B |
| **S2_State_Swap_Only** | $492.3B | $0.0B | $42.4B | $-1.0B | $+0.0B | $-1.0B (-0.003%) | $181.1B / **$209.0B** / $233.1B |
| **S3_Integrated_Ceiling** | $492.3B | $324.4B | $42.4B | $-0.4B | $+0.0B | $-0.4B (-0.001%) | $307.9B / **$343.9B** / $382.6B |
| **S3_Integrated_Realistic** | $393.9B | $259.5B | $33.9B | $-0.3B | $+0.0B | $-0.3B (-0.001%) | $268.3B / **$303.2B** / $338.9B |
| **S4_Deep_Frontier_GST** | $492.3B | $436.7B | $41.0B | $+124.0B | $+0.0B | $+124.0B (+0.310%) | $355.4B / **$401.5B** / $456.6B |

### 2.2 Recommended Package Bands (`S3_Integrated_Ceiling` vs. `S3_Integrated_Realistic`)
- **Conditional Theoretical Ceiling (`S3_Integrated_Ceiling`, conditional on 100% voluntary State legislation & FFA execution):**
  - Consolidated 10-year static net fiscal impact: **`$-0.4B` (`-0.001%` of 10-year GDP)** — strictly revenue-neutral on a static basis.
  - State net static budget impact: **`$+0.0B`** (bridged by `$42.4B` in Part 3D transition grants; fixed statutory ceiling in `s 15H` = `$42.4B`).
  - Illustrative 10-year cumulative Harberger deadweight-loss reduction: **`$307.9B` (Low) / `$343.9B` (Central, `0.86%` of GDP) / `$382.6B` (High)**.
  - Housing-vs-Business EMTR wedge reduction: **`-14.5` percentage points**.
- **Friction-Adjusted Realistic (`S3_Integrated_Realistic`, 80% effective participation & grandfathering/compliance drag):**
  - Consolidated 10-year static net fiscal impact: **`$-0.3B` (`-0.001%` of 10-year GDP)**.
  - Expected Part 3D transition grants: **`$33.9B`**.
  - Illustrative 10-year cumulative Harberger deadweight-loss reduction: **`$268.3B` (Low) / `$303.2B` (Central) / `$338.9B` (High)**.
- **Why Scenario 4 (`S4_Deep_Frontier_GST`) Was Not Selected as Default:** While GST base-broadening raises a `$+124.0B` static surplus and lifts central Harberger welfare gains to `$401.5B`, it hits a **Distributional Inflection Point** by imposing regressive costs on the bottom 3 income deciles unless ~30% is recycled through complex transfer compensation. Scenario 3 achieves **85.7%** of the deep-frontier welfare gain with **strictly progressive incidence**.

---

## Chapter 3: Regulation Impact, Consultation & Post-Implementation Monitoring

1. **Compliance Burden Minimisation:** Section 9 of the Companion Rules grants a zero-valuation safe harbour to all home sales with total capital proceeds below the indexed `$3,000,000` threshold (~97%+ of Australian residential sales). `Subdivision 40-BD` uses standard ATO depreciation return labels with self-assessment.
2. **Consultation Protocol:** Exposure Draft consultation (minimum 8 weeks) with State and Territory Treasuries, the Council on Federal Financial Relations (CFFR), Australian Valuation Institute, CPA Australia, Tax Institute, and consumer/pensioner advocacy bodies.
3. **Post-Implementation Monitoring (`Clause 4` of the Bill):** Mandates an independent Productivity Commission review every 3 years (tabled in Parliament within 15 sitting days) and an annual Treasury de-identified monitoring dashboard covering business capital formation, housing turnover, pensioner deferral uptake, and State MoE compliance.

---

## Chapter 4: Senate Scrutiny of Bills & Constitutional Flags

### 4.1 Senate Standing Committee for the Scrutiny of Bills
- **Delegation of Legislative Power (`s 40-160(3)`, `s 12AC(4)`, `s 118-112(6)`):** All three rule-making powers are **disallowable legislative instruments** under section 42 of the *Legislation Act 2003* and subject to 10-year sunsetting. Core rates, caps, and formulas are fixed in the Primary Acts.
- **Exemption from Disallowance (`s 15G(3)` FFRA 2009):** Mirrors existing sections `15D(2)` and `15E(3)` of FFRA 2009 to provide intergovernmental payment certainty once bilateral FFA milestones are certified; Parliament retains oversight via the fixed `$42.4 billion` statutory ceiling in `s 15H` and the mandatory `Clause 4` tabled reviews.
- **Merits Review Rights:** Every adverse Commissioner assessment or valuation determination under `Subdivision 40-BD` (`s 40-155(4)`) and `s 118-112` (`s 118-112(5)`) is subject to full objection and independent Administrative Review Tribunal (ART) merits review under Part IVC of the *Taxation Administration Act 1953*.

### 4.2 Constitutional Heads of Power & Mandatory AGS / Solicitor-General Clearance Flags
> **[!WARNING] Constitutional Risk Flags Requiring Formal AGS / Solicitor-General Sign-Off Before Introduction**
> 1. **Section 55 of the Constitution (Laws Imposing Taxation — Single-Subject & Separate-Bill Rule):** Because Schedule 2 amends *Income Tax Rates Act 1986* (a tax imposition Act) while Schedules 1, 3, and 4 amend assessment and `s 96` grant Acts, **introducing all four Schedules in a single omnibus Bill would contravene section 55 of the Constitution**. Prior to Parliamentary introduction, OPC and AGS **must split Schedule 2 into a companion Rates Imposition Bill** (and verify whether `s 118-112` or `s 293-20` requires a separate imposition enactment). They are presented together in this Exposure Draft solely for integrated fiscal and economic scrutiny.
> 2. **Section 51(ii) & Section 99 (No Discrimination Between States):** Federal tax provisions in Schedules 1–3 apply uniformly across all States and Territories without geographic preference.
> 3. **Section 96 (Grants of Financial Assistance to States):** Schedule 4 relies on `s 96`, under which the Commonwealth may attach voluntary conditions (including Maintenance-of-Effort and pensioner deferral) to financial assistance. AGS should confirm that `s 15G(5)` payment suspension does not constitute coercive interference with State constitutional functions under the *Melbourne Corporation* doctrine.
> 4. **Section 51(xxxi) (Acquisition of Property on Just Terms):** Taxation laws under `s 51(ii)` are generally outside `s 51(xxxi)`; prospective operation with the 1 July 2027 market-value cost-base reset (`s 118-112(2)(b)`) further eliminates any retrospective confiscation risk.

---

## Chapter 5: Statement of Compatibility with Human Rights

*Prepared in accordance with Part 3 of the Human Rights (Parliamentary Scrutiny) Act 2011.*

1. **Right to an Adequate Standard of Living and Housing (ICESCR, Article 11):** **Promoted.** Eliminating conveyancing stamp duty removes a ~$35,000–$50,000 upfront transaction barrier for young families and downsizing retirees, while Gate 1 of the FFA Schedule guarantees as-of-right land-tax deferral for age pensioners and low-income owner-occupiers with zero forced sales. The `s 118-112` CGT cap applies only prospectively to post-1-July-2027 real gains exceeding `$3,000,000` (indexed), preserving 100% exemption for ordinary households.
2. **Right to Privacy (ICCPR, Article 17):** **Protected.** Subsection `15G(6)` of FFRA 2009 and section 11 of the Companion Rules strictly prohibit transfer of personally identifiable State land-registry or taxpayer records to the Commonwealth, mandating de-identified SA3/postcode aggregate statistics with cell suppression (<10 taxpayers).
3. **Right to Equality and Non-Discrimination (ICCPR, Article 26):** **Compatible.** Progressive incidence shifts tax burden away from wage earners (via CPI bracket indexation) and home movers (via stamp duty repeal) onto ultra-prime post-commencement housing gains and top-decile superannuation tax concessions, with statutory rollover protection for spousal relationship breakdowns (`s 118-112(4)(c)`).
4. **Conclusion:** This Bill is compatible with human rights because it promotes housing affordability and labour mobility while embedding enforceable privacy, deferral, and non-retrospectivity safeguards in operative statutory text.

---

## Chapter 6: Item-by-Item Notes on Clauses

- **Clause 1 (Short Title):** Names the Act.
- **Clause 2 (Commencement):** Clauses 1–4 commence on Royal Assent; Schedules 1, 2, 3, and 5 commence on **1 July 2027** (safely after `C2026A00112` and `C2026A00113` commence on 1 January 2027); Schedule 4 commences by Proclamation (not earlier than 1 July 2027, or 12 months after Royal Assent) to align with bilateral FFA execution.
- **Clause 3 (Schedules):** Gives operative effect to Schedules 1–5.
- **Clause 4 (Independent Review & Annual Monitoring):** Establishes 3-yearly Productivity Commission reviews tabled in Parliament and annual Treasury de-identified dashboards.
- **Schedule 1 (Items 1–2 — ITAA 1997 `Subdivision 40-BD`, `s 995-1(1)`):** Enacts permanent immediate expensing for new productive depreciating assets first used on or after 1 July 2027, excluding residential dwellings (`s 960-580`), luxury cars above the car limit, passive collectibles, and related-party asset shuffling (`s 40-165`), with Part IVC objection rights (`s 40-155(4)`).
- **Schedule 2 (Items 1–3 — ITRA 1986 `s 12AC`, `s 23(2)(b)`, `Schedule 7`):** Inserts `s 12AC` (after `s 12AB` inserted by `C2026A00113`) for annual CPI-only indexation of resident personal tax thresholds floored at 1.000; phases the non-BRE corporate rate from 30.0% to 28.0% by 2031-32 (`s 23(2)(b)`); adds cross-reference note to Schedule 7.
- **Schedule 3 (Items 1–3 — ITAA 1997 `s 118-112`, `s 293-20(1)`, `s 995-1(1)`):** Caps main residence CGT exemption prospectively on post-1-July-2027 gains *exceeding* the indexed `$3,000,000` lifetime cap (with 1 July 2027 market-value cost-base reset, optional CPI indexation of excess cost base, and Part IVC review); aligns `s 293-20(1)` Division 293 threshold to the indexed top personal bracket (`$190,000` in 2027-28).
- **Schedule 4 (Items 1–4 — FFRA 2009 `s 4`, `Part 3D` (`s 15G`–`s 15H`), `s 21(ae)`, `s 22`):** Authorises `s 96` transition grants up to a fixed `$42.4 billion` statutory ceiling across 2027-28 to 2036-37, conditioned on enacted State duty repeal, as-of-right pensioner deferral, 10-year recent-buyer credits, Maintenance-of-Effort (`s 15G(4)-(5)`), and de-identified privacy rules (`s 15G(6)`).
- **Schedule 5 (Items 1–5 — Transitional & Savings):** Protects pre-1-July-2027 contracts, pre-commencement home equity, existing Division 40 pools, and in-flight Part IVC / ART proceedings.

---

## Chapter 7: Institutional Handoff Readiness Ledger (Stage 7)

| Complete & Verified Locally (Exposure-Draft Ready) | External Institutional Sign-Offs Required Before a Live Floor Vote |
|---|---|
| **23 primary sources** ingested and SHA-256-verified in `sources/manifest.json` (ITAA 1997 Comp. 269, ITRA 1986 Comp. 66, FFRA 2009 Comp. 14, uncommenced 2027 Acts `C2026A00112` & `C2026A00113`, ABS 55060DO001/002 2024-25, ABS 643201 Sep 2026, Treasury TEIS 2024-25, Budget 2026-27 BP1). | **Parliamentary Budget Office (PBO) / Treasury Microdata Costing:** Individual taxpayer-level ATO ALife & State Valuer-General microsimulation for exact scoring of `s 118-112`, `s 293-20`, `Subdivision 40-BD`, and State-by-State land tax credit lags. |
| **Full-Act & Future-Law Collision Audit** (`scripts/audit_bill_collisions.py`): Verified 0 collisions; resolved 3 real collisions (`40-BB` → `40-BD`, `12AB` → `12AC`, `15F` → `15G`/`15H`). | **AGS / Solicitor-General Constitutional Clearance:** Mandatory split of Schedule 2 (Rates Imposition) from Assessment/Grants Schedules under **section 55 of the Constitution**; confirmation of `s 96` MoE suspension clause (`s 15G(5)`). |
| **Same-Window 10-Year Ramped Python Model** (`scripts/scenario_model.py`): Verified strict static revenue neutrality (`-0.001%` of GDP) for `S3_Integrated_Ceiling` and `S3_Integrated_Realistic`, with Low/Central/High MEB welfare bands and State spillovers. | **Council on Federal Financial Relations (CFFR) & State First Ministers:** Bilateral execution of the `s 96` FFA Schedule, enactment of State Land Tax & Duty Repeal Bills, and Treasurer's CGC Terms of Reference quarantining Part 3D grants from GST HFE relativities. |
| **Complete 4-Document Exposure Draft Package** (Primary Bill, Companion Rules, `s 96` FFA Schedule, Formal EM) verified by automated Stage 6 validator (`scripts/validate_package.py`). | **Formal OPC Settling & Public Exposure Consultation:** Minimum 8-week stakeholder consultation and final Office of Parliamentary Counsel drafting verification against any 2027 amending Bills introduced before passage. |
