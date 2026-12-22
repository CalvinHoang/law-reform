# Diagnosis — EPBC Act 1999 (`packages/epbc_energy`)

## Layer 1 Strategy Thesis (`Question → Delete` + Cowen–Baumol Frontier Lens)

- **Question & Delete first:** Before tuning federal environmental assessment rules, Layer 1 asks why the Commonwealth maintains (a) an absolute statutory prohibition on civil nuclear power (`s 140A`) and (b) an open-ended, discretionary federal pre-approval veto (`ss 67, 75, 130, 134`) duplicating State planning/environmental regimes. Both fail Step 1–2 and are **deleted / replaced** rather than tuned.
- **Second-order frontier effects (Cowen–Baumol):**
  - *Capital magnetism & compounding growth:* Cheap, abundant, firm energy and fast physical permitting are foundational inputs for AI compute, advanced manufacturing, mineral processing, and urban construction. Multi-year federal approval uncertainty raises the hurdle rate on Australian physical capital.
  - *Talent allocation (Baumol):* Open-ended EIS paperwork, stop-the-clock extensions, and dual federal-state approvals divert thousands of engineers, geoscientists, and project managers from physical building into regulatory compliance.
  - *Conservative Floor Note:* Layer 2 (`results.json`) reports only the **conservative 10-year static lower-bound floor** (entry-barrier wedge removal + compliance-hour savings), explicitly excluding compounding frontier-growth upside.

---

## Price theory

- **Absolute statutory entry ban on civil nuclear energy (`s 140A`) — `M1`, `M2`, `M3`, `M8`:** Section 140A is an absolute quantity-zero entry barrier on a proven firm electricity generation technology, independent of safety or externality pricing (which belong under ARPANSA safety regulation and general emissions policy, not a blanket ban, `M1`). Deleting `s 140A` removes a binding supply restriction in the \$63.8B electricity/utilities market (`abs_5204_table5_gva_by_industry`), expanding long-run supply elasticity (`M2`) and lowering long-run wholesale power costs (`M3`).
- **Discretionary pre-approval delay as an implicit capital tax (`ss 67, 75, 130, 134`) — `M1`, `M2`, `M7`, `M8`:** Unbounded stop-the-clock delays on major mining (\$253.8B GVA) and construction (\$212.7B GVA) projects act as an implicit entry wedge—destroying capital value through delay without internalising environmental externalities better than objective ex-post liability standards (`M1`, `M8`). Replacing discretionary vetoes with notify-over-permit thresholds and a binding 90-day deemed-approval clock (`s 130A`) removes the deadweight delay wedge (`M2`, `M7`).

## Public finance

- **Two-ledger separation (`M6`, `M7`):**
  - *Ledger A (Fiscal):* Deleting duplicative federal assessment workflows and referral processing saves direct Commonwealth administrative outlays (DCCEEW/NEPA processing), while leaving non-budgetary private productivity and energy-cost gains strictly off Ledger A (`M6`).
  - *Ledger B (Economic):* Combines real resource savings and Harberger triangle gains from `entry_barrier` (`s 140A` repeal and `ss 67/75/130` delay removal), private compliance-hour savings from `compliance_burden` (`s 146` single-touch devolution), and MEB valuation of net Commonwealth fiscal savings via `core/blocks/flows_to_gni.py` (`meb_rate` = 0.34 central, 0.16–0.48 band).

## Public choice

- **Concentrated veto rents & consultancy capture (`ss 75, 130, 146`) — `D1`, `D2`, `M8`:** Open-ended federal assessment processes create concentrated rents for incumbent firms shielded from new entrants, specialist environmental-approval consultancies, and activist lawfare litigants (`D1`), while spreading higher energy and construction costs across 28 million residents (`M8`). A hard 90-day deemed-approval clock (`s 130A`) and automatic single-touch state accreditation (`s 146(1A)`) eliminate administrative discretion creep (`D2`).
- **Explicit loser transparency:** High-cost incumbent generators (`rent`), federal EIS compliance intermediaries (`rent`), and legacy dual-tier federal bureaucracy (`can_adjust`) are listed explicitly in the per-clause losers table.

## Law & economics

- **Notify-over-permit and touchpoint reduction (`ss 67, 75, 130A, 146`) — `D3`, `M7`:** Moving standard projects to notify-over-permit with ex-post enforcement against actual environmental harm and single-touch state accreditation cuts annual federal regulatory touchpoints per project from multi-stage referral/assessment/variation loops to a single automated notification (`D3`).
- **Uncommenced amendment collision avoidance (`ep_reform_act_2025`) — `D4`:** Mechanical audit (`packages/epbc_energy/collision_audit.json`) identified 4 schedules/parts of the *Environment Protection Reform Act 2025* touching `ss 67, 75, 130, 134, 140A, 146`. Drafting the binding 90-day deemed-approval clock as new `s 130A` and commencing immediately after the 2025 Act schedules avoids textual collision (`D4`).
- **Kaplow–Shavell & Charter modularity — `M9`:** The Main Maximal Bill deletes `s 140A` and federal project vetoes cleanly. Optional transition/biodiversity landholder offset funding (Module A) and expanded ARPANSA nuclear safety regulator funding (Module B) sit in the severable Optional Module Ledger (`M9`).
