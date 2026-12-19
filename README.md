# Law Reform: Deterministic Legislative & Fiscal Reform Engine

A source-verified, deterministic legal-economic workflow and reusable AI Skill ([`.agents/skills/legislative-fiscal-reform/SKILL.md`](.agents/skills/legislative-fiscal-reform/SKILL.md)) for reviewing public legislation, modelling order-of-magnitude net taxpayer cost reductions (including cross-budget spillovers), and drafting collision-free **Exposure Draft Legislative Packages**.

**Live Reference Implementation:** Australia's *National Disability Insurance Scheme Act 2013* (Cth) (Compilation No. 30, `C2026C00517`, reconciled against all uncommenced 2027–2028 schedules of `C2026A00066`).

---

## Key Deliverables

### 1. Reusable AI Workflow Skill
- [`.agents/skills/legislative-fiscal-reform/SKILL.md`](.agents/skills/legislative-fiscal-reform/SKILL.md) — 7-stage Statute-to-Floor workflow with mandatory pre-drafting collision gates and EM↔Bill↔Rules bi-directional sync checks.
- [`.agents/skills/legislative-fiscal-reform/references/gates_and_checklists.md`](.agents/skills/legislative-fiscal-reform/references/gates_and_checklists.md) — Australian Commonwealth OPC, Senate Scrutiny of Bills, and PJCHR Human Rights checklists.

### 2. NDIS Exposure Draft Legislative Package (Scenario `S3` — Optimal Net Taxpayer Cost Frontier)
- **Primary Amendment Bill (OPC format — Clauses 1–4, 6 Schedules, 28 Items):** [`reforms/02_s3_optimal_frontier_amendment_bill.md`](reforms/02_s3_optimal_frontier_amendment_bill.md)
- **3 Companion Subordinate NDIS Rules:**
  - [`reforms/package/01_rule_means_testing_2027.md`](reforms/package/01_rule_means_testing_2027.md) (*Means-Testing and Co-Payment Rules 2027*)
  - [`reforms/package/02_rule_shared_living_benchmark_2027.md`](reforms/package/02_rule_shared_living_benchmark_2027.md) (*Shared and Technology-Enabled Living Benchmark Rules 2027*)
  - [`reforms/package/03_rule_core_scope_outcome_gates_2027.md`](reforms/package/03_rule_core_scope_outcome_gates_2027.md) (*Core Scope, Outcome Gates and Basic Community Access Rules 2027*)
- **Intergovernmental Agreement (`s 96` FFA Schedule):** [`reforms/package/04_iga_foundational_supports_compact.md`](reforms/package/04_iga_foundational_supports_compact.md)
- **Formal Explanatory Memorandum:** [`reforms/package/05_explanatory_memorandum.md`](reforms/package/05_explanatory_memorandum.md)
- **Vertical Slice 1 Deep-Dive (`s 45C` Pricing & SCHADS Margin Math):** [`reforms/01_s45c_pricing_reform_dossier.md`](reforms/01_s45c_pricing_reform_dossier.md)

### 3. Quantitative Economic & Scenario Modelling
- **1.2×–100× Net Taxpayer Cost Matrix:** [`reforms/scenario_matrix.md`](reforms/scenario_matrix.md) (`S3-Realistic`: -46.5% / ~\$455B 10-yr net saved; `S3-Ceiling`: -66.8% / ~\$594B 10-yr net saved; proves why legal-only 10×/100× cuts bounce \$15.6B–\$20.7B/yr back into public hospitals and welfare).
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
