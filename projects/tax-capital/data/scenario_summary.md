# Stage 3 Quantitative Summary — Empirical MEB Ranking & 10-Year Revenue-Neutral Swap Scenarios

> **Machine-Generated Output (v2 — Harberger Triangle / Trapezoid Welfare Calibration):** All figures in this document are computed deterministically by `scripts/scenario_model.py` from SHA-256-verified primary sources (`ABS 55060DO001_202425.xlsx`, `Budget_2026_27_BP1_s5_t1.csv`, `Budget_2026_27_BP1_s2_nominal_GDP.xlsx`, `Treasury_TEIS_2024_25_chart_data.xlsx`, `ABS_643201_Dwellings_Sep2026.xlsx`). Welfare gains use the Harberger quadratic triangle / trapezoid rule ($\overline{\text{MEB}}(f) = (1 - f/2)\text{MEB}_0$, so full repeal evaluates at $0.5 \times \text{MEB}_0$ rather than marginal MEB) calibrated to Cao et al. (2015) and Murphy (2016).
> **State Repeal Conditionality:** A Commonwealth Bill can only authorise and fund voluntary transition grants under Part 3D of the *Federal Financial Relations Act 2009* and s 96 of the Constitution. Actual repeal of conveyancing stamp duty and insurance taxes requires voluntary State and Territory legislation; `S3_Integrated_Ceiling` (100% national State participation) is a conditional ceiling, not a unilateral Commonwealth certainty.

## 1. Empirical Deadweight Loss Ranking of Major Australian Taxes (2024-25 Actuals)

| Rank | Tax Instrument | 2024-25 Actual ($B) | MEB Low (¢/$) | MEB Central (¢/$) | MEB High (¢/$) | Implied Harberger Total DWL ($B/yr, 0.5×MEB) | Primary Source |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | Stamp duties on conveyances (State) | 34.45 | 60 | 80 | 95 | 13.78 | ABS 55060DO001 Table_10 R35 |
| 2 | Taxes on insurance (State) | 9.81 | 55 | 70 | 85 | 3.43 | ABS 55060DO001 Table_10 R32 |
| 3 | Company income tax (Federal) | 138.76 | 35 | 50 | 65 | 34.69 | Budget 2026-27 BP1 s5 t1 |
| 4 | State payroll tax (narrow base) | 41.70 | 18 | 26 | 36 | 5.42 | ABS 55060DO001 Table_10 R07 |
| 5 | Personal income tax (unindexed brackets) | 338.31 | 19 | 25 | 35 | 42.29 | Budget 2026-27 BP1 s5 t1 |
| 6 | Goods and Services Tax (Federal/State) | 90.32 | 12 | 18 | 22 | 8.13 | Budget 2026-27 BP1 s5 t1 |
| 7 | Current narrow State land taxes | 20.00 | -5 | 4 | 10 | 0.40 | ABS 55060DO001 Table_10 R11 |

## 2. Same-Window 10-Year Ramped Scenarios (`2027-28` to `2036-37`, Cumulative Nominal $B)

| Scenario | Stamp + Ins Repealed ($B) | Corp Exp/Rate + PIT Relief ($B) | FFA Transition Grants ($B) | Cth Static Net ($B) | State Static Net ($B) | Consolidated Net ($B / % GDP) | 10-Yr Welfare Gain Low / Central / High ($B) | Housing-Business EMTR Wedge Cut (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **S0_Baseline** | 0.0 | 0.0 | 0.0 | +0.0 | +0.0 | +0.0 (+0.000%) | 0.0 / **0.0** / 0.0 | -0.0 pp |
| **S1_Federal_Only** | 0.0 | 255.9 | 0.0 | +1.4 | +0.0 | +1.4 (+0.004%) | 98.6 / **100.9** / 109.7 | -5.8 pp |
| **S2_State_Swap_Only** | 492.3 | 0.0 | 42.4 | -1.0 | +0.0 | -1.0 (-0.003%) | 181.1 / **209.0** / 233.1 | -7.2 pp |
| **S3_Integrated_Ceiling** | 492.3 | 324.4 | 42.4 | -0.4 | +0.0 | -0.4 (-0.001%) | 307.9 / **343.9** / 382.6 | -14.5 pp |
| **S3_Integrated_Realistic** | 393.9 | 259.5 | 33.9 | -0.3 | +0.0 | -0.3 (-0.001%) | 268.3 / **303.2** / 338.9 | -11.6 pp |
| **S4_Deep_Frontier_GST** | 492.3 | 436.7 | 41.0 | +124.0 | +0.0 | +124.0 (+0.310%) | 355.4 / **401.5** / 456.6 | -18.8 pp |

## 3. Year-by-Year Ramped Cashflows — `S3_Integrated_Ceiling` ($B)

| Year | GDP ($B) | Stamp+Ins Cut | Corp+PIT Relief | Broad Land Tax (Net) | FFA Grant | MRE Cap + Super Trim | Cth Net | State Net | Consolidated Net | Welfare Gain (Central) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2027-28 | 3183 | -8.17 | -12.05 | +7.22 | 0.95 | +17.76 | +4.76 | +0.00 | +4.76 | **11.62** |
| 2028-29 | 3334 | -17.11 | -15.70 | +14.75 | 2.37 | +21.92 | +3.86 | +0.00 | +3.86 | **18.24** |
| 2029-30 | 3506 | -27.00 | -20.01 | +23.42 | 3.57 | +26.53 | +2.95 | +0.00 | +2.95 | **24.53** |
| 2030-31 | 3686 | -37.84 | -25.00 | +32.44 | 5.41 | +31.56 | +1.15 | +0.00 | +1.15 | **30.36** |
| 2031-32 | 3871 | -49.68 | -30.41 | +42.62 | 7.05 | +36.25 | -1.21 | +0.00 | -1.21 | **35.40** |
| 2032-33 | 4064 | -59.71 | -34.44 | +52.63 | 7.09 | +39.78 | -1.76 | +0.00 | -1.76 | **38.90** |
| 2033-34 | 4267 | -67.99 | -38.81 | +61.69 | 6.30 | +42.69 | -2.43 | +0.00 | -2.43 | **41.68** |
| 2034-35 | 4478 | -71.35 | -43.70 | +66.85 | 4.50 | +46.63 | -1.58 | +0.00 | -1.58 | **44.59** |
| 2035-36 | 4700 | -74.89 | -49.19 | +71.64 | 3.25 | +49.90 | -2.54 | +0.00 | -2.54 | **47.67** |
| 2036-37 | 4932 | -78.59 | -55.10 | +76.72 | 1.86 | +53.37 | -3.59 | +0.00 | -3.59 | **50.93** |

## 3. Year-by-Year Ramped Cashflows — `S3_Integrated_Realistic` ($B)

| Year | GDP ($B) | Stamp+Ins Cut | Corp+PIT Relief | Broad Land Tax (Net) | FFA Grant | MRE Cap + Super Trim | Cth Net | State Net | Consolidated Net | Welfare Gain (Central) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2027-28 | 3183 | -6.54 | -9.65 | +5.78 | 0.76 | +14.21 | +3.81 | +0.00 | +3.81 | **9.41** |
| 2028-29 | 3334 | -13.69 | -12.55 | +11.80 | 1.89 | +17.53 | +3.09 | +0.00 | +3.09 | **14.98** |
| 2029-30 | 3506 | -21.59 | -16.01 | +18.74 | 2.86 | +21.23 | +2.36 | +0.00 | +2.36 | **20.50** |
| 2030-31 | 3686 | -30.27 | -20.00 | +25.95 | 4.33 | +25.25 | +0.92 | +0.00 | +0.92 | **25.89** |
| 2031-32 | 3871 | -39.75 | -24.33 | +34.10 | 5.64 | +29.00 | -0.97 | +0.00 | -0.97 | **30.92** |
| 2032-33 | 4064 | -47.77 | -27.56 | +42.10 | 5.67 | +31.81 | -1.41 | +0.00 | -1.41 | **34.66** |
| 2033-34 | 4267 | -54.39 | -31.05 | +49.35 | 5.04 | +34.15 | -1.94 | +0.00 | -1.94 | **37.72** |
| 2034-35 | 4478 | -57.08 | -34.96 | +53.48 | 3.60 | +37.31 | -1.26 | +0.00 | -1.26 | **40.27** |
| 2035-36 | 4700 | -59.91 | -39.35 | +57.31 | 2.60 | +39.92 | -2.03 | +0.00 | -2.03 | **42.98** |
| 2036-37 | 4932 | -62.87 | -44.08 | +61.38 | 1.49 | +42.69 | -2.87 | +0.00 | -2.87 | **45.84** |
