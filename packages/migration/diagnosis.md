# Diagnosis — Migration Act 1958 & Migration Regulations 1994

## Layer 1 Strategy Thesis (`Question → Delete` + Cowen–Baumol Frontier Lens)

- **Question & Delete first:** Discretionary occupation lists (`s 140GB`) and prescriptive Labour Market Testing (`s 140GBA`) treat high-skill global talent matching as a bureaucratic permit queue instead of using the market wage itself as the scarcity signal. Layer 1 deletes LMT and occupation-list gatekeeping for high-wage Tier-1 nominations (`>= 1.25x AWOTE`) and replaces ad-hoc annual caps with an automatic housing-capacity formula (`s 85A`).
- **Second-order frontier effects (Cowen–Baumol):**
  - *Frontier talent magnetism:* Attracting globally mobile engineers, founders, and researchers—while cutting low-wage volume-driven urban housing congestion—compounds long-run innovation and capital deepening far beyond static 10-year fiscal balances.
  - *Conservative Floor Note:* Layer 2 (`packages/migration/results.json`: **+\$9.85B** 10-year real GNI NPV7, **+\$14.80B** 10-year fiscal) reports only the **conservative 10-year static lower-bound floor**, explicitly excluding compounding frontier-innovation spillover upside.

---

## Price theory

- **Occupation-list and Labour Market Testing barriers (ss 140GB, 140GBA) — `M1`, `M2`, `M7`:** Mandatory Labour Market Testing (LMT) and discretionary occupation lists act as administrative entry barriers on high-productivity skilled labour matching. For high-wage nominations (>= 1.25x AWOTE), the market wage itself is a stronger scarcity signal than bureaucratic advertising rules; LMT imposes deadweight compliance costs (`M7`) and hiring delays without correcting a genuine market failure (`M1`).
- **Urban housing and infrastructure congestion externality (s 85 / s 85A) — `M1`, `M6`, `M8`:** When annual Net Overseas Migration (NOM) exceeds net dwelling completions capacity in supply-inelastic metro housing markets, marginal arrivals impose unpriced congestion and capital-shallowing costs on existing residents. Because housing supply elasticity is low in the short run (`M2`), capping excess non-humanitarian intake to dwelling capacity reduces real congestion drag on existing residents, while recognising that land-use reform is the first-best complement (`M1`).
- **Existing-resident GNI vs. aggregate GDP fallacy — `M6`, `M8`:** Counting incoming migrants' own wages as a GNI gain to existing residents confuses aggregate GDP with GNI per existing resident. Under the objective function (`flows_to_gni`), newcomer wages accrue to newcomers; existing residents gain only from net fiscal surplus (valued at MEB), congestion relief, compliance cost savings, and bounded labour complementarity.

## Public finance

- **Two-ledger separation and fiscal incidence (ss 31, 45, 140ZM) — `M7`, `C1`:** Higher-earning skilled migrants pay substantially more income and consumption tax than they draw in recurrent public services, whereas older parent-visa entrants carry high lifetime health and aged-care outlays without prior working-life tax contributions. Rebalancing intake toward skilled earners and pricing an upfront actuarial fiscal contribution for parent visas improves the Commonwealth cash balance (Ledger A).
- **MEB valuation of fiscal surplus — `M7`:** Under Ledger B (Economic), a $1 nominal fiscal surplus is NOT a $1 GNI gain; it generates real GNI for existing residents via reduced distortionary taxation (`meb_rate`) and reduced offshore debt-servicing interest, modelled explicitly through `core/blocks/flows_to_gni.py`.
- **Non-budgetary spillovers kept off Ledger A — `M6`:** Housing congestion relief and labour complementarity are real economic effects (Ledger B), not Commonwealth budget cash receipts (Ledger A). Mixing them into Ledger A (as the archived `projects/migration/scripts/scenario_model.py` did) overstates the budget impact.

## Public choice

- **Concentrated rents and discretionary occupation lists (ss 140GB, 140GBA) — `D1`, `D2`:** Discretionary occupation lists (CSOL/MLTSSL) and prescriptive LMT rules invite lobbying by industry associations and create rents for migration intermediaries. Replacing discretionary lists with a published, formula-based wage threshold indexed to ABS AWOTE removes administrative capture (`D1`, `D2`).
- **Discretionary annual caps vs. formulaic capacity trigger (s 85 / s 85A) — `D1`, `D2`:** Purely ministerial caps under s 85 allow ad-hoc political adjustment and drift. A statutory formula tied to published ABS dwelling completions (s 85A) constrains discretion while preserving transparent parliamentary oversight.
- **Loser transparency:** Incumbent migration compliance intermediaries (`rent`), low-wage employers reliant on temporary visa labour (`can_adjust`), urban land-rent beneficiaries (`rent`), and prospective parent-visa applicants (`vulnerable_or_capped`) are explicitly listed in the per-clause losers table rather than hidden.

## Law & economics

- **Touchpoint reduction and notify-over-permit design (ss 140E, 140GBA) — `D3`, `M7`:** Exempting Tier-1 high-wage nominations from LMT and verifying wages ex-post via ATO Single Touch Payroll (STP) replaces multi-stage pre-approval paperwork with a single automated verification touchpoint (cutting employer state touchpoints from 5 to 1 per nomination).
- **Uncommenced amendment collision avoidance (s 85 vs. `C2026A00110`) — `D4`:** The mechanical collision audit (`scripts/law_tools.py`) detected that the uncommenced *Administrative and Judicial Review Legislation Amendment Act 2026* (`C2026A00110`, Schedule 1 Part 1, lines 102–103) touches section 85. Drafting the housing trigger as a new section 85A with explicit commencement coordination avoids statutory collision.
- **Kaplow–Shavell separation — `M9`:** Efficiency levers (wage-tier matching, LMT removal, housing trigger) are kept cleanly separated from humanitarian protection (held constant as an explicit protected floor, not traded off inside the efficiency formula).
