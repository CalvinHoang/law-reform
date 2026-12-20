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

## Purpose

This repo is a general engine for reforming any Australian law (Commonwealth, State, or Territory). Given a law (by legislation register ID) and a reform idea, it produces a Bill-ready package that maximises GNI per existing resident, reasoned through four lenses: **price theory, public finance, public choice, and law and economics** (see [`references/theory_reference.md`](./references/theory_reference.md)).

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
Create `packages/<x>/` using `python scripts/law_tools.py skeleton <x>`, then follow the numbered six-stage workflow below. Never special-case a package inside `core/` or `core/templates/`. Before reporting, run `python scripts/check_package.py <x>` and require it to pass.

#### Numbered "Reform law X" workflow
1. **Read the law → `packages/<x>/clause_map.json`**
   - *Read first:* [`references/theory_reference.md` — Constitutional and administrative law, federalism and competition policy](./references/theory_reference.md#constitutional-and-administrative-law-federalism-and-competition-policy).
   - *Mechanical tools:* Fetch and hash the Act/instrument into `sources/` via `scripts/law_tools.py fetch`, split into sections via `scripts/law_tools.py split`, and build the cross-reference and uncommenced-amendment map via `scripts/law_tools.py xref` / `audit`.
   - *Artefact:* `packages/<x>/clause_map.json` recording every provision touched (section number, heading, what it does, who it affects, cross-references, and uncommenced amendment collision status).
2. **Diagnose → `packages/<x>/diagnosis.md`**
   - *Read first:* [`references/theory_reference.md` — Price theory, Public finance, Public choice and rents, Law and economics and regulatory design, Map: concept to where it is used](./references/theory_reference.md#price-theory).
   - *Artefact:* `packages/<x>/diagnosis.md`. Tie every problem to canonical theory codes (`M1–M9`, `C1–C4`, `D1–D5`) and examine it through **all four lenses**: **Price theory**, **Public finance**, **Public choice**, and **Law & economics**. If a lens has nothing to say for a provision, state that explicitly rather than skipping it.
2a. **Map the money, then explore → `cost_driver_map.json`, `ideas/`, `gate_log.jsonl`, `shortlist.md`** (Gates 14-17, `scripts/ambition.py`)
   - *Cost-driver map first:* before any idea is written, record in `packages/<x>/cost_driver_map.json` the program's annual spend and at least three cost drivers (cohort, support type, price x volume, growth), each as a figure quoted from a hashed source line (`source_id`, `line`, `quoted_figure`, `scale`, `value_b`), plus the measures the Budget has already booked (`booked_measures`). Ideas start from the largest drivers.
   - *Explore every structural lever:* run Stage -1 with the map. Each card carries a `lever` (`eligibility_boundary`, `pricing_and_tendering`, `growth_cap`, `delivery_model`, `red_tape`) and a rough ten-year Budget range (`budget_low_b`, `budget_high_b`) beside its GNI range. A lever with no card needs `levers.<lever>.not_applicable` with a real reason. General blocks for the big levers are in `core/blocks/structural_levers.py` (growth cap with trigger, scheme-boundary shift with lower-tier offset, price setting by formula or tender). For any idea that removes people from a program, use `core/blocks/cohort_exit.py`: split the leavers into tiers by need and send each tier's leavers to four destinations (no further need, a funded alternative, family care, unmet) that add up to one, with per-person costs for each. Never charge a flat cost-shift or carer rate per dollar saved; a tier that no longer needs the service costs nothing elsewhere. If a big idea does not fit them, build a new general block rather than shrinking the idea to fit an old one.
   - *Same evidence test both ways:* an idea is never dropped because no source quantifies it. Carry it with a wide `assumption` band; the status quo is not asked to prove its own effects. A failing idea is redesigned (narrower cohort, later start, opt-in, pilot) and the redesign logged before any drop.
   - *Fidelity and ambition:* a mechanism modelled below its card's `gni_low_b` needs a `fidelity_note` (which channel was not modelled, what overlap was netted). If the package's ten-year Budget effect is under 5% of ten years of program spend, `cost_driver_map.json` needs an `ambition_note` saying why larger levers were not taken forward. This is a flag, not a cap or a target: the objective stays GNI per existing resident.
   - *Sized shortlist:* `python scripts/ambition.py shortlist <x>` writes `shortlist.md` (every idea by lever, GNI and Budget ranges, status). Post it for review before drafting, then carry on with the strongest slate unless the reviewer objects.
3. **Choose reforms and recipes → `packages/<x>/config.py` (or `config.json`)**
   - *Read first:* [`references/theory_reference.md` — Objective and accounting foundations, Industrial organisation, Labour economics, Spatial economics, Actuarial and human-capital economics](./references/theory_reference.md#objective-and-accounting-foundations).
   - *Artefact:* `packages/<x>/config.py` (and/or `config.json`). Every mechanism must name its `core/templates/` recipe or `core/blocks/` block **and** cite at least one valid theory code from `references/theory_reference.md`. If no existing block fits, propose a new general block (test-first, with generality rationale) — never hand-code economic formulas into the package.
4. **Enter data → `packages/<x>/config.py` (`get` / `convention` / `assumption` / `policy` only)**
   - *Read first:* [`references/theory_reference.md` — Evidence quality](./references/theory_reference.md#evidence-quality).
   - *Artefact:* Every numeric input enters exclusively via `get(...)`, `convention(...)`, `assumption(...)`, `policy(...)` (a value the Bill itself sets, with where it is enacted) or `derive(...)` with SHA-256 primary source or explicit rationale/expiry. Zero bare numeric literals or copied figures, including 0 and 1 outside indexes and `range()`.
   - An exact structural 0 or 1 enters through `structural(name, value=0|1, reason=...)`; `derive("subtract", [x, x])` and `derive("divide", [x, x])` fail Gate 1b. Registered `CLAUSE_SAVING_FUNCS` hold at most one operation (Gate 4b).
   - Dates: `policy_date("costing_date", ...)` (the date figures are as at) and `policy_date("commencement_date", ...)` (the Bill's commencement). Run every flow through `core.blocks.timeline`: `compute_in_force_path` gives the financial years and the share of each in force, `compute_commencement_ramp` starts behaviour at commencement, and `compute_growth_index` grows nominal per-unit amounts (wages, prices, payments) from a sourced rate instead of holding them flat. `results.json` carries the `timeline`; Gate 11 fails on any saving booked before commencement.
   - Additionality (Gate 12): every mechanism declares `additionality` against booked Budget measures (`booked_sources`, `search_terms`, `overlap` none/partial, `netted_by` input for partial, `reason`). The terms are searched in the Budget text; "none" must engage any hit by line number. A fully booked saving is not a mechanism.
   - Idea attrition (Gate 13): each mechanism lists the `idea_ids` it carries; every other idea card has a `gate_log.jsonl` resolution, and a drop needs a logged redesign attempt first.
5. **Run → `packages/<x>/results.json`**
   - *Read first:* [`references/theory_reference.md` — Objective and accounting foundations, Public finance](./references/theory_reference.md#objective-and-accounting-foundations).
   - *Artefact:* One single results file (`packages/<x>/results.json`) containing both outputs (`budget_impact` and `economic_impact`), the per-clause table with `losers`, and uncertainty ranges (`p10`/`p50`/`p90` with declared correlations). Results that contradict the rationale are reported, not removed. `packages/<x>/model.py` is the **only** writer of this file and exposes `build_results(*, root)`; anything else that belongs in the file (e.g. a reconciliation from old claims) runs inside that function. `check_package.py` regenerates the file and fails if the committed copy differs.
6. **Draft Bill clauses and Explanatory Memorandum → `packages/<x>/bill.md` and `packages/<x>/explanatory_memorandum.md`**
   - *Read first:* [`references/theory_reference.md` — Institutional economics, Constitutional and administrative law](./references/theory_reference.md#institutional-economics) and [`references/gates_and_checklists.md`](./references/gates_and_checklists.md).
   - *Artefact:* `packages/<x>/bill.template.md` and `packages/<x>/explanatory_memorandum.template.md`, rendered to `bill.md` / `explanatory_memorandum.md` by `python scripts/render_package_docs.py <x>`. Every figure is a placeholder: results as `{{r:<path>|<format>}}` from `results.json`, and the thresholds, rates, amounts and dates the Bill enacts as `{{p:<name>|<format>}}` from `policy()` entries in the config (the model reads the same entries). A template may contain no other number except section/provision references, Act titles with their year, and register identifiers; never edit the rendered files. Cite only sections verified in `packages/<x>/clause_map.json`.
   - *Required parts (Gate 10, `scripts/bill_parts.py`):* the EM template carries `{{part:financial_impact}}`, `{{part:notes_on_clauses}}`, `{{part:human_rights}}`, `{{part:scrutiny}}` and `{{part:delivery_path}}`, generated at render time. The machine finds what must be answered; you answer it in `packages/<x>/bill_parts.json`:
     - **Notes on clauses:** one note per Bill section and per Schedule item: what the item changes (name its provisions; do not restate current law, which comes from `clause_map.json`) and why (cite a theory code).
     - **Statement of Compatibility with Human Rights** (Part 3, *Human Rights (Parliamentary Scrutiny) Act 2011*): per schedule, assess every right `scripts/legal/rights_catalogue.json` finds engaged on the schedule's face, as promoted, limited (with legitimate objective, rational connection, proportionality and less restrictive alternatives) or not engaged with a reason. A schedule with a `vulnerable_or_capped` loser must limit at least one right.
     - **Scrutiny:** answer each matter `scripts/legal/scrutiny_catalogue.json` detects (delegated legislation, review rights, strict liability, retrospectivity, fees…) and state every decision each schedule creates or changes with its review route. Narrowing review is allowed only with a reason in the text.
     - **Delivery path:** the Acts in `clause_map.json` are scanned for provisions requiring State/Territory agreement. A Bill sentence requiring an instrument made under a governed provision makes the schedule *contingent*; other hits need a disposition naming the consent section. Contingent savings are split out in `results.json` and the FIS, and you write the draft intergovernmental agreement's commitments and fallback. Also list other intergovernmental dependencies (funding agreements, State delivery, cost shifts).
     - **Financial impact statement:** generated from `results.json`. `build_results` must call `scripts.bill_parts.annotate_results(payload, pkg_dir, root=root)`.
   - Run `python scripts/check_package.py <x>` before reporting.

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
- **Material guesses are shown (Gate 18).** An unsourced assumption that carries more than 10% of the headline's variance declares `neutral=` (the value that switches its effect off) and the package reports the headline at that value in `economic_impact.neutral_cases` (`core/blocks/neutral_case.py`), or it declares `no_neutral_reason=` saying why no such value exists. A `why_not_derived` note alone does not pass.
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
- Before spawning explorers, build `packages/<pkg>/cost_driver_map.json` (step 2a) and give it to them with `references/explorer.md`.
- Explorers emit one idea card per file in `packages/<pkg>/ideas/*.json` (validated against `schemas/idea_card.schema.json`).
- Light screen ranks cards by rough leverage and advances a slate where **at least ~20%** are high-variance (computed from `gni_low_b` and `gni_high_b`: `high >= 5x low` or range crosses zero, never self-labelled).
- Rejected ideas are appended to `graveyard.jsonl` (`idea_id`, `reason`, `law_reference`, `date`) and re-reviewed when a later package touches the same statute.
- Gate failures during VERIFY are logged to `packages/<pkg>/gate_log.jsonl` (`idea_id`, `gate`, `failed`, `resolution` ∈ `{redesigned, dropped, module}`), and creativity metrics are computed deterministically by `scripts/creativity_metrics.py` (never self-reported).
- Stage 0 accepts **only** cards selected by the light screen. Write the sized shortlist (`scripts/ambition.py shortlist`) before drafting.

### Stage 0 — Reform Leverage Triage *(Why This Law?)*
Score candidate reforms on the 4-factor leverage matrix with an evidence reference for every factor:
$$\text{Leverage Score} = \text{Reach} \times \text{Exposure} \times \text{Restrictiveness} \times \text{Technology Flywheel}$$

### Stage 1 — Two-Ledger Separation & Single Source of Truth
- **Read first:** [Theory Reference — Objective & Accounting Foundations, Public Finance](./references/theory_reference.md#objective-and-accounting-foundations).
- **Ledger A (Fiscal):** Cash and accrual balances, Commonwealth and State separate, vs. latest Budget Forward Estimates, excluding second-round macro feedback.
- **Ledger B (Economic):** Real NPV of GNI per existing resident at 7% (3% and 10% sensitivities), plus OIA declining schedule for horizons > 30 years (`7.0%` yrs 1–30, `5.4%` yrs 31–75, `4.8%` yrs 76–125, `4.3%` yrs 126–200, `4.0%` yrs 201–300, `3.7%` yrs 301+), plus long-run debt term.
- Models (`scripts/scenario_model.py`) write **raw inputs only** to `data/<pkg>_model_output.json`. `scripts/policy_validator.py` recomputes every derived value.

### Stage 2 — Canonical Source Ingestion & Live Register Verification
- Fetch primary sources and record SHA-256 hashes in `sources/manifest.json` via `scripts/ingest_sources.py` (offline hash verification via `--verify`).
- **Live Register Currency Rule:** Verify `isCurrent=True` directly via the Federal Register of Legislation API. Never infer staleness from a compilation date alone.

### Stage 3 — Modelling Hygiene, Parameter Lock & Benchmarks
- **Read first:** [Theory Reference — Price Theory, Labour Economics, Actuarial & Human-Capital, Evidence Quality](./references/theory_reference.md#price-theory).
- Lock parameters `{name, value, low, high, unit, source_sha256}` before running scenarios; enforce anti-p-hacking via `scripts/check_param_diff.py`.
- Rebase `S0` to Budget Forward Estimates with `S0` incremental columns strictly `0.0` and zero double-counting of already-booked savings.
- Enforce dimensional, Harberger, SNA-boundary, stock–flow, and no-double-counting rules in `scripts/policy_validator.py`.
- Every external benchmark must cite a file in `sources/` by SHA-256 whose text contains `quoted_figure`.

### Stage 4 — Full-Act Cross-Reference & Future-Law Collision Audit
- Run `scripts/audit_bill_collisions.py` (and `--check` in CI) before drafting any statutory clause.

### Stage 5 — Exposure Draft Package
- **Read first:** [Theory Reference — Public Choice & Rents, Law & Economics, Institutional Economics, Constitutional & Administrative Law](./references/theory_reference.md#public-choice-and-rents).
- Draft one maximal Primary Amendment Bill plus severable optional-module schedules, companion Rules, IGA (where federal/state), and Explanatory Memorandum. See [Verification Gates & OPC Checklists](./references/gates_and_checklists.md).

### Stage 6 — Executable Pytest Gate & Wiring Verification
- Run `pytest -q`, which executes `scripts/policy_validator.py`, seeded-error regressions, frozen-policy hash checks, and `tests/test_wiring.py`.

### Stage 6.5 — Blind Zero-History Adversarial Reviewer Gate *(Fresh Context / Ideally Different Model)*
- **Read first:** [Theory Reference — Map: Concept to Where It Is Used](./references/theory_reference.md#map-concept-to-where-it-is-used). Every package's reviewer checklist must include a **Concept Disposition Table** stating where each concept was applied or why it is N/A.
Spawn a **fresh, zero-history reviewer** given **ONLY the final files on disk** to audit:
1. Primary-source verification before asserting staleness or factual errors.
2. Quality of qualitative economic judgements (M1, M5, D1, D2).
3. Parameter drift, dimensional/stock–flow hygiene, and narrative honesty.
4. Four-persona stress test (affected citizen, gaming firm, tribunal, scrutiny counsel).

### Stage 7 — Honest Institutional Handoff Ledger
Distinguish what is complete and locally checked from external institutional sign-offs required before a live floor vote (PBO/Scheme Actuary microsimulation, combined PC/Treasury CGE, AGS constitutional clearance, intergovernmental signatures).
