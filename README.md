# Law Reform — General Australian Legislative & Fiscal Reform Engine

## Purpose & Two-Layer Architecture

This repo is a general engine for reforming any Australian law (Commonwealth, State, or Territory), split cleanly into two layers:

1. **Layer 1 — Strategy & Selection ([`strategy_layer.md`](.agents/skills/legislative-fiscal-reform/references/strategy_layer.md), `explorer.md`):** Decides *what* to reform using the five-step order (**Question requirements → Delete → Optimise → Accelerate → Automate**) and the **Cowen–Baumol second-order frontier lens** (talent allocation, compounding growth, capital magnetism, institutional norms). Never lets a static 10-year triangle pick targets or justify optimising a broken institution.
2. **Layer 2 — Conservative Static Floor & Bill Compiler (`core/`, `core/blocks/`, `core/templates/`, `scripts/check_package.py`):** Evaluates selected reforms through four lenses (**price theory, public finance, public choice, and law and economics**; see [`theory_reference.md`](.agents/skills/legislative-fiscal-reform/references/theory_reference.md)), emits a strictly sourced **10-year static real GNI per existing resident lower-bound floor** (zero fabricated growth-rate hockey sticks), and compiles a collision-audited Bill + Optional Module Ledger.

Each package contains:
- **sourced, hashed inputs** (`get()`, `convention()`, `derive()`, or banded `assumption()` — no typed-in numbers);
- **a model run through `core/` and `core/templates/`** (emitting two separated outputs: Charter of Budget Honesty fiscal impact and real GNI per existing resident);
- **checks that can fail** (property tests, closure invariants, AST hygiene bans, mutation tests, and blind zero-history review);
- **a draft Bill, Rules, and Explanatory Memorandum** (one maximal Bill plus severable optional modules);
- **one canonical results file**, which also feeds a plain-English citizen web page.

---

## Layout Rules

- **`core/` and `core/templates/` are general.** Nothing in them may name a specific law or package (enforced in CI).
- **Everything specific to one law lives in `packages/<name>/`.**
- **NDIS (`packages/ndis/`) is the reference package.** It is an example and a regression test for the general engine, not the product.
- **Earlier proof-of-concept packages (`projects/*`) are archived references**, not templates to copy.

---

## When Asked to "Reform Law X"

1. Create `packages/<x>/` with its source manifest, hashed primary documents, and package config.
2. Choose general mechanism templates from `core/templates/` (currently `spending_change` and `entry_barrier`; or propose a new general template).
3. Follow the workflow stages in [`.agents/skills/legislative-fiscal-reform/SKILL.md`](.agents/skills/legislative-fiscal-reform/SKILL.md) (Explore → Cost → Check → Draft → Blind Review).
4. **Never special-case a package inside `core/` or `core/templates/`.**

---

## Repository Map

| Path | Role |
| --- | --- |
| `core/` | General shared modelling engine (`band.py`, `data_entry.py`, `gni_bridge.py`, `clause_map.py`) — law-agnostic |
| `core/templates/` | General mechanism templates (`spending_change.py`, `entry_barrier.py`, `base.py`) — law-agnostic |
| `packages/ndis/` | Reference package configuration and source loaders (NDIS Act 2013) |
| `.agents/skills/legislative-fiscal-reform/` | Reusable workflow skill (`SKILL.md`), canonical `references/theory_reference.md`, isolated `references/explorer.md`, and OPC checklists |
| `tests/` | Frozen acceptance tests, property tests, AST hygiene guards, explorer isolation, and governance checks |
| `projects/` | Archived earlier proof-of-concept packages (`epbc-energy`, `migration`, `tax-capital`, `regulation-awards`) — references only |

---

## Running the Verification Suite (Reference Package)

```powershell
python -m pytest -q
python scripts/scenario_model.py --check
python scripts/policy_validator.py
python scripts/ingest_sources.py --verify
```
