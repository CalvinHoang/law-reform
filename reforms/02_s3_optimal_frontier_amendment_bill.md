# Hardened Draft Bill: *National Disability Insurance Scheme Amendment (Optimal Sustainability and Net Taxpayer Cost) Bill 2027* (Scenario `S3`)

> **Fiscal Outcome Range (Verified in [`scripts/scenario_model.py`](../scripts/scenario_model.py) & [`reforms/scenario_matrix.md`](scenario_matrix.md)):**
> - **Realistic Stress-Tested Steady State (`S3-Realistic` — accounting for ART exception creep, partial dilution & higher state swap):** NDIS **\$51.48B → \$23.57B/yr** (**2.2× cut**); Net Taxpayer Cost **\$51.48B → \$27.55B/yr** (**-46.5% / 1.9× net cut**; 10-yr net spend **\$801B → \$346B**, saving **~\$455B**).
> - **Theoretical Un-Diluted Ceiling (`S3-Ceiling`):** NDIS **\$51.48B → \$13.48B/yr** (**3.8× cut**); Net Taxpayer Cost **\$51.48B → \$17.09B/yr** (**-66.8% / 3.0× net cut**; 10-yr net spend **\$801B → \$207B**, saving **~\$594B**).
>
> **Principal Act Baseline:** *National Disability Insurance Scheme Act 2013* (Cth), Compilation No. 30 (`C2026C00517`, SHA-256 `f1d523183ad4...`, [`sources/extracted/ndis_act_2013_c30.txt`](../sources/extracted/ndis_act_2013_c30.txt)).  
> **Future-Law Collision Audit:** Deterministically reconciled against all uncommenced 2027–2028 schedules of *Securing the NDIS for Future Generations Act 2026* (`C2026A00066`, SHA-256 `4a8003d78c5d...`, [`data/bill_collision_audit.json`](../data/bill_collision_audit.json)).

---

## Preliminary Clauses (OPC Commonwealth Bill Format, Matched to `C2026A00066`)

```text
A Bill for an Act to amend the National Disability Insurance Scheme Act 2013, and for
related purposes

The Parliament of Australia enacts:

1  Short title
This Act is the National Disability Insurance Scheme Amendment (Optimal Sustainability
and Net Taxpayer Cost) Act 2027.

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
                                                   | the s 96 Foundational Supports Compact).|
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

Every item in this Bill is numbered and sequenced to commence **after** or **harmoniously with** uncommenced provisions of `C2026A00066`:

| Uncommenced `C2026A00066` Provision | Commences | Sections Touched | How This Bill Avoids Collision |
| :--- | :--- | :--- | :--- |
| **Sch 1, Pt 5** (Plan renewal) | 1 Feb 2027 | `s 34A` | Bill amends `s 34A(1)` after 1 Feb 2027 commencement. |
| **Sch 1, Pt 6** (Reasonable & necessary) | 1 Feb 2027 | `s 32K(6)`, `s 33(2EA)`, `s 34(1)(g)`, `s 34(1A)–(1K)` | Bill inserts **`s 34(1)(h)`** and **`s 34(1L)`** (zero collision with `34(1)(g)` or `34(1A)–(1K)`), and builds `s 32HA` directly on `s 33(2EA)(c)` (*maximum worker-to-participant ratio*). |
| **Sch 1, Pts 8–9** (Permanence & Alternative Supports) | 1 Jan 2028 | `s 24(5)–(6)`, `s 25(1B)–(1C)`, `ss 25A, 25B`, `s 30(1)(c)` | Bill leverages **`s 25B(4)`** (*declared alternative supports*) for Foundational Supports instead of duplicating `s 24(1)(f)`, and inserts early-intervention expiry at **`s 25(3)–(4)`** (zero collision with `25(1B)–(1C)`). |
| **Sch 2, Pt 6** (Registered plan managers) | Proclamation | `ss 73E(2A)–(2B), 73EA–73EB` | Bill preserves `s 73EA` integrity deeds for the remaining complex-needs plan managers permitted under `s 43(1B)`. |
| **Sch 3, Pt 5** (Debt recovery) | 21 Feb 2027 | `ss 32E, 32H, 32K, 32L, 182` | Bill inserts new subsections (`s 32EA`, `s 32HA`, `s 32K(3F)`, `s 32L(6)(aa)`) that do not disturb `Sch 3 Pt 5` debt-recovery hooks. |

---

## Schedule 1—Access Criteria, Time-Limited Early Intervention & Alternative Supports

**Verified Anchors:** `C2026C00517` lines 1047–1084 (`ss 24–25`), line 1114 (`s 29`), line 1133 (`s 30`); `C2026A00066` lines 717–754 (`s 25B`).

```text
Item 1 — Paragraph 24(1)(c) (C2026C00517, lines 1051–1057)
Omit "substantially reduced functional capacity in relation to one or more of the
following activities (considering each activity as a whole):",
substitute:
"severe or profound reduction in functional capacity, verified by an independent
standardised functional assessment, in relation to:
  (A) self-care or mobility; or
  (B) at least two of the following activities (considering each activity as a whole),
      resulting in a substantial ongoing need for daily personal assistance:".

Item 2 — Subparagraph 25(1)(a)(iii) (C2026C00517, line 1071)
Repeal the subparagraph (transitioning non-permanent childhood developmental delay
from individualised NDIS plans to block-funded Foundational Supports declared under
subsection 25B(4)).

Item 3 — Subsection 25(2) (C2026C00517, line 1082)
Repeal the subsection (abolishing automatic diagnosis-list deemed satisfaction).

Item 4 — At the end of section 25 (after s 25(1C) as inserted by C2026A00066 Sch 1 Pt 8)
Add:
  "(3) A person who becomes a participant solely by meeting the early intervention
       requirements under this section ceases to be eligible for early intervention
       funding at the end of 24 months beginning on the day the person's first plan
       takes effect (the early intervention period).
   (4) Before the end of the early intervention period, the CEO must conduct an
       independent functional reassessment under section 24. Unless the CEO decides
       that the person meets the disability requirements in section 24, the CEO must
       give written notice to the person and the person ceases to be a participant at
       the end of the early intervention period."

Item 5 — Subsection 25B(4) (as inserted by C2026A00066 Sch 1 Pt 9, lines 740–743)
After "alternative support for the impairment", insert "(including a block-funded
Foundational Support funded under an intergovernmental agreement with a host
jurisdiction)".

Item 6 — After paragraph 29(1)(c) (C2026C00517, line 1115)
Insert:
  "(ca) the person's early intervention period ends under subsection 25(4) and the
        CEO has not decided that the person meets the disability requirements in
        section 24; or".
```

---

## Schedule 2—Means-Testing, New & Old Framework Scope Parity, Outcome Gates & Annual Envelope

**Verified Anchors:** `C2026C00517` lines 1362–1387 (`s 32E`), lines 1450–1540 (`ss 32K–32L`), lines 1631–1678 (`ss 34–34A`); `C2026A00066` lines 518–572 (`s 34(1)(g)`, `s 34(1A)–(1K)`).

```text
Item 7 — Section 9 (Definitions)
Insert:
  "assessable household income has the meaning given by the National Disability
   Insurance Scheme rules, aligned with adjusted taxable income under Schedule 3 to
   the A New Tax System (Family Assistance) Act 1999.
   net non-principal-residence assets has the meaning given by the National Disability
   Insurance Scheme rules, aligned with Part 3.12 of the Social Security Act 1991
   (excluding the participant's principal home)."

Item 8 — After section 32E (C2026C00517, after line 1387)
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

Item 9 — After subsection 32K(3E) (C2026C00517, after line 1465 — NEW FRAMEWORK PARITY)
Insert:
  "(3F) A method specified in National Disability Insurance Scheme rules made for the
        purposes of subsection (1) must give effect to:
        (a) the Shared and Technology-Enabled Living Benchmark under section 32HA;
        (b) the household means and asset co-payment under section 32EA;
        (c) the 6-month measurable functional outcome gate and basic community access
            cap equivalent to subsection 34(1L); and
        (d) the Annual Scheme Financial Sustainability Envelope under section 34AA."

Item 10 — After paragraph 32L(6)(a) (C2026C00517, after line 1521 — NEEDS ASSESSMENT PARITY)
Insert:
  "(aa) record the participant's verified functional severity band and suitability for
        shared living and assistive-technology substitution under section 32HA; and".

Item 11 — Paragraphs 34(1)(a) and (b) (C2026C00517, lines 1634–1635 — OLD FRAMEWORK)
Omit paragraphs (a) and (b), substitute:
  "(a) the support is directly required to maintain the participant's essential
       personal care, physical safety, mobility, or functional communication;
   (b) where the support is a capacity building or allied health therapy support,
       the support is time-limited and subject to a 6-month measurable functional
       outcome gate, and cannot be delivered at lower cost through clinically
       equivalent digital, group, or AI-assisted home practice;".

Item 12 — After paragraph 34(1)(g) (as inserted by C2026A00066 Sch 1 Pt 6, line 524)
Insert:
  "; and (h) any applicable household means-tested co-payment reduction under
             section 32EA has been applied."

Item 13 — After subsection 34(1K) (as inserted by C2026A00066 Sch 1 Pt 6, line 571)
Insert:
  "(1L) For the purposes of subsection (1), a support is not a reasonable and
        necessary support to the extent that it consists of general social,
        recreational, or lifestyle companionship exceeding the basic community
        access cap prescribed by the National Disability Insurance Scheme rules."

Item 14 — Subsection 34A(1) (C2026C00517, lines 1643–1647)
Omit "old framework plans", substitute "participants' plans (whether new framework
plans or old framework plans)".

Item 15 — After section 34A (C2026C00517, after line 1678)
Insert:
  "34AA  Annual Scheme Financial Sustainability Envelope
   (1) Total annual NDIS payments in each financial year commencing on or after
       1 July 2027 must be managed within an annual funding envelope whose steady-state
       nominal year-on-year growth does not exceed:
         CPI + Australian Population Growth + Weighted Modern Award Wage Indexation
         (capped at 4.0% nominal per annum once steady-state transition is complete).
   (2) If projected quarterly payments exceed the annual envelope by more than 2%,
       the Minister must table a remedial determination under section 34A or 45C
       within 30 days."
```

---

## Schedule 3—Shared Supported Independent Living (1:3/1:4) & Smart-Home / AT Substitution

**Verified Anchors:** `C2026C00517` lines 1373–1387 (`s 32E(3)`), line 1435 (`s 32H`), line 1636 (`s 34(1)(c)`); `C2026A00066` lines 510–516 (`s 33(2EA)`).

```text
Item 16 — After section 32H (C2026C00517, after line 1449)
Insert:
  "32HA  Value-for-money benchmark for High Core Supports and Supported Independent Living
   (1) In determining a reasonable and necessary budget under section 32K (or a
       statement of participant supports under section 33, including any worker-to-
       participant ratio under paragraph 33(2EA)(c)) for Supported Independent Living
       or High Core Supports (exceeding $150,000 per annum), the CEO must apply the
       Shared and Technology-Enabled Living Benchmark as the default standard.
   (2) Under the Shared and Technology-Enabled Living Benchmark:
       (a) active daytime and evening support funding is benchmarked to a shared
           staffing ratio of 1:3 or 1:4 in congregate or clustered living settings;
       (b) passive overnight sleepover funding ($311.79/night) is substituted by
           ambient fall-detection, vital-sign, and smart-home remote monitoring with
           shared on-call rapid response where clinically safe; and
       (c) 1:1 or 2:1 continuous human staffing may be funded only where an
           independent clinical and behavioural risk panel certifies in writing,
           applying objective risk criteria prescribed by the rules, that shared or
           technology-assisted support poses an unacceptable risk of serious physical
           harm or acute hospitalisation.
   (2A) Privacy Safeguard for Ambient Monitoring:
        Ambient monitoring under paragraph (2)(b) must use non-visual, privacy-
        preserving telemetry (such as fall-detection, bed-exit, or vital-sign sensors)
        and must not involve continuous video or audio recording in bedrooms, bathrooms,
        or private living spaces.
   (3) Priority Capital Substitution Rule:
       The CEO must approve capital funding for Assistive Technology, home
       automation, or environmental modifications as a stated support under
       subsection 32E(3) where the Agency's cost model demonstrates that the capital
       outlay reduces recurring hourly disability support worker expenditure by at
       least 2.0 times the capital cost within 24 months."
```

---

## Schedule 4—Digital Direct-Pay (Intermediary Phase-Out) & `s 45C` Pricing Guardrails

**Verified Anchors:** `C2026C00517` lines 1814–1882 (`s 43`), lines 2010–2054 (`s 45C`), line 2627 (`s 59C(1)(d)`); `C2026A00066` lines 1497–1515 (`ss 73EA–73EB`).

```text
Item 17 — Paragraph 43(1)(b) (C2026C00517, line 1817)
After "registered plan management provider", insert "(only if the participant meets
the complex-support criteria under subsection (1B))".

Item 18 — After subsection 43(1) (C2026C00517, after line 1818)
Insert:
  "(1A) From 1 July 2027, standard plans must default to Agency Digital Direct-Pay
        (real-time automated invoice clearing with automated section 45C price-cap
        verification under section 59C(1)(d)), at zero intermediary fee to the
        participant's budget.
   (1B) Separately funded Plan Management (subject to deed-of-arrangement integrity
        requirements under section 73EA) or Support Coordination may be included in a
        plan only where the participant has severe cognitive, psychosocial, or complex
        multi-system needs and lacks an informal nominee."

Item 19 — Section 45C (incorporating Verified Dossier 01 Redlines 1A–1C)
Amend section 45C as set out in reforms/01_s45c_pricing_reform_dossier.md:
  (a) Insert s 45C(1A): Mandatory publication of trailing 12-month regional median
      Market Reference Prices alongside maximum caps;
  (b) Insert s 45C(2A): Written above-cap price-disclosure notice for self-managed
      invoices;
  (c) Insert ss 45C(9A)–(9B): Statutory Modern-Award Direct Cost Floor;
  (d) Insert s 45C(11A) & amend s 45C(16B) / ss 32KA, 32KB, 34B: Close unchecked
      ambulatory subdelegation for material downward price cuts (>2%).
```

---

## Schedule 5—Administrative Review (`s 99`), External Consequentials & Intergovernmental Alignment (`s 209`)

**Verified Anchors:** `C2026C00517` lines 4467–4555 (`ss 99–100`), lines 6051–6165 (`ss 209–209C`).

```text
Item 20 — Subsection 99(1) (Reviewable decisions table, C2026C00517, lines 4472–4487)
Insert the following table items:
  Item 3B | a decision that a person's early intervention period ends without meeting
            section 24 | subsection 25(4) | CEO
  Item 4B | a decision determining a household means and asset co-payment reduction |
            section 32EA | CEO
  Item 4C | a decision refusing a 1:1 or 2:1 staffing exception under the Shared and
            Technology-Enabled Living Benchmark | paragraph 32HA(2)(c) | CEO
  Item 4D | a decision refusing separately funded plan management or support
            coordination | subsection 43(1B) | CEO

Item 21 — At the end of section 103 (Applications to the Administrative Review Tribunal)
Add:
  "(2) In reviewing a decision covered by table item 4B or 4C of subsection 99(1),
       the Administrative Review Tribunal is bound by the objective Means-Test
       Threshold in section 32EA and the objective clinical risk criteria prescribed
       for paragraph 32HA(2)(c), and may not override the Annual Scheme Financial
       Sustainability Envelope under section 34AA."

Item 22 — Consequential Amendment: Taxation Administration Act 1953 (Cth)
Schedule 1, subsection 355-65(8) (table):
Add a table item authorising a taxation officer to disclose protected information
(adjusted taxable income) to the CEO of the NDIA for the sole purpose of administering
household means-testing under section 32EA of the National Disability Insurance Scheme
Act 2013.

Item 23 — Consequential Amendment: Social Security (Administration) Act 1999 (Cth)
Subsection 202(2):
Insert paragraph authorising disclosure of Disability Support Pension, Age Pension,
and assessable asset status by Services Australia to the CEO of the NDIA for the
purpose of verifying exemptions and asset thresholds under section 32EA.

Item 24 — Subsection 209(8), Table Item 1 (Category A rules, C2026C00517, line 6089)
Move operational budget-methodology and plan-management rule powers (ss 32K(1),
32L(2), 43(2D)) from Table Item 1 (Category A) to Table Item 3 (Category C — majority
host-jurisdiction agreement). Primary access rules (ss 24, 25, 25B, 27) remain
Category A (subject to the Prime Ministerial majority override in s 209C(8)).

Item 25 — National Foundational Supports Tied Grant (Constitution s 96)
Appropriate $3.61B–$6.50B/yr (indexed to CPI + population) from Consolidated Revenue
as tied grants to States and Territories under section 96 of the Constitution to fund
block-funded school developmental-delay support, community psychosocial hubs, and
mainstream community participation for cohorts transitioned under Schedule 1.
```

---

## Schedule 6—Transitional and Savings Provisions (782,013 Existing Plans)

```text
Item 26 — Continuity of existing plans on commencement day
(1) A participant's plan in effect immediately before commencement day continues in
    force according to its existing terms until the earlier of:
      (a) the plan's scheduled reassessment date; or
      (b) 18 months after commencement day (the transition window).
(2) No existing participant may have their status revoked under Schedule 1, nor their
    SIL staffing ratio altered under Schedule 3, without:
      (a) at least 90 days' written notice;
      (b) completion of an independent functional and risk assessment; and
      (c) confirmed handover to a state/territory Foundational Support (where
          applicable) or capital smart-home installation (for SIL transitions).

Item 27 — Preservation of accrued debts and in-flight reviews
(1) Accrued debts due to the Agency under section 182 before commencement day remain
    recoverable as if this Act had not been enacted.
(2) Applications for internal review (section 100) or Administrative Review Tribunal
    review (section 103) lodged before commencement day are determined under the law
    in force on the day the application was lodged.

Item 28 — Existing provider service agreements
Where a participant's funding is adjusted under Schedule 2 or 3 during the transition
window, a registered or unregistered provider's existing service agreement is deemed
varied without early-termination penalty upon 30 days' written notice.
```

---

## Constitutional Head-of-Power & Human Rights Compatibility Check

1. **Constitutional Footing:**
   - Tightening `ss 24` and `34` reduces reliance on the UN CRPD (*external affairs*, **s 51(xxix)**), so the Bill anchors squarely on **s 51(xxiiiA)** (*invalid pensions / sickness & hospital benefits*), **s 51(xx)** (*trading corporations* — regulating corporate NDIS providers under `s 45C`), and **s 96** (*tied financial assistance to States* for the Foundational Supports Block Grant).
2. **Statement of Compatibility with Human Rights (*Human Rights (Parliamentary Scrutiny) Act 2011*, Part 3):**
   - Engages Articles 19 (independent living) and 28 (adequate standard of living) of the UN CRPD.
   - Limitations on open-ended individualised budgets are **reasonable, necessary, and proportionate** to the legitimate objective of preserving the long-term fiscal sustainability of the NDIS for Australians with severe and profound disability, safeguarded by: (a) 100% DSP/low-income means-test exemption (`s 32EA(2)`), (b) mandatory clinical risk exemptions for 1:1 SIL (`s 32HA(2)(c)`), (c) a guaranteed block-funded Foundational Supports handover (`Schedule 5 Item 25`), and (d) full ART merits review (`s 99` Items `3B, 4B, 4C, 4D`).
