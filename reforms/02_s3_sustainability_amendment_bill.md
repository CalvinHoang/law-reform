# Exposure Draft Bill: *National Disability Insurance Scheme Amendment (Sustainability and Net Fiscal Cost) Bill 2027*

> **Drafting Baseline:** *National Disability Insurance Scheme Act 2013* (Cth), Compilation No. 30 (`C2026C00517`, SHA-256 `f1d523183ad4...`, [`sources/extracted/ndis_act_2013_c30.txt`](../sources/extracted/ndis_act_2013_c30.txt)), reconciled against uncommenced 2027–2028 schedules of the *National Disability Insurance Scheme Amendment (Securing the NDIS for Future Generations) Act 2026* (`C2026A00066`, SHA-256 `4a8003d78c5d...`, [`data/bill_collision_audit.json`](../data/bill_collision_audit.json)).  
> **Illustrative Parametric Fiscal Range:** See [`reforms/scenario_matrix.md`](scenario_matrix.md) and [`reforms/package/05_explanatory_memorandum.md`](package/05_explanatory_memorandum.md) (parametric scenario estimates based on FY 2025–26 NDIA aggregate spend buckets and stated assumptions; formal Budget costing requires PBO/Scheme Actuary microdata).  
> **Modularity Note:** Schedules 1 to 5 are drafted as modular reform blocks that Parliament may enact together or independently.

---

## Preliminary Clauses (Commonwealth Bill Format)

```text
A Bill for an Act to amend the National Disability Insurance Scheme Act 2013, and for
related purposes

The Parliament of Australia enacts:

1  Short title
This Act is the National Disability Insurance Scheme Amendment (Sustainability and Net
Fiscal Cost) Act 2027.

2  Commencement
(1) Each provision of this Act specified in column 1 of the table commences, or is
    taken to have commenced, in accordance with column 2 of the table. Any other
    statement in column 2 has effect according to its terms.

    Commencement information
    Column 1 (Provisions)                          | Column 2 (Commencement)                 | Column 3 (Date/Details)
    -----------------------------------------------+-----------------------------------------+------------------------
    1. Sections 1 to 4 and anything in this Act    | The day this Act receives the Royal     |
       not elsewhere covered by this table         | Assent.                                 |
    2. Schedule 4 and Schedule 2 (Items 11, 13-15) | 1 July 2027.                            | 1 July 2027
    3. Schedule 2 (Items 7-10, 12), Schedule 3     | 1 January 2028.                         | 1 January 2028
       and Schedule 5                              |                                         |
    4. Schedule 1                                  | A single day to be fixed by             |
                                                   | Proclamation (not earlier than 1 July   |
                                                   | 2028 and following certification under  |
                                                   | an intergovernmental agreement for      |
                                                   | Foundational Supports).                 |
    5. Schedule 6                                  | The day this Act receives the Royal     |
                                                   | Assent.                                 |

    Note: This table relates only to the provisions of this Act as originally enacted.
          It will not be amended to deal with any later amendments of this Act.
(2) Any information in column 3 of the table is not part of this Act. Information may
    be inserted in this column, or information in it may be edited, in any published
    version of this Act.

3  Schedules
Legislation that is specified in a Schedule to this Act is amended or repealed as set
out in the applicable items in the Schedule concerned, and any other item in a Schedule
to this Act has effect according to its terms.

4  Review of amendments and quarterly monitoring
(1) Within 30 days after the end of each quarter following commencement of Schedule 2,
    the Agency must publish a monitoring dashboard reporting:
      (a) public hospital delayed-discharge and bed-block rates for NDIS cohorts;
      (b) provider availability in regional and remote thin markets (MMM 4-7);
      (c) intake wait times and geographic coverage of state Foundational Supports; and
      (d) functional outcomes for participants exiting section 25 early intervention.
(2) The Minister must cause an independent review to be conducted of the operation of
    the amendments made by this Act 24 months after the commencement of Schedule 1.
(3) The persons conducting the review must be independent of the Agency and of the
    Department, and must consider:
      (a) access to the NDIS and interaction with Foundational Supports;
      (b) participant outcomes, including continuity and safety of supports;
      (c) review and appeal rights under the National Disability Insurance Scheme Act 2013;
      (d) viability and sustainability of the provider market and thin markets.
(4) The Minister must cause a copy of the written report of the review to be tabled in
    each House of the Parliament within 15 sitting days of that House after receiving it.
```

---

## 0. Future-Law Collision Reconciliation (`C2026A00066` 2027–2028 Schedules)

| Uncommenced `C2026A00066` Provision | Commences | Sections Touched | Reconciliation in This Bill |
| :--- | :--- | :--- | :--- |
| **Sch 1, Pt 5** (Plan renewal) | 1 Feb 2027 | `s 34A` | Amends `s 34A(1)` after 1 Feb 2027 commencement. |
| **Sch 1, Pt 6** (Reasonable & necessary) | 1 Feb 2027 | `s 32K(6)`, `s 33(2EA)`, `s 34(1)(g)`, `s 34(1A)–(1K)` | Inserts **`s 34(1)(h)`** and **`s 34(1L)`** after `34(1)(g)` and `34(1A)–(1K)`; anchors `s 32HA` to `s 33(2EA)(c)`. |
| **Sch 1, Pts 8–9** (Permanence & Alternative Supports) | 1 Jan 2028 | `s 24(5)–(6)`, `s 25(1B)–(1C)`, `ss 25A, 25B`, `s 30(1)(c)` | Uses **`s 25B(4)`** (*declared alternative supports*) for Foundational Supports; inserts early-intervention expiry at **`s 25(3)–(4)`**. |
| **Sch 2, Pt 6** (Registered plan managers) | Proclamation | `ss 73E(2A)–(2B), 73EA–73EB` | Preserves `s 73EA` deeds for complex-needs plan managers under `s 43(1B)`. |
| **Sch 3, Pt 5** (Debt recovery) | 21 Feb 2027 | `ss 32E, 32H, 32K, 32L, 182` | Inserts new subsections (`s 32EA`, `s 32HA`, `s 32K(3F)`, `s 32L(6)(aa)`) without disturbing `Sch 3 Pt 5`. |

---

## Schedule 1—Access Criteria, Time-Limited Early Intervention and Alternative Supports

*National Disability Insurance Scheme Act 2013*  
*(Baseline anchors: `C2026C00517` lines 1047–1084, 1114, 1133; `C2026A00066` lines 717–754.)*

```text
1  Paragraph 24(1)(c)
Omit "substantially reduced functional capacity in relation to one or more of the
following activities (considering each activity as a whole):",
substitute:
"severe or profound reduction in functional capacity, verified by an independent
standardised functional assessment, in relation to:
  (A) self-care or mobility; or
  (B) at least two of the following activities (considering each activity as a whole),
      resulting in a substantial ongoing need for daily personal assistance:".

2  Subparagraph 25(1)(a)(iii)
Repeal the subparagraph.

3  Subsection 25(2)
Repeal the subsection.

4  At the end of section 25 (after subsection 25(1C) as inserted by C2026A00066 Sch 1 Pt 8)
Add:
  "(3) Early intervention funding for a person who becomes a participant solely by
       meeting the early intervention requirements under this section is subject to a
       tapered, capped lifetime Early Intervention Budget prescribed by the National
       Disability Insurance Scheme rules (varying by age band and functional tier)
       that steps down progressively into block-funded Foundational Supports.
   (4) Upon exhaustion of a participant's tapered Early Intervention Budget, the CEO
       must conduct an independent functional reassessment under section 24. Unless the
       CEO decides that the person meets the disability requirements in section 24, the
       CEO must give written notice to the person and the person ceases to be a
       participant."

5  Subsection 25B(4) (as inserted by C2026A00066 Sch 1 Pt 9)
After "alternative support for the impairment", insert "(including a block-funded
Foundational Support funded under an intergovernmental agreement with a host
jurisdiction)".

6  After paragraph 29(1)(c)
Insert:
  "(ca) the person's tapered Early Intervention Budget under subsection 25(3) is
        exhausted and the CEO has not decided under subsection 25(4) that the person
        meets the disability requirements in section 24; or".
```

---

## Schedule 2—Means-Testing, New and Old Framework Scope Parity, Outcome Gates and Fiscal Sustainability Review Trigger

*National Disability Insurance Scheme Act 2013*  
*(Baseline anchors: `C2026C00517` lines 1362–1387, 1450–1540, 1631–1678; `C2026A00066` lines 518–572.)*

```text
7  Section 9
Insert:
  "assessable household income has the meaning given by the National Disability
   Insurance Scheme rules, aligned with adjusted taxable income under Schedule 3 to
   the A New Tax System (Family Assistance) Act 1999.
   net non-principal-residence assets has the meaning given by the National Disability
   Insurance Scheme rules, aligned with Part 3.12 of the Social Security Act 1991
   (excluding the participant's principal home)."

8  After section 32E
Insert:
  "32EA  Household means and asset co-payment for reasonable and necessary budgets
   (1) Subject to subsection (2), a participant's total funding amount under a new
       framework plan (section 32K) or old framework plan (section 33) is subject to
       an annual means-tested co-payment reduction worked out in accordance with the
       National Disability Insurance Scheme rules where assessable household income
       or net non-principal-residence assets exceed the Means-Test Threshold.
   (2) No co-payment reduction applies to:
       (a) a participant who receives the Disability Support Pension, Age Pension,
           or whose assessable household income is below 150% of national median
           equivalised household income; or
       (b) Specialist Disability Accommodation or Assistive Technology required for
           immediate physical safety.
   (3) Above the Means-Test Threshold, the NDIS funding proportion tapers progressively
       up to a maximum co-payment of 50% of non-catastrophic supports for households
       above 300% of median income or $2.5 million in net non-principal-residence assets."

9  After subsection 32K(3E)
Insert:
  "(3F) A method specified in National Disability Insurance Scheme rules made for the
        purposes of subsection (1) must give effect to:
        (a) the Casemix Needs-Tier Benchmark Budget under section 32HA;
        (b) the household means and asset co-payment under section 32EA; and
        (c) the prospective bundled annual therapy and community access dollar
            allowances prescribed for paragraph 34(1)(b) and subsection 34(1L)."

10  After paragraph 32L(6)(a)
Insert:
  "(aa) record the participant's verified functional severity band and casemix needs-tier
        classification for the purposes of section 32HA; and".

11  Paragraphs 34(1)(a) and (b)
Repeal the paragraphs, substitute:
  "(a) the support is directly required to maintain the participant's essential
       personal care, physical safety, mobility, or functional communication;
   (b) where the support is a capacity building or allied health therapy support,
       the support is funded within a prospective bundled annual therapy allowance
       prescribed by the National Disability Insurance Scheme rules for the
       participant's functional tier, subject to independent sample outcome audits
       conducted by the Agency;".

12  After paragraph 34(1)(g) (as inserted by C2026A00066 Sch 1 Pt 6)
Insert:
  "; and (h) any applicable household means-tested co-payment reduction under
             section 32EA has been applied."

13  After subsection 34(1K) (as inserted by C2026A00066 Sch 1 Pt 6)
Insert:
  "(1L) For the purposes of subsection (1), funding for social, economic and community
        participation (excluding Supports in Employment) is capped at the prospective
        annual community access dollar allowance prescribed by the National Disability
        Insurance Scheme rules for the participant's functional tier, which the
        participant may allocate flexibly across 1:1, group, or mainstream community
        supports."

14  Subsection 34A(1)
Omit "old framework plans", substitute "participants' plans (whether new framework
plans or old framework plans)".

15  After section 34A
Insert:
  "34AA  Fiscal Sustainability Benchmark and Parliamentary Remediation Trigger
   (1) For each financial year commencing on or after 1 July 2027, the Scheme Actuary
       must assess in each quarterly financial sustainability report whether projected
       annual nominal Scheme payment growth exceeds the Fiscal Sustainability Benchmark
       worked out by the following weighted-basket formula:
         (Labour Share x Modern Award Wage Index)
         + ((1 - Labour Share) x CPI)
         + Australian Population Growth
       where Labour Share is the proportion of total Scheme payments attributable to
       direct human-labour supports as published in the latest Annual Financial
       Sustainability Report.
   (2) If the Scheme Actuary reports that projected annual Scheme payments exceed the
       Fiscal Sustainability Benchmark by more than 2 percentage points, the Minister
       must, within 30 sitting days:
       (a) table a Financial Sustainability Remediation Statement in each House of the
           Parliament explaining the drivers of the variance; and
       (b) consider whether to make a prospective determination under section 34A or
           section 45C, or introduce amending legislation, to restore sustainability.
   (3) To avoid doubt, nothing in this section operates as an aggregate funding cap
       limiting an individual participant's statutory entitlement under section 32E,
       section 34, or on review under section 103."
```

---

## Schedule 3—Casemix Needs-Tier Budgets, Commissioned SIL and SDA/SIL Structural Separation

*National Disability Insurance Scheme Act 2013*  
*(Baseline anchors: `C2026C00517` lines 1373–1387, 1435, 1636; `C2026A00066` lines 510–516.)*

```text
16  After section 32H
Insert:
  "32HA  Casemix Needs-Tier Benchmark Budgets and Commissioned SIL Safeguards
   (1) In determining a reasonable and necessary budget under section 32K (or a
       statement of participant supports under section 33) for Supported Independent
       Living (SIL) or High Core Supports (exceeding $150,000 per annum), the CEO
       must fund the participant according to a risk-adjusted prospective Casemix
       Needs-Tier Benchmark Budget prescribed by the National Disability Insurance
       Scheme rules (indexed annually by an RPI-X efficiency factor).
   (2) Within a participant's Casemix Needs-Tier Benchmark Budget, the participant
       and provider may flexibly choose the optimal safe mix of shared living, host-
       family or home-share models, direct staffing, and assistive technology without
       prescriptive statutory input ratios.
   (3) Commissioned SIL Contracting, Minimal Safety Floor and Structural Separation:
       Any commissioned SIL contract entered into by the Agency must:
       (a) be priced at or below the applicable Casemix Needs-Tier Benchmark Budget;
       (b) enforce minimal, non-gameable safety and outcome floors monitored by the
           NDIS Quality and Safeguards Commission (including maximum overnight physical
           response times, serious-incident and unplanned-hospitalisation rate triggers,
           and independent resident choice audits);
       (c) cap maximum residents per dwelling in alignment with Specialist Disability
           Accommodation (SDA) design standards; and
       (d) require legal and operational separation between the registered SDA housing
           provider and the SIL support provider so a participant may change support
           providers without losing housing tenure.
   (4) Privacy Safeguard for Assistive Monitoring:
       Where a participant elects assistive overnight monitoring within their budget,
       it must use non-visual, privacy-preserving telemetry and must not involve
       continuous video or audio recording in bedrooms, bathrooms, or private spaces.
   (5) Priority Capital Substitution Rule:
       The CEO must approve capital funding for Assistive Technology, home automation,
       or environmental modifications as a stated support under subsection 32E(3) where
       the Agency's cost model demonstrates that the capital outlay reduces recurring
       hourly disability support worker expenditure by at least 2.0 times the capital
       cost within 24 months."
```

---

## Schedule 4—Digital Direct-Pay and Section 45C Pricing Guardrails

*National Disability Insurance Scheme Act 2013*  
*(Baseline anchors: `C2026C00517` lines 1479, 1490, 1680, 1814–1882, 2010–2054, 2627; `C2026A00066` lines 1497–1515.)*

```text
17  Paragraph 43(1)(b)
After "registered plan management provider", insert "(only if the participant meets
the complex-support criteria under subsection (1B))".

18  After subsection 43(1)
Insert:
  "(1A) From 1 July 2027, standard plans must default to Agency Digital Direct-Pay
        (real-time automated invoice clearing with automated section 45C price-cap
        verification under section 59C(1)(d)), at zero intermediary fee to the
        participant's budget.
   (1B) Separately funded Plan Management (subject to deed-of-arrangement integrity
        requirements under section 73EA) or Support Coordination may be included in a
        plan only where the participant has severe cognitive, psychosocial, or complex
        multi-system needs and lacks an informal nominee."

19  After subsection 45C(1)
Insert:
  "(1A) For each support or class of supports for which a maximum amount is determined
        under subsection (1), the Agency must publish, alongside the maximum amount in
        the relevant pricing document, the trailing 12-month regional median price paid
        under the Scheme (the Market Reference Price) where sufficient transaction data
        exists.
   (1B) Where a participant acquires a flexibly funded support from a registered NDIS
        provider (or a provider that has passed an independent quality and outcome
        audit conducted by the Commission) at a price below the applicable Market
        Reference Price, 50% of the realised unit-price saving may roll over within
        the participant's flexible budget for approved assistive technology or core
        supports in accordance with the National Disability Insurance Scheme rules."

19A  After subsection 45C(2)
Insert:
  "(2A) Although a determination under subsection (1) does not cap the amount payable
        for self-managed funding under subsection (2), an NDIS provider who proposes to
        charge a self-managed participant more than the applicable maximum amount
        determined under subsection (1) for an NDIS support must, before providing the
        support, give the participant a written price-disclosure notice stating:
        (a) the applicable maximum amount under subsection (1);
        (b) the Market Reference Price published under subsection (1A); and
        (c) the dollar and percentage premium above the maximum amount.
   (2B) A failure by an NDIS provider to comply with subsection (2A) is taken to be a
        contravention of the NDIS Code of Conduct for the purposes of section 73V."

19B  After subsection 45C(9)
Insert:
  "(9A) Where a determination under subsection (1) makes different provision under
        subparagraph (9)(b)(ii) between registered NDIS providers and unregistered NDIS
        providers for a support delivered primarily by disability support workers:
        (a) the maximum amount for an unregistered NDIS provider must not be set below
            the Award Direct Cost Floor for the relevant shift and classification; and
        (b) the percentage differential between registered and unregistered maximum
            amounts must not exceed the Agency's published estimate of incremental
            registration, audit, and NDIS Commission compliance costs per billable hour.
   (9B) In subsection (9A), Award Direct Cost Floor means the sum of:
        (a) the applicable minimum hourly base rate (including shift, weekend, public
            holiday, or casual loading) under the relevant modern award made under the
            Fair Work Act 2009;
        (b) statutory superannuation, leave accruals, and award allowances; and
        (c) a minimum non-discretionary statutory on-cost loading (comprising workers'
            compensation insurance, public liability insurance, and payroll tax where
            applicable) as published in the Agency's cost model."

19C  Subsection 45C(11)
Omit "with or without modification, any matter contained in an instrument or other
writing as in force or existing from time to time.",
substitute:
"with or without modification, any matter contained in an instrument or other writing
as in force or existing from time to time, subject to subsection (11A)."

19D  After subsection 45C(11)
Insert:
  "(11A) An amendment to an instrument or other writing incorporated under
         subsection (11) does not have effect for the purposes of this section to the
         extent that it:
         (a) reduces the maximum amount (or alters a method so as to reduce the maximum
             amount) for an NDIS support or class of NDIS supports by more than 2% in
             any 12-month period; or
         (b) introduces or widens a differential maximum amount under
             subparagraph (9)(b)(ii) between registered and unregistered NDIS providers
             by more than 2 percentage points;
         unless the Minister varies the determination under subsection (1) by
         disallowable legislative instrument to adopt the amendment."

19E  Paragraph 45C(14)(a)
After "value for money", insert "(including compliance with applicable modern awards
under the Fair Work Act 2009 and the Award Direct Cost Floor under subsection (9A))".

19F  Subsection 45C(16B)
After "makes", insert "or varies". At the end of subsection 45C(16B), add:
"If the determination or variation reduces any maximum amount or introduces a
differential maximum amount under subparagraph (9)(b)(ii), the tabled advice must
include the Agency's itemised cost-model build-up and modern award wage benchmark."

19G  Subsections 32KA(1), 32KB(1) and 34B(1)
After "under section 45C", insert "(including by an upward wage-indexation update to
an incorporated document under subsection 45C(11))".
```

---

## Schedule 5—Administrative Review, Consequential Amendments and Intergovernmental Funding Authority

*National Disability Insurance Scheme Act 2013*

```text
20  Subsection 99(1) (table)
Insert the following table items:
  Item 3B | a decision that a person's tapered Early Intervention Budget is exhausted
            without meeting section 24 | subsection 25(4) | CEO
  Item 4B | a decision determining a household means and asset co-payment reduction |
            section 32EA | CEO
  Item 4C | a decision classifying a participant's Casemix Needs-Tier Benchmark Budget
            (or refusing tier reclassification) | subsection 32HA(1) | CEO
  Item 4D | a decision refusing separately funded plan management or support
            coordination | subsection 43(1B) | CEO

21  At the end of section 103
Add:
  "(2) In reviewing a decision covered by table item 4B or 4C of subsection 99(1),
       the Administrative Review Tribunal must apply the objective Means-Test
       Threshold prescribed for section 32EA and the standardised casemix assessment
       criteria prescribed for subsection 32HA(1)."

22  Subsection 209(8) (table item 1, column headed "Description")
Omit "(cha) subsection 32K(1); (ci) subsection 32L(2), paragraphs 32L(4)(b) and (c)
and subsections 32L(6) and (7A);" and "(eab) paragraph 43(2C)(c) and
subsection 43(2D);", and insert those provisions into table item 3 (Category C rules).
```

*Taxation Administration Act 1953*

```text
23  Schedule 1, subsection 355-65(8) (table)
Add at the end of the table [ITEM NUMBER TO BE CONFIRMED AGAINST CURRENT COMPILATION]:
  Column 1 (Entity): The Chief Executive Officer of the National Disability Insurance
  Agency (see subsection 117(1) of the National Disability Insurance Scheme Act 2013).
  Column 2 (Purpose): Administering household means and asset co-payment verification
  under section 32EA of the National Disability Insurance Scheme Act 2013 (limited to
  confirmation of adjusted taxable income band).
```

*Social Security (Administration) Act 1999*

```text
24  Subsection 202(2)
Insert after paragraph (df) [PARAGRAPH LETTER TO BE CONFIRMED AGAINST CURRENT COMPILATION]:
  "(dg) for the purposes of verifying Disability Support Pension, Age Pension, Carer
        Payment, or assessable asset status for section 32EA of the National Disability
        Insurance Scheme Act 2013; or".
```

*Federal Financial Relations Act 2009*

```text
25  Funding Authority for Foundational Supports Intergovernmental Agreement
[TO BE DRAFTED AS SCHEDULE ITEM TO FEDERAL FINANCIAL RELATIONS ACT 2009 / ANNUAL
APPROPRIATION BILL:]
(1) The Treasurer may, under section 16 of the Federal Financial Relations Act 2009,
    determine financial assistance to a State or Territory for the purpose of a signed
    Federation Funding Agreement Schedule for National Foundational Supports.
(2) The total amount payable under this section in the 2028-29 financial year must not
    exceed $6,500,000,000 (indexed in each subsequent financial year by CPI plus
    Australian population growth), debited to the COAG Reform Fund / Consolidated
    Revenue Fund under a fixed statutory appropriation ceiling.
    Note: This section provides Commonwealth funding authority only; substantive
          delivery obligations and milestones are governed by a separate executed
          Federation Funding Agreement Schedule with participating States and
          Territories.
```

---

## Schedule 6—Transitional and Savings Provisions

```text
26  Continuity of existing plans on commencement day
(1) A participant's plan in effect immediately before commencement day continues in
    force according to its existing terms until the earlier of:
      (a) the plan's scheduled reassessment date; or
      (b) 18 months after commencement day (the transition window).
(2) No existing participant may have their status revoked under Schedule 1, nor their
    SIL funding transitioned to a Casemix Needs-Tier Benchmark Budget under Schedule 3,
    without:
      (a) at least 90 days' written notice;
      (b) completion of an independent functional and casemix assessment; and
      (c) confirmed handover to a state/territory Foundational Support (where
          applicable) or commissioned SIL placement with separated SDA housing tenure.

27  Preservation of accrued debts and in-flight reviews
(1) Accrued debts due to the Agency under section 182 before commencement day remain
    recoverable as if this Act had not been enacted.
(2) Applications for internal review (section 100) or Administrative Review Tribunal
    review (section 103) lodged before commencement day are determined under the law
    in force on the day the application was lodged.

28  Existing provider service agreements
Where a participant's funding is adjusted under Schedule 2 or 3 during the transition
window, a registered or unregistered provider's existing service agreement is deemed
varied without early-termination penalty upon 30 days' written notice.
```

---

## Constitutional Risk & AGS Pre-Introduction Clearance Note

1. **Unsettled Constitutional Footing (`s 51(xxiiiA)` vs. `s 51(xxix)`):**
   - The *NDIS Act 2013* currently relies heavily on **s 51(xxix)** (*external affairs* / UN CRPD), supplemented by **s 51(xxiiiA)** (*invalid pensions / pharmaceutical, sickness & hospital benefits*), **s 51(xx)** (*trading corporations*), and **s 96** (*tied state grants*).
   - Because Schedule 1 and Schedule 2 narrow statutory alignment with broad CRPD participation rights, reliance on `s 51(xxix)` weakens. Whether individualised disability *service* funding (as distinct from cash invalid pensions) can rest independently on `s 51(xxiiiA)`—and whether `s 32HA` commissioned SIL conditions or `s 45C` caps engage the *civil conscription* prohibition in `s 51(xxiiiA)`—is **unsettled constitutional law** requiring formal Solicitor-General / AGS clearance before introduction.
2. **Administrative Law (`s 103(2)`):**
   - Removing `s 34AA` from `s 103(2)` resolves the demand-driven entitlement incoherence; AGS clearance is still required to confirm that binding the ART to prescribed objective clinical/means-test criteria under `s 103(2)` operates cleanly within Chapter III and *Administrative Review Tribunal Act 2024* principles.
