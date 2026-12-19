# Empirical Bottleneck Diagnosis, Instrument Selection, 10-Year Scenario Frontier & Institutional Handoff Ledger

*All verified empirical statistics and illustrative 10-year scenario figures in this report are rendered deterministically by `scripts/render_package_docs.py` directly from `sources/manifest.json`, `data/empirical_actuals.json`, and `data/scenario_results.json` (zero hand-typed numbers; `S0_baseline == 0.0` asserted in all incremental columns).*

---

## 1. Verified Primary Sources & SHA-256 Provenance (`12` Primary Sources)

| Source ID | Official Title | Bytes | SHA-256 (Prefix) | Lines / Records |
| --- | --- | ---: | --- | ---: |
| `epbc_act_1999_comp70_vol1` | EPBC Act 1999 (Compilation No. 70, Vol 1) | 556,461 | `1db5f1689e065e38...` | 7,455 |
| `epbc_act_1999_comp70_vol2` | EPBC Act 1999 (Compilation No. 70, Vol 2) | 362,518 | `41d8d35426077822...` | 5,327 |
| `epbc_act_1999_comp70_vol3` | EPBC Act 1999 (Compilation No. 70, Vol 3) | 678,231 | `1af1eeb38df2dae6...` | 7,316 |
| `ep_reform_act_2025` | Environment Protection Reform Act 2025 (Act No. 68, 2025) | 719,891 | `501a6a1382741a12...` | 8,178 |
| `nepa_act_2025` | National Environmental Protection Agency Act 2025 (Act No. 69, 2025) | 131,467 | `0042a8fb7a89d008...` | 548 |
| `eia_act_2025` | Environment Information Australia Act 2025 (Act No. 63, 2025) | 125,369 | `06a1936db4ebc156...` | 462 |
| `nes_mnes_2026` | National Environmental Standard (Matters of National Environmental Significance) 2026 | 142,062 | `98047e2888a98ade...` | 154 |
| `nes_offsets_2026` | National Environmental Standard (Environmental Offsets) 2026 | 168,074 | `d314b49cb1aeb819...` | 256 |
| `epr_dec_transitional_rules_2026` | Environment Protection Reform (December Commencements) Transitional Rules 2026 | 161,788 | `986ba64b57b3441c...` | 76 |
| `dcceew_epbc_referrals_all` | DCCEEW EPBC Act Referrals Spatial Database (Public Attribute Table, 2000-2026) | 3,233,401 | `3077ed1241e91138...` | 8,150 |
| `abs_cpi_electricity` | ABS Consumer Price Index (All Groups & Electricity, Quarterly 2019-2026) | 18,041 | `b77b2826d03bd46f...` | 94 |
| `abs_ana_agg` | ABS Australian System of National Accounts (Aggregates & Productivity, 2015-2026) | 1,171,052 | `d7a831813171b52e...` | 5,077 |

*Access Control Note (Stage 2 Rule 3):* `aemo.com.au` returned HTTP 403 Forbidden (WAF/anti-bot); access controls were strictly respected without bypass. Empirical baselines are anchored in openly accessible DCCEEW GIS (`8,150` EPBC referrals) and ABS SDMX APIs (`CPI` and `ANA_AGG`).

---

## 2. Empirical Hypothesis Testing (Primary DCCEEW & ABS Data)

| Hypothesis Tested | Primary Data Verdict | Evidence & Statutory Consequence |
| --- | --- | --- |
| **H1: Federal EPBC assessment backlog is dominated by clean energy projects** | **SUPPORTED** | Energy projects represent **176 of 507 (34.7%)** of the entire active federal assessment backlog (Onshore Wind: 61, Storage: 29, Hybrid/Other: 29, Solar: 24, Transmission: 17, Offshore Wind: 9, Gas/Fossil: 4). Median age in assessment is **2.9 years** (55.7% > 2 years). **Retained -> Schedule 1 (`s 87B`, `s 100B(2)`, `s 130A`, `s 132C`).** |
| **H2: Federal-State bilateral duplication in NSW & QLD is a primary binding bottleneck** | **SUPPORTED** | **NSW (72) + QLD (44) = 116 of 173 (67.1%)** of all active energy projects in federal assessment, driven by sequential State EIS + federal Part 9 approval. **Retained -> Schedule 2 (`s 46D`) + FFA Readiness Gate.** |
| **H3: The 2025 Reform Act already solved energy assessment clocks** | **REFUTED** | Direct verbatim audit of `ep_reform_act_2025.txt` confirms `Division 5A` (`s 100B(2)`) has **no statutory clock** (*"as soon as practicable"*), `s 132` RFIs remain uncapped, and no opt-in exists for the 176 legacy in-flight projects. **Targeted by Schedule 1 & Schedule 4 Item 1.** |
| **H4: Repealing `s 487` extended standing is required to clear the energy backlog** | **DROPPED (Narrowed)** | Routine backlog delays are overwhelmingly administrative/bilateral assessment and offset-negotiation lags, not `s 487` litigation. Repealing `s 487` would fail Senate scrutiny and degrade ecological accountability without clearing the 176-project queue. **Dropped `s 487` repeal**; substituted narrow post-financial-close `s 78D` administrative reconsideration finality while expressly preserving `section 487` judicial review. |

---

## 3. Microeconomic Instrument-Selection Audit (Stage 3.5 Gate)

1. **Weitzman (1974) Price-vs-Quantity Switching:** Uses a price-led deterministic Restoration Contribution (`s 134AB`) where marginal ecological damage is smooth/replaceable (clearing 12–24 month offset bargaining immediately upon payment), while enforcing a hard quantity/no-go boundary (`s 134AA`, World Heritage, Ramsar) where marginal ecological damage is steep/irreversible.
2. **Kaplow (1992) Primary Act vs. Disallowable Rules:** Primary Bill holds durable rights, clock accountability, deemed net-gain satisfaction, and FFA Proclamation gates; Companion Disallowable Rules (`01_rule`, `02_rule`) hold adjustable MW/kV thresholds and per-hectare pricing tiers.
3. **Holmstrom-Milgrom (1991) / Hart-Shleifer-Vishny (1997) Anti-Goodhart Guardrails:** Explicitly rejects "deemed approval on clock expiry" (which induces ecological quality shading) in favour of parliamentary delay statements + 50% fee rebates (`s 130A(3)`), paired with independent EIA spatial outcome audits (`Clause 4`, `s 134AB(4)`) and Shleifer (1985) quarterly yardstick benchmarking across States.
4. **Herd-Moynihan (2018) / Ayres-Braithwaite (1992):** Eliminates discretionary exception panels and binary land-offset cliffs; establishes a responsive enforcement pyramid for `s 46D` bilateral accreditation (audit -> 90 days public remediation notice -> suspension of new referrals).

---

## 4. Same-Window 10-Year Ramped Scenario Frontier (FY2027–28 to FY2036–37, Strictly Incremental vs. `S0_baseline`)

*Baseline Verified Inputs: Nominal GDP = \$2,977.66B (ABS `ANA_AGG`); Active Energy Backlog = 176 projects; Median Age = 2.9 yrs (DCCEEW GIS); Electricity CPI +30.8% to +32.0% since 2019-Q1 (ABS `CPI`). All incremental columns strictly satisfy `S0_baseline == 0.0`; absolute ecological escrow levels shown in parentheses.*

| Scenario ID | Speedup | Median Yrs | Eco Boundary | Inc. Gross 10Y | Inc. Public Outlay | Inc. Eco Escrow *(Level)* | Inc. Spillover (Central) | Inc. Net 10Y Value Central (High–Low Spill.) | Inc. Net / Public \$ | Inc. TFP |
| --- | ---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `S0_baseline` | 1.0× | 2.90 | PASS | \$0.00B | \$0.00B | \$0.00B *(\$1.02B)* | \$0.00B | **\$0.00B** (\$0.00B–\$0.00B) | **\$0.00** | +0.0 bps |
| `S1_admin_only` | 1.3× | 2.20 | PASS | \$18.81B | \$0.45B | \$0.29B *(\$1.31B)* | \$-0.15B | **\$18.51B** (\$18.58B–\$18.47B) | **\$8.82** | +3.2 bps |
| `S2_realistic` | 2.6× | 1.10 | PASS | \$53.74B | \$0.60B | \$1.89B *(\$2.90B)* | \$-0.65B | **\$53.79B** (\$54.08B–\$53.59B) | **\$23.91** | +11.5 bps |
| `S2_ceiling` | 3.2× | 0.90 | PASS | \$69.31B | \$0.57B | \$1.89B *(\$2.90B)* | \$-0.80B | **\$69.54B** (\$69.90B–\$69.30B) | **\$31.33** | +14.4 bps |
| `S3_tech_rez` | 7.2× | 0.40 | PASS | \$64.36B | \$1.60B | \$1.89B *(\$2.90B)* | \$-0.70B | **\$63.46B** (\$63.78B–\$63.25B) | **\$19.53** | +17.1 bps |
| `S4_naive_dereg_10x` | 10.0× | 0.30 | FAIL | \$40.36B | \$-0.25B | \$-1.02B *(\$0.00B)* | \$11.15B | **\$29.46B** (\$24.44B–\$32.81B) | **\$21.04** | +4.0 bps |
| `S5_repeal_100x` | 100.0× | 0.03 | FAIL | \$34.72B | \$-0.60B | \$-1.02B *(\$0.00B)* | \$26.65B | **\$8.67B** (\$-3.33B–\$16.66B) | **\$8.25** | +1.4 bps |

### Cost-of-Delay (WACC) & Component Sensitivity Decomposition (`S2_realistic`)

| Delay-Cost Sensitivity Case | Pre-FID Carry Rate | Grid Delay Cost | TFP Mult. | Carry / WACC Savings (% share) | Avoided Grid Spillover (% share) | TFP / GDP Uplift (% share) | Gross 10Y Benefit | Inc. Net 10Y Value | Inc. Net / Public \$ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Conservative / Low Delay Cost** | 2.5% | \$1.00B/yr | 0.60× | \$8.70B (27.5%) | \$5.30B (16.8%) | \$17.60B (55.7%) | **\$31.60B** | **\$31.65B** | **\$14.07** |
| **Central Case (Headline)** | 4.5% | \$1.65B/yr | 1.00× | \$15.66B (29.1%) | \$8.75B (16.3%) | \$29.33B (54.6%) | **\$53.74B** | **\$53.79B** | **\$23.91** |
| **High WACC / High Delay Cost** | 7.0% | \$2.25B/yr | 1.35× | \$24.37B (32.1%) | \$11.93B (15.7%) | \$39.59B (52.2%) | **\$75.89B** | **\$75.94B** | **\$33.75** |

**Spillover Inflection Point:** Beyond `S2_realistic` / `S3_tech_rez`, unpriced deregulation (`S4_naive_dereg_10x`: +\$11.15B incremental spillover) and statutory repeal (`S5_repeal_100x`: +\$26.65B incremental spillover) breach the ecological spillover boundary and collapse incremental net 10-year value from **\$53.79B** down to **\$8.67B** (and **\$-3.33B** under High spillover).

---

## 5. Stage 7 — Honest Institutional Handoff Ledger

| Complete & Verified Locally (Exposure-Draft Ready) | External Institutional Sign-Offs Required Before a Live Floor Vote |
| --- | --- |
| **12 SHA-256-verified primary sources** ingested and indexed (`epbc_act_1999_comp70_vol1..3`, `ep_reform_act_2025`, `nepa_act_2025`, `eia_act_2025`, 2026 NES instruments, 8,150 DCCEEW EPBC referrals, ABS CPI & National Accounts). | **Treasury & Parliamentary Budget Office (PBO) Microdata Costing:** Full project-level CapEx, NEM wholesale price dispatch (with direct AEMO 2026 ISP workbook ingestion), and GST/company-tax general-equilibrium scoring. |
| **Full Stage 4 Collision Audit** across EPBC Compilation 70, `C2025A00068` (including 1 Dec 2026 commenced-but-unincorporated schedules), and `C2025A00069`; zero occupied section collisions (`46D`, `78D`, `87B`, `130A`, `132C`, `134AB`, `134AC`). | **AGS / Solicitor-General Constitutional Clearance:** Formal opinion on `s 55` (taxation vs. voluntary election fee for `s 134AB` Restoration Contributions), `s 51(xxix)` executive delegation bounds for `s 46D`, and `s 83` appropriation authority for `s 130A(3)(b)` fee rebates. |
| **Complete 4-Part Exposure Draft Package:** Primary OPC Bill (`4` Schedules), 2 Companion Disallowable Rules (zero blank-cheque delegation), FFA Readiness Schedule (\$420M fixed ceiling), and Formal EM (Scrutiny of Bills, Constitutional Flags, PJCHR Human Rights, Cost-of-Delay Decomposition). | **Threatened Species Scientific Committee & Restoration Contributions Holder Calibration:** Final bioregional calibration of `02_rule` per-hectare replacement rates and `s 134AA(1)` no-go species lists before instrument registration. |
| **Automated Verification Suite (`scripts/validate_package.py`):** Hash integrity, `S0 == 0.0` incremental assertion, formula dimension checks (`0.65×WPI + 0.35×CPI`), cross-file grep, zero-placeholder check, and bi-directional EM ↔ Bill ↔ Rules sync passing with exit code `0`. | **Intergovernmental & Parliamentary Execution:** National Cabinet / State Ministerial signatures on the FFA Schedule (specifically NSW & QLD), Exposure Draft public consultation, and Senate Environment & Communications Legislation Committee inquiry. |
