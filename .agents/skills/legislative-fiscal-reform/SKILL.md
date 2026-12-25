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

- **Layer 1 — Strategy & Selection ([`references/strategy_layer.md`](./references/strategy_layer.md), EXPLORE & TRIAGE):** Applies the five-step engineering order (**Question requirements → Delete → Optimise → Accelerate → Automate**) and the **Cowen–Baumol second-order frontier lens** (talent allocation, compounding growth, capital magnetism, institutional norms): start with free brainstorming and test full repeal first for every major part; read and diagnose the whole law before finally selecting or dropping anything; run a second round of ideas after diagnosis; then compare `keep`, `narrow`, `repeal`, and `whole_scheme_redesign` on expected growth with harm counted.
- **Layer 2 — Conservative Static Floor & Bill Compiler (`core/`, `core/blocks/`, `core/templates/`, `scripts/law_tools.py`, `scripts/check_package.py`):** Evaluates selected reforms through four lenses (**price theory, public finance, public choice, and law and economics**; see [`references/theory_reference.md`](./references/theory_reference.md)), computes a strictly sourced **10-year static real GNI effect per existing resident** (zero fabricated growth-rate hockey sticks), and compiles collision-audited Bills + Optional Module Ledgers.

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
- NDIS (`packages/ndis/`), `core/templates/spending_change.py`, and `core/gni_bridge.py` are legacy: they predate the block design and are retained strictly as the engine regression baseline. All new packages must use `core/blocks/` (including `flows_to_gni`) and block-based recipes in `core/templates/`. No new code may copy legacy modules.

### When asked to "reform law X"
For a new investigation, start in `research/<x>/` outside package discovery. Through Stage 1.5, use that directory for the package-relative paths below, including the economic-constraint / cost-driver map, qualitative explorer idea cards (no speculative dollar ranges required), law index and research record. Use explicit output paths where supported. Defer package-only commands until scaffolding.

At Stage 1.5 choose one of three supported completion paths based on the available evidence (after documenting reasonable evidence exhaustion via `evidence_gap_type` ∈ `{genuinely_unavailable, available_uncollected, requires_original_empirical_analysis, amenable_to_bounds_or_switching}` and `exhaustion_log`, computing defensible switching bounds where possible or explaining precisely why none can be established):

- **A. Quantified legislative package (`quantified_legislative_package`).** When required inputs can be substantiated, run `python scripts/law_tools.py skeleton <x>` and complete the full pipeline through Stage 7, passing `python scripts/check_package.py --strict <x>` and Stage 6.5.
- **B. Conditional legislative package (`conditional_legislative_package`).** When a reform merits complete operative Bill + EM + constitutional + implementation drafting despite unquantifiable material economic effects, set `package_mode: "conditional_legislative_package"` in `results.json` alongside `claims.json` (with documented `evidence_gap_type`, `exhaustion_log`, and switching bounds or impossibility rationale). Fabricated GNI/GDP/MC numbers are never required, while **all** legal, cross-Act dependency, OPC Bill, constitutional, and blind-critic gates remain strictly enforced.
- **C. Research-only assessment (`research_only`).** When evidence or policy coherence does not yet justify drafting, keep the assessment in `research/<x>/` (`claims.json`, `observations.json`, `research.md`), register it in `research/registry.json`, and verify via `python scripts/check_research_assessments.py`. Never create a dummy package or claim verification. Never special-case a package inside `core/` or `core/templates/`.

#### Key Engine Requirements (Gates 1–21)
- **Full-law loading & indexing (`scripts/law_tools.py fetch-act`, `instruments`, `index`, Gate 6):** Dynamically discover and fetch EVERY volume of the principal Act from the Register (never hardcode volume counts), enumerate in-force subordinate instruments (`instruments`), and build `law_index.json` (`index`) so Definitions, Application/Objects, and Transitional provisions are ALWAYS read even without a search hit, duplicate sections across volumes/Schedules are caught, and all unread units & Register gaps are stated explicitly.
- **Symmetric options, breakeven & two-tier results (`options.json`, `core/blocks/breakeven.py`, Gates 18–19):** Before drafting, compare `keep`, `narrow`, and `repeal` for every major part plus one `whole_scheme_redesign` on `what_it_costs`, `what_it_protects`, `dynamic_effects`, two-way `durability` (`likelihood_to_last` + `reversal_cost`), and two-tier results (`identified_floor` with strictly 0% unsourced inputs + `scenario_or_breakeven` with explicit harm/breakeven accounting). Choose on expected GNI per existing resident (including uncertain upside and durability; explain GDP and productivity in words). Never drop an idea solely for thin evidence.
- **Pre-drafting allowlist blind critic (`references/blind_critic.md`, `scripts/critic_packet.py`, Gate 20):** Before drafting `bill.md`, generate `critic_packet.json` from an explicit neutral-field allowlist (never revealing `selected_option`, `selected`, `preferred_option`, or author prose) so selection-only edits leave `packet_sha256` unchanged while material evidence/number edits invalidate sign-off. Run one fresh blind-critic session that produces an `independent_ranking` per part before seeing the author's recommendation, attacks `leading_option` and `status_quo` equally, audits external validity (`source_fit`), and asks what bigger reform was missed. Every `unresolved` objection is published in full in the Explanatory Memorandum.
- **Executable Bill & cross-Act dependency checks (`scripts/bill_checks.py`, `scrutiny_catalogue.json`, Gate 21):** Verify every quoted `Omit "..."` exists verbatim across all fetched volumes, scan all volumes for leftover references to repealed Parts/sections (allowing explicit reasoned exceptions in `clause_map.json::reference_exceptions`), verify cross-Act external dependencies across other Commonwealth Acts and subordinate instruments (`clause_map.json::external_dependency_audit`, distinguishing `verified_dependencies`, `no_dependencies_found_within_coverage`, and `incomplete_search` — never treating incomplete search as proof of absence), disclose every affected subordinate instrument, and address `ss 53, 56, 83` of the Constitution whenever a Bill appropriates from the Consolidated Revenue Fund.
- **Economic-constraint / ambition & rendering gates (Gates 1b, 4b, 9–17):** `cost_driver_map.json` supports both `spending` laws (`annual_spend` + 3 numeric `drivers`) and `regulatory`/`taxation`/`institutional` laws (3 `economic_constraints` without agency-budget proxies). Exploratory idea cards do not require speculative dollar ranges (`estimate_basis: "unquantified"`).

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

- **Long-run debt cost:** each dollar of net debt added is charged its future GNI cost (servicing via future taxes at their marginal excess burden). This is how fiscal sustainability enters the objective. Budget savings are not a second objective, but every package reports its ten-year Budget effect beside GNI, and a package that is small against program spend must say why (Gate 16).
- **Dynamism:** bounded frontier-convergence upside, reported separately from the level headline, never as a permanent growth-rate increase.
- **Welfare and distribution** (including non-market outcomes) are reported, not maximised.
- Report results that contradict the rationale. Never tune parameters to rescue a narrative.

### One maximal Bill, plus optional modules
- **The Bill:** every lever set to maximise GNI per existing resident, drafted as one complete Bill. No second "constrained" Bill.
- **Optional modules:** compensation and transition schedules, safety floors, and fiscal limits are drafted as **severable schedules** that can be added to the Bill without redrafting it. They are off by default.
- **Module ledger:** for each module, report its GNI NPV cost if switched on, its fiscal cost, and the risk it addresses (e.g. "safety failure", "hardship for a group that cannot adjust"). The user decides which to include.
- **Out of scope:** partisan tactics for getting the Bill passed (Senate negotiations, coalition-building, timing). **In scope:** constitutional limits and federal–state institutional mechanics (intergovernmental agreements, NCC assessment, state implementation capacity), because they determine whether the gain is legally available and delivered. Every lens in this workflow is there only because it changes the GNI result or how long the gain lasts.
- **Non-market programs (e.g. NDIS):** the Bill maximises GNI per existing resident even where the program's main output is non-market. C2 reports the non-market impact, and protections such as core disability support sit in the module ledger with their GNI cost. Count measured output correctly: care services are in GDP at cost, so cutting them removes that output unless the workers move to other work, and carers leaving paid work reduce GNI. The GNI gain from cutting non-work supports is therefore roughly the excess burden of the tax saved plus any labour reallocation gain, not the full saving. How much care is still needed, and who provides it, depends on who is removed: model it by tier (`cohort_exit`), not as one rate, and let each share be zero where the evidence supports it.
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
- **Big levers first:** ideation starts from the cost-driver map and covers every structural lever (eligibility and scheme boundary, pricing and tendering, growth caps, delivery model) as well as red tape. Uncertain ideas go forward with wide bands; lack of a source is never a reason to drop one.
- **Graveyard:** rejected ideas are kept with a one-line reason, and reviewed again when a later package touches the same law.
- **Creativity metrics (reported per package):** number of idea cards, share that are high-variance, and share of gate failures fixed by redesigning the provision rather than dropping it.
- **Wiring test requirement:** fail if any explorer prompt file contains a gate ID (`M1`–`M9`, `C1`–`C4`, `D1`–`D5`) or the gate checklist path (`references/gates_and_checklists.md`).

### Execution guardrails (against self-grading and silent shortcuts)
1. **Fixtures before gates.** Whenever adding a new engine gate, commit its seeded failing fixture first, then implement the gate that catches it.
2. **No weakening tests.** Never delete, skip, loosen a tolerance on, or mark expected-failure any existing frozen test or fixture. If a test seems wrong, stop and report it.
3. **No fabricated sources.** If a data source, API or file cannot be fetched, stop and report. Never substitute remembered figures, placeholder data or synthetic files for a real source.
4. **Judgement fields need evidence.** Free-text answers to M1, M5, D1, D2 and the market/state-failure test must cite evidence by SHA-256 or line reference; boilerplate repeated across provisions fails.
5. **Human-only settings.** Branch protection and required CI checks are set by the repository owner; report the exact settings needed instead of attempting them.
6. **Frozen tests are a floor, not the spec.** Before committing any implementation, walk every requirement of the run prompt against the actual code — specifically checking items the frozen tests do not pin down (distribution calibration, all declared correlation pairs, per-clause MC, outputs wired into the real package path rather than test-only helpers).
7. **Mandatory pre-commit diff audit.** Before `git commit`, inspect the staged diff and block the commit if it introduces: (a) bare numeric literals in `scripts/*model*.py` or `core/templates/*.py`, (b) hardcoded `True`/`False`/`0.0` in closure or reconciliation-residual dicts, (c) undeclared `max(0, ...)` clamps that hide negative flows or costs, or (d) helper functions called only by unit tests and absent from real package outputs.
8. **No post-push footnotes for shortcuts.** Any shortcut or unsourced input identified during self-audit must be fixed — or paused to ask the user for missing primary documents — *before* committing and pushing.

---

## Operational Pipeline

### Stage -1 — EXPLORE *(Unconstrained Idea Generation)*
- The orchestrator spawns explorer subagents with **`references/explorer.md` only** (never pass `SKILL.md`, gate lists, or `references/gates_and_checklists.md` to explorer subagents).
- Before spawning explorers, build `packages/<pkg>/cost_driver_map.json` (step 2a) and give it to them with `references/explorer.md`.
- Explorers emit one idea card per file in `packages/<pkg>/ideas/*.json` (validated against `schemas/idea_card.schema.json`).
- Light screen ranks cards by structural leverage and advances a slate where **at least ~20%** are high-variance (computed deterministically from substantiated ranges or qualitative `rough_gni_sign == "uncertain"` / `uncertainty_level == "high"` with `potential_scale` ∈ `{large, transformative}`, never self-labelled).
- Rejected ideas are appended to `graveyard.jsonl` (`idea_id`, `reason`, `law_reference`, `date`) and re-reviewed when a later package touches the same statute.
- Gate failures during VERIFY are logged to `packages/<pkg>/gate_log.jsonl` (`idea_id`, `gate`, `failed`, `resolution` ∈ `{redesigned, dropped, module}`), and creativity metrics are computed deterministically by `scripts/creativity_metrics.py` (never self-reported).
- Stage 0 accepts **only** cards selected by the light screen. Write the sized shortlist (`scripts/ambition.py shortlist`) before drafting.

### Stage 0 — Layer 1 Strategy Triage *(Question → Delete + Frontier Leverage)*
- **Read first:** [Layer 1 — Strategy & Selection](./references/strategy_layer.md).
- Follow the exact four-step order:
  1. Start with free brainstorming (Stage -1 EXPLORE) and **test full repeal first (`Question → Delete`)** for every major part.
  2. Do **not** finally select or drop any option until the whole law is read (Stage 1), diagnosed with `theory_reference.md`, and checked against key evidence.
  3. After the diagnosis, run a **second round of ideas**, then calculate and compare `keep`, `narrow`, `repeal`, and `whole_scheme_redesign` (`options.json` + `evaluate_options.py`), run the blind critic (`critic_packet.py`), and draft (`amendments.json` -> `bill.md`).
  4. Repeal must still beat `keep`, `narrow`, and `whole_scheme_redesign` on expected growth, with the harm from deleting counted.
- Score candidate reforms on the 4-factor leverage matrix with an evidence reference for every factor, and document the **Cowen–Baumol second-order frontier effects** (talent allocation, compounding growth, institutional norms) qualitatively before handing off to Layer 2's conservative static floor:
$$\text{Leverage Score} = \text{Reach} \times \text{Exposure} \times \text{Restrictiveness} \times \text{Technology Flywheel}$$

### Stage 1 — Know the Whole Law (`law_index.json` & `clause_map.json`)
- **Read first:** [Theory Reference — Constitutional & Administrative Law](./references/theory_reference.md#constitutional-and-administrative-law-federalism-and-competition-policy).
- Fetch and SHA-256-hash **all volumes** of the principal Act via `scripts/law_tools.py fetch-act` (never hardcode volume counts), discover in-force subordinate instruments via `scripts/law_tools.py instruments`, and build `packages/<x>/law_index.json` via `scripts/law_tools.py index`.
- Always read the **Definitions, Application/Objects, and Transitional** provisions (`mandatory_read_sections`), every `duplicate_sections` mirror hit, every `focus_hits` unit, and every affected subordinate instrument. List all unread units and Register gaps explicitly.
- Run `scripts/law_tools.py audit` against uncommenced Amending Acts (`packages/<x>/collision_audit.json`) and record every touched section in `packages/<x>/clause_map.json`.

For eligibility changes, use `core/blocks/cohort_exit.py` to split each tier between no further need, funded alternatives, family care and unmet need. Support destination shares with evidence or show conditional scenarios. For changes to purchased services, use `core/blocks/service_reallocation.py` where applicable to model worker transitions and output. Count lost carer output only once across both blocks.

### Stage 1.5 — Economic evidence and identification

Follow [the economic research guide](./references/research/README.md) after open exploration. Record the counterfactual and search plan before choosing estimates. Trace material claims for every option, including keep. Assess GDP, productivity and growth separately. Withhold unsupported numbers. The field name `identified_floor` alone does not establish a lower bound. For every unresolved material claim, document `evidence_gap_type`, `exhaustion_log`, and either a defensible switching/breakeven analysis or an explicit proof of why none can be established; then choose the appropriate completion path (`quantified_legislative_package`, `conditional_legislative_package`, or `research_only`). Only a fully verified package can claim completion of the pipeline.

### Stage 2 — Competing Options, Two-Tier Measurement & Pre-Drafting Blind Critic (`options.json`, `critic_log.json`, `diagnosis.md`)
- **Read first:** [Theory Reference — Price Theory, Public Finance, Public Choice, Law & Economics](./references/theory_reference.md#price-theory) and [Pre-Drafting Blind Critic](./references/blind_critic.md).
- **Build `config.py` / `model.py` (`evaluate_options`) BEFORE finalising `options.json`:** Calculate each option's `identified_floor_npv_7pct_b` (0% unsourced), `inputs_used`, and `scenario_or_breakeven` (`core/blocks/breakeven.py`) mechanically via `python scripts/evaluate_options.py <x>` -> `options_computed.json` (never type option figures by hand). Choose on expected GNI per existing resident including uncertain upside and two-way durability (never on the floor alone, and never drop an idea solely for thin evidence); explain GDP and productivity effects in words.
- Generate the allowlist blind critic packet via `python scripts/critic_packet.py <x>` (explicit neutral-field allowlist excluding `selected_option`, `selected`, `preferred_option`, and author prose, recording `packet_sha256`), then run one fresh **pre-drafting blind critic** session (`references/blind_critic.md`) writing `critic_objections.json` (including `independent_ranking` per part) and `critic_verdicts.json` (with author responses in `author_responses.json`). Render and publish every `unresolved` objection in full in the Explanatory Memorandum (`critic_packet.render_unresolved_section`).
- Write `packages/<x>/diagnosis.md` across all four lenses (**Price theory**, **Public finance**, **Public choice**, **Law & economics**) tied to canonical theory codes (`M1–M9`, `C1–C4`, `D1–D5`).

### Stage 3 — Recipes, Sourced Data & Single-Writer Model (`config.py`, `model.py`, `results.json`)
- **Read first:** [Theory Reference — Objective & Accounting Foundations, Evidence Quality](./references/theory_reference.md#objective-and-accounting-foundations).
- Every mechanism in `config.py::MECHANISMS` must name a `core/templates/` recipe or `core/blocks/` block, cite valid theory codes, and list explicit `losers`.
- Every numeric input enters exclusively via `get()`, `convention()`, `assumption()`, or `derive()` (zero unwrapped literals; zero fabricated sources).
- `packages/<x>/model.py` is the **sole writer** of `packages/<x>/results.json` (with `--check` freshness mode), emitting Ledger A (`budget_impact`), Ledger B (`economic_impact`, labelled by evidentiary scope, with a lower bound claimed only when demonstrated, with correlated MC `p10`/`p50`/`p90` & OAT), per-clause LOO with `losers`, `optional_module_ledger`, and `hand_coded_report`.

### Stage 4 — Structured Amendments (`amendments.json`), Bill & Explanatory Memorandum (`bill.md`, `explanatory_memorandum.md`)
- **Read first:** [Verification Gates & OPC Checklists](./references/gates_and_checklists.md).
- Author every statutory amendment as structured data in `packages/<x>/amendments.json` (`schemas/amendments.schema.json`) targeting exact Word-style `full_path` nodes (with `sub_target` for subsections/paragraphs/definitions/table items and `commencement_rows` / transitional items). Do **not** draft amendment schedules directly in `bill.md`: put surrounding clauses in `bill.template.md` with `{{part:amendment_schedules}}` and render `bill.md` and `explanatory_memorandum.md` mechanically via `python scripts/render_package_docs.py <x>`.
- Gate 21 (`scripts/bill_checks.py`) applies `amendments.json` to the Act's `.docx` text in memory, scans all post-patch text (including amended sections and inserted text) for leftover references, verifies `bill.md` matches `amendments.json`, and checks subordinate instrument disclosures.

### Stage 5 — Executable Mechanical Gates & Citizen Site (`check_package.py --strict`, `build_site.py`, `pytest`)
- Run `python scripts/check_package.py --strict <x>` (enforcing Gates 1–8: literals, theory codes, four lenses, recipe rule, results file, SHA-256 sources & clause map, OPC Bill & EM floor, and `model.py --check` freshness + `ideas/*.json` schema validation), `python scripts/ingest_sources.py --verify`, `python scripts/build_site.py`, and `python -m pytest -q`.

### Stage 6.5 — Mandatory Dual Blind Zero-History Adversarial Review *(Hard Stop)*
Spawn **two fresh, zero-history reviewers** (or two explicit, separate passes) given **ONLY the final files on disk**:
- **Pass A — Economic & Structural Auditor (`MUST-FIX` hard stop):**
  Run [the final economic review](./references/research/review.md) and all five checks below in this single pass. Record which checks were independent and which were self-checks.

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
