# Law Reform: Source-Grounded Australian Legislative & Fiscal Reform Engine

A deterministic legal-economic workflow and reusable AI Skill ([`.agents/skills/legislative-fiscal-reform/SKILL.md`](.agents/skills/legislative-fiscal-reform/SKILL.md)) for auditing public legislation against SHA-256-verified primary sources, modelling parametric net-taxpayer-cost and productivity scenarios (with spillovers and phase-in ramps), and drafting modular **Exposure Draft Legislative Packages**.

> **Provenance Distinction:** Primary statutory compilations, uncommenced amending schedules, and official statistical/pricing files across all 5 packages (**72 SHA-256-verified primary sources**) are hashed and line-indexed from official Australian Government endpoints. Multi-year fiscal and welfare impacts are **illustrative parametric scenario estimates** computed deterministically by Python scripts—formal Budget costing requires PBO/Treasury microdata.

---

## Reusable AI Skill
- [`.agents/skills/legislative-fiscal-reform/SKILL.md`](.agents/skills/legislative-fiscal-reform/SKILL.md) — 7-stage Statute-to-Exposure-Draft workflow including **Stage 3.5 (Microeconomic Instrument-Selection Gate)**, **Stage 4 (Future-Law Collision Audit)**, and **Stage 6 (Bi-Directional EM↔Bill↔Rules Sync)**.
- [`.agents/skills/legislative-fiscal-reform/references/gates_and_checklists.md`](.agents/skills/legislative-fiscal-reform/references/gates_and_checklists.md) — Australian Commonwealth OPC, Senate Scrutiny of Bills, and PJCHR Human Rights checklists.

---

## 5 Complete Exposure Draft Reform Packages

| # | Reform Package | Directory | Verified Sources | Friction-Adjusted Realistic 10-Yr Parametric Finding | Primary Bill & Formal EM |
| :-: | :--- | :--- | :---: | :--- | :--- |
| **1** | **NDIS Sustainability (`v7`)** | `reforms/` | 9 | **-\$157B** incremental 10-yr net saving beyond 2026–27 Budget FE (\$615B → \$457B; **0.93% GDP** by FY36; zero double-counting of Securing Act's \$37.8B); bottom-up 5-tier Casemix SIL + SDA/SIL separation + Means-Test + Foundational Swap | [Bill](reforms/02_s3_sustainability_amendment_bill.md) · [EM](reforms/package/05_explanatory_memorandum.md) · [Matrix](reforms/scenario_matrix.md) |
| **2** | **EPBC & Energy Permitting (`v2`)** | `projects/epbc-energy/` | 12 *(incl. 8,150 DCCEEW referrals)* | **+\$53.79B** inc. 10-yr net value (Low–High WACC band: \$31.65B–\$75.94B; +11.5 bps TFP; `S0 == 0.0` asserted); falsified & dropped `s 487` repeal; Weitzman `s 134AB` Restoration Contribution | [Bill](projects/epbc-energy/reforms/epbc_energy_throughput_amendment_bill_2027.md) · [EM](projects/epbc-energy/reforms/package/04_explanatory_memorandum_2027.md) |
| **3** | **High-Skill Migration (`v2`)** | `projects/migration/` | 13 *(incl. ABS Dec 2026 NOM)* | **+\$31.19B** 10-yr net fiscal gain, **+3.93%** per-capita GDP level, **+\$10.05B** housing relief (220k NOM, 50% skilled, ATO STP wage-tier; reconciled to Treasury 2021 FIONA) | [Bill](projects/migration/reforms/migration_productivity_amendment_bill_2027.md) · [EM](projects/migration/reforms/package/04_explanatory_memorandum.md) |
| **4** | **Tax Mix & Capital Allocation (`v2`)** | `projects/tax-capital/` | 23 *(incl. uncommenced `C2026A00112/113`)* | **+\$303.2B** Harberger 10-yr welfare gain (revenue-neutral `-0.001%` GDP, 80% conditional state participation; Stamp Duty/Insurance → Land Tax + Full Expensing + CPI Bracket Indexation) | [Bill](projects/tax-capital/reforms/treasury_laws_amendment_capital_productivity_bill_2027.md) · [EM](projects/tax-capital/reforms/package/03_explanatory_memorandum.md) |
| **5** | **Regulation & Modern Awards (`v2`)** | `projects/regulation-awards/` | 15 *(incl. FWA Comp 73 + 24,206 FRL count)* | **+\$168.7B** non-double-counted 10-yr net economic benefit, **+0.17 pp/yr** services productivity lift, **0.0%** real min-wage loss (preserves `s 135A` & reconciles `s 557D(4)` with `s 327B`) | [Bill](projects/regulation-awards/reforms/regulatory_award_productivity_amendment_bill.md) · [EM](projects/regulation-awards/reforms/package/04_explanatory_memorandum.md) |

---

## Reproducibility & Validation

Run the NDIS validation pipeline from the repo root:
```powershell
python scripts/parse_vertical_slice.py
python scripts/validate_graph.py
python scripts/audit_bill_collisions.py
python scripts/scenario_model.py
```

Each project under `projects/<name>/` is self-contained with its own `scripts/ingest_sources.py`, `scripts/scenario_model.py`, `scripts/audit_bill_collisions.py`, and `scripts/validate_package.py`.
