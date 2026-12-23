# Explanatory Memorandum: *Competition and Consumer Amendment (Repeal of Gatekeeping Regimes) Bill 2027*

> **Single Source of Truth:** Every fiscal and economic figure in this Explanatory Memorandum is cited verbatim from `packages/competition_cca/results.json` (generated solely by `packages/competition_cca/model.py`). Every statutory reference is verified against `packages/competition_cca/clause_map.json` and `sources/extracted/cca_2010_vol1.txt` / `cca_2010_vol2.txt` (Compilation No. 168, `C2026C00486`).

---

## 1. Abbreviations Table

| Abbreviation | Full Term |
| --- | --- |
| ABS | Australian Bureau of Statistics |
| ACCC | Australian Competition and Consumer Commission |
| ACL | Australian Consumer Law (Schedule 2 to the CCA) |
| ACE | Australian Centre for Evaluation |
| AGS | Australian Government Solicitor |
| BLADE | Business Longitudinal Analysis Data Environment |
| CCA | *Competition and Consumer Act 2010* (Cth) |
| CGC / HFE | Commonwealth Grants Commission / Horizontal Fiscal Equalisation |
| CRF | Consolidated Revenue Fund |
| GNI | Gross National Income |
| GVA | Gross Value Added |
| LOO | Leave-One-Out (per-clause attribution) |
| MEB | Marginal Excess Burden |
| NCC | National Competition Council |
| NCP | National Competition Policy |
| NPV | Net Present Value |
| OIA | Office of Impact Analysis |
| OPC | Office of Parliamentary Counsel |
| PBO | Parliamentary Budget Office |
| PLIDA | Person Level Integrated Data Asset |
| RBM | Regulatory Burden Measurement |
| SLC | Substantial Lessening of Competition |

---

## 2. General Outline, Original Statutory Purpose Audit & Veto-Player Feasibility Map

### General Outline
The *Competition and Consumer Amendment (Repeal of Gatekeeping Regimes) Bill 2027* applies a **Delete-first** structural reform to the *Competition and Consumer Act 2010* (Cth) (`C2026C00486`, Compilation No. 168), removing three high-friction ex ante Federal gatekeeping regimes while preserving core ex post judicial competition enforcement (`s 50(1)–(2)` and Part IV cartel prohibitions), voluntary Part VII `s 88` authorisations (restored by repealing `s 88(1A)`), and voluntary opt-in industry codes:
1. **Schedule 1 — Repeal of Mandatory Suspensory Merger Control (`Part IVA`, `Division 1A of Part IV` & `s 50(3)`):** Repeals mandatory pre-merger notification (`s 45AW`), mandatory standstill (`s 45AY`), automatic statutory voidness `ab initio` (`s 45AZA`), Part IVA (`ss 51ABA–51ABE` et seq.), anti-scale "creating, strengthening or entrenching a substantial degree of power" deeming (`s 50(3)–(3B)`), and all itemised Part I/II/III/IV/VI/IX consequential provisions (`ss 2B(1)(d), 2BA, 4(1), 4A(5A), 5(1)(fa), 6(2)(h), 6(5C)–(5E), 29(1A)(a), 37, 45AMA, 45AT(3)–(4), 50(5B), 50A(1A), 50A(7A), 51(1C)(b), 51(2)(e), 76(4AA), 77D, 77E, 80(1A), 80AD, 81B, 88(1A), Part IX Divs 1A–1B [ss 100A–100T], ss 111–112`).
2. **Schedule 2 — Repeal of Part IIIA National Access Regime (`ss 44B, 44G, 44H` et seq.):** Repeals Part IIIA and all itemised consequentials (`ss 4N, 6AA(2), 29(1A)(a), 29J(2), 29O, 53ZY(3)(b)`), eliminating regulatory hold-up on sunk private transport, port, rail, and logistics capital investment.
3. **Schedule 3 — Repeal of Mandatory B2B Industry Codes (`Part IVB`) and News Media Bargaining Code (`Part IVBA`):** Restricts Part IVB (`ss 51ACA, 51ACB, 51AE`) strictly to voluntary opt-in codes, repeals executive mandatory code-making and civil-penalty powers (`Div 2A`, `s 51AE(1A)–(2B)`, `s 51AF`), and repeals `Part IVBA` (`s 52A` et seq.) alongside all itemised Part I/II/VI consequentials (`ss 2B(1)(aaa), 5(1)(aa), 29(1A)(a), 76(1)(a)(iaa)/(iv), 76(1A) items 4–7, 76(4A), 80(1)(a)(iiaa), 87(1)/(1A)/(1C)`).
4. **Schedule 4 — Application, Saving and Transitional Provisions:** Provides formulaic 100%/50% Part IVA fee refunds backed by a standing Consolidated Revenue Fund appropriation (`s 83` Constitution), immediate title validation extinguishing `s 45AZA` title-clouding without private gaming triggers, full statutory enforcement continuation for existing Part IIIA declarations/undertakings/determinations/notified disputes until expiry, explicit full repeal of named mandatory code regulations (eliminating zombie instruments), and preservation of all pre-commencement accrued civil rights and commercial contracts.

### Original Statutory Purpose Audit (`stage_2_5_purpose_audit`)
- **Part IVA & Division 1A (enacted 2024, commenced 1 Jan 2026):** Intended to align Australia with overseas mandatory suspensory merger regimes; in practice imposes ex ante permit delays, voidness risk, and anti-scale chilling across corporate M&A where 50 years of voluntary judicial `s 50` enforcement functioned effectively. Verdict: **REMOVE**.
- **Part IIIA (enacted 1995):** Intended to open legacy state-owned vertically integrated monopolies; in practice triggered multi-decade private-infrastructure declaration litigation deterring greenfield port and rail investment. Verdict: **REMOVE**.
- **Part IVB Mandatory Codes (1998) & Part IVBA (2021):** Expanded from voluntary franchising disclosure into sector-specific executive B2B contracting and compulsory media-subsidy arbitration. Verdict: **REMOVE (mandatory codes & Part IVBA) / KEEP (voluntary opt-in codes)**.

### Institutional & Constitutional Feasibility Map (In Scope)
- **Federal-Pure Enactment (Zero State IGA Veto):** Unlike Schedule 2 (Australian Consumer Law), Parts IIIA, IV, IVA, IVB, and IVBA operate directly under Commonwealth constitutional heads of power (`s 51(xx)` corporations power and `s 51(i)` trade and commerce power). No State/Territory intergovernmental consent is required to enact Schedules 1 to 4.
- **Uncommenced Amending Act Collision Audit:** Verified via `packages/competition_cca/collision_audit.json` against *Competition and Consumer Amendment (Unfair Trading Practices) Act 2026* (`C2026A00064`, comm. 1 July 2027, Schedule 2 ACL only) and *Domestic Gas Reservation (Consequential Amendments) Act 2026* (`C2026A00121`, comm. 1 Jan 2027, Schedule 1 Part IVBB / Schedule 2 Gas Market Code). Zero substantive textual collisions exist.
- **High Court `s 51(xxxi)` & `s 83` Constitution:** Repealing statutory regulatory regimes does not acquire property (*Health Insurance Commission v Peverill* (1994); *JT International SA v Commonwealth* (2012)), and Schedule 4 preserves existing Part IIIA declarations, undertakings, active arbitrations, and commercial contracts. Schedule 4 item 1(3) provides an explicit standing CRF appropriation (`s 83`) for Part IVA fee refunds.
- **Cross-Statute Note (News Bargaining Incentive):** Repealing Part IVBA removes compulsory arbitration under the CCA; if any separate tax-based News Bargaining Incentive operates under Commonwealth tax legislation, a separate tax-amendment Bill (subject to `s 55` of the Constitution) would be required to repeal that tax measure.

---

## 3. Ledger A — Financial Impact Statement (Charter of Budget Honesty / PBO)

> **Ledger A Convention:** Reports strictly direct Commonwealth fiscal impacts over 10 years (nominal AUD billions), net of foregone Part IVA cost-recovery filing fees. Second-round macroeconomic tax-receipt feedback and private compliance/productivity gains are strictly excluded (`S0 == 0.0` baseline). Underlying Cash Balance and Accrual Fiscal Balance impacts are equal for direct departmental operating outlays and fee receipts. State/Territory budgets are not directly affected. *Transitional footnote:* One-off Year-1 statutory fee refunds for lapsed Part IVA notifications (Schedule 4 item 1(2)) and residual administration of saved Part IIIA undertakings/determinations (Schedule 4 item 3(1)) represent minor transitional timing offsets (single-digit $M) absorbed within the Year-1 departmental profile.

| Schedule / Component | 10-Year Nominal Net Fiscal Saving ($B) | Annualised Nominal Saving ($M/yr) | Key Budget Mechanism |
| --- | ---: | ---: | --- |
| **Schedule 1** (Part IVA, Div 1A & s 50(3) Repeal) | `$0.050B` | `$5.0M` | ACCC merger-assessment & Tribunal outlays saved **strictly net of foregone Part IVA filing fees** |
| **Schedule 2** (Part IIIA National Access Regime Repeal) | `$0.120B` | `$12.0M` | NCC declaration inquiries & ACCC Part IIIA arbitration outlays saved |
| **Schedule 3** (Part IVB Mandatory Codes & Part IVBA Repeal) | `$0.200B` | `$20.0M` | ACCC mandatory-code enforcement, Franchise Register & Part IVBA oversight outlays saved |
| **Total Main Maximal Bill (Ledger A)** | **`$0.370B`** | **`$37.0M`** | **Net direct Commonwealth fiscal saving (nominal, 10-year)** |

---

## 4. Ledger B — Economic Impact & Conservative Static Lower-Bound Floor (OIA Framework)

> **Layer 2 Conservative Floor Label:** All NPV figures below represent the **conservative 10-year static lower-bound floor** (real AUD billions, discounted at OIA 7% central with 3% and 10% sensitivities). Direct fiscal savings and MEB are applied strictly once inside `core/blocks/flows_to_gni.py` (never double-counted inside `entry_barrier`). Compounding frontier dynamism, startup-exit valuation upside, and Baumol talent-reallocation gains are documented qualitatively in `diagnosis.md` and excluded from `results.json`.

### Headline GNI per Existing Resident Impact
- **10-Year Real GNI NPV @ 7% (Central):** **`$10.217B`**
- **Discount-Rate Sensitivities:** **`$12.518B`** (3% real) | **`$8.883B`** (10% real)
- **Correlated Monte Carlo Uncertainty (2,000 draws):** **P10 `$4.544B`** | **P50 `$9.852B`** | **P90 `$18.251B`**
  - *Seed stability check:* Alternate seeds (`20261221`, `20261320`) produce P10 `$4.294B`/`$4.437B`, P50 `$9.664B`/`$9.661B`, P90 `$17.446B`/`$17.600B`.
- **Annual Real GNI Level Delta:** `$1.326B` (Year 1) rising to `$1.677B` (Year 10) as Schedule 2 private port/rail infrastructure capacity clears its 2.5-year physical construction lead time (applied strictly once via `apply_lead_ramp`). *Phase-in caveat:* Schedule 1 credits full static deal-delay savings from Year 1, whereas complex post-merger operational integration can phase in over 6–18 months.
- **Annual Real GNI per Existing Resident:** **`+$47.39`** (Year 1) rising to **`+$59.90`** (Year 10) per existing Australian resident.
- **Regulatory Touchpoints Delta (Schedule 3):** **`-4.5` touchpoints per regulated firm per year** (`micro_diagnostics.code_touchpoints_delta_per_firm`).

### Per-Clause Leave-One-Out (LOO) Attribution & Explicit Losers

| Clause Unit | 10-Yr Budget ($B nom) | 10-Yr GNI NPV @ 7% ($B real) | MC P10 / P90 ($B) | Explicit Losers & Class |
| --- | ---: | ---: | --- | --- |
| **Schedule 1** (Part IVA, Div 1A & s 50(3)) | `$0.050B` | `$8.521B` | `$3.219B` / `$15.921B` | Competition-law/economic merger consultancies (`rent`); inefficient incumbent rivals (`rent`) |
| **Schedule 2** (Part IIIA Access Regime) | `$0.120B` | `$0.895B` | `$0.306B` / `$1.914B` | Opportunistic third-party access litigants (`rent`); access-declaration advisers (`rent`) |
| **Schedule 3** (Part IVB Mandatory Codes & IVBA) | `$0.200B` | `$0.801B` | `$0.315B` / `$1.474B` | Incumbent media groups under Part IVBA (`rent`); code/mediation intermediaries (`rent`); small franchisees/growers (`can_adjust`) |
| **Interaction Residual** | — | `$0.0002B` | — | Near-linear separability across non-overlapping bases |

### Cross-Package Non-Overlapping GVA Audit
To eliminate cross-package base double-counting against active packages (`packages/epbc_energy/` claiming Mining, Utilities, Construction; `packages/fair_work/` claiming Retail, Accommodation & Food, Health ex-NDIS), this package applies:
- **Schedule 1** strictly to **`$757.720B`** of non-overlapping ABS 5204 Table 5 FY25-26 GVA (Manufacturing, Wholesale, Info Media & Telecoms, Financial & Insurance Services, Professional Services), scaled to the M&A-contestable share (`15%–35%`).
- **Schedule 2** strictly to **`$134.591B`** of non-overlapping Transport, Postal & Warehousing GVA, scaled to Part IIIA-exposed private facilities (`20%–45%`) and gated by a single 1.5–4.0 year physical construction lead-time ramp.
- **Schedule 3** strictly via OIA RBM compliance-hour savings (`compliance_burden.py`, zero GVA overlap).

### Material Uncertainty Drivers (OAT Variance Share > 10%)
1. `cca_merger_wedge_pct` (65.9% variance share; NPV7 swing `$5.478B` to `$16.894B`; assumption — Evidence Grade D pending post-2026 Australian Part IVA outturn data).
2. `cca_merger_exposed_gva_share` (23.5% variance share; NPV7 swing `$6.812B` to `$13.622B`; assumption — Evidence Grade C/D).

### External Benchmark Sanity & Contradicting-Evidence Disclosure
- **PC (2024) Benchmark (`pc_ncp_modelling_2024`):** The Productivity Commission estimates revitalised economy-wide National Competition Policy reforms lift annual GDP by `$26B–$45B` (1.0%–1.7% of GDP). Our central annualised real GNI uplift (`$1.33B–$1.68B/yr`, or ~5%–6.5% of PC's lower bound) is strictly conservative and well within `<= 2.0×` benchmark bounds.
- **Candid Contradicting-Evidence Disclosure:**
  1. *Type II merger enforcement risk:* Repealing mandatory suspensory pre-notification increases the risk that a genuinely anticompetitive "stealth" or serial acquisition completes before ACCC detection, requiring costlier ex post Federal Court divestiture under `s 50(1)–(2)`.
  2. *Fiscal offset:* Because Part IVA is cost-recovered via filing fees, Schedule 1's net fiscal saving (`$0.050B` over 10y) is small and could be slightly negative (`-$0.015B/yr` low bound) if Part IVA filing fees exceeded marginal ACCC administration costs.
  3. *Bottleneck monopoly risk:* Repealing Part IIIA relies on state concession contracts, sector-specific regimes, and general `s 46` misuse-of-market-power law to police genuine natural-monopoly bottlenecks; if a private bottleneck owner exercises hold-up against upstream users, ex post `s 46` litigation is slower than ex ante access pricing.

---

## 5. Optional Module Ledger (Severable Schedules, Off by Default)

| Module | Title | Default | 10-Yr Fiscal ($B nom) | 10-Yr GNI NPV @ 7% ($B real) | Risk Addressed |
| --- | --- | --- | ---: | ---: | --- |
| **Module A** | 24-Month Voluntary Informal Merger Clearance Desk (Non-Suspensory) | Off | `-$0.024B` | `-$0.006B` | Transitional upfront comfort for complex cross-border M&A deals while restoring ex post s 50 norms. |
| **Module B** | 18-Month Small-Business Franchise & Agribusiness Mediation Voucher (24-Month Statutory Sunset) | Off | `-$0.050B` | `-$0.013B` | Adjustment support for small franchisees and growers transitioning from mandatory codes to standard contract law (Kaplow–Shavell). |

---

## 6. Distributional Impact (Parametric Caveat) & Senate Scrutiny / Human Rights

### Distributional Incidence (Parametric Assessment Pending Stage 7 Microsimulation)
- **Q1–Q5 Households:** Broad-based consumer price and service-availability gains via pass-through of scale, logistics, and B2B compliance cost savings (`45%–90%` pass-through band), mildly progressive in consumption-share terms across Q1–Q3 households (`+$47.39` to `+$59.90` per existing resident annually at central).
- **Concentrated Losers:** Competition-law/economic merger consultancies, third-party Part IIIA litigants, legacy media groups receiving Part IVBA transfers, and code-compliance intermediaries (primarily Q5 professional/corporate rent recipients), plus transitional adjustment for small franchisees/growers (addressed optionally via Module B). *Caveat: Parametric assessment only; formal Q1–Q5 household microsimulation is deferred to Stage 7 (Treasury/PBO).*

### Senate Scrutiny of Bills & PJCHR Compatibility
- **Commencement & Non-Retrospectivity:** Clause 2 uses a standard non-retrospective Proclamation / 6-month post-Assent default commencement, eliminating any risk of retrospective statutory repeal or impossible refund deadlines.
- **Delegation & Disallowance:** The Bill *reduces* executive legislative delegation by repealing Ministerial acquisition-scope determinations (`s 51ABB(2)`), Ministerial access declarations (`s 44H`), and mandatory industry-code regulations (`s 51AE(1A)–(2B)`).
- **Merits Review & Judicial Oversight:** Shifts merger enforcement from administrative ACCC clearance back to independent Federal Court judicial determination under `s 50(1)–(2)`, while restoring voluntary Part VII `s 88` authorisations.
- **Human Rights Compatibility (PJCHR):** Compatible with Australia's obligations under the ICCPR, ICESCR, CRPD, and CRC. Repealing corporate regulatory gatekeeping does not limit individual human rights; consumer protections under Schedule 2 (Australian Consumer Law) remain completely untouched.
