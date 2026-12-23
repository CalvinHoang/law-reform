# Layer 1 — Strategy & Selection (Competing Options + Frontier Production)

> **Project Vision — Australia’s Legislative Operating System:**
> - **Goal:** Build a clean-sheet, enactable legislative operating system to make Australia one of the few places on Earth that genuinely produces at the global frontier—not a polite policy shop that shaves 5% off broken Acts.
> - **Culture–Policy Link (Cowen–Baumol):** Laws are not just fiscal line items; they shape norms. Uncapped state bureaucracies, gatekeeping permits, and price controls normalise gaming the state, rent-seeking, and dependency—which are fundamentally incongruent with the scarce cultural intangibles (ambition, risk-taking, dynamic markets, rewarding builders) required for frontier production.
> - **Why Two Layers Exist:**
>   - **Layer 1 (this document, Stage -1 EXPLORE & Stage 0 TRIAGE)** decides **which laws to target** and **compares `keep`, `narrow`, `repeal`, and one `whole_scheme_redesign` symmetrically** on expected growth, productivity, and two-way durability (never letting a static floor alone justify optimising a broken institution or vetoing uncertain upside).
>   - **Layer 2 (`core/blocks/`, `core/templates/`, `scripts/law_tools.py`, `scripts/check_package.py`)** ensures ambitious Bills cannot be dismissed as hand-wavy op-eds—delivering exact multi-volume statutory sections, collision-audited Bill text, SHA-256 primary sources, and honest two-tier measurement (`identified_floor` with 0% unsourced inputs + `scenario_or_breakeven`).

---

## 1. The Five-Step Engineering Order (Apply Strictly in Sequence)

Before drafting any statutory amendment, apply the five steps in order:

1. **Question requirements:** Why does this Act, agency, licensing regime, or entitlement exist? What was the pre-enactment counterfactual? Would a clean-sheet builder create this statutory machinery today?
2. **Let real options compete symmetrically (`keep`, `narrow`, `repeal`, plus one `whole_scheme_redesign`):** Test full repeal, clean-sheet whole-scheme redesign, narrowing, and keeping the status quo on the exact same criteria—what each costs, what it protects, how it affects investment/entry/competition/innovation, and two-way **durability** (likelihood to last and cost of reversal for *every* option). Never optimise a broken institution, and never delete a rule that protects more productivity than it costs.
3. **Optimise:** Apply *only* to residual core functions that survive Step 1 and Step 2 (e.g., catastrophic tail-risk insurance, pure public goods, non-substitutable enforcement).
4. **Accelerate:** Remove approvals, waiting periods, discretionary queues, and administrative friction on surviving functions (notify-over-permit, automatic thresholds).
5. **Automate:** Replace manual case-by-case discretion and intermediary gatekeepers with published formulas and direct digital execution (e.g., ATO STP / direct-pay).

---

## 2. Frontier Production & Second-Order Effects (Cowen–Baumol Lens)

Only a few places in the world sustain the intangible institutional mix—high ambition, capital magnetism, builder culture, low rent-seeking—that produces at the global frontier. Static 10-year Treasury models cannot see second-order institutional dynamics; Layer 1 evaluates every candidate law against four frontier criteria before Layer 2 runs:

1. **Talent & Entrepreneurial Allocation (Baumol):**
   - Does this law pull founders, managers, and skilled workers *out* of tradable frontier industries into compliance, billing arbitrage, credentialed gatekeeping, or state-funded rent-seeking?
   - High-priority targets either **delete major talent drains** or **release constrained high-skill labour and builders**.
2. **Compounding Growth & Capital Magnetism (Cowen):**
   - Over 20–50 years, small shifts in compounding real growth dwarf static 10-year level transfers.
   - Prioritise laws that unlock **frontier inputs and scale**—energy & project approvals, land & urban housing supply, capital & corporate taxation, labour-market & award flexibility, and high-skill talent attraction—over marginal tuning of transfer schemes.
3. **Institutional & Cultural Norms (Second-Order Policy Effects):**
   - Does this law reward building, price discovery, and competition—or does it normalise gaming the state, diagnostic/regulatory arbitrage, and permanent constituency capture?
   - Flag where preserving a flawed statutory architecture (even "optimised") entrenches norms incongruent with frontier production.
4. **Conservative Floor Labelling (Handoff to Layer 2):**
   - When a reform advances from Layer 1 to Layer 2, Layer 2 reports its 10-year real GNI NPV strictly as the **conservative static lower-bound floor** (excluding compounding dynamism, Baumol talent-allocation upside, and norm effects).
   - Second-order frontier effects are documented qualitatively in Stage 0 triage and `diagnosis.md` with explicit direction and mechanism—**never** converted into fabricated point numbers inside `results.json`.

---

## 3. Core Design Lessons & Anti-Patterns to Avoid

1. **Never optimise a thing that should not exist — and never delete what protects more growth than it costs:** Always compare `keep`, `narrow`, `repeal`, and one `whole_scheme_redesign` symmetrically before drafting.
2. **Never let Layer 2 pick the target:** A static 10-year NPV calculator systematically produces the "median Treasury economist" view (5–10% incremental shaves). Use Layer 1 (frontier production, talent allocation, compounding dynamism) to pick targets, and Layer 2 strictly as the conservative lower-bound floor and Bill compiler.
3. **Compare against the pre-enactment counterfactual:** Treating today’s inflated outlays or regulatory scope as the baseline of genuine need hides post-enactment excess growth, crowd-out, and rent-seeking.
4. **Never overfit `core/` to one law:** Do not add a new `core/blocks/` module or `check_package.py` gate for a pattern that only appears in one law type (e.g., spending-cut spillover breakevens). Only promote a pattern to `core/` after it recurs across distinct laws.
5. **Protect the assumption surface:** Do not replace 1 unanchored assumption with 4–5 correlated assumptions (e.g., guessing `fraud_share` and `targeting_efficiency` without empirical data). Use hard sourced historical data (`get()`) and breakeven thresholds instead of false precision.

