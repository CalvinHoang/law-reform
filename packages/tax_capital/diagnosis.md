# Diagnosis — ITAA 1997 & ITRA 1986 (`packages/tax_capital`)

## Layer 1 Strategy Thesis (`Question → Delete` + Cowen–Baumol Frontier Lens)

- **Question & Delete first:** Australia levies one of the highest corporate income tax rates in the OECD (30%, raising **\$154.0B** in FY 2026–27 per `budget_2026_27_bp1_s5_t1`), layers a two-tier `$50M` turnover cliff (`s 23AA`) that penalises scaling firms, and forces businesses to depreciate productive capital over multi-year Division 40 schedules (`ss 40-25, 40-80`). Layer 1 applies **Delete** to the anti-scaling cliff and depreciation-timing wedges, and executes a **Diamond–Mirrlees tax-mix switch** off mobile frontier capital onto broad final consumption.
- **Second-order frontier effects (Cowen–Baumol):**
  - *Capital magnetism & compounding growth:* In a small open economy competing with Singapore, Ireland, and the US for mobile frontier capital (data centres, advanced manufacturing, energy infrastructure, R&D), a 30% corporate rate + delayed depreciation raises the cost of capital and shifts real investment offshore—shrinking capital per worker and real wages over decades.
  - *Talent allocation (Baumol):* Complex two-tier corporate rules and Division 40 depreciation registers divert thousands of accountants, lawyers, and CFO hours from capital deployment into tax arbitrage.
  - *Conservative Floor Note:* Layer 2 (`results.json`) reports only the **conservative 10-year static lower-bound floor** (differential Harberger DWL + MEB fiscal valuation), explicitly excluding compounding capital-deepening growth upside.

---

## Price theory

- **High-MEB taxation of mobile capital (`ss 23, 23AA`, `ss 40-25, 40-80`) — `M1`, `M2`, `M3`, `M9`:** Under Diamond–Mirrlees production efficiency (`M9`), taxing intermediate business capital inputs distorts production decisions and carries a far higher marginal excess burden than taxing immobile final consumption. Cutting the company rate from 30% to 20% and deleting `s 23AA` + multi-year Division 40 depreciation lowers the user cost of capital (`M2`), with incidence falling substantially on domestic labour through lower capital-to-labour ratios (`M3`).
- **Broad final-consumption tax switch (`s 12` / GST base) — `M2`, `M3`, `M9`:** Final consumption has a lower long-run elasticity than internationally mobile capital (`M2`), so shifting revenue from corporate capital onto broad final consumption generates a net Harberger deadweight-loss reduction even at zero net fiscal deficit.

## Public finance

- **Revenue-neutrality & MEB discipline (`M6`, `M7`, `C1`):**
  - *Ledger A (Fiscal):* Explicitly tracks the gross mechanical revenue loss of the corporate rate cut (on the \$513.3B implied corporate base from `budget_2026_27_bp1_s5_t1`) and full expensing against the broad consumption-base revenue offset, keeping net 10-year fiscal balance transparent and avoiding hidden debt buildup (`M7`).
  - *Ledger B (Economic):* Models each tax change strictly through `core/templates/tax_change.py` (Harberger DWL delta, `is_intermediate_input_tax` Diamond–Mirrlees flag, compliance cost, and `flows_to_gni` MEB/offshore-debt valuation).

## Public choice

- **Anti-scaling threshold capture & tax-planning industry rents (`s 23AA`, `Div 40`) — `D1`, `D2`, `M8`:** Multi-tier corporate rates (`$50M` base-rate cliff) and bespoke asset-life depreciation schedules create concentrated rents for tax-structuring intermediaries and distort firm boundaries (`D1`, `M8`). A flat 20% corporate rate with permanent 100% expensing eliminates lobbying over bespoke asset-life concessions (`D2`).
- **Explicit loser transparency:** Corporate tax-structuring intermediaries (`rent`), foreign treasury revenue collectors (`can_adjust`), and uncompensated high-consumption households (`can_adjust`; low-income household compensation sits transparently in Optional Module A).

## Law & economics

- **Touchpoint & compliance-burden reduction (`ss 23AA, 40-25, 40-80`) — `D3`, `M7`:** Permanent full expensing and repealing `s 23AA` eliminate annual multi-year depreciation-register tracking and base-rate entity passive-income tests across corporate taxpayers (`D3`, `M7`).
- **Collision audit (`tla_tax_reform3_2026`) — `D4`:** Mechanical audit (`packages/tax_capital/collision_audit.json`) confirmed zero textual collisions against *Treasury Laws Amendment (Tax Reform No. 3) Act 2026* (`C2026A00112`).
- **Kaplow–Shavell separation — `M9`:** Efficiency-maximising production-tax deletion sits in the Main Maximal Bill; low-income household consumption compensation (Module A) and phased corporate-rate transition (Module B) sit in the severable Optional Module Ledger (`M9`).
