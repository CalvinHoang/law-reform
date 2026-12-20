# Exposure Draft — Migration Amendment (Productivity & Housing Capacity) Bill 2027

> **Statutory base:** *Migration Act 1958* (Cth) (C2026C00522) and *Migration Regulations 1994* (Cth) (F2026C01333).
> **Collision coordination:** Drafted with explicit commencement coordination for the uncommenced *Administrative and Judicial Review Legislation Amendment Act 2026* (C2026A00110, Schedule 1 Part 1 touching section 85); the housing-capacity trigger is inserted as new **section 85A** rather than amending section 85 directly.
> **Figures:** every amount, threshold and rate below is filled from `packages/migration/results.json`; policy parameters come from the package config (`policy()`), through the same file.

### Section 1 — Short title

This Act is the *Migration Amendment (Productivity & Housing Capacity) Act 2027*.

### Section 2 — Commencement

This Act commences on {{p:commencement_date|date}}. If it receives the Royal Assent after that day, it commences at the start of the first financial year that begins after the Royal Assent.

### Section 3 — Schedules

Legislation that is specified in a Schedule to this Act is amended or repealed as set out in the applicable items in the Schedule concerned.

## Schedule 1 — Top-Tier Labour Market Testing Exemption & Automated STP Verification
*(Amends sections 140E, 140GB and 140GBA of the Migration Act 1958)*

- **Item 1 — section 140GBA (Labour market testing—condition):** Insert subsection 140GBA(1A) exempting an employer nomination from labour market testing where the guaranteed annual earnings equal or exceed {{p:tier1_wage_threshold_awote_multiple|x2}} ABS Average Weekly Ordinary Time Earnings (AWOTE). The dollar threshold is indexed each year by the ratio of the latest AWOTE to the previous year's AWOTE and rounded to the nearest {{p:wage_threshold_rounding_aud|aud0}}.
- **Item 2 — sections 140E and 140GB (Sponsor and nomination approval):** Replace manual documentary pre-approval for top-tier nominations with notify-and-verify wage confirmation via ATO Single Touch Payroll (STP). The package models employer touchpoints per nomination falling from {{r:inputs.assumptions.lmt_touchpoints_before.central|num}} to {{r:inputs.assumptions.lmt_touchpoints_after.central|num}} (central assumptions).

## Schedule 2 — Wage-Tier Skilled Rebalance & Actuarial Parent Fiscal Contribution
*(Amends sections 31, 45 and 140ZM of the Migration Act 1958 and the Migration Regulations 1994)*

- **Item 1 — section 31 (Classes of visas):** Establish a statutory top skilled wage tier (at least {{p:tier1_wage_threshold_awote_multiple|x2}} AWOTE) and a core skilled wage tier (at least {{p:core_wage_threshold_awote_multiple|x2}} AWOTE), holding the Humanitarian program floor unchanged.
- **Item 2 — section 45 (Application for visa):** Prescribe an upfront actuarial health and aged-care fiscal contribution of {{p:parent_fiscal_contribution_aud|aud0}} for each contributory parent visa grant.
- **Item 3 — section 140ZM (Nomination training contribution charge):** Retain existing SAF charge accounting strictly on Ledger A without double-counting as a Ledger B output gain.

## Schedule 3 — Formulaic Housing-Capacity Trigger (New Section 85A)
*(Inserts section 85A after section 85 of the Migration Act 1958)*

- **Item 1 — new section 85A (Housing-capacity trigger):** Where ABS net overseas migration over the latest {{p:capacity_trigger_window_quarters|int}} quarters exceeds published ABS net dwelling completions capacity (modelled central capacity {{r:inputs.assumptions.dwelling_capacity_nom.central|int}} a year), non-skilled temporary visa grants (students, working holiday makers and other non-skilled temporary streams) are throttled by formula to remove the excess. Skilled, family, parent and humanitarian grants are not throttled, so a larger skilled intake under Schedule 2 is offset by fewer non-skilled temporary grants while the trigger binds.
- **Item 2 — commencement coordination:** Inserted as new section 85A after section 85 to avoid textual collision with C2026A00110 Schedule 1 Part 1.
