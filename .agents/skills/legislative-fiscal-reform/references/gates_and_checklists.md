# Verification Gates & Jurisdiction Checklists

Reference checklist for `legislative-fiscal-reform` (Australian Commonwealth Adapter `au-cth`).

## 1. Mandatory Pre-Drafting Audit Checklist (Stage 4 Gate)
- [ ] All target sections read **verbatim** from `sources/extracted/` (never from memory).
- [ ] All internal cross-references mapped across the full Principal Act.
- [ ] All **uncommenced schedules** of recent Amending Acts scanned for subsection/item collisions.
- [ ] Parallel **Old Framework vs. New Framework** (or transitional) provisions checked for parity.
- [ ] **Reviewable decisions table** (e.g., `s 99` / ART) mapped for every new adverse CEO/Ministerial decision.
- [ ] **External statutory consequentials** (Taxation Administration Act, Social Security Administration Act, Privacy Act) identified.

## 2. Australian Commonwealth OPC Bill Format Checklist (Stage 5)
- [ ] Long Title (*"A Bill for an Act to amend..., and for related purposes"*).
- [ ] Enacting Formula (*"The Parliament of Australia enacts:"*).
- [ ] Clause 1 (Short Title), Clause 2 (3-column Commencement Table + `s 2(2)` note + Proclamation wording for conditional items), Clause 3 (Schedules), Clause 4 (Standalone Independent Review & Quarterly Monitoring).
- [ ] Transitional & Savings Schedule protecting existing active plans/contracts, accrued debts, and in-flight tribunal reviews.

## 3. Explanatory Memorandum Scrutiny Checklist (PJCHR & Scrutiny of Bills)
- [ ] Abbreviations Table & General Outline.
- [ ] Financial Impact Statement publishing **both** Theoretical Ceiling and Friction-Adjusted Realistic bands.
- [ ] Consultation Protocol & Post-Implementation Monitoring (regional thin markets, hospital/welfare spillover early warnings).
- [ ] **Senate Scrutiny of Bills:** Justification for any delegation of legislative power, disallowance/sunsetting status (LEOMR check), and any bounds on ART merits review.
- [ ] **Constitutional Head-of-Power & AGS Sign-Off Flags:** Check `s 51(xxiiiA)` (*civil conscription* boundary), `s 51(xx)`, `s 51(xxix)`, `s 96`, and Chapter III.
- [ ] **Human Rights Compatibility (*Human Rights (Parliamentary Scrutiny) Act 2011*):** Explicitly check CRPD, ICESCR, ICCPR (**incl. Art. 17 Privacy** for any data-matching or monitoring), and CRC (**Art. 3 Best Interests of the Child** for any childhood eligibility change).

## 4. Bi-Directional Sync Gate (Stage 6)
- [ ] Every safeguard promised in the EM (privacy bans, exemptions, hardship waivers, monitoring dashboards, review rights) appears in the operative text of the Primary Bill and/or Companion Rules.
- [ ] Item counts, Schedule numbers, and commencement dates match 1:1 across Primary Bill, Companion Rules, IGA, and EM.
- [ ] Automated validator (`scripts/validate_graph.py` / citation checker) exits with code `0`.
