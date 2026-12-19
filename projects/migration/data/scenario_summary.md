# 10-Year Migration Fiscal & Per-Capita GDP Scenario Results (FY2027-28 to FY2036-37)

> **Provenance Notice:** Empirical baseline anchors are extracted deterministically from SHA-256-verified ABS datasets (`34070DO004_202526.xlsx`, `MSODC01_2026.xlsx`). All 10-year forward figures below are **illustrative parametric scenario ranges** computed by `scripts/scenario_model.py` over the identical 10-year window with coded commencement ramps.

## Central Spillover Frontier Comparison (FY2027-28 to FY2036-37)

| Scenario | Steady-State NOM | Skilled Share | Net Fiscal / Migrant (AUD/yr) | 10-Yr Net Fiscal Gain vs S0 (Ceiling) | 10-Yr Net Fiscal Gain vs S0 (Realistic) | 10-Yr Per-Capita GDP Level vs S0 (Realistic) | 10-Yr Housing Congestion Relief (Realistic) |
|---|---:|---:|---:|---:|---:|---:|---:|
| S0: Baseline (Status Quo + 2026 Regs) | 265,000 | 27.2% | \$-6,999 | \$+0.00B | \$+0.00B | +0.00% | \$+0.00B |
| S1: Incremental Processing & Admin Tweaks (1.2x) | 267,000 | 30.7% | \$-5,785 | \$+2.90B | \$+2.37B | +0.50% | \$-0.24B |
| S2: Wage-Tier Productivity Rebalance & Housing Trigger (Recommended Frontier) | 220,000 | 50.0% | \$10,102 | \$+38.12B | \$+31.19B | +3.93% | \$+10.05B |
| S3: Aggressive Volume Cut / Near-Zero NOM Shock (Spillover Inflection Breach) | 65,000 | 38.5% | \$-9,724 | \$+11.43B | \$+9.35B | +0.25% | \$+10.05B |
| S4: High-Volume Uncapped Surge (Housing Congestion Breach) | 390,000 | 35.9% | \$-17,236 | \$-45.51B | \$-37.23B | +1.15% | \$-49.45B |

## Sensitivity Band for Recommended Scenario (S2: Wage-Tier Productivity Rebalance)

| Spillover Regime | 10-Yr Net Fiscal Gain vs S0 (Ceiling) | 10-Yr Net Fiscal Gain vs S0 (Realistic) | Steady-State Net Fiscal / Migrant | 10-Yr Per-Capita GDP Level vs S0 (Realistic) |
|---|---:|---:|---:|---:|
| Low Spillover (0.70x) | \$+34.35B | \$+28.11B | \$10,251 | +3.87% |
| Central Spillover (1.00x) | \$+38.12B | \$+31.19B | \$10,102 | +3.93% |
| High Spillover (1.35x) | \$+42.52B | \$+34.79B | \$9,930 | +4.01% |

## Methodological Reconciliation: Baseline Whole-of-NOM Balance (\$-6,999/yr) vs. Treasury 2021 FIONA Lifetime Estimates

There is **no contradiction** between this model's S0 annualised whole-of-NOM net balance (`\$-6,999/migrant/yr`) and the Australian Treasury's 2021 FIONA working paper (*The lifetime fiscal impact of the Australian permanent migration program*, `p2021-220773`), which projects a positive discounted lifetime fiscal impact for the *permanent* migration program (especially the Skill stream). The two metrics measure different scopes and horizons:

1. **Cohort Scope (Whole-of-NOM vs. Permanent Program Only):** FIONA models the *permanent* intake (predominantly skilled). Within this model, a high-wage Skilled migrant (`\$148,000` baseline earnings) generates a strongly positive direct annual fiscal balance of **\$+31,855/yr** (consistent with FIONA). By contrast, S0 averages across the *entire* 265,000 NOM flow, where **59.6%** (158,000) are lower-earning non-skilled temporary arrivals (Students, WHM, Visitors) and only **27.2%** are Skilled.
2. **Explicit Spillover Boundary Pricing:** FIONA tracks direct tax receipts minus recurrent outlays. S0 additionally charges marginal **housing and urban infrastructure congestion costs** (`\$28,000` per excess migrant above the 225,000 net-dwelling-completion capacity, amplified by 52.8% NSW+VIC concentration) and **annualised unfunded Medicare/welfare/NDIS tail exposure** directly against the cohort.
3. **Time Horizon (Annualised Cross-Sectional Cash Flow vs. Discounted Lifetime NPV):** Upfront infrastructure and initial settlement outlays occur immediately in cross-sectional annual cash flows, whereas FIONA discounts 30–40 years of compounding progressive tax receipts over a permanent migrant's remaining lifetime. Under S2 (rebalancing to 50.0% Skilled within dwelling capacity), even the conservative cross-sectional whole-of-NOM balance flips to **\$+10,102/migrant/yr**.
