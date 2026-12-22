# Diagnosis — NDIS Act 2013 Reset (`packages/ndis_reset`)

## Layer 1 Strategy Thesis (`Question → Delete` + Cowen–Baumol Frontier Lens)

- **Pre-NDIS Historical Counterfactual (`pc_disability_care_support_2011_overview`, SHA-256 `67a699c7...`, lines 239, 287–295):** Before the NDIS Act 2013, combined Commonwealth ($2.3B) and State ($4.7B) disability funding totalled **over $7B/yr**; the Productivity Commission projected a mature NDIS at **~410,000 participants** and **+\$6.5B/yr** above existing spend. Today, outlays exceed **\$51.5B–\$56.1B/yr** (**\$638.9B** over 10 years per `budget_2026_27_bp1_bs6`) across **780,000+ participants**.
- **Question & Delete first (Why legacy `packages/ndis/` failed Layer 1):** Legacy `packages/ndis/` (`S3`) tried to *optimise* the existing NDIS (achieving only a 6.6% net cut / +\$5.44B GNI NPV7) by keeping the `s 45C` price guide, keeping an uncapped entitlement, and baking exemptions and state vetoes into the main Bill. `packages/ndis_reset/` applies **Delete + Dynamic Markets**: delete the uncapped entitlement (`s 34AA` hard cap), delete non-catastrophic individual plans (`ss 24, 25`), delete plan-management intermediaries (`s 43`), delete the `s 45C` administrative price guide for non-SIL, and replace non-SIL with **capped consumer-directed cash vouchers** while competitively block-commissioning catastrophic SIL (`s 32HA`).
- **Second-order frontier effects (Cowen–Baumol):**
  - *Talent & entrepreneurial misallocation:* An uncapped \$56B→\$80B/yr state care bureaucracy is Australia's fastest-growing magnet for managers, sole traders, and entrepreneurs—pulling scarce talent into non-tradable billing arbitrage instead of frontier industries.
  - *Cultural norms:* Open-ended fee-for-service claiming with subjective eligibility normalises state-gaming and crowds out informal family/civil-society care.
  - *Conservative Floor Note:* Layer 2 (`results.json`) reports only the **conservative 10-year static lower-bound floor** (MEB of net fiscal savings + market price-discovery & compliance savings net of honest carer labour-supply offsets), explicitly excluding Baumol talent-reallocation and cultural-norm upside.

---

## Price theory

- **Price-cap-as-floor & third-party payer agency failure (`s 45C`, `s 32E`, `s 73E`) — `M1`, `M2`, `M3`, `M8`:** When third-party payers fund uncapped plans under published maximum prices, providers cluster at the cap and consumers have zero incentive to shop on price (`M1`). Deleting `s 45C` price caps and `s 73E` low-risk registration while issuing **capped consumer-directed cash vouchers** (100% consumer retention of unspent savings) restores competitive price discovery (`M2`, `M3`) and removes provider/intermediary rents (`M8`).
- **Differentiated spillovers & honest care-sector GNI accounting — `M6`, `M8`:** Removing \$1.90B/yr of plan-management and support-coordination intermediaries (`ndia_quarterly_report_q1_2026_27`) has **zero** hospital or carer spillover (`M8`). Conversely, resetting non-catastrophic eligibility and competitively commissioning SIL carry honest state-fiscal spillover and informal-carer labour-supply offsets, explicitly charged in `flows_to_gni` (`M6`).

## Public finance

- **Hard statutory cap vs. uncapped demand-driven entitlement (`s 34AA`) — `M7`, `C1`:** Imposing a binding annual expenditure envelope (`s 34AA`) ends automatic debt accumulation financed at personal income tax MEB (`0.34` central, `0.16–0.48` band).
- **Two-ledger separation (`M6`, `M7`):**
  - *Ledger A (Fiscal):* Separates gross Commonwealth NDIS savings from explicit State/Territory spillover offsets (calibrated separately for zero-spillover intermediaries vs. low-spillover post-2013 non-catastrophic expansion vs. higher-spillover SIL).
  - *Ledger B (Economic):* Values net fiscal savings via MEB + avoided offshore debt-servicing interest (`core/blocks/flows_to_gni.py`), adds real market efficiency gains from `entry_barrier` (`s 45C`/`s 73E` deregulation) and `compliance_burden` (`s 43`/`s 103` touchpoint deletion), and subtracts honest informal-carer market-output losses (`labour_supply_delta_b`).

## Public choice

- **Eliminating intermediary & diagnostic capture (`ss 43, 45C, 209`) — `D1`, `D2`, `M8`:** Plan managers (\$659M/yr), support coordinators (\$1,245M/yr), and registered SIL/SDA conglomerates form a concentrated rent-seeking constituency (`D1`, `M8`). Abolishing publicly funded plan management (`s 43`), mandating SDA/SIL separation (`s 32HA`), and moving operational rules to `s 209` Category C remove administrative capture and unanimous-state veto hold-up (`D2`).
- **Explicit loser transparency:** Plan managers & support coordinators (`rent`), above-market non-SIL providers (`rent`), non-catastrophic/developmental-delay households (`can_adjust`), and severe SIL participants (`cannot_adjust`, whose safety-floor and transition protections are costed transparently in Optional Modules A, B, and C).

## Law & economics

- **Touchpoint reduction & notify-over-permit (`ss 43, 73E, 99, 103`) — `D3`, `M7`:** Automated direct cash-voucher disbursements, notify-over-permit low-risk provider entry, and formula-bound ART review slash annual state touchpoints across participants, providers, and tribunal caseloads (8,082+ ART NDIS finalisations/yr per `art_annual_report_2025_26`, `D3`).
- **Uncommenced collision avoidance (`C2026A00066`) — `D4`:** Mechanical audit (`packages/ndis_reset/collision_audit.json`) mapped all 17 uncommenced parts of *Securing the NDIS Act 2026*; inserting `s 34AA` and `s 32HA` after 2026 Act commencement avoids statutory collision (`D4`).
- **Kaplow–Shavell & Charter modularity — `M9`:** The Main Maximal Bill executes the Delete-first reset; low-income/DSP co-payment exemptions (Module A), 18-month transition + State Foundational block grant (Module B), and legacy ART/SIL safety-floor preservation (Module C) sit in the severable Optional Module Ledger (`M9`).
