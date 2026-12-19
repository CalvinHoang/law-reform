---
name: legislative-fiscal-reform
description: >-
  End-to-end deterministic workflow for triaging high-leverage public legislation
  and drafting evidence-grounded Exposure Draft legislative packages. Maximises
  GDP/GNI per existing resident and welfare (10-year real NPV) subject to
  distributional, safety, and fiscal constraints, enforced via executable pytest
  gates anchored to Australian Government OIA/PBO/ACE standards and SHA-256 primary sources.
---

# Deterministic Legislative & Productivity Reform Workflow

A repeatable, test-enforced 8-stage process for selecting high-leverage statutes, auditing their original purpose, modelling their fiscal/economic/distributional trade-offs, and drafting collision-free **Exposure Draft Legislative Packages** anchored to published Australian Government standards.

> **Core Objective (Productivity, Welfare & Honest Decision Support):**
> **Maximise GDP and GNI per existing resident, and societal welfare, by year 10 (real Net Present Value), subject to explicit distributional and safety limits, with the fiscal effect treated as a constraint—not the sole goal.**
> Explicitly report results that contradict the policy rationale. Never tune parameters to rescue a narrative, and never rely on model memory for statutory citations, currency flags, or unit-cost math.

> **Sequential Discipline Rule:** Never start a new reform package until the current package passes **every executable gate** (`pytest tests/test_policy_gates.py` → `exit 0`).

---

## Stage 0 — Reform Leverage Triage *(Why This Law?)*
Before selecting a statute, score candidate reforms on a 4-factor leverage matrix (where the Legislative Leverage Engine plugs in):
$$\text{Leverage Score} = \text{Reach} \times \text{Exposure} \times \text{Restrictiveness} \times \text{Technology Flywheel}$$
- **Reach:** Share of GDP, households, or firms governed by the statute.
- **Exposure:** Fraction of governed activity actually constrained by the bottleneck clauses.
- **Restrictiveness:** Empirical deadweight loss, delay cost, or regulatory friction per unit.
- **Technology Flywheel:** Whether removing the legal bottleneck accelerates technology adoption, firm entry/dynamism, or labour/capital reallocation.

---

## Stage 1 — Objective Function, Two-Ledger Separation & Scope Lock
1. **Separate the Two Ledgers from Day 1 (Never Mix Them):**
   - **Ledger A — Fiscal Constraint (Charter of Budget Honesty / PBO / Treasury):** Underlying cash balance and accrual fiscal balance vs. the latest Budget Forward Estimates, Commonwealth vs. State budgets separate (with CGC HFE equalisation noted), **excluding** second-round macro feedback.
   - **Ledger B — Economic & Welfare Objective (OIA Impact Analysis Framework, eff. 1 July 2026):** Real Net Present Value at **7%** with **3% & 10%** sensitivities (plus declining long-term discount rate for environmental horizons > 30 years), GDP/GNI **per existing resident** as **one-off level effects** (not permanent growth-rate claims unless grounded in an explicit technology-adoption channel), spending cuts valued at `saving × MCPF` net of spillovers, Harberger deadweight loss, Regulatory Burden Measure (RBM), non-market externalities, and **Q1–Q5 income quintile + cohort distributional incidence**.
2. **Lock Scope Discipline:** Identify the **3–5 structural economic bottlenecks**. Exclude boilerplate governance sections unless operationally required. Do **not** include extreme 10×/100× blunt-cut scenarios by default unless specifically evaluating a statutory counterfactual.
3. **Prove One Vertical Slice First:** Verify one end-to-end chain (Primary Section → Subordinate Instrument → Data/Cost Table → Unit Math → Verified JSON Graph).

---

## Stage 2 — Canonical Source Ingestion & Live Register Verification
1. **Fetch Official Primary Sources** into `sources/raw/` via `scripts/ingest_sources.py`:
   - Latest compiled Principal Act + recent Amending Acts (**including uncommenced future-law schedules**).
   - **Live Register Currency Rule:** Verify `isCurrent=True` directly via the Federal Register of Legislation API (`api.prod.legislation.gov.au`). Never infer staleness from a compilation date alone (applies equally to builders and reviewers).
   - Active subordinate instruments, Explanatory Statements, official cost/ABS/Budget tables, and 3–4 years of historical actuals.
2. **Hash & Line-Index Deterministically:** Record SHA-256 hashes in `sources/manifest.json`; extract `.docx`/`.pdf` to line-numbered text and `.xlsx` to `.csv`.
3. **Respect Access Controls:** Never bypass WAF/anti-bot blocks (e.g., HTTP 403). Document blocked URLs transparently.

---

## Stage 2.5 — Original Statutory Purpose Audit *(Keep / Replace / Remove)*
Before repealing or amending any operative provision:
1. Read the provision's original **Explanatory Memorandum** and/or **Second Reading Speech** (or Productivity Commission / statutory review history).
2. Test whether the original mischief or public-interest purpose still holds today.
3. Record an explicit disposition for every targeted mechanism: **`KEEP`** (purpose holds, mechanism works), **`REPLACE`** (purpose holds, mechanism is outdated/distortive—swap for a better instrument), or **`REMOVE`** (purpose is obsolete or superseded).

---

## Stage 3 — First-Principles Modelling, Parameter Lock & External Benchmarking
1. **Lock Behavioural & Spillover Parameters BEFORE Running Scenarios (`gate_3_parameters_locked`):**
   - Record `{name, value, low, high, unit, empirical_source}` before ranking scenarios.
   - **Anti-P-Hacking Rule:** A parameter may **never** be changed to rescue a narrative. Any parameter change that flips a headline ranking requires a newly cited empirical source in the commit message and explicit disclosure.
   - **Contradicting-Evidence Rule:** Every package must explicitly report results that contradict or weaken its own policy rationale (`contradicts_rationale_disclosure`).
2. **Counterfactual & Level Hygiene:**
   - Rebase `S0` to the **latest official Budget Forward Estimates** or ABS level. Never subtract a counterfactual Budget saving from historical actuals to create a phantom baseline level.
   - Assert `S0_incremental == 0.0` across every delta/NPV/fiscal column.
3. **Macroeconomic, Dimensional & Stock–Flow Hygiene in Code:**
   - Report **one-off level effects** in GDP/GNI **per existing resident** (never headline total GDP alone, and never permanent growth-rate lifts without an explicit dynamism/adoption mechanism).
   - Label variables explicitly with units (`_per_worker` vs `_per_capita`, `_annual_flow` vs `_cumulative_stock`, `_sna_gdp` vs `_welfare_externality`).
   - **Never** divide output *per worker* by GDP *per capita* without an explicit participation/dependant bridge.
   - **Never** subtract non-market externalities (e.g., housing congestion) inside an SNA GDP equation—put them in Ledger B (OIA CBA).
   - **Never** cumulate temporary arrivals/flows into a permanent stock without applying the empirical departure/attrition rate.
   - **Harberger Triangle Rule:** Never multiply a *marginal* excess burden by *total* revenue (`≈ 0.5 × MEB × Rev` for full repeal).
   - **No Cost-Saving + Output Double-Counting:** Never add RBM compliance savings on top of the GVA lift those savings produce.
   - **No Naive Cross-Package Summing:** Economy-wide multi-package claims must go through `scripts/macro_consistency_check.py` (locally) and Stage 7 combined CGE modelling.
4. **External Benchmark Sanity Gate (`gate_7_external_benchmarks`):**
   - Compare every headline estimate against published estimates for similar reforms (Productivity Commission, Treasury, OECD, Grattan).
   - Any model headline exceeding **2.0×** the published upper benchmark fails validation unless accompanied by an explicit quantitative reconciliation.
5. **Scenario-Family Constraint Integrity:** Any scenario tagged `revenue_neutral: true` must assert `abs(net_fiscal_pct_gdp) <= 0.05%`. Non-neutral policies must be quarantined in a separate `policy_family`.

---

## Stage 3.5 — Microeconomic Instrument-Selection & Technology-Adoption Gate
Test every proposed statutory mechanism against:
1. **Technology-Adoption & Dynamism Lens:** Does this reform accelerate or slow technology adoption, firm entry/exit dynamism, and labour/capital mobility?
2. **Prices vs. Quantities (Weitzman, 1974) & Casemix / Yardstick Funding (Shleifer, 1985):** Prefer risk-adjusted prospective prices/allowances over rigid input ratios or occupation lists.
3. **Rules vs. Standards (Kaplow, 1992):** Durable rights/separation in Primary Acts; adjustable parameters in disallowable Rules.
4. **Incomplete Contracts & Quality Shading (Holmström–Milgrom, 1991; Hart–Shleifer–Vishny, 1997):** Pair price-led funding with non-gameable outcome/safety floors and structural separation of conflicted roles.
5. **Responsive Regulation & Administrative Burden (Ayres–Braithwaite, 1992; Herd–Moynihan):** Prefer tapered step-downs and graduated enforcement over binary cliffs and discretionary panels.
6. **Political Feasibility & Veto-Player Map:** Explicitly identify who can veto or stall implementation (States/IGA, Senate crossbench, High Court s 51 / s 55) and how the Bill's modularity handles it.

---

## Stage 4 — Full-Act Cross-Reference & Future-Law Collision Audit *(Hard Gate)*
> **HARD GATE:** Do **not** draft a single statutory clause until `scripts/audit_bill_collisions.py` has run and been inspected.
1. Audit every internal cross-reference and every **uncommenced future-law schedule** in recent Amending Acts.
2. Read the exact verbatim text of every target section from `sources/extracted/` and run a **Substantive-Equivalent Search** for existing provisions in the same policy space.
3. Check external statutory hooks (data-matching, s 55 separate imposition Acts).

---

## Stage 5 — Full Exposure Draft Package *(Zero Blank-Cheque Delegation)*
Draft all companion artifacts together in exact jurisdiction format (see [Verification Gates & OPC Checklists](./references/gates_and_checklists.md)):
1. **Primary Amendment Bill (`reforms/*_bill.md`):** Long Title, Enacting Formula, Clauses 1–4 including an **Australian Centre for Evaluation (ACE)-compliant Clause 4 (`Review of amendments`)** specifying statutory metrics, named administrative data sources, baseline date, and review deadline; Collision Table; Numbered Schedules; Transitional & Savings Schedule.
2. **Companion Subordinate Rules (`reforms/package/01_rule_*.md` ...):** Draft all load-bearing thresholds/tiers (zero academic citations in operative text).
3. **Intergovernmental Funding Agreement (`reforms/package/*_iga_*.md`, where federal/state):** Official FFA Schedule with binding readiness milestone gates.
4. **Formal Explanatory Memorandum (`reforms/package/*_explanatory_memorandum.md`):** General Outline, Original Purpose Audit (`KEEP/REPLACE/REMOVE`), Veto-Player Feasibility Map, Two-Ledger Financial & OIA Impact Statement (Cash/Accrual, Cth/State, 7%/3%/10% real NPV, External Benchmark comparison, Q1–Q5 Distribution Table, Contradicting-Evidence disclosure), Scrutiny of Bills & Constitutional Flags, Human Rights Compatibility Statement, and Notes on Clauses.

---

## Stage 6 — Executable Pytest Gate (`tests/test_policy_gates.py`) *(Hard-Failing Gate)*
Prose checklists do not bind fast generation. Every package **must pass `pytest tests/test_policy_gates.py` (`exit 0`)**, which runs `scripts/policy_validator.py` across all 7 hard gates:
1. **Gate 1 (Fiscal):** Budget FE baseline, `S0 == 0.0` incremental, Cash vs. Accrual & Cth vs. State separated, CGC HFE noted, no second-round macro feedback, revenue-neutral invariant asserted.
2. **Gate 2 (OIA CBA):** Real NPV at **7%**, **3%**, and **10%** (+ declining long-term environmental NPV where horizon > 30 years), valuation rule named.
3. **Gate 3 (Parameters & Anti-P-Hacking):** Locked parameters bounded `[low <= value <= high]` with units & empirical sources + explicit `contradicts_rationale_disclosure`.
4. **Gate 4 (Distribution):** Populated `Q1–Q5` income quintile table + affected cohorts + parametric caveat.
5. **Gate 5 (Macro):** Level vs. growth discipline, GNI & per-incumbent-resident impact, `no_naive_summing_warning: true`, `cge_status: "pending_stage_7_external_cge"`.
6. **Gate 6 (ACE Evaluation & Feasibility):** Statutory metrics, named datasets, review date verified in JSON and Bill Clause 4, plus veto-player feasibility map.
7. **Gate 7 (External Benchmarks & Tone):** Headline compared against published PC/Treasury/OECD estimates (fails if `> 2.0×` upper benchmark without reconciliation); zero banned overclaiming phrases.

---

## Stage 6.5 — Blind Zero-History Adversarial Reviewer Gate *(Fresh Context / Ideally Different Model)*
Spawn a **fresh, zero-history reviewer** (ideally a different model family as well as a fresh context) given **ONLY the final files on disk** to verify:
1. **Primary-Source Verification Rule:** Reviewers must verify against the live register/primary source before asserting staleness or factual errors.
2. **Parameter Drift & Anti-P-Hacking Check:** Inspect locked parameters and `git diff` for unjustified retuning.
3. **Dimensional & Stock–Flow Audit:** Verify denominators, SNA vs. welfare boundaries, and stock–flow equations directly in Python.
4. **Four-Persona Stress Test ("Reading from the Losing Side"):** Affected citizen, gaming provider/firm, tribunal (ART), and Senate Scrutiny / PJCHR counsel.
5. **Narrative Honesty Check:** Confirm contradicting results are reported candidly.

---

## Stage 7 — Honest Institutional Handoff Ledger
Always close with a two-column readiness ledger distinguishing:
- **Complete & Verified Locally (Exposure-Draft Ready):** Collision-checked legislation, SHA-256 primary corpus, Two-Ledger OIA/PBO scripts, and passing `pytest` 7-gate suite.
- **External Institutional Sign-Offs Required Before a Live Floor Vote:** PBO / Scheme Actuary unit-record microsimulation (ALife / STINMOD+ / NDIA microdata), full combined PC / Treasury CGE modelling (ORANI-G / VU-TERM), formal AGS / Solicitor-General constitutional clearance, and intergovernmental signatures.
