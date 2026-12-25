# Exposure Draft — Migration Amendment (Productivity & Housing Capacity) Bill 2027

A Bill for an Act to amend the *Migration Act 1958*, and for related purposes.

> **Statutory base:** *Migration Act 1958* (Cth) (C2026C00522) and *Migration Regulations 1994* (Cth) (F2026C01333).
> **Collision coordination:** Drafted with explicit commencement coordination for the uncommenced *Administrative and Judicial Review Legislation Amendment Act 2026* (C2026A00110, Schedule 1 Part 1 touching section 85); the housing-capacity trigger is inserted as new **section 85A** rather than amending section 85 directly.
> **Figures:** every amount, threshold and rate below is filled from `packages/migration/results.json`; policy parameters come from the package config (`policy()`), through the same file.

**The Parliament of Australia enacts:**

### Section 1 Short title

This Act is the *Migration Amendment (Productivity & Housing Capacity) Act 2027*.

### Section 2 Commencement

This Act commences on {{p:commencement_date|date}}. If it receives the Royal Assent after that day, it commences at the start of the first financial year that begins after the Royal Assent.

### Section 3 Schedules

Legislation that is specified in a Schedule to this Act is amended or repealed as set out in the applicable items in the Schedule concerned.

### Transitional and savings provisions

The amendments made by Schedules 1, 2 and 3 apply prospectively to visa applications and employer nominations lodged on or after commencement; pending applications lodged before commencement are saved and continue to be assessed under the *Migration Act 1958* as in force immediately before commencement.

## Schedule 1 — Top-Tier Labour Market Testing Exemption & Automated STP Verification
*(Amends sections 140E, 140GB and 140GBA of the Migration Act 1958)*

- **Item 1 — section 140GBA (Labour market testing—condition):**
Insert:
  "subsection 140GBA(1A): An approved work sponsor is exempt from the labour market testing condition in relation to a nomination if the guaranteed annual earnings for the nominated position equal or exceed {{p:tier1_wage_threshold_awote_multiple|x2}} ABS Average Weekly Ordinary Time Earnings (AWOTE), indexed annually and rounded to the nearest {{p:wage_threshold_rounding_aud|aud0}}."
- **Item 2 — sections 140E and 140GB (Sponsor and nomination approval):**
Insert:
  "subsection 140GB(1B): For a nomination exempt under subsection 140GBA(1A), the Minister must verify guaranteed earnings through automated Australian Taxation Office Single Touch Payroll (STP) data matching rather than manual documentary pre-approval."
  *(Modelled central employer touchpoints fall from {{r:inputs.assumptions.lmt_touchpoints_before.central|num}} to {{r:inputs.assumptions.lmt_touchpoints_after.central|num}} per nomination.)*

## Schedule 2 — Wage-Tier Skilled Rebalance & Actuarial Parent Fiscal Contribution
*(Amends sections 31, 45 and 140ZM of the Migration Act 1958 and the Migration Regulations 1994)*

- **Item 1 — section 31 (Classes of visas):**
Insert:
  "subsection 31(3A): Regulations prescribing criteria for skilled visa classes must establish a top skilled wage tier (at least {{p:tier1_wage_threshold_awote_multiple|x2}} AWOTE) and a core skilled wage tier (at least {{p:core_wage_threshold_awote_multiple|x2}} AWOTE), while leaving the Humanitarian program floor unchanged."
- **Item 2 — section 45 (Application for visa):**
Insert:
  "subsection 45(2A): A valid application for a contributory parent visa must be accompanied by an upfront actuarial health and aged-care fiscal contribution of {{p:parent_fiscal_contribution_aud|aud0}} for each contributory parent visa grant."
- **Item 3 — section 140ZM (Nomination training contribution charge):**
  Retain existing SAF charge accounting strictly on Ledger A without double-counting as a Ledger B output gain.

## Schedule 3 — Formulaic Housing-Capacity Trigger (New Section 85A)
*(Inserts section 85A after section 85 of the Migration Act 1958)*

- **Item 1 — new section 85A (Housing-capacity trigger):**
Insert:
  "section 85A(1) Housing-capacity trigger: Where published ABS net overseas migration over the latest {{p:capacity_trigger_window_quarters|int}} quarters exceeds published ABS net dwelling completions capacity (modelled central capacity {{r:inputs.assumptions.dwelling_capacity_nom.central|int}} per year), non-skilled temporary visa grants are throttled by statutory formula to remove the excess while leaving skilled, family, parent and humanitarian grants unthrottled."
- **Item 2 — commencement coordination:**
  Inserted as new section 85A after section 85 to avoid textual collision with C2026A00110 Schedule 1 Part 1.
