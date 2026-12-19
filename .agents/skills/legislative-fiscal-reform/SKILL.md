---
name: legislative-fiscal-reform
description: >-
  End-to-end deterministic workflow for reviewing public legislation and drafting
  economically and fiscally optimal, floor-ready Exposure Draft legislative packages.
  Use when the user asks to review a statute or government program, model 2x-100x
  cost/growth reductions with spillover analysis, or produce collision-free primary
  Bills, companion subordinate Rules, Intergovernmental Agreements, and Explanatory
  Memoranda grounded in SHA-256-verified primary sources.
---

# Deterministic Legislative & Fiscal Reform Workflow

A repeatable, evidence-verified 7-stage process for taking a public statute or spending program from macro economic diagnosis to a hardened, collision-free **Exposure Draft Legislative Package** optimised for **Net Total Taxpayer Cost** (not naive single-line-item cuts).

> **Core Discipline:** Never rely on model memory for statutory citations, commencement dates, or unit-cost math. Every clause, dollar figure, and trade-off must trace deterministically to a SHA-256-hashed primary source file and exact line/row number.

---

## Stage 1 — Objective Function & Scope Lock
1. **Define the Objective Function & Spillover Boundary** before touching any statute:
   - Default target: **Minimise Net Total Taxpayer Cost** (Program Direct Spend + Hospital, Welfare, Justice, and Lost-Tax Spillovers), subject to explicit safety/continuity floors.
   - Never optimise a single budget line item in isolation without pricing cross-budget bounce-back.
2. **Lock Scope Discipline:** Identify the **3–5 structural economic bottlenecks** driving spend and growth. Explicitly exclude boilerplate governance/administrative sections.
3. **Prove One Vertical Slice First:** Before scaling across an entire Act, verify one end-to-end chain (Primary Section → Subordinate Instrument → Cost Catalogue → Margin/Unit-Cost Math → Verified JSON Graph).

---

## Stage 2 — Canonical Source Ingestion & SHA-256 Provenance
1. **Fetch Official Primary Sources** into `sources/raw/` via an automated script (`scripts/ingest_sources.py`):
   - Latest compiled Principal Act + recent Amending Acts (**including uncommenced future-law schedules**).
   - Active subordinate legislative instruments + Explanatory Statements.
   - Official cost/pricing schedules (`.xlsx`/`.docx`), wage/award benchmarks, and **multi-year historical actuals** (at least 3–4 financial years).
2. **Hash & Line-Index Deterministically:**
   - Compute SHA-256 hashes for every raw file and record them in `sources/manifest.json`.
   - Extract `.docx` files into line-numbered plain text (`sources/extracted/*.txt`) and `.xlsx` into normalized `.csv`.
3. **Respect Access Controls:** Never bypass WAF/anti-bot blocks (e.g., HTTP 403). If a portal blocks automated download, note the gap transparently and benchmark against openly accessible official documents.

---

## Stage 3 — Multi-Year Actuals, First-Principles Cost Decomposition & Scenario Frontier
1. **Audit Multi-Year Actuals First:** Compare 3–4 years of actual outlays and participant/user counts to verify what prior reforms actually improved vs. what failed to budge (and *why*—political economy vs. statutory gaps).
2. **Decompose the Governing Cost Equation:**
   $$\text{Total Spend} = N_{\text{cohort}} \times H_{\text{units / person}} \times P_{\text{price / unit}} + \text{Admin / Intermediaries}$$
   - Identify hard physical/legal floors (e.g., statutory award wages as a % of hourly price caps) so you know mathematically why pure pricing/admin tweaks hit a ceiling.
3. **Run a Rebased, Same-Window Scenario Simulator (`scripts/scenario_model.py`):**
   - **Counterfactual Gate ("Saving Versus What?"):** Rebase `S0` directly onto the **latest official Budget Forward Estimates** (and Scheme Actuary / official agency baseline)—never an outdated pre-reform growth rate that already-enacted laws have superseded.
   - **Marginal Contribution Test (Ablation):** Model each major Schedule independently (e.g., `S1`, `S2`, `S3`) and report the exact incremental delta each Schedule adds beyond the others so savings are never misattributed.
   - **Bottom-Up Parameter Linkage:** Connect every rate/tier/threshold in the Companion Rules directly to the Python scenario calculator (no hardcoded retention multipliers disconnected from the drafted tiers), and run a **unit-level sanity check** (e.g., what does `$X/person` mean in daily staffed hours for a real resident?).
   - **Economic-Math Invariants (Automated Assertions in Code):**
     1. *Harberger Triangle Rule:* Never multiply a **marginal** rate (e.g., Marginal Excess Burden) by a **total** revenue base—use average excess burden (`≈ 0.5 × MEB` for full repeal) or integrate the quadratic triangle.
     2. *No Cost-Saving + Output Double-Counting:* Never add direct compliance/cost savings on top of the GVA/output lift those savings generate—report one or strictly non-overlapping components.
     3. *Baseline-Equals-Zero Assertion (`assert S0_incremental == 0.0`):* Every incremental/delta column must equal `0.0` for `S0` (never mix levels with differences).
   - Model scenarios spanning **1.2× → 2×–3× → Target Frontier → 10× → 100×** with **Low / Central / High spillover coefficients**, publishing both **Theoretical Ceiling** and **Friction-Adjusted Realistic** bands.

---

## Stage 3.5 — Microeconomic Instrument-Selection Gate *(Mandatory Before Drafting)*
Before choosing statutory mechanisms in Stage 5, test every proposed reform against canonical public and regulatory economics so you never default to rigid command-and-control input mandates:

1. **Prices vs. Quantities (Weitzman, 1974) & Yardstick / Casemix Funding (Shleifer, 1985; AN-ACC / DRGs):** When unit costs or user needs vary widely, prefer **risk-adjusted prospective price tiers / fixed dollar allowances** over prescriptive input ratios, weekly hour caps, or bureaucratic occupation/item lists. Let participants and providers optimise the mix of labour, housing, and technology within the price envelope.
2. **Rules vs. Standards (Kaplow, 1992) & Primary vs. Delegated Legislation:** Put durable governance, rights, and structural separation in Primary Acts; keep adjustable tiers, benchmarks, and pricing parameters in disallowable subordinate Rules.
3. **Incomplete Contracts, Multitasking & Quality Shading (Holmström–Milgrom, 1991; Hart–Shleifer–Vishny, 1997; Goodhart's Law):** Never rely on provider self-reported renewal scores (which get gamed). Pair price-led funding or commissioning with **minimal, non-gameable outcome & safety floors** (response times, incident/hospitalisation monitoring, independent sample audits) and **structural separation of conflicted roles** (e.g., separating housing from care).
4. **Responsive Regulation & Administrative Burden (Ayres–Braithwaite, 1992; Herd–Moynihan):** Avoid high-burden discretionary exception panels or binary eligibility cliffs that create welfare-cliff gaming and tribunal backlogs; prefer tapered step-downs, objective tier classification, and graduated enforcement.
5. **Demand-Side Incentives & Optimal Tax/Market Design (Ramsey / Henry / Littlechild RPI–X):** Where feasible, include demand-side bargaining incentives (e.g., shared-savings rollovers below reference prices), RPI–X efficiency indexing, and shifts away from high-deadweight transaction taxes toward immobile bases.

---

## Stage 4 — Full-Act Cross-Reference & Future-Law Collision Audit *(Mandatory Gate)*
> **HARD GATE:** Do **not** draft a single statutory clause until this audit script has run and its output is inspected.

1. Run a deterministic audit script (`scripts/audit_bill_collisions.py`) across:
   - Every internal cross-reference to every target section in the Principal Act.
   - Every **uncommenced future-law schedule** in recent Amending Acts to prevent numbering or substantive collisions.
2. Read the **exact verbatim text** of every target section (and any parallel Old vs. New Framework equivalents, reviewable-decisions tables, and intergovernmental rule-consent tables) directly from `sources/extracted/`. Also run a **Substantive-Equivalent Search** across the Act for existing provisions occupying the same policy space (e.g., existing compliance codes or safe harbours), not just unused section numbers.
3. Check **external statutory hooks** required for operation (e.g., Tax/Social Security data-matching provisions for means-testing).

---

## Stage 5 — Full Exposure Draft Package *(Zero Blank-Cheque Delegation)*
Draft all four companion artifacts **together** in exact official jurisdiction format (for Australian Commonwealth law, see [Verification Gates & OPC Checklists](./references/gates_and_checklists.md)):

1. **Primary Amendment Bill (`reforms/*_amendment_bill.md`):**
   - Long Title, Enacting Formula, Preliminary Clauses (Short Title, 3-column Commencement Table + `s 2(2)` note, Schedules clause, and Standalone Statutory Review/Monitoring Clause).
   - Future-Law Collision Reconciliation Table.
   - Numbered Schedules & Items with exact verbatim anchors, parallel Old/New framework parity, administrative tribunal review wiring, external statute consequentials, privacy/safety guardrails, and a **Transitional & Savings Schedule**.
2. **Companion Subordinate Rules (`reforms/package/01_rule_*.md` ...):**
   - Draft every load-bearing threshold, taper table, clinical risk rubric, and cap delegated by the Bill so Parliament never votes on an empty shell.
3. **Intergovernmental Funding Agreement (`reforms/package/*_iga_*.md`, where federal/state):**
   - Use official Federation Funding Agreement (FFA) Schedule structure (*Preliminaries, Outputs & 4-Year Financial Table, Performance Milestones & Payment Triggers, Signatories*) with a **binding readiness milestone gate** preventing eligibility cuts before alternative services are certified operational.
4. **Formal Explanatory Memorandum (`reforms/package/*_explanatory_memorandum.md`):**
   - Abbreviations, General Outline, Financial Impact Statement (Ceiling + Realistic), Regulation Impact & Consultation Protocol, Post-Implementation Monitoring, Scrutiny of Bills & Constitutional Flags, full Human Rights Compatibility Statement (including Privacy & Children's Rights), and Item-by-Item Notes on Clauses.

---

## Stage 6 — Automated Verification, Drafting Discipline & Bi-Directional Sync Gate *(Mandatory Gate)*
Before declaring the package complete, verify programmatically and editorially:
1. **Provenance & Hash Integrity:** Every SHA-256 hash matches raw files on disk; every cited line/row is in bounds and contains the exact expected statutory text.
2. **Strict Separation of Verified Facts vs. Parametric Estimates (Zero Hand-Typed Numbers):** Reserve *"verified"* strictly for primary-source hashes, statutory citations, and exact unit-rate arithmetic. Present fiscal savings as **illustrative parametric scenario ranges** computed directly by Python on a **same-window multi-year calendar with a coded commencement phase-in ramp**—never hand-type ramped figures in markdown, never compare mismatched time windows, and never open a Bill with a savings banner or self-praising adjectives (*"Hardened", "Optimal", "proves", "mathematical optimum"*).
3. **Zero Placeholder Drafting, Formula Dimension Checks & Legal Coherence:**
   - Never reference external markdown files inside statutory items—inline all operative amendments verbatim (or tag unverified external Act item numbers `[TO BE CONFIRMED AGAINST CURRENT COMPILATION]`).
   - Verify exact statutory entity names directly from the current Act compilation on disk (never from memory), and check sequential item numbering within each Act heading.
   - Dimension-check every statutory indexation/trigger formula in code (never double-count inflation by adding CPI and nominal wage growth together—use a weighted labour/non-labour basket).
   - Never use non-operative legislative `Note:` blocks to create legal obligations—draft an operative deeming clause or civil penalty.
   - Never draft an appropriation as a dollar range (use a fixed statutory ceiling / standing funding authority) and never purport to *create* an intergovernmental agreement via a unilateral statute.
   - Inside a demand-driven statutory entitlement, draft fiscal envelopes as **prospective parliamentary remediation triggers**, never as aggregate caps overriding individual tribunal merits review.
   - Use **technology-neutral** statutory language (avoid buzzwords like *"AI-assisted"* in primary Acts).
   - Frame unsettled constitutional heads of power honestly as **risks requiring Solicitor-General clearance**, never as settled certainty.
4. **Bi-Directional EM ↔ Bill ↔ Rules Sync:** Confirm that **every safeguard, privacy restriction, review right, and monitoring duty promised in the EM** is written into the operative legal text of the Primary Bill and Rules, and state deliberate policy trade-offs candidly.

---

## Stage 6.5 — Blind External-Reviewer Gate *(Zero-History Subagent — Mandatory)*
A builder agent checking its own work shares its own blind spots and optimises only for prior review notes (Goodhart's Law). Before declaring any package complete, spawn a **fresh, zero-history subagent** (`invoke_subagent`) given **ONLY the final files on disk** (no build history, no prior reviews) to execute 5 adversarial checks:
1. **Number Provenance Audit:** Trace every headline figure in the Bill, Rules, EM, and Matrix back to a Python script output (flag any hand-typed number or hardcoded multiplier disconnected from drafted Rule tiers).
2. **Counterfactual & Marginal Contribution Check:** Verify `S0` matches the latest official Budget Forward Estimates and check row-by-row deltas between Schedules to expose misattributed savings.
3. **Unit-Level Sanity Arithmetic:** Translate abstract aggregates into concrete human units (e.g., staffed hours/day per resident, dollars/week per household) to catch implausible cuts.
4. **Four-Persona Adversarial Pass ("Reading from the Losing Side"):** Stress-test the package separately as: (a) an **affected participant/citizen** (e.g., backward-looking harm gates), (b) a **provider trying to game the rule** (quality shading / multitasking), (c) a **tribunal member (ART)**, and (d) **Senate Scrutiny of Bills / PJCHR counsel** (including zero academic citations in operative Rules).
5. **Cross-File Consistency Grep:** Grep across every deliverable for stale titles, old subsection numbers, and mismatched numbers or timeframes.

---

## Stage 7 — Honest Institutional Handoff Ledger
Always close with an explicit two-column readiness ledger distinguishing:
- **Complete & Verified Locally (Exposure-Draft Ready):** What is fully drafted, collision-checked, and reproducible in the repository.
- **External Institutional Sign-Offs Required Before a Live Floor Vote:** Microdata actuarial costing (e.g., PBO / Scheme Actuary), formal constitutional clearance (e.g., AGS / Solicitor-General), and political/intergovernmental signatures.
