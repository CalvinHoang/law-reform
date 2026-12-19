# NDIS Spend Decomposition & Rebased 2026–27 Budget Scenario Matrix (v6)

> **Rebased Counterfactual (`S0`):** Rebased directly to the **2026–27 Federal Budget Forward Estimates** (already incorporating *Securing the NDIS for Future Generations Act 2026*): **\$53.7B (FY27), \$53.8B (FY28), \$54.3B (FY29), \$54.8B (FY30)**, drifting at **5.5%** nominal from FY31–FY36 (**\$614.8B** cumulative 10-year baseline). Every saving below is **strictly incremental beyond already-legislated 2026 reforms**.
> **Bottom-Up 5-Tier Casemix SIL:** Schedule 3 SIL spend is computed directly from Rule 2 tier prices (`$160k, $215k, $295k, $385k, $520k` × `1.03` blended regional loading) × **36,874** SIL residents: **\$11.87B** (`S3-Realistic`, avg \$321,875/resident) and **\$10.10B** (`S3-Ceiling`, avg \$273,774/resident).
> **Exogenous `s 34AA(1)` Benchmark:** `0.75 × 4.0% award wages + 0.25 × 2.8% CPI + 1.4% population = 5.10%` nominal/yr (parliamentary remediation trigger fires above **7.10%**).

---

## 1. Bottom-Up 5-Tier Casemix SIL Derivation (`36,874` Residents, Baseline = \$16.60B)

| Casemix Tier (Rule 2) | Base Price | Blended w/ MMM 4–7 (+3%) | `S3-Realistic` Share | `S3-Ceiling` Share |
| :--- | :---: | :---: | :---: | :---: |
| `tier_1_lower_shared` | \$160,000 | \$164,800 | 10% | 22% |
| `tier_2_standard_shared` | \$215,000 | \$221,450 | 22% | 32% |
| `tier_3_high_intensity_shared` | \$295,000 | \$303,850 | 32% | 26% |
| `tier_4_complex_clinical_behav` | \$385,000 | \$396,550 | 24% | 14% |
| `tier_5_acute_life_sustaining` | \$520,000 | \$535,600 | 12% | 6% |
| **Weighted Average / Total SIL Spend** | — | **\$321,875** *(Realistic)* / **\$273,774** *(Ceiling)* | **\$11.87B** (-28.5%) | **\$10.10B** (-39.2%) |

---

## 2. Rebased Scenario Matrix (Incremental Beyond 2026–27 Budget Forward Estimates)

| Scenario | Steady-State NDIS (2026 \$) | Steady-State Spillover [Low–High] | **Steady-State Net Cost** | **Net Cut vs FY26** | Post-FE CAGR | **FY36 NDIS % GDP** | **10-Yr Ramped Net (FY27–36)** | **Incremental 10-Yr Saving vs Budget S0** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **S0: 2026-27 Budget Forward Estimates Baseline** | \$51.48B (--0.0%) | +\$0.00B [\$0.00–\$0.00B] | **\$51.48B** | **--0.0% (1.00×)** | 5.5% | 1.54% | **\$615B** | **—** |
| **S1: Schedule 4 Only (Pricing, Shared Savings & Direct-Pay)** | \$45.16B (-12.3%) | +\$0.17B [\$0.11–\$0.24B] | **\$45.33B** | **-11.9% (1.14×)** | 5.0% | 1.31% | **\$546B** | **-\$69B** |
| **S2: Schedules 1 & 2 Only (Access Reset, Means-Test & Bundled Allowances)** | \$29.34B (-43.0%) | +\$2.61B [\$1.48–\$4.04B] | **\$31.95B** | **-37.9% (1.61×)** | 4.8% | 0.84% | **\$420B** | **-\$195B** |
| **S3-Realistic: Full Bill (Sch 1-5, Bottom-Up Casemix SIL)** | \$25.44B (-50.6%) | +\$3.26B [\$1.96–\$4.95B] | **\$28.70B** | **-44.2% (1.79×)** | 4.6% | 0.72% | **\$388B** | **-\$227B** |
| **S3-Ceiling: Upper-Bound Parametric Stress Test (Bottom-Up Casemix SIL)** | \$18.59B (-63.9%) | +\$3.40B [\$2.03–\$5.16B] | **\$21.99B** | **-57.3% (2.34×)** | 4.3% | 0.52% | **\$323B** | **-\$292B** |
| **S4: 10x NDIS Cut — Legal/Fiscal Rationing Only (No Robotics)** | \$5.23B (-89.8%) | +\$15.56B [\$10.32–\$22.43B] | **\$20.79B** | **-59.6% (2.48×)** | 3.5% | 0.14% | **\$313B** | **-\$302B** |
| **S6: 100x NDIS Cut — Repeal Chapter 3 (Equipment-Only Grant Fund)** | \$0.52B (-99.0%) | +\$20.70B [\$13.93–\$29.63B] | **\$21.22B** | **-58.8% (2.43×)** | 3.0% | 0.01% | **\$318B** | **-\$296B** |

---

## 3. Honest Attribution: Which Schedules Drive the Incremental Savings?

- **Schedule 1 + Schedule 2 (`S2` — Access Reset, Foundational Swap, Means-Testing & Bundled Allowances):** Generates **~\$195B** of incremental 10-year net savings beyond the 2026–27 Budget (**85.8%** of `S3-Realistic`'s total **\$227B** saving). The primary fiscal incidence falls on cohorts transitioning to state Foundational Supports, higher-income co-payers (>150% MEHI), and non-SIL daily/community/therapy budgets.
- **Schedule 3 (`s 32HA` — Bottom-Up Casemix SIL Commissioning & SDA/SIL Separation):** Adds an incremental **~\$3.25B/yr** in steady-state net savings (**+\$32B** over 10 years on top of `S2`) while cutting gross SIL spend from \$16.60B to **\$11.87B** (Realistic) or **\$10.10B** (Ceiling). Its primary role alongside fiscal discipline is **replacing per-house quoting with yardstick commissioning, preventing hospital spillover, and ending SDA/SIL housing lock-in**.
- **Schedule 4 (`S1` — Pricing, Quality-Gated Shared Savings & Digital Direct-Pay):** Standalone unilateral Commonwealth reform delivering **~\$69B** over 10 years with zero eligibility changes.
- **Spillover Wall (`S4` & `S6`):** Even against the rebased Budget baseline, legal-only 10× (`S4`: \$20.79B net) and 100× (`S6`: \$21.22B net) cuts leave net taxpayer cost *higher* than `S3-Ceiling` (\$21.99B net) because raw SIL cuts bounce +\$15.56B–\$20.70B/yr back into public hospitals and welfare.
