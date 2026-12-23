---
name: legislative-fiscal-reform
description: >-
  End-to-end deterministic workflow for triaging high-leverage public legislation
  and drafting evidence-grounded Exposure Draft legislative packages. Maximises
  GNI per existing resident (10-year real NPV plus long-run debt cost), enforced
  via executable pytest gates, seeded-error regressions, SHA-256 primary sources,
  and blind zero-history adversarial review.
---

# Deterministic Legislative & Productivity Reform Workflow

## Purpose & Two-Layer Architecture

This repo is a general engine for reforming any Australian law (Commonwealth, State, or Territory). It separates **Strategy & Selection (Layer 1)** from **Conservative Static Floor & Bill Compilation (Layer 2)** so strict Treasury-grade accounting never traps the engine into median-economist incrementalism:

- **Layer 1 — Strategy & Selection ([`references/strategy_layer.md`](./references/strategy_layer.md), EXPLORE & TRIAGE):** Applies the five-step engineering order (**Question requirements → Delete → Optimise → Accelerate → Automate**) and the **Cowen–Baumol second-order frontier lens** (talent allocation, compounding growth, capital magnetism, institutional norms) to decide *which laws to target* and *what to delete or replace with dynamic markets*. Never uses the 10-year static calculator to pick targets or justify optimising a broken institution.
- **Layer 2 — Conservative Static Floor & Bill Compiler (`core/`, `core/blocks/`, `core/templates/`, `scripts/law_tools.py`, `scripts/check_package.py`):** Evaluates selected reforms through four lenses (**price theory, public finance, public choice, and law and economics**; see [`references/theory_reference.md`](./references/theory_reference.md)), computes a strictly sourced **10-year static real GNI per existing resident lower-bound floor** (zero fabricated growth-rate hockey sticks), and compiles collision-audited Bills + Optional Module Ledgers.

Each package contains:
- sourced, hashed inputs (no typed-in numbers);
- a model run through `core/` and `core/templates/`;
- checks that can fail;
- a draft Bill, Rules and an Explanatory Memorandum;
- one results file, which also feeds a plain-English citizen web page.

### Layout rules
- `core/`, `core/blocks/`, and `core/templates/` are general. Nothing in them may name a specific law or package.
  - `core/blocks/` holds small, single-purpose economic building blocks (e.g. `harberger_dwl`, `rent_split`, `rationing_cost`, `pass_through`, `behavioural_ramp`, `compliance_cost`, `emtr_and_notches`, `discount`, `monte_carlo`, `per_clause`, `additionality`), each tested independently on synthetic inputs.
  - `core/templates/` holds short, pure **recipes** that compose `core/blocks/` and `core/gni_bridge.py` with zero inline multiplication/division/exponentiation (enforced mechanically by `core/blocks/recipe_rule.py`).
- Everything specific to one law lives in `packages/<name>/` (sourced inputs via `get`/`convention`/`assumption`/`derive`, plus explicitly registered `CLAUSE_SAVING_FUNCS` with no discounting, sampling, DWL, or `run_gni_bridge` calls).
- NDIS (`packages/ndis/`), `core/templates/spending_change.py`, and `core/gni_bridge.py` are legacy: they predate the block design and are kept as the working reference and regression check. `packages/ndis/` and `core/templates/spending_change.py` are moved onto blocks when the NDIS means-test redraft uses `transfer_change`; `core/gni_bridge.py` stays legacy until Step 4's `flows_to_gni` replaces it. No new code may copy them.
- The earlier proof-of-concept packages (`projects/*`) are archived references, not templates to copy.

### When asked to "reform law X"
Create `packages/<x>/` using `python scripts/law_tools.py skeleton <x>`, then follow the single unified **Operational Pipeline** below (Stage -1 through Stage 7). Never special-case a package inside `core/` or `core/templates/`. You may optionally save the exact prompt used to launch the run in `packages/<x>/prompt.md` for reproducibility. Before reporting, run `python scripts/check_package.py --strict <x>` and require it to pass alongside Dual Blind Review (Stage 6.5).

---

## Charter

### Identity
This project designs **ambitious reforms that maximise GNI per existing resident**. Everything in the workflow serves one of three pillars, in this order:
1. **Objective** — pick and design the reforms with the largest durable gain.
2. **Accuracy** — public-finance and economic rules so every figure survives Treasury, PBO and Productivity Commission scrutiny.
3. **Durability** — design so gains are not eroded by capture, administrator discretion creep or excess interaction with the state.

Any check that serves none of the three is removed.

### Objective function
**Maximise GNI per existing resident**: real NPV of level effects at 7% (3% and 10% sensitivities), over 10 years plus a long-run term for debt. Hard limits only: constitutional validity, existing legal obligations, and the accuracy gates.

Compensation, safety floors and fiscal limits are **not** built into the Bill by default. They are optional modules the user can switch on (see below).

- **Long-run debt cost:** each dollar of net debt added is charged its future GNI cost (servicing via future taxes at their marginal excess burden). This is how fiscal sustainability enters the objective; fiscal cuts are not a separate goal.
- **Dynamism:** bounded frontier-convergence upside, reported separately from the level headline, never as a permanent growth-rate increase.
- **Welfare and distribution** (including non-market outcomes) are reported, not maximised.
- Report results that contradict the rationale. Never tune parameters to rescue a narrative.

### One maximal Bill, plus optional modules
- **The Bill:** every lever set to maximise GNI per existing resident, drafted as one complete Bill. No second "constrained" Bill.
- **Optional modules:** compensation and transition schedules, safety floors, and fiscal limits are drafted as **severable schedules** that can be added to the Bill without redrafting it. They are off by default.
- **Module ledger:** for each module, report its GNI NPV cost if switched on, its fiscal cost, and the risk it addresses (e.g. "safety failure", "hardship for a group that cannot adjust"). The user decides which to include.
- **Out of scope:** partisan tactics for getting the Bill passed (Senate negotiations, coalition-building, timing). **In scope:** constitutional limits and federal–state institutional mechanics (intergovernmental agreements, NCC assessment, state implementation capacity), because they determine whether the gain is legally available and delivered. Every lens in this workflow is there only because it changes the GNI result or how long the gain lasts.
- **Non-market programs (e.g. NDIS):** the Bill maximises GNI per existing resident even where the program's main output is non-market. C2 reports the non-market impact, and protections such as core disability support sit in the module ledger with their GNI cost. Count measured output correctly: care services are in GDP at cost, so cutting them removes that output unless the workers move to other work, and carers leaving paid work reduce GNI. The GNI gain from cutting non-work supports is therefore roughly the excess burden of the tax saved plus any labour reallocation gain, not the full saving.
- Accuracy gates apply to the Bill and every module. A maximal case with inflated numbers is not more ambitious, only wrong.

### Design principles (scored in the ranking, not just stated)
1. **Fewer interactions with the state:** count touchpoints per affected person or firm per year (applications, approvals, registrations, audits, discretionary decisions) before and after.
2. **Broad over targeted** instruments.
3. **Notify over permit:** activity proceeds by default; enforcement is after the fact against actual harm.
4. **Automatic over application-based:** prefilled, formula-based, default entitlements.
5. **Formula over negotiation:** prices and thresholds set from published external data.
6. **No private gatekeepers:** do not move discretion from an agency to an accredited private body.
7. **No surveillance creep:** fewer interactions must not mean more data collection without a stated need.
8. **No redistribution through regulation** (Kaplow–Shavell): regulatory and legal rules are designed for efficiency; any redistribution is done through the tax-transfer system or an optional compensation module, because redistributing through rules distorts twice (the rule and the tax system's work-incentive effect).
9. **Production efficiency in tax provisions** (Diamond–Mirrlees): do not tax intermediate inputs or transactions between firms (e.g. stamp duty on business property, insurance taxes on business inputs); tax final consumption, land or rents instead.

Depart from 2–5 only when the comparative-institutions test (M1) shows the market failure outweighs the state failure of the lighter instrument.

### Standing rules (every phase)
1. **Verify before asserting:** check every file path, script flag, register status and figure against the repo or primary source. If a script lacks a flag named here, add it or adapt the call.
2. **One source of truth:** models write raw inputs; the validator computes everything derived. Nothing derived is typed into markdown or JSON.
3. **Every gate ships with a seeded failing fixture.** A gate without one is treated as not implemented.
4. **No silent passes:** anything not migrated is marked `status: "pending_migration"` and skipped with a visible reason.
5. **Honest labels:** "verified" only for primary-source hash checks. Banned: "optimal", "hardened", "proves", "mathematical optimum".
6. **No untraced numbers** in packages, commit messages or reports, including estimates from other reviews or agents.
7. **Small commits:** one gate or capability per commit, stating what changed and which tests cover it.

### Two kinds of check
- **pytest gates** check deterministic things only: arithmetic, provenance, units, structure, sensitivity bands, and that every judgement field cites evidence and is not boilerplate.
- **Blind reviewer (Stage 6.5):** a fresh, zero-history reviewer, ideally a different model, audits the *quality* of the judgements in M1, M5, D1 and D2 at the end of each phase and each package. A green test suite is never reported as proof that the economic reasoning is sound.

### Gate tiers (to avoid overhead)
- **Canonical code definitions:** Every check code (`M1–M9`, `C1–C4`, `D1–D5`) is defined in one place — the **Concept Map** in [Theory Reference](./references/theory_reference.md#map-concept-to-where-it-is-used). Never link `theory_reference.md` from `references/explorer.md` (explorer agents stay isolated from gate codes).
- **Core (always):** all Phase 1 accuracy gates, M1, M2, M6, M8, D3 touchpoint count.
- **Triggered:** M3 (price/tax/levy change), M4 (per-unit cost driving >10% of saving), M5 (price, tier or threshold design), M9 (each check by its own trigger), C1–C4, D1–D2 (any new mechanism or discretionary power).
- **Light track:** amendments touching ≤ 10 provisions and creating no new mechanism, discretionary power or payment run Core only.

### Exploration before verification
- **Two modes:**
  - **EXPLORE:** generate reform ideas with no gates applied. Explorer agents are not shown the gate list or gate names.
  - **VERIFY:** gates run only on ideas selected for drafting.
- **Idea cards:** each idea gets a card (`provision`, `mechanism`, `rough GNI sign and size`, `biggest uncertainty`). No sourcing is required at this stage.
- **Light screen:** rank cards by rough leverage; at least ~20% of the ideas taken forward must be high-variance (large upside, uncertain).
- **Graveyard:** rejected ideas are kept with a one-line reason, and reviewed again when a later package touches the same law.
- **Creativity metrics (reported per package):** number of idea cards, share that are high-variance, and share of gate failures fixed by redesigning the provision rather than dropping it.
- **Wiring test requirement:** fail if any explorer prompt file contains a gate ID (`M1`–`M9`, `C1`–`C4`, `D1`–`D5`) or the gate checklist path (`references/gates_and_checklists.md`).

### Execution guardrails (against self-grading and silent shortcuts)
1. **One phase per run.** Complete one phase, post the report, and stop. Do not begin the next phase in the same run.
2. **Fixtures before gates.** In each phase, commit the seeded failing fixtures first (they must fail CI), then implement the gates that catch them. Never edit a seeded fixture in the same commit as the gate it tests.
3. **No weakening tests.** Never delete, skip, loosen a tolerance on, or mark expected-failure any existing test or fixture. If a test seems wrong, stop and report it.
4. **Frozen policy text.** Record SHA-256 hashes of every package's Bill, Rules, IGA and EM before Phase 1; a test fails if any changes before Phase 4.
5. **No fabricated sources.** If a data source, API or file cannot be fetched, stop and report. Never substitute remembered figures, placeholder data or synthetic files for a real source.
6. **Judgement fields need evidence.** Free-text answers to M1, M5, D1, D2 and the market/state-failure test must cite evidence by SHA-256 or line reference; boilerplate repeated across provisions fails.
7. **Human-only settings.** Branch protection and required CI checks are set by the repository owner; report the exact settings needed instead of attempting them.
8. **Frozen tests are a floor, not the spec.** Before committing any implementation, walk every requirement of the run prompt against the actual code — specifically checking items the frozen tests do not pin down (distribution calibration, all declared correlation pairs, per-clause MC, outputs wired into the real package path rather than test-only helpers).
9. **Mandatory pre-commit diff audit.** Before `git commit`, inspect the staged diff and block the commit if it introduces: (a) bare numeric literals in `scripts/*model*.py` or `core/templates/*.py`, (b) hardcoded `True`/`False`/`0.0` in closure or reconciliation-residual dicts, (c) undeclared `max(0, ...)` clamps that hide negative flows or costs, or (d) helper functions called only by unit tests and absent from real package outputs.
10. **Guardrail 4 is a pre-commit blocker, not a post-push footnote.** Any shortcut or unsourced input identified during self-audit must be fixed — or paused to ask the user for missing primary documents — *before* committing and pushing.

---

## Operational Pipeline

### Stage -1 — EXPLORE *(Unconstrained Idea Generation)*
- The orchestrator spawns explorer subagents with **`references/explorer.md` only** (never pass `SKILL.md`, gate lists, or `references/gates_and_checklists.md` to explorer subagents).
- Explorers emit one idea card per file in `packages/<pkg>/ideas/*.json` (validated against `schemas/idea_card.schema.json`).
- Light screen ranks cards by rough leverage and advances a slate where **at least ~20%** are high-variance (computed from `gni_low_b` and `gni_high_b`: `high >= 5x low` or range crosses zero, never self-labelled).
- Rejected ideas are appended to `graveyard.jsonl` (`idea_id`, `reason`, `law_reference`, `date`) and re-reviewed when a later package touches the same statute.
- Gate failures during VERIFY are logged to `packages/<pkg>/gate_log.jsonl` (`idea_id`, `gate`, `failed`, `resolution` ∈ `{redesigned, dropped, module}`), and creativity metrics are computed deterministically by `scripts/creativity_metrics.py` (never self-reported).
- Stage 0 accepts **only** cards selected by the light screen.

### Stage 0 — Layer 1 Strategy Triage *(Question → Delete + Frontier Leverage)*
- **Read first:** [Layer 1 — Strategy & Selection](./references/strategy_layer.md).
- **Record launch prompt (optional):** When starting a package from a user or `/goal` prompt, record the verbatim prompt in `packages/<x>/prompt.md` (directly or via `python scripts/law_tools.py skeleton <x> --prompt "..."`).
- Apply **Question requirements → Delete** before any optimisation: explicitly test whether the statutory regime should be repealed, sunset, devolved, or replaced by dynamic markets.
- Score candidate reforms on the 4-factor leverage matrix with an evidence reference for every factor, and document the **Cowen–Baumol second-order frontier effects** (talent allocation, compounding growth, institutional norms) qualitatively before handing off to Layer 2's conservative static floor:
$$\text{Leverage Score} = \text{Reach} \times \text{Exposure} \times \text{Restrictiveness} \times \text{Technology Flywheel}$$

### Stage 1 — Read the Law & Mechanical Collision Audit (`packages/<x>/clause_map.json`)
- **Read first:** [Theory Reference — Constitutional & Administrative Law](./references/theory_reference.md#constitutional-and-administrative-law-federalism-and-competition-policy).
- Fetch and SHA-256-hash primary Acts and official datasets into `sources/manifest.json` via `scripts/law_tools.py fetch` (preserving `.pdf`/`.csv`/`.xlsx`/`.docx` suffixes).
- Run `scripts/law_tools.py audit` against uncommenced Amending Acts (`packages/<x>/collision_audit.json`) and record every touched section (verbatim heading, what it does, who it affects, collision coordination) in `packages/<x>/clause_map.json`.

### Stage 2 — Four-Lens Diagnosis (`packages/<x>/diagnosis.md`)
- **Read first:** [Theory Reference — Price Theory, Public Finance, Public Choice, Law & Economics](./references/theory_reference.md#price-theory).
- Open with the **Layer 1 Strategy Thesis** (`Question → Delete` + Cowen–Baumol second-order frontier effects, plus pre-enactment historical counterfactual where applicable).
- Diagnose every problem across **all four lenses** (**Price theory**, **Public finance**, **Public choice**, **Law & economics**) tied to canonical theory codes (`M1–M9`, `C1–C4`, `D1–D5`).

### Stage 3 — Recipes, Sourced Data & Single-Writer Model (`config.py`, `model.py`, `results.json`)
- **Read first:** [Theory Reference — Objective & Accounting Foundations, Evidence Quality](./references/theory_reference.md#objective-and-accounting-foundations).
- Every mechanism in `config.py::MECHANISMS` must name a `core/templates/` recipe or `core/blocks/` block, cite valid theory codes, and list explicit `losers`.
- Every numeric input enters exclusively via `get()`, `convention()`, `assumption()`, or `derive()` (zero unwrapped literals; zero fabricated sources).
- `packages/<x>/model.py` is the **sole writer** of `packages/<x>/results.json` (with `--check` freshness mode), emitting Ledger A (`budget_impact`), Ledger B (`economic_impact`, explicitly labelled as the conservative 10-year static lower-bound floor, with correlated MC `p10`/`p50`/`p90` & OAT), per-clause LOO with `losers`, `optional_module_ledger`, and `hand_coded_report`.

### Stage 4 — OPC-Grade Exposure Draft Bill & Explanatory Memorandum (`bill.md`, `explanatory_memorandum.md`)
- **Read first:** [Verification Gates & OPC Checklists](./references/gates_and_checklists.md).
- Draft `packages/<x>/bill.md` to **Australian Commonwealth OPC standards**: Long Title, Enacting Formula, Clause 1 (Short Title), Clause 2 (3-column Commencement Table), Clause 3 (Schedules), Clause 4 (Review/Monitoring), verbatim OPC amendatory text (`Repeal`, `Omit "...", substitute "..."`, `Insert`) anchored to `sources/extracted/`, consequential cross-reference clean-up, a **Transitional & Savings Schedule**, and severable Optional Modules (off by default). Never emit summary-only outline prose.
- Draft `packages/<x>/explanatory_memorandum.md` citing ONLY figures verbatim from `results.json` and sections verified in `clause_map.json`.

### Stage 5 — Executable Mechanical Gates (`check_package.py --strict` & `pytest`)
- Run `python scripts/check_package.py --strict <x>` (enforcing Gates 1–8: literals, theory codes, four lenses, recipe rule, results file, SHA-256 sources & clause map, OPC Bill & EM floor, and `model.py --check` freshness + `ideas/*.json` schema validation), `python scripts/ingest_sources.py --verify`, and `python -m pytest -q`.

### Stage 6.5 — Mandatory Dual Blind Zero-History Adversarial Review *(Hard Stop)*
Spawn **two fresh, zero-history reviewers** (or two explicit, separate passes) given **ONLY the final files on disk**:
- **Pass A — Economic & Structural Auditor (`MUST-FIX` hard stop):**
  1. **Impossible physical or construction lead times** (e.g., booking Year-1 output from multi-year infrastructure/nuclear buildout without a lead-time ramp).
  2. **Omitted first-order statutory or tax-system interactions** (e.g., ignoring Australian dividend imputation / franking-credit clawback on corporate rate cuts).
  3. **Cross-package base double-counting** (e.g., applying a sector wedge to an industry GVA base that overlaps another active package without deducting the overlap).
  4. **Unpriced Type II market-failure downside:** When deleting a gate that addresses a non-zero market failure (e.g., mergers, natural-monopoly bottlenecks, environmental harm), verify Type II residual risk is either handled by an intact ex post remedy or bounded in `flows_to_gni` (not hidden in a prose footnote).
  5. **Arithmetic, sign, MEB double-counting, or Bill/EM-vs-`results.json` mismatches.**
- **Pass B — Four-Persona Legal & Market Stress Tester (`MUST-FIX` hard stop on `bill.md`):**
  Test the actual statutory text of `bill.md` as: (1) an **affected citizen**, (2) a **gaming firm / litigant**, (3) a **Federal Court / tribunal**, and (4) **Senate scrutiny counsel**. Flag every Day-1 operational loophole (e.g., unrepealed lawfare standing, trapped startup tax losses, contract-transition litigation, missing cap-clearing/fiduciary rules, visa employer lock-in, or outline-only prose masquerading as OPC text) as **`MUST-FIX`**.
- **Rule:** Never downgrade a structural or Day-1 legal loophole to `SHOULD-NOTE`. Every `MUST-FIX` item must be fixed in code/Bill/EM and re-verified (`check_package.py --strict` + `model.py --check`) before the run is marked complete.

### Stage 7 — Honest Institutional Handoff Ledger
Distinguish what is complete and locally checked from external institutional sign-offs required before a live floor vote (PBO/Scheme Actuary microsimulation, dynamic CGE, AGS constitutional clearance, intergovernmental State/Territory consent).
