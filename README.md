# Law Reform — Australian Legislative & Fiscal Reform Engine

A deterministic engine for drafting **Delete-first, OPC-grade Australian Exposure Draft Bills** and auditing their economic and fiscal impacts against one transparent objective: **real Gross National Income (GNI) per existing resident** (with GDP and productivity channels explained alongside it).

Every reform package is compiled into a plain-English static citizen web site ([`docs/index.html`](docs/index.html)) directly from canonical `packages/*/results.json` files—with interactive Optional Module toggles, explicit losers tables, uncertainty bands, and SHA-256 primary-source verification.

---

## Economic research for agents

The [Competition and Consumer Act benchmark](research/competition_cca/README.md) preserves the pre-upgrade draft, source inputs and reproducible model for reassessment. It remains outside the citizen site. Reproducing the arithmetic does not validate the policy estimates.

For program eligibility changes, see [cohort exit modelling](docs/run_reports/run6_cohort_exit.md) and [service reallocation](core/blocks/service_reallocation.py). When using both, assign lost carer output to one calculation only.

Start with the [research guide](.agents/skills/legislative-fiscal-reform/references/research/README.md) after open exploration. Use the [research record](.agents/skills/legislative-fiscal-reform/references/research/record.md) to document evidence, counterfactuals and unresolved effects. A sourced subtotal needs separate justification before it can be called a lower bound. The [engineering brief](.agents/skills/legislative-fiscal-reform/references/research/implementation.md) describes future automation.

## Two-Layer Architecture

1. **Layer 1 — Strategy & Selection ([`strategy_layer.md`](.agents/skills/legislative-fiscal-reform/references/strategy_layer.md), [`explorer.md`](.agents/skills/legislative-fiscal-reform/references/explorer.md)):** Applies the five-step engineering order (**Question requirements → Delete → Optimise → Accelerate → Automate**) and the **Cowen–Baumol second-order frontier lens** (talent allocation, compounding growth, capital magnetism, institutional norms): start with free brainstorming and test full repeal first for every major part, read and diagnose the whole law before selecting or dropping anything, run a second round of ideas after diagnosis, then compare `keep`, `narrow`, `repeal`, and `whole_scheme_redesign` on expected growth with harm counted.
2. **Layer 2 — Conservative Static Floor & Bill Compiler (`core/blocks/`, `core/templates/`, `scripts/law_tools.py`, `scripts/check_package.py`):** Evaluates selected reforms through four lenses (**price theory, public finance, public choice, and law and economics**; see [`theory_reference.md`](.agents/skills/legislative-fiscal-reform/references/theory_reference.md)), emits a strictly sourced **10-year static real GNI effect per existing resident** (zero fabricated growth-rate hockey sticks), and compiles a collision-audited OPC Bill + severable Optional Module Ledger.

---

## What Every Reform Package Contains

- **Sourced, hashed inputs:** Zero bare numeric literals in package code (enforced via AST). Every input enters via `get()` (SHA-256 primary source), `convention()`, `derive()`, or an explicitly banded `assumption()`.
- **Two separated ledgers:** Charter of Budget Honesty nominal fiscal impact (Ledger A) and real GNI per existing resident (Ledger B) with correlated Monte Carlo `p10`/`p50`/`p90` and one-at-a-time sensitivity drivers.
- **Executable strict gates (`--strict`, Gates 1–8):** Provenance, theory codes, four-lens diagnosis, recipe rule, results schema, SHA-256 source & clause-map audit, OPC Bill/EM structural floor, and `model.py --check` freshness.
- **OPC-grade Exposure Draft Bill & Explanatory Memorandum:** One maximal Bill plus severable Optional Modules (compensation, transition, safety floors — off by default).
- **Plain-English citizen web page:** Rendered deterministically into `docs/` via `python scripts/build_site.py`.

---

## Quick Start

```powershell
pip install -e ".[dev]"

# Run the full verification suite
python -m pytest -q
python scripts/check_package.py --all --strict
python scripts/ingest_sources.py --verify
python scripts/build_site.py
```

Open [`docs/index.html`](docs/index.html) in any browser to inspect the generated citizen web site (GitHub Pages ready from `main` → `/docs`).

---

## Building a New Reform Package ("Reform Law X")

1. Scaffold `packages/<x>/` with `python scripts/law_tools.py skeleton <x>`.
2. Follow the unified pipeline in [`.agents/skills/legislative-fiscal-reform/SKILL.md`](.agents/skills/legislative-fiscal-reform/SKILL.md) (Stage -1 EXPLORE → Stage 0 Layer 1 Triage → Stages 1–5 → Stage 6.5 Dual Blind Review → Stage 7 Handoff).
3. **Never special-case a package inside `core/` or `core/templates/`.**
4. Require `python scripts/check_package.py --strict <x>` (Gates 1–8) to pass, then rebuild the site with `python scripts/build_site.py`.

### Reusable One-Shot `/goal` Prompt Template

```text
/goal Follow .agents/skills/legislative-fiscal-reform/SKILL.md and references/strategy_layer.md end-to-end to build one production-ready, Delete-first Federal reform package from scratch for `packages/<pkg>/` (<Act Name> — <core bottleneck>).

Hard rules:
- Zero changes to `core/` or `core/templates/`; never edit frozen tests; never fabricate sources.
- Must pass `python scripts/check_package.py --strict <pkg>` (Gates 1–8), Stage 6.5 Dual Blind Zero-History Review (Pass A Economic/Structural Auditor + Pass B Four-Persona Legal/Market Stress Tester with zero unresolved `MUST-FIX` items), `python scripts/ingest_sources.py --verify`, `python scripts/build_site.py`, and `python -m pytest -q`.
```

---

## Repository Map

| Path | Role |
| --- | --- |
| `core/` | General law-agnostic modelling primitives (`band.py`, `data_entry.py`, `clause_map.py`) |
| `core/blocks/` | Independently tested economic building blocks (`harberger_dwl`, `rent_split`, `flows_to_gni`, `monte_carlo`, `per_clause`, `recipe_rule`, etc.) |
| `core/templates/` | Pure law-agnostic mechanism recipes (`tax_change`, `entry_barrier`, `compliance_burden`, `transfer_change`, legacy `spending_change`) |
| `scripts/law_tools.py` | Mechanical FRL Act fetcher, SHA-256 hasher, section splitter, cross-reference & collision auditor, and package scaffolder |
| `scripts/check_package.py` | Executable Gates 1–8 verifier (`--strict` enforced in CI) |
| `scripts/build_site.py` | Zero-dependency static HTML citizen web site generator (`docs/index.html` + `docs/packages/*.html`) |
| `.agents/skills/legislative-fiscal-reform/` | Reusable operational skill (`SKILL.md`), `strategy_layer.md`, canonical `theory_reference.md`, isolated `explorer.md`, and OPC checklists |
| `packages/` | Law-specific reform packages (`packages/ndis/` is retained as the legacy engine regression baseline) |
| `docs/` | Generated GitHub Pages static web site (`docs/index.html`) and historical verification run reports (`docs/run_reports/`) |
| `tests/` | Frozen block/recipe acceptance tests, mutation tests, AST hygiene guards, explorer isolation, and site generator tests |
