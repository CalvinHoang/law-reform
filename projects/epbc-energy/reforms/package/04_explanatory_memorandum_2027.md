# EXPOSURE DRAFT — EXPLANATORY MEMORANDUM

**THE PARLIAMENT OF THE COMMONWEALTH OF AUSTRALIA**

**HOUSE OF REPRESENTATIVES**

# Environment Protection and Biodiversity Conservation Amendment (Clean Energy and Critical Infrastructure Throughput) Bill 2027

**EXPLANATORY MEMORANDUM**

*(Circulated by authority of the Minister for the Environment and Water)*

---

## 1. Abbreviations

| Abbreviation | Meaning |
| --- | --- |
| **ABS** | Australian Bureau of Statistics |
| **AEMO** | Australian Energy Market Operator |
| **AGS** | Australian Government Solicitor |
| **EIA** | Environment Information Australia (established under the *Environment Information Australia Act 2025*) |
| **EPBC Act** | *Environment Protection and Biodiversity Conservation Act 1999* (Cth) |
| **EP Reform Act 2025** | *Environment Protection Reform Act 2025* (No. 68, 2025) |
| **FFA** | Federation Funding Agreement |
| **ISP** | Integrated System Plan |
| **MNES** | Matters of National Environmental Significance |
| **NEPA** | National Environmental Protection Agency (established under the *National Environmental Protection Agency Act 2025*) |
| **NES** | National Environmental Standard (2026 instruments) |
| **PJCHR** | Parliamentary Joint Committee on Human Rights |
| **REZ** | Renewable Energy Zone |
| **RFI** | Request for Further Information |
| **TFP** | Total Factor Productivity |

---

## 2. General Outline and Empirical Diagnosis

The *Environment Protection and Biodiversity Conservation Amendment (Clean Energy and Critical Infrastructure Throughput) Bill 2027* amends the *Environment Protection and Biodiversity Conservation Act 1999* (EPBC Act) and the *National Environmental Protection Agency Act 2025* to resolve four empirically verified statutory bottlenecks left unaddressed by the *Environment Protection Reform Act 2025* (No. 68, 2025):

1. **Unbounded Streamlined Assessment Timelines & Stop-the-Clock Drift:** Primary DCCEEW referral records (`dcceew_epbc_referrals_all.csv`, N = 8,150) show **176 active energy projects** currently in federal assessment (**34.7%** of the entire 507-project Commonwealth assessment backlog), with a verified median age since referral of **2.9 years** (55.7% older than 2 years). Although the *Environment Protection Reform Act 2025* introduced Division 5A (streamlined assessment), subsection `100B(2)` requires recommendation reports only *"as soon as practicable"*, leaving stop-the-clock further information requests under `s 132` uncapped and providing no opt-in pathway for legacy in-flight projects.
2. **Federal-State Duplication in Priority REZs:** **116 of 173 (67.1%)** active energy projects in federal assessment are concentrated in NSW (72) and QLD (44), where projects undergo sequential State EIS and federal Part 9 approval. Schedule 2 introduces `s 46D` single-touch REZ accreditation, gated strictly behind a Proclamation tied to verified FFA readiness milestones.
3. **Bespoke Offset Negotiation Friction vs. Ecological Spillover Protection:** Schedule 3 introduces `s 134AB` deterministic Restoration Contributions (priced at full ecological replacement cost multiplied by a **1.25× net-gain liquidity buffer**), granting immediate deemed satisfaction of the `s 527K` net gain test upon payment while preserving a hard quantity/no-go boundary for World Heritage properties, Ramsar wetlands, and `s 134AA(1)` irreplaceable habitats.
4. **Post-Financial-Close Reconsideration Uncertainty (Preserving `section 487` Standing):** Schedule 1 inserts `s 78D` to narrow post-financial-close `s 78A` reconsideration requests to genuinely new evidence of unacceptable impact (`s 527F`), while **explicitly preserving `section 487` judicial review standing untouched** because primary data confirms that routine delays are driven by administrative/bilateral assessment pipelines rather than `s 487` litigation.

---

## 3. Financial Impact Statement (Same-Window 10-Year Ramped Scenarios: FY2027–28 to FY2036–37)

*Methodological Separation & Baseline-Equals-Zero Convention:* Primary historical baselines (Australian nominal GDP of **\$2,977.66B** from ABS `ANA_AGG`, 176 active energy projects in assessment from DCCEEW GIS) are **verified primary data**. All forward 10-year projections below are **illustrative parametric scenario ranges** computed deterministically by `scripts/scenario_model.py` over the exact 10-year window **FY2027–28 to FY2036–37** (real FY2026–27 AUD). Every incremental row below is strictly incremental relative to `S0_baseline` (asserted `S0 == 0.0` in Python), with absolute 10-year levels reported separately. Formal microdata actuarial costing by Treasury and the Parliamentary Budget Office (PBO) is required before introduction.

| Metric (10-Year Window: FY2027–28 to FY2036–37) | Status Quo (`S0_baseline`) | Recommended Package — Friction-Adjusted Realistic (`S2_realistic`) | Recommended Package — Theoretical Ceiling (`S2_ceiling`) |
| --- | ---: | ---: | ---: |
| **Target Median Assessment Duration (Years, Level)** | 2.90 | **1.10** | 0.90 |
| **Throughput Multiple vs. Baseline** | 1.0× | **2.6×** | 3.2× |
| **Incremental 10-Year Public Fiscal Outlay (\$B)** | \$0.00B | **\$0.60B** *(FFA \$0.42B + Digital \$0.18B)* | \$0.57B |
| **Incremental Proponent Ecological Escrow (\$B)** *(Absolute Level)* | \$0.00B *(\$1.02B)* | **+\$1.89B** *(\$2.90B)* | +\$1.89B *(\$2.90B)* |
| **Incremental Gross Economic & Grid Benefit (\$B)** | \$0.00B | **\$53.74B** | \$69.31B |
| **Incremental Spillovers vs. S0 — Central (\$B)** *(neg. = avoided)* | \$0.00B | **\$-0.65B** | \$-0.80B |
| **Incremental Net 10Y Value — Central [Low–High Spillover] (\$B)** | \$0.00B | **\$53.79B** [\$53.59B–\$54.08B] | \$69.54B |
| **Incremental Net Value per Public Dollar (Central)** | \$0.00 | **\$23.91** | \$31.33 |
| **Incremental Steady-State TFP / GDP Level Gain (bps)** | 0.0 bps | **+11.5 bps** | +14.4 bps |
| **Illustrative Incremental 10Y Tax Dividend (\$B)** | \$0.00B | **\$7.04B** | \$9.42B |

### Cost-of-Delay (WACC) & Component Sensitivity Decomposition (`S2_realistic`)

To provide full transparency on how much of the headline `\$53.74B` gross economic benefit (and `\$23.91` net value per public dollar) is driven by cost-of-delay assumptions, the table below decomposes `S2_realistic` across Conservative/Low, Central, and High WACC/delay-cost parameter bands:

| Delay-Cost Sensitivity Case | Pre-FID Carry Rate | Grid Delay Cost | TFP Mult. | Carry / WACC Savings (% share) | Avoided Grid Spillover (% share) | TFP / GDP Uplift (% share) | Gross 10Y Benefit | Inc. Net 10Y Value | Inc. Net / Public \$ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Conservative / Low Delay Cost** | 2.5% | \$1.00B/yr | 0.60× | \$8.70B (27.5%) | \$5.30B (16.8%) | \$17.60B (55.7%) | **\$31.60B** | **\$31.65B** | **\$14.07** |
| **Central Case (Headline)** | 4.5% | \$1.65B/yr | 1.00× | \$15.66B (29.1%) | \$8.75B (16.3%) | \$29.33B (54.6%) | **\$53.74B** | **\$53.79B** | **\$23.91** |
| **High WACC / High Delay Cost** | 7.0% | \$2.25B/yr | 1.35× | \$24.37B (32.1%) | \$11.93B (15.7%) | \$39.59B (52.2%) | **\$75.89B** | **\$75.94B** | **\$33.75** |

*Key Sensitivity Takeaway:* Even under the **Conservative / Low Delay Cost** case (2.5% real carry rate, \$1.00B/yr grid spillover, 0.60× TFP elasticity), `S2_realistic` generates **\$31.65B** in incremental 10-year net value (**\$14.07** per public dollar). In the Central case, **54.6%** of gross value comes from lower industrial energy cost TFP/GDP uplift, **29.1%** from pre-FID capital carrying savings, and **16.3%** from avoided NEM grid-reliability spillover.

**Direct Budget Impact:** The Bill requires an illustrative 4-year FFA grant appropriation of **\$420.0M** (FY2027–28 to FY2030–31) plus **\$180.0M** over 10 years for EIA spatial mapping and NEPA fast-track administration (\$0.60B total incremental outlay). Proponent-funded Restoration Contributions (**\$2.90B** absolute level / **+\$1.89B** incremental over 10 years) are ring-fenced in the Restoration Contributions Special Account and are budget-neutral to general revenue.

---

## 4. Regulation Impact, Consultation Protocol & Post-Implementation Monitoring

- **Consultation Protocol:** Exposure Draft consultation (minimum 6 weeks) with State/Territory planning and environment departments (NSW, QLD, VIC, WA, TAS, SA, NT), AEMO, Clean Energy Council, Threatened Species Scientific Committee, Restoration Contributions Advisory Committee, First Nations Land Councils, and environmental legal groups.
- **Anti-Quality-Shading Monitoring (Clause 4 & `s 134AB(4)`):** To prevent regulatory multitasking distortion (cutting assessment time by degrading ecological scrutiny), Clause 4 mandates quarterly public reporting by NEPA of both **speed metrics** (median/75th-percentile business days, stop-the-clock days, fee rebates) and **independent ecological outcome audits** conducted by the Head of EIA using spatial verification, plus a mandatory 3-year Independent Statutory Review.
- **Deliberate Policy Trade-Offs Stated Candidly:**
  1. *No Deemed Approval on Clock Expiry:* Failure to decide within the clock under `s 130A(3)` expressly **does not constitute a deemed approval**; instead it triggers parliamentary tabling of reasons and a 50% assessment fee rebate—deliberately trading off absolute deadline certainty to protect irreplaceable MNES against regulatory rubber-stamping.
  2. *Narrowed `s 78D` Reconsideration Post-FID:* Limits third-party `s 78A` administrative reconsideration after financial close to genuinely new evidence of unacceptable impact (`s 527F`), trading off routine post-FID administrative reopening for lower clean-energy financing WACC while preserving full `section 487` Federal Court judicial review.

---

## 5. Senate Scrutiny of Bills & Constitutional Risk Flags

### Senate Standing Committee for the Scrutiny of Bills
1. **Delegation of Legislative Power (`s 87B(4)`, `s 134AB(2)`):** Operational MW/kV eligibility thresholds and per-hectare Restoration Contribution pricing tiers are placed in **disallowable legislative instruments** subject to full parliamentary scrutiny and disallowance under section 42 of the *Legislation Act 2003*, and are published concurrently as Companion Exposure Draft Rules (`01_rule` and `02_rule`) so Parliament does not vote on an empty shell.
2. **Administrative Review & Judicial Review:** Decisions under `s 87B`, `s 130A`, and `s 134AB` remain subject to judicial review under the *Administrative Decisions (Judicial Review) Act 1977* and section 75(v) of the Constitution. Section 487 extended standing is expressly preserved by `s 78D(3)(b)`.
3. **Retrospectivity / Transitional Fairness:** Schedule 4, item 1 provides a strictly *voluntary* opt-in for in-flight energy projects and protects all existing approvals and pre-commencement court proceedings (Schedule 4, item 2).

### Constitutional Heads of Power & AGS / Solicitor-General Clearance Flags
The Bill relies primarily on the external affairs power (`s 51(xxix)` — biodiversity/World Heritage/Ramsar treaties), corporations power (`s 51(xx)`), trade and commerce power (`s 51(i)`), and grants power (`s 96` — for the companion FFA Schedule). **Formal AGS / Solicitor-General clearance is required prior to introduction on three specific risks:**
1. **`s 134AB` Restoration Contributions & `s 55` of the Constitution (Taxation vs. Fee for Service / Regulatory Charge):** Whether a deterministic Restoration Contribution elected by a proponent under `s 134AB(2)` constitutes a voluntary statutory election/fee or a tax requiring a separate imposing Act under section 55 of the Constitution.
2. **`s 46D` Bilateral Accreditation & Executive Accountability:** Ensuring State-level `s 46D` approval decisions do not impermissibly abdicate Commonwealth legislative responsibility under `s 51(xxix)` treaty obligations (mitigated by mandatory NES consistency and `s 46D(4)` suspension powers).
3. **`s 130A(3)(b)` Fee Rebates & `s 81`/`s 83` Appropriation Authority:** Confirming the NEPA operating appropriation or a dedicated standing appropriation supports automatic 50% assessment fee refunds without breaching `s 83`.

---

## 6. Statement of Compatibility with Human Rights

*Prepared in accordance with Part 3 of the* Human Rights (Parliamentary Scrutiny) Act 2011 *(Cth).*

This Bill is compatible with the human rights and freedoms recognised or declared in the international instruments listed in section 3 of the *Human Rights (Parliamentary Scrutiny) Act 2011*.

- **Right to an Adequate Standard of Living & Health (ICESCR Articles 11 & 12):** By accelerating clean energy generation, storage, and transmission delivery (addressing a +30.8%–32.0% electricity CPI rise since 2019-Q1) while enforcing a hard no-go ecological boundary (`s 134AA`, World Heritage, Ramsar) and funding \$2.90B in net-gain biodiversity restoration, the Bill promotes both affordable, reliable electricity and a healthy environment.
- **Right to Privacy (ICCPR Article 17):** Schedule 4, item 3 expressly prohibits the publication of personal information (within the meaning of the *Privacy Act 1988*) or commercially confidential trade secrets in quarterly monitoring reports (`Clause 4`) or delay statements (`s 130A`).
- **Right to a Fair Hearing & Access to Justice (ICCPR Article 14):** Section `78D(3)(b)` expressly preserves extended judicial review standing under `section 487` and Federal Court access. Narrowing post-FID administrative reconsideration under `s 78D(2)` is proportionate and preserves reopening for genuinely new evidence of unacceptable impact (`s 527F`).
- **Rights of Indigenous Peoples (UNDRIP / Cultural Heritage):** Existing *National Environmental Standard (Community Engagement) 2026* and *Aboriginal and Torres Strait Islander Heritage Protection Act 1984* consultation obligations are left intact and remain mandatory prerequisites for `s 87B` completeness and `s 46D` REZ accreditation.

---

## 7. Notes on Clauses and Schedules

- **Clauses 1–3:** Standard OPC Short Title, 3-column Commencement Table (including Proclamation readiness gate for Schedule 2, item 1), and Schedules clause.
- **Clause 4:** Establishes quarterly public yardstick reporting by the NEPA CEO (tabled within 5 sitting days) and a mandatory 3-year Independent Statutory Review.
- **Schedule 1 (Items 1–5):** Inserts `s 78D` (post-FID reconsideration finality preserving `section 487`), `s 87B` (streamlined pathway + 10-business-day completeness gate), amends `s 100B(2)` (60 business days report ceiling), inserts `s 130A` (25 business days approval clock + parliamentary reasons + 50% fee rebate; does not constitute a deemed approval), and inserts `s 132C` (single-round consolidated RFI capped at 30 business days).
- **Schedule 2 (Items 1–2):** Inserts `s 46D` (single-touch REZ accreditation gated by FFA readiness and biennial EIA spatial audits with a 90 days public remediation notice and suspension pyramid) and amends `s 157C(2)` (adds electricity system security and actionable ISP throughput to national-interest considerations).
- **Schedule 3 (Item 1):** Inserts `s 134AB` (deterministic Restoration Contribution payment conferring deemed satisfaction of `s 527K` net gain test outside `s 134AA`/Ramsar/World Heritage no-go zones, with 1.25× liquidity buffer and 80%/36-month acquittal rule) and `s 134AC` (dimension-checked `0.65 × WPI + 0.35 × CPI` annual indexation).
- **Schedule 4 (Items 1–5):** Provides a 90-day voluntary opt-in for the 176 in-flight energy projects without re-exhibition (Item 1), savings for existing approvals and court proceedings (Item 2), privacy/FOI protection (Item 3), transitional rules power (Item 4), and NEPA Act 2025 `s 13(1)` consequential function (Item 5).
