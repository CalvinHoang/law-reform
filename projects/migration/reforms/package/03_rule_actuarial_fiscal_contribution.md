# Exposure Draft — Migration Amendment (Actuarial Health and Welfare Contribution) Regulations 2027

**Authority:** Made under sections 140GBAC, 338(9) and 504 of the *Migration Act 1958* (as amended by Schedule 3, Part 2 to the *Migration Amendment (Productivity, Fiscal Sustainability and Housing Alignment) Act 2027*) and contingent upon the commencement of the companion *Migration (Actuarial Health and Welfare Fiscal Contribution) Imposition Act 2027*.

**Disallowable Legislative Instrument:** Subject to disallowance under section 42 of the *Legislation Act 2003*.

---

## 1  Name and Commencement
- **Name:** *Migration Amendment (Actuarial Health and Welfare Contribution) Regulations 2027*.
- **Commencement:** At the same time as Schedule 3, Part 2 to the *Migration Amendment (Productivity, Fiscal Sustainability and Housing Alignment) Act 2027* commences (contingent on commencement of the companion Taxing Act under section 55 of the Constitution).

---

## 2  Prescribed Contributory Fiscal Visas and Statutory Exemptions (for s 140GBAC)

### Reg 2.75A — Prescribed Visas and Exemptions
(1) For subsection 140GBAC(1) of the Act, the following non-humanitarian permanent visa classes are **contributory fiscal visas**:
  - Subclass 143 (Contributory Parent) and Subclass 864 (Contributory Aged Parent);
  - Subclass 103 (Parent) and Subclass 804 (Aged Parent) for new applications lodged on or after commencement; and
  - Subclass 114 (Aged Dependent Relative) and Subclass 838 (Aged Dependent Relative).
(2) **Mandatory Statutory Exemptions (s 140GBAC(2)):** These Regulations do **not** apply to:
  - any Protection or Humanitarian visa class;
  - any Partner (Subclass 820/801/309/100) or Child (Subclass 101/802) visa covered by section 87; or
  - any primary applicant granted a visa under a Tier-1 productivity nomination (s 140GBAA(1)).

---

## 3  Age-Graduated Actuarial Contribution / Refundable Bond Schedule (Zero Cliff)

### Reg 2.75B — Smooth Age-Graduated Schedule (2027–28 AUD)
(1) To avoid arbitrary age cliffs, the required actuarial fiscal contribution (or equivalent irrevocable refundable fiscal bond under paragraph 140GBAC(3)(b)) is graduated smoothly by the applicant's age at the time of visa grant ($A$), benchmarked to Australian Government Actuary (AGA) lifetime net Medicare, public-hospital, aged-care, and welfare exposure (central target **$85,000** average per parent visa in `scenario_model.py` S2):

| Age at Visa Grant ($A$) | Actuarial Fiscal Contribution OR Equivalent Refundable Bond (2027–28 AUD) | Bond Retention Period (for para 140GBAC(3)(b)) |
|---|---:|---|
| $A < 50$ | \$45,000 | 10 years |
| $50 \le A \le 75$ | $\$45{,}000 + \$3{,}200 \times (A - 50)$ (smooth linear ramp from \$45,000 at age 50 to \$125,000 at age 75; e.g., \$85,000 at age 62.5) | 10 years (or until death/permanent departure) |
| $A > 75$ | \$125,000 (capped) | 10 years (or until death/permanent departure) |

(2) **Annual Indexation:** Dollar amounts in subregulation (1) are indexed on 1 July each financial year solely by the Australian Government Actuary's published annual per-capita public health-cost index, rounded to the nearest \$100.
(3) **Refundable Fiscal Bond Option (para 140GBAC(3)(b)):** Where an applicant or sponsor elects to lodge a refundable fiscal bond in the Migration Health and Welfare Fiscal Bond Special Account, the Commonwealth may draw down only verified net Medicare, public-hospital, or means-tested income-support outlays incurred during the 10-year retention period (net of any private health insurance coverage), and must refund the remaining principal plus accrued Treasury bond interest upon permanent departure, death, or expiry of the retention period.

---

## 4  Compassionate Hardship Waiver and ART Review (for s 140GBAC(4)–(5))

### Reg 2.75C — Hardship Waiver Criteria
(1) The Minister may waive up to 100% of the requirement in regulation 2.75B where the applicant demonstrates compelling and compassionate circumstances, including:
  - the applicant is the sole surviving carer of a minor Australian-citizen child (ensuring strict compliance with CRC Article 3 — Best Interests of the Child); or
  - severe, unforeseen family bereavement or disability arising after visa lodgement where refusal would cause acute hardship to an Australian-citizen or permanent-resident family member.
(2) Under subsection 140GBAC(5) and regulation 4.02, any refusal of a hardship waiver is a reviewable migration decision subject to full merits review by the Administrative Review Tribunal (ART).
