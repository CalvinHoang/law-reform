# Verification Gates & Jurisdiction Checklists

Reference checklist for `legislative-fiscal-reform` (Australian Commonwealth Adapter `au-cth`).
Every mechanical gate below is **enforced in code** by `scripts/check_package.py --strict`, `packages/<x>/model.py --check`, and `pytest -q`.

---

## 0. Reform Leverage Triage & Original Purpose Audit (Stages 0 & 2.5)
- [ ] **Leverage Score (`stage_0_leverage_score`):** `Reach × Exposure × Restrictiveness × Technology Flywheel` scored in `(0, 10]` before starting the package.
- [ ] **Live Register Currency:** `isCurrent=True` verified directly via `api.prod.legislation.gov.au` (never infer staleness from a date alone).
- [ ] **Original Statutory Purpose Audit (`stage_2_5_purpose_audit`):** Original Explanatory Memorandum / Second Reading Speech checked for each target provision; explicit `KEEP`, `REPLACE`, or `REMOVE` recorded.
- [ ] **Sequential Gate:** Previous package passed `python scripts/check_package.py --strict <prev>` (`exit 0`) before starting a new package.

---

## 1. Mandatory Pre-Drafting Audit Checklist (Stage 4 Gate)
- [ ] All target sections read **verbatim** from `sources/extracted/` (never from memory).
- [ ] All internal cross-references mapped across the full Principal Act.
- [ ] All **uncommenced schedules** of recent Amending Acts scanned for subsection/item collisions.
- [ ] **Substantive-Equivalent Search** completed for existing provisions occupying the same policy space (e.g., existing compliance codes or safe harbours).
- [ ] Parallel **Old Framework vs. New Framework** (or transitional) provisions checked for parity.
- [ ] **Reviewable decisions table** (e.g., `s 99` / ART) mapped for every new adverse CEO/Ministerial decision.
- [ ] **External statutory consequentials** (Taxation Administration Act, Social Security Administration Act, Privacy Act, s 55 separate imposition Acts) identified.

---

## 2. Australian Commonwealth OPC Bill Format Checklist (Stage 5)
- [ ] Long Title (*"A Bill for an Act to amend..., and for related purposes"*).
- [ ] Enacting Formula (*"The Parliament of Australia enacts:"*).
- [ ] Clause 1 (Short Title), Clause 2 (3-column Commencement Table + `s 2(2)` note + Proclamation wording for conditional items), Clause 3 (Schedules).
- [ ] **Clause 4 (ACE-Aligned Statutory Evaluation & Monitoring):** Names specific evaluation metrics, official administrative datasets (e.g., PLIDA, NDIA, DCCEEW, ATO, FWC, ABS), baseline date, and statutory review deadline.
- [ ] Transitional & Savings Schedule protecting existing active plans/contracts, accrued debts, and in-flight tribunal reviews.
- [ ] Zero academic citations or non-operative `Note:` obligations in operative statutory text.

---

## 3. Explanatory Memorandum & Two-Ledger Standards Checklist (Stage 5–6)
- [ ] Abbreviations Table, General Outline, Original Purpose Audit summary, and **Veto-Player Feasibility Map** (States/IGA, Senate crossbench, High Court s 51 / s 55).
- [ ] **Ledger A — Fiscal Constraint (Charter of Budget Honesty / PBO):** Rebased to latest Budget Forward Estimates; `S0 == 0.0` incremental; Underlying Cash Balance vs. Accrual Fiscal Balance separate; Commonwealth vs. State budgets separate with **CGC HFE equalisation** noted; second-round macro feedback excluded; non-revenue-neutral scenarios quarantined from revenue-neutral families.
- [ ] **Ledger B — Economic & Welfare Objective (OIA Impact Analysis Framework, eff. 1 July 2026):** Real NPV at **7%** with **3% & 10%** sensitivities (+ declining long-term environmental discount rate where horizon > 30 years); spending cuts valued via `saving × MCPF` net of spillovers; Harberger triangle DWL (never `MEB × total revenue`); RBM compliance savings never double-counted with GVA; non-market externalities excluded from SNA GDP.
- [ ] **Macro & Technology-Adoption Lens:** One-off level effects distinguished from permanent growth channels; GDP/GNI reported **per existing resident**; technology-adoption & dynamism channel stated; no naive summing across packages; full CGE marked pending Stage 7.
- [ ] **Distribution Table:** Q1–Q5 income quintiles + affected cohorts (winners & losers) with explicit parametric caveat pending microsimulation.
- [ ] **External Benchmark Sanity & Contradicting-Evidence Disclosure:** Head-to-head comparison against published PC / Treasury / OECD estimates (`<= 2.0×` upper bound or explicitly reconciled) + candid disclosure of results that contradict the policy rationale.
- [ ] **Senate Scrutiny of Bills, Constitutional Flags & PJCHR:** Delegation justification, disallowance/sunsetting (LEOMR), ART merits review, s 51/s 55/s 96/Ch III AGS flags, and CRPD/ICESCR/ICCPR/CRC compatibility.

---

## 4. Executable Gates & Dual Blind Review (Stages 5 & 6.5)
- [ ] `python scripts/check_package.py --strict <pkg>` passes (`exit 0`) across Gates 1–8 (including OPC Bill floor and `model.py --check` freshness) + `pytest -q` green.
- [ ] Bi-directional EM ↔ Bill ↔ `results.json` sync verified; zero hand-typed numbers diverging from `results.json`.
- [ ] Dual Blind Zero-History Review completed with all `MUST-FIX` blockers resolved: Pass A (Economic & Structural Auditor) + Pass B (Four-Persona Legal/Market Stress Tester on `bill.md`).
