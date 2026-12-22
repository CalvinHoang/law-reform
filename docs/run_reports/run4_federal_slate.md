# Run 4 Report — Production Federal Delete-First / Frontier Reform Slate (`docs/run_reports/run4_federal_slate.md`)

**Status:** Complete. All 5 Federal packages (`epbc_energy`, `tax_capital`, `fair_work`, `ndis_reset`, `migration`) pass `model.py --check`, `scripts/check_package.py --all`, `scripts/ingest_sources.py --verify`, `pytest -q`, and Stage 6.5 blind zero-history adversarial review (with all 4 MUST-FIX items resolved). Legacy `packages/ndis/` and all frozen tests remain untouched.

---

## 1. Federal Slate Comparison (Layer 1 Frontier Thesis + Layer 2 Conservative Static Floor)

> **Important:** Layer 2 GNI NPV (7%) figures are **conservative 10-year static lower-bound floors** computed strictly via `core/blocks/` and `core/templates/` (excluding compounding frontier growth, capital-deepening dynamism, and Baumol talent-reallocation upside).

| Package | Statute | Layer 1 Step | Ledger A: 10-Yr Net Fiscal (Nom) | Ledger B: 10-Yr Real GNI NPV7 (Central) | MC Correlated P10 – P90 | Yr-10 GNI / Existing Resident | Optional Modules (Off by Default) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`tax_capital`** | ITAA 1997 / ITRA 1986 | Delete | -\$66.39B | **+\$106.36B** | +\$68.25B to +\$164.42B | **+\$626.95/yr** | Mod A (Low-inc comp: -\$10.02B), Mod B (3-yr phase: -\$2.00B) |
| **`fair_work`** | Fair Work Act 2009 | Delete | +\$1.20B | **+\$48.50B** | +\$26.00B to +\$81.44B | **+\$247.03/yr** | Mod A (EITC: -\$4.18B), Mod B (EA grandfather: -\$1.00B) |
| **`epbc_energy`** | EPBC Act 1999 | Delete | +\$1.20B | **+\$30.94B** | +\$15.47B to +\$58.19B | **+\$157.78/yr** | Mod A (Offsets: -\$0.42B), Mod B (ARPANSA: -\$0.17B) |
| **`ndis_reset`** | NDIS Act 2013 | Delete + Market | **+\$162.78B** | **+\$25.98B** | +\$11.68B to +\$40.28B | **+\$155.70/yr** | Mod A (<\$165k shield: -\$5.35B), Mod B (State grant: -\$6.68B), Mod C (ART/SIL floor: -\$3.34B) |
| **`migration`** | Migration Act 1958 | Delete + Automate | +\$14.80B | **+\$9.85B** | +\$5.08B to +\$13.94B | **+\$55.94/yr** | Humanitarian floor held constant |
| *Legacy `ndis` (`S3`)* | *NDIS Act 2013 (archived ref)* | *Optimise* | *+\$42.30B* | *+\$5.44B* | *+\$0.14B to +\$9.43B* | *+\$47.39/yr* | *Safeguards baked into main Bill* |

---

## 2. What Changed in Run 4

1. **Two-Layer Architecture (`a7c81f6`, `8748a1b`):** Added `references/strategy_layer.md` (Project Vision, 5-step `Question → Delete → Optimise → Accelerate → Automate` order, Cowen–Baumol frontier lens, 5 anti-patterns) and updated `explorer.md`, `idea_card.schema.json`, `SKILL.md`, and `README.md`.
2. **`scripts/law_tools.py` URL Extension Fix (`b496f1c`):** Preserves `.pdf`/`.csv`/`.xlsx`/`.docx` extensions on URL downloads with unit tests in `tests/test_law_tools_extensions.py`.
3. **Four New End-to-End Verified Federal Packages (`bcf3629`, `e04858e`, `90e1559`, `a7b914f`) + Layer 1 Framing on `migration` (`6c245a5`):**
   - Zero changes to `core/` or `core/templates/`; zero law names in `core/`.
   - Every numeric input entered via `get()` / `convention()` / `assumption()` / `derive()` from SHA-256-verified primary Acts and ABS/Budget/DCCEEW/PC sources.

---

## 3. Stage 6.5 Blind Zero-History Review — Resolutions & Open Caveats

### MUST-FIX Items Resolved
1. **`ndis_reset` intermediary double-counting:** Excluded `intermediary_spend_b` (\$1.90B) from Schedule 1's base (`non_sil_ex_intermediary_b`), removing ~\$0.75B/yr of overlap with Schedule 2 (`+$169.41B -> +$162.78B` fiscal; `+$26.26B -> +$25.98B` GNI NPV7).
2. **`ndis_reset` EM & Module A consistency:** Aligned Optional Module A to "Low-Income (<\$165k) & DSP Hard-Cap Voucher Top-Up Shield" and disclosed the `+$6.24B` LOO interaction residual in `explanatory_memorandum.md`.
3. **`tax_capital` Schedule 3 statutory transparency:** Clarified that the `+5pp` broad consumption switch requires a companion amendment to the *GST Imposition Act 1999* and unanimous State/Territory IGA consent under *FFRA 2009*, coordinated with `ITRA 1986 s 12`.
4. **Loser-table sync:** Synced all losers from `diagnosis.md` into `config.py` / `results.json` / EMs across `epbc_energy`, `tax_capital`, and `fair_work`.

### SHOULD-NOTE Methodological Caveats (External Institutional Sign-Offs Required Before Enactment)
- **`epbc_energy` Sch 1 lead time:** Nuclear `s 140A` repeal assumes immediate entry-barrier flow on Utilities GVA; real nuclear buildout has 8–15 yr lead times (CGE / AEMO ISP dynamic timing required for Budget costing).
- **`tax_capital` microsimulation:** Partial-equilibrium `tax_change` omits dividend-imputation franking clawback, treats Div 40 full expensing as a flat 10-yr fiscal cost rather than a timing shift, and applies a uniform 10pp cut across 25% base-rate entities (PBO/Treasury CGE required).
- **`fair_work` & `ndis_reset` cross-package overlap:** `fair_work` applies the award wedge to total Health/Care GVA (\$265.2B, which includes public hospitals and NDIS care); combined cross-package totals should not be naively summed without subtracting overlapping Health/NDIS labour-cost savings.

---

## 4. Changes to `core/` and Reasons
- **None.** Zero files under `core/` or `core/templates/` were modified in Run 4.

## 5. Every Way These Checks Could Be Passed Without Doing the Work
- Wide `assumption()` bands for unobserved counterfactuals (e.g., post-`s 140A` nuclear wedge, post-award rigidity wedge, post-voucher price compression) pass Gate 1 provenance checks automatically; they remain flagged as prospective assumptions pending PBO/PC/Treasury CGE microsimulation.
