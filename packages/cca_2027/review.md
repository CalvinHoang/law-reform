# Independent Adversarial Review Record — `packages/cca_2027/`

**Date:** 2026-12-25  
**Package mode:** `conditional_legislative_package`  
**Refreshed `critic_packet.json` SHA-256:** `caa10a6ba9f63fd36a66554a496e15562d35a6992be573e32fd9201f00c0532d`  
**Refreshed `results.json` SHA-256:** `3e1fd6e8fc5a8557207283cb7ab4b2aa0461075123d81d18d4a46b4bdc1d4fd5`

## Independent Zero-History Reviewers

| Role | Independent Subagent Conversation ID | Isolation | Initial Verdict | Final Disposition |
|---|---|---|---|---|
| Blind Critic Verifier | `ebd20ffc-dc5c-4ed6-8e94-cafdf4122ca2` | Read-only; blind to `diagnosis.md`, `shortlist.md`, `research.md` | 1 resolved (`OBJ_4`), 6 unresolved (`OBJ_1`, `OBJ_2`, `OBJ_3`, `OBJ_5`, `OBJ_6`, `OBJ_7`) | Re-verified on refreshed packet `caa10a6b...`; all 6 unresolved objections published in `explanatory_memorandum.md`. |
| Stage 6.5 Pass A — Economic & Replication Auditor | `8166de7f-8f95-4f4c-ba5b-37b874a8b0cf` | Read-only, zero history | **PASS WITH FIXES** (6 `MUST-FIX` items; all 7 quantitative inputs replicated cleanly) | All 6 `MUST-FIX` items (`MF-1`–`MF-6`) fixed and re-verified; `Note 1` (`s 51ABU(4A)` alignment) also adopted. |
| Stage 6.5 Pass B — Four-Persona Legal & Market Stress Tester | `5508e12f-2672-47f9-b1ea-3338a8000d69` | Read-only, zero history | **FAIL** (9 `MUST-FIX` statutory drafting defects) | All 9 `MUST-FIX` statutory drafting items repaired in `amendments.json`, `bill.template.md`, `bill_parts.json`, and `explanatory_memorandum.template.md`, then re-verified across all 4 CCA volumes via Gate 21. |

## Summary of `MUST-FIX` Findings Caught & Repaired

1. **Part V Division 5 / `s 153N` preservation (Gate 6 + Gate 21 + Pass A MF-1):** Fetching all 4 CCA volumes (`C2026C00486`) revealed that Part XICA `s 153N` incorporates Part V Division 5 (`ss 60L–60R`) by reference for electricity-market infringement notices. Schedule 2 was narrowed to repeal only spent carbon-tax sections (`ss 60AA, 60B, 60C–60K`) and add Volume 3 Part XII clean-up (`ss 155, 155AAA`), preserving Division 5 intact.
2. **Catastrophic `principal party` vs `target` loophole (Pass B #1):** Under `s 51ABI(1)(a)`, `principal party` means only the acquirer, while `target` is defined in `s 51ABI(3)`. Rewrote `s 51ABRC(1)(a)–(b)` and aligned `s 51ABU(4A)` to test horizontal and vertical overlap against the **target** (and its connected entities) as well as any other principal party.
3. **Duplicate subsection numbering in `s 51ABV` (Pass B #2):** Existing `s 51ABV` already contained subsections `(5)` and `(6)`. Renumbered inserted subsections to `(7)`, `(8)`, and `(9)` after `sub_target: (6)`.
4. **Non-existent Part IVA civil penalty citation (Pass B #3):** Replaced `"civil penalty provisions of this Part"` with `"Division 1B of Part IV (including sections 45AW, 45AY, 45AZA and 45AZB), section 50 and Part VI (including remedial orders under sections 77D and 77E)"`.
5. **Dedicated anti-avoidance & 3-year cumulative value aggregation (Pass B #4 & #5):** Replaced ineffective `s 51ABS(3)` reference with dedicated `s 51ABRC(4)` anti-avoidance, added 3-year cumulative value aggregation in `s 51ABRC(1)(c)`, handled non-contractual acquisitions and individual applicants, defined `connected entity` via `s 51ABP` instrument, and aligned `s 51ABU(4A)` with `s 51ABRC(1)(a)–(c)` (Pass A Note 1).
6. **Knowing/reckless void-ab-initio fault element & single stop-the-clock (Pass B #8):** Matched `s 45AZB(c)` fault standard in `s 51ABV(9)`, clarified unambiguous upstream/downstream 20% shares in `s 51ABRC(1)(b)`, and limited `s 51ABV(8)` to one written incompleteness notice.
7. **Schedule 2 dangling cross-references (Pass B #6 & #7):** Added consequential amendments for `s 5(1)(f)`, `s 60AA`, `s 60B`, `s 60A` (`regulated goods`), `s 76(1B)`, `s 76(1B)(c)`, `s 77A(3)`, and `s 84(1)(b)/(3)(b)`.
8. **Commencement fallback & EM rendering bug (Pass A MF-4 & Pass B #9):** Added Royal Assent commencement fallback (`The later of 1 July 2027 and the day after this Act receives the Royal Assent`), fixed `scripts/bill_parts.py::render_part` so `Notes on clauses` and `Review rights by schedule` render in full, removed duplicate EM headings, synced `claims.json` `benchmark_ref.sha256`, and softened the `Wollmann (2019)` causal verb (Pass A MF-6).

## Residual Uncertainties Preserved Honestly

All six unresolved blind-critic objections (`OBJ_1`, `OBJ_2`, `OBJ_3`, `OBJ_5`, `OBJ_6`, `OBJ_7`) and the Pass A/Pass B policy trade-offs (Schedule 1 self-assessment dynamic; Schedule 3 residual `s 53W(2)(j)(iv)` arbitration and `C2026A00121` `s 32(ga)(ii)` good-faith pricing test; withheld GNI/GDP/productivity point estimates pending Treasury 2027 Merger Threshold Review microdata) are published transparently in `packages/cca_2027/explanatory_memorandum.md`.
