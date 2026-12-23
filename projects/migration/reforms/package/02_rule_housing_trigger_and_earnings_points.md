# Exposure Draft — Migration Amendment (Housing Alignment and Earnings Points) Regulations 2027

**Authority:** Made under sections 85A, 93, 93A and 504 of the *Migration Act 1958* (as amended by Schedules 2 and 3 to the *Migration Amendment (Productivity, Fiscal Sustainability and Housing Alignment) Act 2027*).

**Disallowable Legislative Instrument:** Subject to disallowance under section 42 of the *Legislation Act 2003*.

---

## 1  Name and Commencement
- **Name:** *Migration Amendment (Housing Alignment and Earnings Points) Regulations 2027*.
- **Commencement:**
  - *Part 1 (Schedule 6D Part 6D.11 — Verified Earnings Points):* Immediately after Part 2 of Schedule 1 to the *Migration Amendment (Points Test Reform) Regulations 2026* (F2026L01742) commences (1 July 2027), or on 1 January 2028, whichever is later.
  - *Part 2 (Housing and Infrastructure Capacity Scaling Formula for s 85A):* 1 July 2028 (at the same time as Schedule 2 to the Act commences).

---

## 2  Part 1 — Verified Earnings Qualification (Inserting Part 6D.11 into Post-1-July-2027 Schedule 6D)

*Future-Law Collision Note:* Part 2 of `F2026L01742` (commencing 1 July 2027) replaces `Schedule 6D` with Parts `6D.1` through `6D.10` and inserts `Part 174` into `Schedule 13`. This instrument cleanly appends **Part 6D.11** (Earnings) and **Part 175** (Application provisions) with zero numbering collision.

### Schedule 6D — Insert after Part 6D.10:

> **Part 6D.11—Verified earnings and guaranteed salary qualification**
>
> **Continuous Graduated Scale (Zero Binary Cliff):** To satisfy subsection 93A(2) of the Act, an applicant receives points on a continuous piecewise-linear scale based on **verified Australian taxable earnings** (from the applicant's most recent ATO Notice of Assessment / STP record) OR a **verified guaranteed annual salary offer** from an approved work sponsor (excluding superannuation and non-monetary benefits), relative to full-time adult AWOTE ($\text{AWOTE}_t$, baseline $104,000 in 2026–27 AUD):
>
> | Item | Verified Annual Earnings / Guaranteed Salary ($E$) | Points Awarded |
> |---|---|---|
> | 6D111 | $E < 1.00 \times \text{AWOTE}_t$ ($< \$104{,}000$) | `0` |
> | 6D112 | $1.00 \times \text{AWOTE}_t \le E \le 2.00 \times \text{AWOTE}_t$ ($\$104{,}000$ to $\$208{,}000$) | $\left\lfloor 40 \times \dfrac{E - 1.00 \times \text{AWOTE}_t}{1.00 \times \text{AWOTE}_t} \right\rfloor$ (1 point per 2.5% of AWOTE, i.e., ~1 point per \$2,600 above AWOTE; smooth 0 to 40 points) |
> | 6D113 | $E > 2.00 \times \text{AWOTE}_t$ ($> \$208{,}000$) | `40` (capped) |
>
> **Regional Earnings Uplift (Item 6D114):** Where the applicant's verified earnings or guaranteed salary offer is for employment physically located in a designated regional area, the effective earnings figure $E$ used in items 6D111–6D113 is multiplied by `1.10` (mirroring the 10% regional differential in reg 2.72AB), subject to the overall 40-point cap.

### Schedule 13 — Insert after Part 174 (as inserted by F2026L01742):
> **Part 175—Amendments made by the Migration Amendment (Housing Alignment and Earnings Points) Regulations 2027**
> **17501 Operation of amendments:** Part 6D.11 of Schedule 6D applies to invitations issued on or after the commencement of Part 1 of these Regulations.

---

## 3  Part 2 — Smooth Proportional Housing-Capacity Scaling Formula (for s 85A)

### Reg 2.39A — Calculation of Non-Skilled Temporary Visa Capacity Allocation
(1) For paragraph 85A(1)(c) of the Act, the Minister must calculate the annual **non-skilled temporary visa capacity allocation** ($C_{t+1}$) for financial year $t+1$ using the following smooth proportional formula:
$$C_{t+1} = \max\!\Big(C_{\min},\; \min\!\big(C_{\max},\; \big(H_t \times P_d - N_{\text{nat},t} - M_{\text{exempt},t+1}\big)\big)\Big)$$
where:
- $H_t$ is the 3-year rolling average of net dwelling completions published by the Australian Statistician (approx. 180,000 dwellings/yr baseline);
- $P_d = 2.45$ is the ABS average persons per dwelling;
- $N_{\text{nat},t}$ is projected annual natural population increase (births minus deaths, approx. 115,000/yr);
- $M_{\text{exempt},t+1}$ is projected net overseas migration across **exempt streams** under subsection 85A(3) (Protection/Humanitarian, `s 87` spouses/dependent children, Tier-1 `s 140GBAA` skilled visas, regional critical-infrastructure visas, and returning Australian/NZ citizens);
- $C_{\min} = 50{,}000$ (statutory continuity floor preventing abrupt sector collapse in higher education or regional seasonal work); and
- $C_{\max} = 130{,}000$ (upper ceiling).
(2) **Quarterly Tranche Release & Smooth Scaling:** $C_{t+1}$ is released in four equal quarterly tranches. If aggregate offshore non-skilled temporary visa applications exceed a quarterly tranche, excess applications are queued into the next quarter rather than refused, and priority is allocated by verified institutional housing-supply ratio (providers supplying purpose-built student accommodation receive priority tranche weighting).
(3) **Statutory Exemptions Enforced:** In strict compliance with subsection 85A(3), no determination under this regulation may cap or delay Protection/Humanitarian visas, `s 87` spouse/partner/dependent-child visas, Tier-1 `s 140GBAA` skilled visas, or prescribed regional healthcare/construction visas.
