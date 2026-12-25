# First Empirical Study — Australian Merger Review (CCA Part IVA, as of 2026-12-25)

> **Status:** `research_only` (`preferred_option: unresolved`). Follows [`.agents/skills/legislative-fiscal-reform/references/research/merger_study.md`](../../../.agents/skills/legislative-fiscal-reform/references/research/merger_study.md) and [`record.md`](../../../.agents/skills/legislative-fiscal-reform/references/research/record.md). Preserves [`research/competition_cca/`](../../competition_cca/README.md) and [`research/competition_cca_reassessment/`](../research.md) untouched for comparison.

---

## 1. Plan fixed before selecting estimates

- **Owner, date, code revision, data vintage and jurisdiction:** Empirical study run `2026-12-25` on `main` (`68067f9`); Commonwealth jurisdiction — *Competition and Consumer Act 2010* (Cth) Part IVA (`C2026C00486`, 77 sections `ss 51ABA–51ABZZU`) and *Competition and Consumer (Notification of Acquisitions) Determination 2025* (`F2025L00753`, hashed in `sources/manifest.json`).
- **Decision and binding constraint:** Compare five feasible options on one baseline:
  1. **Keep** enacted Part IVA + `F2025L00753` thresholds and waiver pathway.
  2. **Narrow** thresholds/classes (e.g., raise `$200m/$50m` and `$500m/$10m` revenue tests, expand automatic waiver classes, retain Part 3 sunset).
  3. **Repeal** Part IVA mandatory suspensory notification, reverting to voluntary informal clearance + ex post `s 50` / `s 80` / `s 81` judicial enforcement.
  4. **Whole-scheme redesign** (fast-track statutory safe harbours + court-first injunctions on contested deals).
  5. **Administrative alternative** (tighter ACCC waiver criteria, streamlined short-form data requirements, published clock-pause statistics without amending Part IVA).
- **Effect sought:** Separate three distinct mechanisms: (a) direct real compliance and regulator resource costs, (b) incremental suspensory deal delay net of overlapping commercial/FIRB/foreign approvals, and (c) incremental anticompetitive harm averted (including deterrence of horizontal/serial acquisitions) relative to surviving ex post `s 50` enforcement.
- **Baseline:** Enacted Part IVA mandatory regime commenced `1 January 2026` (following `1 July 2025` voluntary transition); `2026-27` Budget Paper No. 4 ACCC aggregate appropriation (`$358.271m/yr`); Part 3 supermarket/land targeted classes sunset 5 years from registration (`s 51ABQ(6)`).
- **Search scope and stopping rule:** Searched local hashed primary sources (`C2026C00486_cca_2010_vol1.docx`, `f2025l00753_es.txt`, `budget_2026_27_bp4_tables.txt`), ACCC FY 2025–26 merger operational statistics, Treasury Impact Analysis (`OIA23-06015`), and empirical antitrust literature on both sides (deterrence/harm: Wollmann 2019, Kwoka 2015, Ashenfelter–Hosken–Weinberg; critiques/selection: Vita & Osinski 2018; compliance/delay/abandonment literature).
- **Dated departures from plan:** None.

---

## 2. Statutory verification (in force on 2026-12-25)

Verified directly from hashed `sources/raw/C2026C00486_cca_2010_vol1.docx` (77 sections, `ss 51ABA–51ABZZU`) and `sources/extracted/f2025l00753_es.txt`:
- **Thresholds (`F2025L00753` Parts 2–3):**
  - Large corporate group (`s 2-1`): combined Australian revenue `>= $200m` AND (target Australian revenue `>= $50m` OR transaction value `>= $250m`).
  - Very large corporate group (`s 2-2`): acquirer Australian revenue `>= $500m` AND target Australian revenue `>= $10m`.
  - Creeping/serial acquisitions (`s 2-3`): 3-year cumulative acquisitions in same/substitutable goods or services (`>= $2m` small-acquisition floor, `s 1-14`) hitting tier-1 (`$50m`) or tier-2 (`$10m`).
  - Targeted class (`Part 3`): Coles and Woolworths + connected entities and specified land acquisitions (sunsets 5 years from registration under `s 51ABQ(6)`).
- **Statutory fees (`F2025L00753` Part 7 Div 5, lines 650–662):**
  - Notification waiver (`s 51ABU(3)`): **`$8,300`**
  - Phase 1 formal notification (`s 51ABX(2)`): **`$56,800`**
  - Phase 2 additional fee (`s 7-51`): **`$952,000`** (payable within 7 business days)
  - Public benefit application (`s 51ABZP(3)`): **`$401,000`**
  - Small business exemption (`s 7-50(2)`): **`$0`** where all notifying parties are small business entities under ITAA 1997.
- **Surviving powers if Part IVA is repealed:** Ex post `s 50` (prohibition of acquisitions substantially lessening competition), `s 80` (injunctions), `s 81` (divestiture), and `s 88` (authorisation).

---

## 3. Search log & study / exclusion register

| Search ID | Date & query | Retained IDs | Exclusions / access limits |
|---|---|---|---|
| `Q1` | `2026-12-25` local hashed sources (`f2025l00753_es.txt`, `C2026C00486_cca_2010_vol1.docx`, `budget_2026_27_bp4_tables.txt`) | `S1`, `S2` | Budget Paper No. 4 reports aggregate ACCC resourcing (`$358.271m`) without a merger-specific staffing line. |
| `Q2` | `2026-12-25` web: ACCC FY 2025–26 mandatory merger statistics (waivers, notifications, Phase 2, timelines) | `S3` | Transaction-level CSV with announcement, FIRB, and completion dates not publicly downloadable in bulk here; open cohorts remain in flight. |
| `Q3` | `2026-12-25` web: Treasury Impact Analysis `OIA23-06015` (*Merger Reform: A Faster, Stronger and Simpler System*) | `S4` | Pre-commencement regulatory burden estimate (ex ante RBE), not an ex post causal evaluation. |
| `Q4` | `2026-12-25` web: Wollmann (2019) *Stealth Consolidation*; Kwoka (2015); Vita & Osinski (2018); Ashenfelter, Hosken & Weinberg; merger delay/abandonment | `S5`, `S6`, `S7`, `S8` | Foreign (US/EU) studies; none directly identifies Australian Part IVA's incremental margin. |

| Study ID | Source & version | Design & sample | Key finding | `evidence_class` (for AU Part IVA) & threat |
|---|---|---|---|---|
| `S1` | `F2025L00753` Explanatory Statement (hashed `sources/extracted/f2025l00753_es.txt`, lines 48–218, 650–662) | Statutory instrument & fee schedule | `$8,300` waiver, `$56,800` Phase 1, `$952,000` Phase 2, `$401,000` public benefit; small-business exemption `$0`. | `measured` (rates only; fiscal transfers, not real resource costs). |
| `S2` | 2026-27 Budget Paper No. 4 (`budget_2026_27_bp4_tables`) | Commonwealth appropriation | ACCC aggregate resourcing `$358.271m/yr`. | `measured` (agency envelope only; cannot be used as merger saving). |
| `S3` | ACCC FY 2025–26 merger operational data (1 Jul 2025 – 30 Jun 2026; mandatory from 1 Jan 2026) | Administrative register counts (6-month mandatory window + 13 voluntary 2025 filings) | **444 matters** = **286 waivers** (64.4%; 234 granted, ~14 rejected; median 11–13 bus. days) + **158 notifications** (145 mandatory-window, 115 Phase 1 approved; median 17–18 bus. days) + **6 Phase 2**; 92% resolved <= 20 bus. days; **75 open/withdrawn/pending**. | `measured` for observed 6-month counts; **descriptive only** for delay (elapsed review != incremental delay; incomplete year). |
| `S4` | Treasury Impact Analysis `OIA23-06015` (Sep 2024) | Ex ante Regulatory Burden Estimate (Option 2) | Estimated business compliance cost increase of **`$10.8m/yr`** (familiarisation, notifiability assessment, filing prep). | `structural` / ex ante RBE (not causal; excludes indirect delay and deterrence). |
| `S5` | Wollmann (2019), *AER: Insights* ("Stealth Consolidation") | Quasi-experimental DiD on US 2001 HSR threshold hike (`$15m` → `$50m`) | Scrutiny on newly exempt deals fell to near zero; horizontal competitor mergers surged (>`$50B` US output over decade). Strong deterrence effect. | `transferred_causal` (US `$15m–$50m` margin != AU `$200m/$50m` + `$500m/$10m` + waiver pathway + surviving `s 50`). |
| `S6` | Kwoka (2015), *Mergers, Merger Control, and Remedies* | Meta-analysis of US merger retrospectives | Argues horizontal mergers frequently raise prices and structural remedies often underperform. | `descriptive` / contested meta-analysis (selection onto controversial deals; challenged by `S7`). |
| `S7` | Vita & Osinski (2018), *Antitrust Law Journal* (reviewing Kwoka & Ashenfelter–Hosken–Weinberg) | Methodological critique of retrospective meta-analysis | Shows Kwoka's coding smoothed over mixed/negative price estimates and sample selection bias; retrospectives cannot be extrapolated to all cleared mergers. | `descriptive` (critical counter-evidence against assuming high Type II harm on benign filings). |
| `S8` | Corporate finance / antitrust delay & reverse-break-fee literature | Observational & cross-jurisdiction studies | Protracted Phase 2 / Second Request reviews raise abandonment rates and financing/attrition costs; fast-track waivers mitigate deadweight delay on benign deals. | `descriptive` (directional mechanism; no Australian causal elasticity). |

---

## 4. Descriptive replication & falsification of the historical benchmark

Run `python research/competition_cca_reassessment/part_iva/analysis.py --check` to reproduce [`switching_summary.json`](switching_summary.json).

1. **Waiver pathway dominates observed volume (`64.4%`):** In the first 6 months of mandatory operation (plus 13 voluntary 2025 filings), `286` of `444` matters were `$8,300` waiver applications (`234` granted, `~14` rejected) and only `145` were mandatory-window formal notifications (`115` cleared in Phase 1, `6` escalated to Phase 2, `75` open/withdrawn/pending).
2. **Incomplete-year / open-cohort discipline:** Because `75` matters (`16.9%`) remain open, withdrawn, or pending and mandatory operation covers only 6 months (`1 Jan – 30 Jun 2026`), we **do not** linearly double counts to an annual steady state.
3. **Observed 6-month gross fee envelope (fiscal transfer, NOT real resource cost):** Before small-business exemptions (`s 7-50(2)`), the observed 6-month gross fee bill is `$2.374m` (waivers) + `$8.236m` (mandatory Phase 1) + `$5.712m` (Phase 2) = **`$16.322m` over 6 months**. Removing fees is a fiscal transfer (lower Commonwealth receipts, lower applicant outlays) unless accompanied by avoidable ACCC resource savings.
4. **Direct falsification of the historical CCA benchmark (`research/competition_cca/`):** The historical draft assumed `400` full `$56,800` notifications/yr, `12` Phase 2 reviews/yr, `750` compliance hours/deal, `30–120` business day stays, and **`$180m/yr`** in static delay losses. Real rollout data show **92% of determinations resolved within 20 business days** (waiver median 11–13 days, Phase 1 median 17–18 days) and Treasury's own `OIA23-06015` RBE is **`$10.8m/yr`**—17× smaller than the benchmark's assumed delay wedge alone.

---

## 5. Empirical identification design & unexecuted microdata plan

Per `merger_study.md` §2, neither a threshold RD nor a clean DiD can be executed from public aggregate register counts alone:

- **Candidate Design A — Regression Discontinuity (RD) around `F2025L00753` revenue thresholds (`$50m` target / `$10m` target for `$500m+` acquirers):**
  - *Required variables (restricted / commercial):* Deal-level M&A universe (Capital IQ / Refinitiv / Mergermarket + ATO/ASIC Australian revenue for acquirer & target), announcement date, notification/waiver date, FIRB & foreign clearance dates, completion/abandonment date, deal value, ANZSIC code.
  - *Validity tests required:* Bunching/McCrary density test below `$50m`/`$10m` (strategic deal-splitting), covariate balance across threshold, bandwidth sensitivity, exclusion of deals subject to overlapping FIRB or foreign merger stays.
  - *Access status:* **Unexecuted** (requires commercial M&A database licence + matched Australian revenue records; never presented as completed).
- **Candidate Design B — Matched announcement-to-completion event study (2024–2025 voluntary vs 2026–2027 mandatory):**
  - *Control group:* Below-threshold domestic acquisitions of comparable size/sector (and transactions already bound by FIRB/foreign clearances).
  - *Threats:* Pre-2026 anticipation pull-forward, concurrent macroeconomic/interest-rate shocks, selection into voluntary 2025 filings.
  - *Access status:* **Unexecuted** (requires full 12–24 month post-commencement cohort without open-deal truncation).

---

## 6. Switching conditions & 5-option comparison (common baseline)

Because real compliance savings (`D_comp`), incremental delay savings (`D_delay`), extra ex post `s 50` enforcement cost (`E_extra`), and incremental competition harm (`H_comp`) are not causally identified, the decision rule is the switching inequality:
$$\text{Repeal or Narrow beats Keep iff } H_{\text{comp}} + E_{\text{extra}} < D_{\text{comp}} + D_{\text{delay}}$$
From [`switching_summary.json`](switching_summary.json):
- At Treasury's pre-commencement RBE (`D_comp = $10.8m/yr`) and **zero** binding incremental delay (`D_delay = $0`, consistent with 11–18 day medians overlapping normal due diligence), repeal can offset **at most `$10.8m/yr`** of combined competition harm + extra ex post enforcement cost.
- If real compliance + binding delay savings reached `$60.8m/yr` (`$10.8m` compliance + `$50m` delay), repeal would still lose if undetected anticompetitive mergers (`S5` stealth-consolidation channel) caused more than `$60.8m/yr` in deadweight loss.

| Option | Claim IDs & verified facts | Protections, costs & incidence | Unknowns & reversal condition | Decision |
|---|---|---|---|---|
| **Keep** | `PIVA_FEE_PHASE1`, `PIVA_FEE_PHASE2`, `S3` (92% <= 20 bus. days) | Retains mandatory visibility & deterrence (`S5`); imposes `$8.3k`/`$56.8k`/`$952k` fee transfers + real compliance burden (`S4`: `$10.8m/yr` RBE). | Unproven that `$500m/$10m` and serial thresholds avert >`$10.8m+` in net harm beyond `s 50`. Reverses if binding delay or chilled benign M&A is shown to be large. | **Unresolved** |
| **Narrow** | Raise `$200m/$50m` & `$500m/$10m` thresholds; widen automatic waiver classes | Cuts compliance on the ~64% low-risk waiver tail while keeping mandatory scrutiny on large/concentrated deals. | Margin where stealth consolidation (`S5`) begins in Australia is unobserved. Reverses toward `keep` if local roll-ups escape below higher thresholds. | **Unresolved** (high-leverage candidate for `s 51ABZZU` review) |
| **Repeal** | `PIVA_REAL_COMPLIANCE`, `PIVA_INCREMENTAL_DELAY`, `PIVA_COMPETITION_HARM` | Eliminates mandatory fees & statutory stay (`s 51ABE`); relies on ex post `s 50`/`s 80`/`s 81`. | Exposes consumers to stealth consolidation (`S5`); reverses immediately if `H_comp + E_extra > D_comp + D_delay`. | **Unresolved** |
| **Whole-scheme redesign** | Statutory safe harbours + court-first injunctions on contested deals | Removes ex ante administrative delay on benign deals while preserving rapid judicial blocks. | Federal Court speed/capacity and transition litigation risk unquantified. | **Unresolved** |
| **Administrative** | Streamline `F2025L00753` short-form data & auto-waiver guidelines | Zero statutory reversal risk; reduces touchpoints on the 64.4% waiver cohort immediately. | Cannot remove statutory stay or `$8.3k`/`$56.8k` fees without amending `F2025L00753`. | **Unresolved** (lowest-regret near-term option) |

---

## 7. Outcome coverage (Part IVA)

| Metric | Keep | Narrow | Repeal | Redesign | Administrative |
|---|---|---|---|---|---|
| Budget | `PIVA_FEE_PHASE1`, `PIVA_FEE_PHASE2` (rates) | `U1` | `PIVA_FEE_PHASE1`, `PIVA_FEE_PHASE2` (rates) | `U1` | `U1` |
| Real GDP level | `U2` | `U2` | `PIVA_REAL_COMPLIANCE` | `U2` | `U2` |
| GDP per capita | `U2` | `U2` | `U2` | `U2` | `U2` |
| Output per hour | `U2` | `U2` | `U2` | `U2` | `U2` |
| Multifactor productivity | `U2` | `U2` | `U2` | `U2` | `U2` |
| GNI per capita | `U2` | `U2` | `PIVA_INCREMENTAL_DELAY`, `PIVA_COMPETITION_HARM` | `U2` | `U2` |
| Incumbent income | `U2` | `U2` | `U2` | `U2` | `U2` |
| Persistent growth | `PIVA_PERSISTENT_GROWTH` | `PIVA_PERSISTENT_GROWTH` | `PIVA_PERSISTENT_GROWTH` | `PIVA_PERSISTENT_GROWTH` | `PIVA_PERSISTENT_GROWTH` |
| Welfare | `PIVA_COMPETITION_HARM` | `U3` | `PIVA_COMPETITION_HARM` | `U3` | `U3` |
| Distribution | `U3` | `U3` | `U3` | `U3` | `U3` |

- **Shared reasons:** `U1` (Budget): net fiscal impact depends on full-year steady-state filing counts, small-business exemptions, and avoidable ACCC staffing. `U2` (GDP/productivity/GNI): incremental compliance, binding deal delay, and competition effects are causally unidentified. `U3` (Welfare/distribution): consumer markup vs. founder/acquirer surplus split (resident vs. foreign ownership) is unobserved.
