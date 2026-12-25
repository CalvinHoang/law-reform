# Law Reform — Australian Legislative & Fiscal Reform Engine

A deterministic engine for drafting **Delete-first, OPC-grade Australian Exposure Draft Bills** and auditing their economic and fiscal impacts against one transparent objective: **real Gross National Income (GNI) per existing resident** (with GDP and productivity channels explained alongside it).

Every reform package is compiled into a plain-English static citizen web site ([`docs/index.html`](docs/index.html)) directly from canonical `packages/*/results.json` files—with interactive Optional Module toggles, explicit losers tables, uncertainty bands, and SHA-256 primary-source verification.

---

## Economic research for agents

The [Competition and Consumer Act benchmark](research/competition_cca/README.md) preserves the pre-upgrade draft, source inputs and reproducible model for reassessment. It remains outside the citizen site. Reproducing the arithmetic does not validate the policy estimates.

For program eligibility changes, see [cohort exit modelling](docs/run_reports/run6_cohort_exit.md) and [service reallocation](core/blocks/service_reallocation.py). When using both, assign lost carer output to one calculation only.

Start with the [research guide](.agents/skills/legislative-fiscal-reform/references/research/README.md) after open exploration. Use the [research record](.agents/skills/legislative-fiscal-reform/references/research/record.md) to document evidence, counterfactuals and unresolved effects. A sourced subtotal needs separate justification before it can be called a lower bound. The [engineering brief](.agents/skills/legislative-fiscal-reform/references/research/implementation.md) tracks the first implementation. Next, [verify claim integrity](.agents/skills/legislative-fiscal-reform/references/research/claim_integrity.md) and [investigate merger review](.agents/skills/legislative-fiscal-reform/references/research/merger_study.md).

## Two-Layer Architecture

1. **Layer 1 — Strategy & Selection ([`strategy_layer.md`](.agents/skills/legislative-fiscal-reform/references/strategy_layer.md), [`explorer.md`](.agents/skills/legislative-fiscal-reform/references/explorer.md)):** Applies the five-step engineering order (**Question requirements → Delete → Optimise → Accelerate → Automate**) and the **Cowen–Baumol second-order frontier lens** (talent allocation, compounding growth, capital magnetism, institutional norms): start with free brainstorming and test full repeal first for every major part, read and diagnose the whole law before selecting or dropping anything, run a second round of ideas after diagnosis, then compare `keep`, `narrow`, `repeal`, and `whole_scheme_redesign` on expected growth with harm counted.
2. **Layer 2 — Conservative Static Floor & Bill Compiler (`core/blocks/`, `core/templates/`, `scripts/law_tools.py`, `scripts/check_package.py`):** Evaluates selected reforms through four lenses (**price theory, public finance, public choice, and law and economics**; see [`theory_reference.md`](.agents/skills/legislative-fiscal-reform/references/theory_reference.md)), emits a strictly sourced **10-year static real GNI effect per existing resident** (zero fabricated growth-rate hockey sticks), and compiles a collision-audited OPC Bill + severable Optional Module Ledger.

---

## What Every Reform Package Contains

- **Sourced, hashed inputs:** Zero bare numeric literals in package code (enforced via AST). Every input enters via `get()` (SHA-256 primary source), `convention()`, `derive()`, or an explicitly banded `assumption()`.
- **Two separated ledgers:** Charter of Budget Honesty nominal fiscal impact (Ledger A) and real GNI per existing resident (Ledger B) with correlated Monte Carlo `p10`/`p50`/`p90` and one-at-a-time sensitivity drivers.
- **Package checks (Gates 1–21, where applicable)** cover inputs, modelling, legislative coverage, options, critic records and amendment integrity. Strict mode adds Bill and memorandum structure checks, model freshness via `model.py --check` and idea-card validation. Legacy coverage varies.
- **OPC-grade Exposure Draft Bill & Explanatory Memorandum:** One maximal Bill plus severable Optional Modules (compensation, transition, safety floors — off by default).
- **Plain-English citizen web page:** Rendered deterministically into `docs/` via `python scripts/build_site.py`.

---

## Quick Start

```powershell
pip install -e ".[dev]"

# Run the core local checks used by CI
python -m pytest -q
python scripts/check_package.py --all --strict
python research/competition_cca/model.py --check
python scripts/check_research_assessments.py
python scripts/ingest_sources.py --verify
python scripts/build_site.py
```

The [CI workflow](.github/workflows/gates.yml) enforces `--all --strict` on every non-legacy package, verifies registered and discovered research assessments (`scripts/check_research_assessments.py`), and checks reproducibility of the frozen CCA benchmark. Three completion paths are supported: **quantified legislative package**, **conditional legislative package** (complete OPC Bill + strict legal/critic checks without fabricated economic numbers), and **research-only assessment** (`research/<x>/`).

Open [`docs/index.html`](docs/index.html) in any browser to inspect the generated citizen web site (GitHub Pages ready from `main` → `/docs`).

---

## Building a New Reform Package ("Reform Law X")

1. Follow the [reform skill](.agents/skills/legislative-fiscal-reform/SKILL.md) from open exploration through Stage 1.5 in `research/<x>/`. Record the baseline and supporting evidence.
2. If mandatory estimates remain unsupported, deliver a research assessment with unresolved effects and next tests. Leave it outside package discovery.
3. For a viable new package, run `python scripts/law_tools.py skeleton <x>`, transfer the research files and complete the remaining stages. Never special-case a package in the shared engine.
4. Require `python scripts/check_package.py --strict <x>` and both Stage 6.5 reviews before reporting completion. Rebuild the site after corrections.

### Reusable One-Shot `/goal` Prompt Template

```text
/goal Follow .agents/skills/legislative-fiscal-reform/SKILL.md for <Act Name> and <core bottleneck>. Start in research/<pkg>/. Explore repeal and alternatives independently. At Stage 1.5 choose the evidence-supported route. If required figures cannot be supported, deliver the research-only assessment with gaps and next tests. Never fabricate sources or figures.

For a viable package, complete the legislative workflow in packages/<pkg>/. Preserve shared engine code and frozen tests. Require python scripts/check_package.py --strict <pkg>, Stage 6.5 Pass A and Pass B with no unresolved MUST-FIX items, python scripts/ingest_sources.py --verify, python scripts/build_site.py and python -m pytest -q.
```

---

## Repository Map

| Path | Role |
| --- | --- |
| `core/` | General law-agnostic modelling primitives (`band.py`, `data_entry.py`, `clause_map.py`) |
| `core/blocks/` | Independently tested economic building blocks (`harberger_dwl`, `rent_split`, `flows_to_gni`, `monte_carlo`, `per_clause`, `recipe_rule`, etc.) |
| `core/templates/` | Pure law-agnostic mechanism recipes (`tax_change`, `entry_barrier`, `compliance_burden`, `transfer_change`, legacy `spending_change`) |
| `scripts/law_tools.py` | Mechanical FRL Act fetcher, SHA-256 hasher, section splitter, cross-reference & collision auditor, and package scaffolder |
| `scripts/check_package.py` | Package verification through Gate 21 where applicable. CI runs `--all`. Release checks add `--strict`. |
| `scripts/build_site.py` | Zero-dependency static HTML citizen web site generator (`docs/index.html` + `docs/packages/*.html`) |
| `.agents/skills/legislative-fiscal-reform/` | Reusable operational skill (`SKILL.md`), `strategy_layer.md`, canonical `theory_reference.md`, isolated `explorer.md`, and OPC checklists |
| `packages/` | Law-specific reform packages (`packages/ndis/` is retained as the legacy engine regression baseline) |
| `docs/` | Generated GitHub Pages static web site (`docs/index.html`) and historical verification run reports (`docs/run_reports/`) |
| `tests/` | Frozen block/recipe acceptance tests, mutation tests, AST hygiene guards, explorer isolation, and site generator tests |
