# NDIS Clause-Level Reform Dossier 01: Section 45C Pricing Determinations, Subdelegation & Registration-Based Price Differentiation

> **Scope:** Vertical Slice 1 (Bottleneck 1 — `s 45C` Pricing Determinations & Price Caps Acting as Floors)  
> **As-of Date:** 19 December 2026 (13 days prior to the 1 January 2027 unregistered price differentiation taking effect)  
> **Verified Knowledge Graph:** [`data/vertical_slice_s45c.json`](../data/vertical_slice_s45c.json) (39 nodes, 57 edges, 22 deterministic margin analyses — 100% SHA-256 & line/row validated via [`scripts/validate_graph.py`](../scripts/validate_graph.py))

---

## 1. Verified Primary Source Provenance

Every statutory citation and dollar figure in this dossier is deterministically extracted from the canonical government files hashed in [`sources/manifest.json`](../sources/manifest.json):

| Source ID | Official Title | Register ID | Effective Date | SHA-256 (first 16 hex) |
| :--- | :--- | :--- | :--- | :--- |
| `ndis_act_2013_c30` | *National Disability Insurance Scheme Act 2013* (Compilation No. 30) | `C2026C00517` | 2026-12-01 | `f1d523183ad4...` |
| `ndis_amendment_2026` | *NDIS Amendment (Securing the NDIS for Future Generations) Act 2026* (No. 66, 2026) | `C2026A00066` | 2026-08-20 (Sch 3 Pt 1: 2026-08-27) | `4a8003d78c5d...` |
| `f2026l01268_determination` | *NDIS (Pricing Arrangements) Determination 2026* | `F2026L01268` | 2026-09-24 | `973afdf558e1...` |
| `f2026l01268_es` | Explanatory Statement — *NDIS (Pricing Arrangements) Determination 2026* | `F2026L01268` | 2026-09-23 | `b5ad62849389...` |
| `ndis_support_catalogue_2026_27` | *NDIS Support Catalogue 2026-27 v1.2* (`.xlsx`, 999 rows) | — | 2026-12-01 | `40bba04fa929...` |
| `ndis_pricing_schedule_dec2026` | *NDIS Pricing Schedule (effective 1 December 2026)* | — | 2026-12-01 | `f303bac72289...` |
| `ndis_price_changes_jan2027` | *Summary of NDIS Price Changes from 1 January 2027* | — | 2027-01-01 | `2b6252d4be00...` |
| `ndis_dsw_cost_model_2026_27` | *NDIS Disability Support Worker Cost Model 2026-27* | — | 2026-07-01 | `90475f101439...` |

---

## 2. Verified Legal-Economic Diagnosis

### Defect 1: Unchecked Ambulatory Subdelegation Bypasses Parliament, Tabling & Plan Indexation
- **Statutory hook:** `NDIS Act 2013` **ss 45C(11)–(13)** (`ndis_act_2013_c30.txt`, lines 2038–2042) override `s 14(2)` of the *Legislation Act 2003*, declare incorporated NDIA website documents **"not a legislative instrument"** (`s 45C(12)(b)`), and expressly authorise subdelegation (`s 45C(13)`).
- **Instrument execution:** `F2026L01268` (`f2026l01268_determination.txt`, lines 1–38) is a **38-line shell** containing zero dollar figures. It incorporates the *NDIS Pricing Schedule 2026–27* **"as in force or existing from time to time"** (`s 4`, lines 30–32) and is **exempt from sunsetting** (`LEOMR` item 42AC; `f2026l01268_es.txt`, line 23).
- **The loophole:** Three statutory accountability safeguards in the Act only fire when **"the Minister makes or varies a determination under section 45C"**:
  1. Parliamentary disallowance (`Legislation Act 2003` s 42),
  2. Tabling of NDIA pricing advice within 5 sitting days (`s 45C(16B)`, line 2050) and mandatory Ministerial regard to Act objects & sustainability (`s 45C(17)`, lines 2051–2054),
  3. Consideration of participant plan budget indexation (`ss 32KA(1)`, `32KB(1)`, `34B(1)`, lines 1479, 1490, 1680).
- **Real-world consequence:** On **1 January 2027**, the NDIA will enact a binding **-20% price cut** for unregistered Community Participation providers and a **-6% cut** for unregistered Daily Living providers simply by republishing a Word document on `ndis.gov.au` (`ndis_price_changes_jan2027.txt`, line 24)—without a new legislative instrument, without parliamentary disallowance, and without triggering `s 45C(16B)` tabling.

### Defect 2: Unbounded Registration-Based Differentiation Creates a Sub-Award Viability Cliff in Category 04
- **Statutory hook:** `s 45C(9)(b)(ii)` (`ndis_act_2013_c30.txt`, lines 2032–2034) allows different maximum amounts based on whether a provider is registered, with **no statutory floor** tying unregistered caps to Fair Work modern award direct labour costs.
- **Deterministic Margin Math (verified against NDIA's own DSW Cost Model 2026–27 & SCHADS Award `[MA000100]`):**

| Support Item | Category & Shift | DSW / SCHADS Base | Registered Cap | Unregistered Cap (1 Jan 2027) | Perm. Direct Cost (Leave+12% Super+1% Allow) | Casual Direct Cost (+25% Load +12% Super+1% Allow) | Unreg. Margin vs. Perm Direct | Unreg. Margin vs. Casual Direct |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `01_011_0107_1_1` | Daily Living — Std Weekday | DSW 1 ($38.50) | $73.58 | $69.17 (-6%) | $52.95 | $54.28 | **+$16.22** (23.4%) | **+$14.89** (21.5%) |
| `01_400_0104_1_1` | Daily Living — High Int. Weekday | DSW 2 ($40.01) | $79.60 | $74.82 (-6%) | $55.02 | $56.41 | **+$19.80** (26.5%) | **+$18.41** (24.6%) |
| `04_104_0125_6_1` | Community Part. — Std Weekday | DSW 1 ($38.50) | $73.58 | **$58.86 (-20%)** | $52.95 | $54.28 | **+$5.91** (10.0%) | **+$4.58** (7.8%) |
| `04_105_0125_6_1` | Community Part. — Std Saturday | DSW 1 ($57.75) | $103.54 | **$82.83 (-20%)** | $74.51 | $75.85 | **+$8.32** (10.0%) | **+$6.98** (8.4%) |
| `04_106_0125_6_1` | Community Part. — Std Sunday | DSW 1 ($77.00) | $133.50 | **$106.80 (-20%)** | $96.07 | $97.40 | **+$10.73** (10.0%) | **+$9.40** (8.8%) |
| `04_400_0104_1_1` | Community Part. — High Int. Weekday | DSW 2 ($40.01) | $79.60 | **$63.68 (-20%)** | $55.02 | $56.41 | **+$8.66** (13.6%) | **+$7.27** (11.4%) |

- **Economic diagnosis:**
  - NDIA's own *DSW Cost Model 2026–27* (`ndis_dsw_cost_model_2026_27.txt`, lines 114–139) models **Operational Overheads** at **$11.46/hr** (DSW 1, 21.65%) and **$14.66/hr** (DSW 2, 26.65%)—covering workers' compensation, unbillable utilisation time, supervision, and rostering—plus **12.00% Corporate Overheads** ($7.73–$8.36/hr) and **2.00% Margin** ($1.44–$1.56/hr).
  - The **-6% Daily Living differential** ($69.17/hr) trims ~$4.41/hr—roughly matching the compliance/audit cost avoided by unregistered providers while remaining viable above direct labour (+$14.89–$16.22/hr).
  - By contrast, the **-20% Community Participation cut** ($58.86/hr) strips **$14.72/hr** out of an identical DSW 1 labour hour, leaving only **$4.58/hr** over casual direct wage + super (before workers' comp, public liability insurance, payroll tax, unbillable time, or platform fees). No compliant employing provider can lawfully pay SCHADS L2.3 wages and operate at $58.86/hr.

### Defect 3: Focal-Point Price-Cap-as-Floor & Uncapped Self-Managed Escape Valve
- **Price caps as floors:** Registered caps built on 36.2% combined overheads (21.65% operational + 12% corporate + 2% margin) publish a single statutory ceiling with no market-clearing reference price, causing providers to cluster at 100% of the cap.
- **Arbitrage & Escape Valves:** Because `s 45C(2)` (`ndis_act_2013_c30.txt`, lines 2013–2015) completely exempts self-managed funding—and `ndis_price_changes_jan2027.txt` (lines 13–21) excludes Group Activities, SIL, and Household/Domestic supports—the -20% cliff creates immediate pressure to: (a) steer participants into uncapped self-management, (b) reclassify 1:1 community participation into excluded Group Activities, or (c) exit plan-managed markets, reducing supply in thin regional markets.

---

## 3. Concrete Clause-Level Statutory & Instrument Redlines

The following draft amendments target the *National Disability Insurance Scheme Act 2013* (Cth) (Compilation No. 30, `C2026C00517`) and *National Disability Insurance Scheme (Pricing Arrangements) Determination 2026* (`F2026L01268`). Because `s 45C` sits outside `s 209` NDIS Rules, **none of these amendments require Category A state/territory unanimous consent**.

### Amendment 1A: Close the Ambulatory Subdelegation & Tabling Loophole
**Target:** `NDIS Act 2013` **ss 45C(11), 45C(12), 45C(13), 45C(16B)** and **ss 32KA(1), 32KB(1), 34B(1)**

```text
Item 1 — Subsection 45C(11)
Omit "with or without modification, any matter contained in an instrument or other writing as in force or existing from time to time.",
substitute:
"with or without modification, any matter contained in an instrument or other writing as in force or existing from time to time, subject to subsection (11A)."

Item 2 — After subsection 45C(11)
Insert:
  "(11A) An amendment to an instrument or other writing incorporated under subsection (11)
   does not have effect for the purposes of this section to the extent that it:
     (a) reduces the maximum amount (or alters a method so as to reduce the maximum amount)
         for an NDIS support or class of NDIS supports by more than 2% in any 12-month period; or
     (b) introduces or widens a differential maximum amount under paragraph (9)(b)(ii) between
         registered and unregistered NDIS providers by more than 2 percentage points;
   unless the Minister varies the determination under subsection (1) by disallowable
   legislative instrument to adopt the amendment."

Item 3 — Subsection 45C(16B)
After "makes", insert "or varies".
At the end of subsection 45C(16B), add:
  "If the determination or variation reduces any maximum amount or introduces a differential
   maximum amount under paragraph (9)(b)(ii), the tabled advice must include the Agency's
   itemised cost-model build-up and modern award wage benchmark."

Item 4 — Subsections 32KA(1), 32KB(1) and 34B(1)
After "under section 45C", insert "(including by an upward wage-indexation update to an
incorporated document under subsection 45C(11))".
```

**Effect:** Preserves NDIA's rapid agility to pass through Fair Work Commission wage increases (the stated rationale in `f2026l01268_es.txt`, line 72), while restoring Parliamentary disallowance, `s 45C(16B)` cost-model transparency, and `ss 32KA/32KB/34B` plan indexation whenever material price cuts or registration differentials are imposed.

---

### Amendment 1B: Statutory Modern-Award Direct Cost Floor for Differential Caps
**Target:** `NDIS Act 2013` **s 45C(9)** and **s 45C(14)**

```text
Item 5 — After subsection 45C(9)
Insert:
  "(9A) Where a determination under subsection (1) makes different provision under
   subparagraph (9)(b)(ii) between registered NDIS providers and unregistered NDIS providers
   for a support delivered primarily by disability support workers:
     (a) the maximum amount for an unregistered NDIS provider must not be set below the
         Award Direct Cost Floor for the relevant shift and classification; and
     (b) the percentage differential between registered and unregistered maximum amounts
         must not exceed the Agency's published estimate of incremental registration,
         audit, and NDIS Commission compliance costs per billable hour.
   (9B) In subsection (9A), Award Direct Cost Floor means the sum of:
     (a) the applicable minimum hourly base rate (including shift, weekend, public holiday,
         or casual loading) under the relevant modern award made under the Fair Work Act 2009;
     (b) statutory superannuation, leave accruals, and award allowances; and
     (c) a minimum non-discretionary statutory on-cost loading (comprising workers'
         compensation insurance, public liability insurance, and payroll tax where applicable)
         as published in the Agency's cost model."

Item 6 — Paragraph 45C(14)(a)
After "value for money", insert "(including compliance with applicable modern awards under
the Fair Work Act 2009 and the Award Direct Cost Floor under subsection (9A))".
```

**Effect:** Immediately prevents the unviable **-20% ($58.86/hr)** cliff in Community Participation, replacing it with an evidence-based compliance-cost differential (similar to the **-6% / $69.17/hr** Daily Living differential) that rewards registration without making lawful award employment mathematically impossible.

---

### Amendment 1C: Break Price-Cap-as-Floor & Curb Self-Managed Arbitrage Without Killing Choice
**Target:** `NDIS Act 2013` **ss 45C(1), 45C(2)** and `F2026L01268` **s 5**

```text
Item 7 — After subsection 45C(1)
Insert:
  "(1A) For each support or class of supports for which a maximum amount is determined under
   subsection (1), the Agency must publish, alongside the maximum amount in the relevant
   pricing document, the trailing 12-month regional median price paid under the Scheme
   (the Market Reference Price) where sufficient transaction data exists."

Item 8 — After subsection 45C(2)
Insert:
  "(2A) Although a determination under subsection (1) does not cap the amount payable for
   self-managed funding under subsection (2), an NDIS provider who proposes to charge a
   self-managed participant more than the applicable maximum amount determined under
   subsection (1) for an NDIS support must, before providing the support, give the participant
   a written price-disclosure notice stating:
     (a) the applicable maximum amount under subsection (1);
     (b) the Market Reference Price published under subsection (1A); and
     (c) the dollar and percentage premium above the maximum amount.
   Note: Failure to provide a notice under this subsection is a breach of the NDIS Code of
   Conduct enforceable by the Commissioner under section 73V."
```

**Effect:**
1. Publishing regional **Market Reference Prices** alongside maximum caps breaks the single-number focal point that causes providers to treat caps as floors.
2. Introducing an **informed-consent price-disclosure rule** (`s 45C(2A)`) for self-managed funding preserves participant choice and control for genuinely specialised supports while eliminating stealth price-gouging and dampening the self-managed arbitrage valve.

---

## 4. Empirical Trade-Offs, Risks & Next Vertical Slices

| Reform | Primary Benefit | Known Trade-Off / Risk | Safeguard Built In |
| :--- | :--- | :--- | :--- |
| **1A (Subdelegation Guardrail)** | Closes executive bypass of Parliament & `s 45C(16B)` tabling | Slightly slower execution for mid-year downward price cuts | Upward Fair Work award pass-throughs remain fast-tracked under `s 45C(11)` |
| **1B (Award Direct Cost Floor)** | Prevents unlawful under-award pressure & sudden supply exit in Cat 04 | Reduces short-term fiscal savings from the -20% unregistered cut | Retains an evidence-based ~6–8% registration differential tied to real audit/compliance costs |
| **1C (Reference Price + Self-Managed Disclosure)** | Breaks ceiling clustering & curbs self-managed arbitrage | Adds minor pre-service paperwork for above-cap self-managed providers | Applies *only* when charging above the `s 45C` cap; zero burden for at-or-below-cap providers |

### Scaling Roadmap (Bottlenecks 2–5)
With the ingestion → deterministic parsing → SHA-256 validation → clause-level redline pipeline proven end-to-end on Bottleneck 1, the same architecture scales cleanly to:
- **Bottleneck 2:** `s 209` state-consent categories & Foundational Supports intergovernmental lock-in
- **Bottleneck 3:** Intermediary drag (Plan Management & Support Coordination pricing/incentives)
- **Bottleneck 4:** Self-managed vs. agency/plan-managed compliance & audit asymmetry
- **Bottleneck 5:** NDIS Commission Practice Standards vs. NDIA payment-integrity audit overlap
