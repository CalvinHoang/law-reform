# NDIS Spend Decomposition & 1.2×–100× Parametric Net Taxpayer Cost Scenario Matrix

> **Methodology:** All dollar figures below are **illustrative parametric scenario estimates** computed directly by [`scripts/scenario_model.py`](../scripts/scenario_model.py) from FY 2025–26 NDIA aggregate spend buckets (**\$51.48B**, **782,013** active participants, **36,874 SIL** at **\$16.60B**) and explicit retention/spillover parameters. Formal Budget costing requires PBO/Scheme Actuary participant microdata.
> **Same-Window 10-Year Calendar Simulation:** Every scenario runs on the exact same **FY 2026–27 to FY 2035–36** window, incorporating the Bill's staged commencement ramp (`0%` FY27 → `30%` FY28 → `65%` FY29 → `90%` FY30 → `100%` FY31–36). The statutory `s 34AA(1)` weighted-basket benchmark computes to **5.10%** nominal/yr (`0.75 × 4.0% award wages + 0.25 × 2.8% CPI + 1.4% population`), aligning directly with `S3-Realistic` (5.0% CAGR).
> **Machine-Readable Data:** [`data/ndis_scenario_model.json`](../data/ndis_scenario_model.json)

---

## 1. Where the \$51.48B Goes (FY 2025–26 Actuals Decomposition)

| Spend Bucket | FY 2025–26 (\$B) | Share of Total | Primary Economic Driver | Spillover Risk if Cut Without Sharing/Tech |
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
| **TOTAL NDIS PARTICIPANT PAYMENTS** | **\$51.48B** | **100.0%** | **782,013 active participants (~1.78% GDP)** | — |

---

## 2. Unified Scenario Matrix (Steady-State Run-Rate & Same-Window FY27–FY36 Ramped 10-Yr Net)

| Scenario | Steady-State NDIS (2026 \$) | Steady-State Spillover [Low–High] | **Steady-State Net Cost** | **Steady-State Net Cut** | NDIS CAGR | **FY36 NDIS % GDP** | **10-Yr Ramped Net (FY27–36)** | **10-Yr Net Saving vs S0** | Tech Dependency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **S0: Status Quo Baseline** | \$51.48B (--0.0%) | +\$0.00B [\$0.00–\$0.00B] | **\$51.48B** | **--0.0% (1.00×)** | 9.5% | 2.60% | **\$877B** | **—** | None |
| **S1: Market, Pricing & Intermediary Reform Only** | \$42.19B (-18.0%) | +\$0.31B [\$0.20–\$0.46B] | **\$42.50B** | **-17.4% (1.21×)** | 6.8% | 1.66% | **\$641B** | **-\$236B** | Digital payments only |
| **S2: Statutory Eligibility, Means-Testing & Basic-Care Reset** | \$25.21B (-51.0%) | +\$3.51B [\$2.05–\$5.36B] | **\$28.72B** | **-44.2% (1.79×)** | 5.2% | 0.85% | **\$446B** | **-\$431B** | None (statutory only) |
| **S3-Realistic: Stress-Tested S3 (Casemix SIL + Bundled Allowances)** | \$24.86B (-51.7%) | +\$3.83B [\$2.37–\$5.74B] | **\$28.69B** | **-44.3% (1.79×)** | 5.0% | 0.83% | **\$442B** | **-\$435B** | Ambient sensors + digital/group therapy |
| **S3-Ceiling: Upper-Bound Parametric Stress Test (Full Casemix + Reset)** | \$14.26B (-72.3%) | +\$3.60B [\$2.20–\$5.41B] | **\$17.86B** | **-65.3% (2.88×)** | 4.5% | 0.45% | **\$320B** | **-\$558B** | Ambient sensors + high digital/group adoption |
| **S4: 10x NDIS Cut — Legal/Fiscal Rationing Only (No Robotics)** | \$5.23B (-89.8%) | +\$15.56B [\$10.32–\$22.43B] | **\$20.79B** | **-59.6% (2.48×)** | 3.5% | 0.15% | **\$351B** | **-\$526B** | None (severe spillover) |
| **S5: 10x NDIS Cut — Future Autonomous Physical Care Robotics** | \$5.53B (-89.3%) | +\$1.59B [\$1.06–\$2.28B] | **\$7.12B** | **-86.2% (7.23×)** | 2.5% | 0.14% | **\$199B** | **-\$678B** | **Unproven (Physical Robotics)** |
| **S6: 100x NDIS Cut — Repeal Chapter 3 (Equipment-Only Grant Fund)** | \$0.52B (-99.0%) | +\$20.70B [\$13.93–\$29.63B] | **\$21.22B** | **-58.8% (2.43×)** | 3.0% | 0.01% | **\$360B** | **-\$517B** | None (extreme spillover) |

---

## 3. Parametric Spillover Inflection Point (Model Findings)

1. **Stress-Tested Realistic Reform (`S3-Realistic`):** Reaches **\$24.86B** NDIS / **\$28.69B** Net Taxpayer Cost in steady state (**-44.3% / 1.79× net**), bringing NDIS to **0.83% of GDP** by FY36 (vs. **2.60%** under `S0`). Including the full 3-year commencement ramp across **FY 2027–FY 2036**, cumulative 10-year net spend falls from **\$877B → \$442B** (saving **~\$435B**).
2. **Upper-Bound Parametric Stress Test (`S3-Ceiling`):** Reaches **\$14.26B** NDIS / **\$17.86B** Net (**-65.3% / 2.88× net**; **0.45% of GDP** by FY36), cutting ramped FY27–FY36 net spend to **\$320B** (saving **~\$558B**).
3. **Why Legal-Only 10× (`S4`) and 100× (`S6`) Cuts Hit the SIL Spillover Wall:** Slashing the 36,874 profound SIL participants (\$16.60B) without physical automation bounces **+\$15.56B/yr** (`S4`) to **+\$20.70B/yr** (`S6`) back into public hospitals, aged care, and carer welfare—leaving steady-state Net Taxpayer Cost at **\$20.79B** (`S4`) and **\$21.22B** (`S6`), both *higher* than `S3-Ceiling` (\$17.86B).
4. **Path Beyond `S3` (`S5` — Future Care Robotics):** Only autonomous physical care robotics substituting 85% of 1:1 human daily/SIL labour drives steady-state Net Taxpayer Cost down to **\$7.12B** (**7.2× net reduction**).
