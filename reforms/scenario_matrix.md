# NDIS Spend Decomposition & 1.2×–100× Parametric Net Taxpayer Cost Scenario Matrix

> **Primary Objective:** Compare **illustrative parametric Net Total Taxpayer Cost** (NDIS Direct Spend + Hospital, Aged Care, Mainstream & Carer-Welfare Spillovers) across 8 scenarios. All dollar savings are parametric steady-state run-rate estimates (in FY 2025–26 dollars, post-transition FY 2030–31+); formal costing requires PBO/Scheme Actuary microdata.
> **Baseline Source:** Official NDIA Q4 2025–26 Quarterly Report (year ending 30 June 2026: **\$51.48B** total payments, **782,013** active participants; **36,874 SIL** participants = 4.7% of people driving **\$16.60B** / 32.3% of total spend).
> **Machine-Readable Model:** [`data/ndis_scenario_model.json`](../data/ndis_scenario_model.json) | **Generator:** [`scripts/scenario_model.py`](../scripts/scenario_model.py)

---

## 1. Where the \$51.48B Actually Goes (FY 2025–26 Decomposition)

| Spend Bucket | FY 2025–26 (\$B) | Share of Total | Primary Economic Driver | Spillover Risk if Cut Without Tech/Sharing |
| :--- | :---: | :---: | :--- | :--- |
| **Core — SIL (36,874 people, 4.7%)** | **\$16.60B** | **32.2%** | 24/7 human rostering (\$450k/person/yr) | **Extreme (0.65–1.25×):** IHACPA subacute hospital bed-day ~\$1,531/day (\$559k/yr) |
| Core — Social, Economic & Community | \$12.21B | 23.7% | 1:1 DSW hours at \$73.58/hr | **Low (0.05–0.18×):** Community block grants |
| Core — Daily Activities (Non-SIL) | \$10.22B | 19.9% | In-home personal care (1:1 SCHADS) | **Mod-High (0.25–0.60×):** Carer exit (\$50.2k/yr) + hospital |
| Capacity Building — Therapy / Allied Health | \$5.96B | 11.6% | Open-ended weekly OT/Speech/Psych | **Low-Mod (0.10–0.28×):** Medicare MBS + schools |
| Capacity Building — Intermediaries (SC + PM) | \$1.88B | 3.7% | Plan Management (\$0.65B) + Support Coord (\$1.24B) | **Near-Zero (0.00–0.05×):** Pure admin drag |
| Capital — Assistive Tech & Home Mods / SDA | \$1.52B | 2.9% | Equipment & accessible housing | **Moderate (0.30–0.75×):** Falls / institutionalisation |
| Core — Transport & Consumables | \$1.50B | 2.9% | Mobility allowances & supplies | **Low (0.10–0.28×):** State subsidies |
| Capacity Building — Relationships (Behaviour) | \$1.07B | 2.1% | Positive behaviour support | **Moderate (0.25–0.60×):** State mental health / crisis |
| Capacity Building — Other (Employment/etc.) | \$0.51B | 1.0% | Employment & life transition | **Low (0.05–0.20×):** Mainstream DES/TAFE |
| **TOTAL NDIS PARTICIPANT PAYMENTS** | **\$51.48B** | **100.0%** | **782,013 active participants** | — |

---

## 2. Unified Scenario Matrix (Full-Effect Steady-State Run-Rate & 10-Year Illustrative Sum)

*Note: Steady-state annual figures reflect post-transition run-rates (FY 2030–31+ after Schedule 1 commencement and 18-month plan transitions). 10-year sums exclude the 3-year 2027–2030 phase-in ramp (which trims cumulative savings by ~\$50B–\$80B).*

| Scenario | Steady-State NDIS | NDIS Cut (Factor) | Spillover Bounce-Back (Central [Low–High]) | **Steady-State Net Cost (Central)** | **Net Cut (Factor)** | NDIS CAGR | 10-Yr Steady-State Net (\$B) | Requires Future Tech? |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **S0: Status Quo Baseline** | \$51.48B | --0.0% (1.0×) | +\$0.00B [\$0.00–\$0.00B] | **\$51.48B** | **--0.0% (1.00×)** | 9.5% | \$801B | No |
| **S1: Market, Pricing & Intermediary Reform Only** | \$42.19B | -18.0% (1.2×) | +\$0.31B [\$0.20–\$0.46B] | **\$42.50B** | **-17.4% (1.21×)** | 6.8% | \$581B | No |
| **S2: Statutory Eligibility, Means-Testing & Basic-Care Reset** | \$23.53B | -54.3% (2.2×) | +\$3.73B [\$2.17–\$5.69B] | **\$27.26B** | **-47.0% (1.89×)** | 4.8% | \$340B | No |
| **S3-Realistic: Stress-Tested S3 (ART Creep + State Bargaining)** | \$23.57B | -54.2% (2.2×) | +\$3.98B [\$2.45–\$5.96B] | **\$27.55B** | **-46.5% (1.87×)** | 5.0% | \$346B | No |
| **S3-Ceiling: Parametric Net-Cost Floor (Full Reset + 1:N Shared + Digital)** | \$13.48B | -73.8% (3.8×) | +\$3.61B [\$2.21–\$5.43B] | **\$17.09B** | **-66.8% (3.01×)** | 4.0% | \$207B | No |
| **S4: 10x NDIS Cut — Legal/Fiscal Rationing Only (No Robotics)** | \$5.23B | -89.8% (9.8×) | +\$15.56B [\$10.32–\$22.43B] | **\$20.79B** | **-59.6% (2.48×)** | 3.5% | \$257B | No |
| **S5: 10x NDIS Cut — Autonomous Physical Robotics + Ambient AI** | \$5.53B | -89.3% (9.3×) | +\$1.59B [\$1.06–\$2.28B] | **\$7.12B** | **-86.2% (7.23×)** | 2.5% | \$82B | **Yes (Robotics)** |
| **S6: 100x NDIS Cut — Repeal Chapter 3 (Equipment-Only Grant Fund)** | \$0.52B | -99.0% (99.0×) | +\$20.70B [\$13.93–\$29.63B] | **\$21.22B** | **-58.8% (2.43×)** | 3.0% | \$266B | No |

---

## 3. The Mathematical Inflection Point (Why S3 Beats S4 & S6 on Net Taxpayer Cost)

1. **With today's proven technology, the true Net-Taxpayer-Cost minimum is `S3` (~3.8× NDIS cut → \$13.48B NDIS; \$17.09B Net Taxpayer Cost, a 66.8% / 3.01× real taxpayer saving).**
   - Over 10 years, `S3` cuts cumulative net taxpayer spend from **\$801B** down to **\$207B** (saving **~\$594B over a decade**).
2. **Pushing to a legal-only 10× cut (`S4`: \$5.23B NDIS) hits the SIL Spillover Wall:**
   - Even though NDIS drops by another \$8.25B below `S3`, raw cuts to profound SIL and daily care trigger **+\$15.56B/yr** in hospital bed-block, aged care, and carer-exit spillovers—leaving Net Taxpayer Cost at **\$20.79B** (actually **\$3.70B WORSE** than `S3`!).
3. **Pushing to a legal-only 100× cut (`S6`: \$0.52B NDIS) is pure cost-shifting:**
   - Repealing Chapter 3 drops NDIS 100× to \$0.52B, but triggers **+\$20.70B/yr** (range \$13.93B–\$29.63B) in bounced-back public hospital, state institutional, and welfare costs—leaving Net Taxpayer Cost at **\$21.22B** (**\$4.13B WORSE** than `S3`).
4. **The ONLY path to a genuine 10× Net Taxpayer Cost reduction is `S5` (Autonomous Physical Robotics + Ambient AI):**
   - Replacing 85% of \$73.58/hr 1:1 human daily & SIL labour with physical care robotics/sensors drives NDIS to **\$5.53B** AND Net Taxpayer Cost to **\$7.12B** (**7.2× net taxpayer reduction**) because care continues without hospital bounce-back.

---

## 4. Statutory Clause Map (Exact *NDIS Act 2013* Levers Verified in `C2026C00517`)

### S1: Market, Pricing & Intermediary Reform Only (~1.25x cut (-20%))
- **State Consent Required:** No (Commonwealth Unilateral)
- **Mechanism:** Keeps current eligibility & care levels intact. Breaks s 45C price-cap-as-floor via reference pricing & competition (-10-15% unit prices), automates Plan Management/Support Coordination via digital direct-pay (-55%), and closes self-managed arbitrage.
- **Target Clauses:**
  - NDIS Act 2013 s 45C (Ministerial Pricing Determinations, lines 2010-2054)
  - NDIS Act 2013 ss 43-45 (Plan Management & Self-Management, lines 1814-2009)

### S2: Statutory Eligibility, Means-Testing & Basic-Care Reset (~2.3x cut (-57%))
- **State Consent Required:** Yes (`s 209` Category A / National Cabinet)
- **Mechanism:** Amends ss 24-25 & s 34: moves mild/moderate Autism L1-2, developmental delay & non-acute psychosocial to block-funded Foundational Supports; introduces means/asset testing; caps plans at basic daily care + time-limited therapy; keeps full SIL for profound/severe cohort.
- **Target Clauses:**
  - NDIS Act 2013 ss 24-25 (Access & Early Intervention, lines 1047-1095)
  - NDIS Act 2013 s 32E (New Framework Reasonable & Necessary Budgets, line 1362)
  - NDIS Act 2013 ss 33-34 (Plan Contents & Reasonable/Necessary Entitlement, lines 1545-1660)
  - NDIS Act 2013 s 45C (Ministerial Pricing Determinations, lines 2010-2054)
  - NDIS Act 2013 s 209 (Intergovernmental State-Consent Rules, line 6051)

### S3-Realistic: Stress-Tested S3 (ART Creep + State Bargaining) (~2.3x NDIS / ~1.9x Net)
- **State Consent Required:** Yes (`s 209` Category A / National Cabinet)
- **Mechanism:** Stress-tests S3 for real-world political & legal friction: ART 1:1 SIL exception creep (SIL cut 32% instead of 58%), partial Senate dilution of means-testing/eligibility, and higher state Foundational Supports bargaining (~$6.5B/yr spillover). Represents realistic steady-state net savings (~47% / 1.9x).
- **Target Clauses:**
  - NDIS Act 2013 ss 24-25 (Access & Early Intervention, lines 1047-1095)
  - NDIS Act 2013 s 32E (New Framework Reasonable & Necessary Budgets, line 1362)
  - NDIS Act 2013 ss 33-34 (Plan Contents & Reasonable/Necessary Entitlement, lines 1545-1660)
  - NDIS Act 2013 ss 43-45 (Plan Management & Self-Management, lines 1814-2009)
  - NDIS Act 2013 s 45C (Ministerial Pricing Determinations, lines 2010-2054)
  - NDIS Act 2013 s 209 (Intergovernmental State-Consent Rules, line 6051)

### S3-Ceiling: Parametric Net-Cost Floor (Full Reset + 1:N Shared + Digital) (~3.8x cut (-74%))
- **State Consent Required:** Yes (`s 209` Category A / National Cabinet)
- **Mechanism:** Un-diluted parametric ceiling combining S2 statutory reset with 1:3/1:4 shared living + ambient overnight monitoring (-58% SIL hours), 6-month clinical outcome gates + digital/group therapy substitution (-88% CB therapy), and Agency Digital Direct-Pay (-88% intermediaries). Represents post-transition steady-state run-rate.
- **Target Clauses:**
  - NDIS Act 2013 ss 24-25 (Access & Early Intervention, lines 1047-1095)
  - NDIS Act 2013 s 32E (New Framework Reasonable & Necessary Budgets, line 1362)
  - NDIS Act 2013 ss 33-34 (Plan Contents & Reasonable/Necessary Entitlement, lines 1545-1660)
  - NDIS Act 2013 ss 43-45 (Plan Management & Self-Management, lines 1814-2009)
  - NDIS Act 2013 s 45C (Ministerial Pricing Determinations, lines 2010-2054)
  - NDIS Act 2013 s 209 (Intergovernmental State-Consent Rules, line 6051)

### S4: 10x NDIS Cut — Legal/Fiscal Rationing Only (No Robotics) (10.0x cut (-90%))
- **State Consent Required:** Yes (`s 209` Category A / National Cabinet)
- **Mechanism:** Hard statutory cap shrinking NDIS to ~$5.15B/yr by cutting even profound SIL (-78%) and non-SIL daily care (-90%) without physical automation. Demonstrates the severe hospital & carer-welfare spillover wall.
- **Target Clauses:**
  - NDIS Act 2013 ss 24-25 (Access & Early Intervention, lines 1047-1095)
  - NDIS Act 2013 ss 33-34 (Plan Contents & Reasonable/Necessary Entitlement, lines 1545-1660)
  - New hard Parliamentary Appropriation Cap repealing uncapped s 34 entitlement

### S5: 10x NDIS Cut — Autonomous Physical Robotics + Ambient AI (10.0x cut (-90%))
- **State Consent Required:** Yes (`s 209` Category A / National Cabinet)
- **Mechanism:** Same ~$5.15B NDIS spend as S4, but achieved via autonomous physical care robotics + ambient AI substituting 85% of 1:1 human daily & SIL care hours at ~$1.50/hr marginal cost (requires future commercial care robotics).
- **Target Clauses:**
  - NDIS Act 2013 s 32E (New Framework Reasonable & Necessary Budgets, line 1362)
  - NDIS Act 2013 ss 33-34 (Plan Contents & Reasonable/Necessary Entitlement, lines 1545-1660)
  - NDIS Act 2013 s 45C (Ministerial Pricing Determinations, lines 2010-2054)
  - New Capital/Robotics Leasing Framework replacing hourly DSW billing

### S6: 100x NDIS Cut — Repeal Chapter 3 (Equipment-Only Grant Fund) (100.0x cut (-99%))
- **State Consent Required:** Yes (`s 209` Category A / National Cabinet)
- **Mechanism:** Repeals Chapter 3 individualised NDIS plans entirely, leaving a ~$0.51B/yr federal Assistive Technology & Home Modification grant fund. All personal care returns to hospitals, aged care, DSP, and unpaid families.
- **Target Clauses:**
  - Repeal Chapter 3 (ss 18-73) of NDIS Act 2013
  - Replace with narrow Federal Assistive Equipment & Home Modification Grants Act
