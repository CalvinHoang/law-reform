# Law Reform: Source-Grounded Legislative & Fiscal Reform Workflow

A deterministic legal-economic workflow and reusable AI Skill ([`.agents/skills/legislative-fiscal-reform/SKILL.md`](.agents/skills/legislative-fiscal-reform/SKILL.md)) for auditing public legislation against primary sources, modelling parametric net-taxpayer-cost scenarios (including cross-budget spillovers), and drafting modular **Exposure Draft Legislative Packages**.

**Reference Implementation:** Australia's *National Disability Insurance Scheme Act 2013* (Cth) (Compilation No. 30, `C2026C00517`, reconciled against uncommenced 2027–2028 schedules of `C2026A00066`).

> **Provenance Distinction:** Primary statutory text, commencement dates, and NDIA 2026–27 pricing tables in `sources/` are **SHA-256-verified** against official government files. Multi-year fiscal savings in `scripts/scenario_model.py` are **illustrative parametric scenario ranges** derived from published FY 2025–26 aggregate spend buckets and stated assumptions—not PBO microdata costings.

---

## Key Deliverables

### 1. Reusable AI Workflow Skill
- [`.agents/skills/legislative-fiscal-reform/SKILL.md`](.agents/skills/legislative-fiscal-reform/SKILL.md) — 7-stage Statute-to-Exposure-Draft workflow with pre-drafting future-law collision gates, drafting-discipline rules, and EM↔Bill↔Rules sync checks.
- [`.agents/skills/legislative-fiscal-reform/references/gates_and_checklists.md`](.agents/skills/legislative-fiscal-reform/references/gates_and_checklists.md) — Australian Commonwealth OPC, Senate Scrutiny of Bills, and PJCHR Human Rights checklists.

### 2. NDIS Exposure Draft Legislative Package (Modular Schedules 1–6)
- **Primary Amendment Bill (Clauses 1–4, 6 Modular Schedules):** [`reforms/02_s3_sustainability_amendment_bill.md`](reforms/02_s3_sustainability_amendment_bill.md)
- **3 Companion Subordinate NDIS Rules:**
  - [`reforms/package/01_rule_means_testing_2027.md`](reforms/package/01_rule_means_testing_2027.md) (*Means-Testing and Co-Payment Rules 2027*)
  - [`reforms/package/02_rule_shared_living_benchmark_2027.md`](reforms/package/02_rule_shared_living_benchmark_2027.md) (*SIL Casemix Benchmarks and Commissioning Rules 2027*)
  - [`reforms/package/03_rule_core_scope_outcome_gates_2027.md`](reforms/package/03_rule_core_scope_outcome_gates_2027.md) (*Bundled Therapy, Community Allowances and Tapered Early Intervention Rules 2027*)
- **Intergovernmental Agreement (`s 96` FFA Schedule):** [`reforms/package/04_iga_foundational_supports_compact.md`](reforms/package/04_iga_foundational_supports_compact.md)
- **Formal Explanatory Memorandum:** [`reforms/package/05_explanatory_memorandum.md`](reforms/package/05_explanatory_memorandum.md)
- **Vertical Slice 1 Deep-Dive (`s 45C` Pricing & SCHADS Margin Math):** [`reforms/01_s45c_pricing_reform_dossier.md`](reforms/01_s45c_pricing_reform_dossier.md)

### 3. Parametric Economic & Scenario Modelling
- **1.2×–100× Net Taxpayer Cost Matrix:** [`reforms/scenario_matrix.md`](reforms/scenario_matrix.md) (same-window FY 2027–FY 2036 ramped simulation: `S3-Realistic` -44.3% steady-state net cut / -\$435B ramped 10-yr net vs. `S0`, 0.83% of GDP by FY36; `S3-Ceiling` -65.3% steady-state net cut / -\$558B ramped 10-yr net).
- **Machine-Readable Data:** [`data/ndis_scenario_model.json`](data/ndis_scenario_model.json), [`data/vertical_slice_s45c.json`](data/vertical_slice_s45c.json), [`data/bill_collision_audit.json`](data/bill_collision_audit.json).

---

## Reproducibility & Verification

Every statutory citation and unit-rate calculation traces back to 9 SHA-256-hashed canonical primary government files in [`sources/raw/`](sources/raw/) and [`sources/manifest.json`](sources/manifest.json).

```powershell
# Re-verify primary corpus, knowledge graph, collision audit, and scenario model
python scripts/parse_vertical_slice.py
python scripts/validate_graph.py
python scripts/audit_bill_collisions.py
python scripts/scenario_model.py
```
