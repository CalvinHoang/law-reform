# Exposure Draft — Migration Amendment (Productivity & Housing Capacity) Bill 2027

> **Statutory base:** *Migration Act 1958* (Cth) (`C2026C00522`) and *Migration Regulations 1994* (Cth) (`F2026C01333`).
> **Collision coordination:** Drafted with explicit commencement coordination for the uncommenced *Administrative and Judicial Review Legislation Amendment Act 2026* (`C2026A00110`, Schedule 1 Part 1 touching section 85); the housing-capacity trigger is inserted as new **section 85A** rather than amending section 85 directly.

## Schedule 1 — Tier-1 Labour Market Testing Exemption & Automated STP Verification
*(Amends sections 140E, 140GB, 140GBA of the Migration Act 1958)*

1. **Section 140GBA (Labour market testing—condition):** Insert subsection `140GBA(1A)` exempting an employer nomination from Labour Market Testing where the guaranteed annual earnings equal or exceed `1.25x` ABS Average Weekly Ordinary Time Earnings (AWOTE), indexed annually by formula `T_t = round_100(T_{t-1} * AWOTE_t / AWOTE_{t-1})`.
2. **Sections 140E and 140GB (Sponsor and nomination approval):** Replace manual documentary pre-approval for Tier-1 nominations with notify-and-verify wage confirmation via ATO Single Touch Payroll (STP), reducing employer state touchpoints from 5 to 1.5 per nomination (`packages/migration/results.json`).

## Schedule 2 — Wage-Tier Skilled Rebalance & Actuarial Parent Fiscal Contribution
*(Amends sections 31, 45, 140ZM of the Migration Act 1958 and Migration Regulations 1994)*

1. **Section 31 (Classes of visas):** Establish statutory Tier-1 (`>= 1.25x AWOTE`) and Core (`>= 1.0x AWOTE`) wage-tier skilled visa streams while holding the Humanitarian program floor unchanged.
2. **Section 45 (Application for visa):** Prescribe an upfront actuarial health and aged-care fiscal contribution for contributory parent-visa grants (`$85,000` central, `$60,000–$110,000` modelled range in `packages/migration/results.json`).
3. **Section 140ZM (Nomination training contribution charge):** Retain existing SAF charge accounting strictly on Ledger A without double-counting as a Ledger B output gain.

## Schedule 3 — Formulaic Housing-Capacity Trigger (New Section 85A)
*(Inserts section 85A after section 85 of the Migration Act 1958)*

1. **New section 85A (Housing-capacity trigger):** Where rolling 4-quarter ABS Net Overseas Migration exceeds published ABS net dwelling completions capacity (central `225,000/yr`), non-humanitarian temporary visa grants are automatically throttled by formula to eliminate excess metro housing congestion.
2. **Commencement coordination:** Inserted as new section 85A after section 85 to avoid textual collision with `C2026A00110` Schedule 1 Part 1 (lines 102–103).
