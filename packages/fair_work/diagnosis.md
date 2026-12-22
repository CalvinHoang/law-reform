# Diagnosis — Fair Work Act 2009 (`packages/fair_work`)

## Layer 1 Strategy Thesis (`Question → Delete` + Cowen–Baumol Frontier Lens)

- **Question & Delete first:** Australia is unique among frontier OECD economies in maintaining 120+ centrally administered Modern Awards (`ss 134, 138`) dictating thousands of granular job classifications, spans of hours, and penalty rates, enforced by a tribunal pre-approval gate (`ss 186, 193` BOOT) and discretionary unfair-dismissal litigation (`s 385`). Layer 1 applies **Delete** to Modern Award micro-pricing and BOOT pre-approval, retaining a simple National Minimum Wage + NES statutory floor and letting dynamic labour markets clear.
- **Second-order frontier effects (Cowen–Baumol):**
  - *Dynamic labour reallocation & entrepreneurship:* Rigid awards lock in high unit labour costs across care (including NDIS SCHADS), hospitality, and retail (\$457.3B combined GVA per `abs_5204_table5_gva_by_industry`) while deterring startups from hiring or experimenting with flexible equity/performance contracts.
  - *Talent allocation (Baumol):* Eliminating 120+ awards and BOOT litigation redirects thousands of IR lawyers, HR compliance officers, and payroll auditors from regulatory interpretation into productive firm operations.
  - *Conservative Floor Note:* Layer 2 (`results.json`) reports only the **conservative 10-year static lower-bound floor** (entry/rigidity wedge removal + compliance-hour savings), explicitly excluding compounding productivity-growth upside.

---

## Price theory

- **Centralised award micro-pricing as a labour-market rigidity wedge (`ss 134, 138`) — `M1`, `M2`, `M3`, `M8`:** Prescriptive award classifications, minimum shift lengths, and non-market penalty differentials create a real productivity and scheduling wedge across \$457.3B of award-heavy service GVA (`abs_5204_table5_gva_by_industry`) without correcting a market failure that a simple statutory minimum-wage floor cannot handle (`M1`). Deleting Modern Award schedules expands labour-demand elasticity (`M2`), lowers consumer service prices (`M3`), and removes deadweight scheduling losses (`M8`).
- **BOOT pre-approval and firing-cost friction (`ss 186, 193, 385`) — `M1`, `M7`:** Requiring Fair Work Commission approval against hypothetical award rosters (`s 193`) and imposing uncertain merits litigation on dismissals (`s 385`) acts as a hiring tax on growing firms (`M7`).

## Public finance

- **Two-ledger separation (`M6`, `M7`):**
  - *Ledger A (Fiscal):* Deleting award-maintenance hearings, BOOT pre-approvals, and discretionary unfair-dismissal merits caseloads saves direct Fair Work Commission / Ombudsman administrative outlays, while keeping private productivity gains strictly off Ledger A (`M6`).
  - *Ledger B (Economic):* Combines real resource and Harberger gains from `entry_barrier` (`ss 134, 138` award deletion) with private compliance-hour savings from `compliance_burden` (`ss 186, 193, 385` notify-over-permit & formula severance) and MEB valuation of fiscal savings via `core/blocks/flows_to_gni.py`.

## Public choice

- **Concentrated IR-club rents (`ss 134, 186, 193`) — `D1`, `D2`, `M8`:** The Modern Award and BOOT ecosystem sustains concentrated rents for specialist IR law firms, employer-association compliance arms, and incumbent union/large-enterprise cartels that use award complexity to raise rivals' costs (`D1`, `M8`). Deleting awards and moving to automatic contract notification eliminates tribunal capture (`D2`).
- **Explicit loser transparency:** IR compliance/litigation intermediaries (`rent`), incumbent protected large employers (`rent`), and legacy penalty-rate beneficiaries in inflexible shifts (`can_adjust`; low-wage worker transition support sits transparently in Optional Module A).

## Law & economics

- **Notify-over-permit & formula over litigation (`ss 186, 193, 385`) — `D3`, `M7`:** Replacing FWC BOOT approval with automatic notification and replacing `s 385` discretionary litigation with a statutory notice/severance formula slashes annual state touchpoints per employing enterprise (`D3`, `M7`).
- **Collision audit (`fwa_amend_2026`) — `D4`:** Mechanical audit (`packages/fair_work/collision_audit.json`) confirmed zero textual collisions against *Fair Work Amendment (Building Cooperative Workplaces) Act 2026* (`C2026A00062`).
- **Kaplow–Shavell separation — `M9`:** Labour-market rules are designed for efficiency in the Main Maximal Bill; low-wage income support (Module A: EITC supplement) and 24-month enterprise-agreement grandfathering (Module B) sit in the severable Optional Module Ledger (`M9`).
