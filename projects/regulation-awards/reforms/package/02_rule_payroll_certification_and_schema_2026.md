# Companion Subordinate Instrument 2 — Exposure Draft Rules

**Title:** *Fair Work (Certified Payroll Calculation Engines and Machine-Readable Award Schema) Rules 2026*  
**Enabling Provision:** Subsection 682A(7) of the *Fair Work Act 2009* (Cth) (as inserted by Schedule 2, Part 3 to the *Regulatory Efficiency and Workplace Productivity Legislation Amendment Act 2026*)  
**Administering Authorities:** Fair Work Commission (Authoritative Award Schema, `s 535A`) and Fair Work Ombudsman (Payroll Engine Certification Scheme & Binding Classification Rulings, `s 682A`)

---

### Part 1 — Preliminary

#### 1 Name
This instrument is the *Fair Work (Certified Payroll Calculation Engines and Machine-Readable Award Schema) Rules 2026*.

#### 2 Commencement
This instrument commences on the day Schedule 2, Part 3 to the *Regulatory Efficiency and Workplace Productivity Legislation Amendment Act 2026* commences.

#### 3 Definitions
In these Rules:
- **Act** means the *Fair Work Act 2009*.
- **Authoritative Award Schema** means the machine-readable schema maintained by the FWC under section 535A of the Act.
- **certified payroll calculation engine** means a software calculation module holding an active certification under section 682A of the Act.
- **deterministic test vector** means a synthetic, de-identified roster-and-entitlement test case published by the FWC under subsection 535A(2) of the Act specifying exact expected gross pay, penalty rates, overtime, shift loadings, and allowances.

---

### Part 2 — Authoritative Award Schema Technical Standards (`s 535A`)

#### 4 Open format and versioning
(1) The FWC must publish the Authoritative Award Schema in open, royalty-free, technology-neutral JSON and CSV distributions with cryptographic SHA-256 checksums and semantic version identifiers.
(2) Each award schema version must include:
  (a) exact base hourly, weekly, and annual minimum rates for every classification level and pay point;
  (b) deterministic rule tables for casual loadings, evening/night/weekend/public-holiday penalty multipliers, daily and weekly overtime triggers, broken-shift and minimum-engagement floors, and monetary allowances; and
  (c) at least 100 deterministic test vectors per major services, retail, hospitality, care, and clerical modern award covering standard, overtime, weekend, public holiday, and mixed-shift patterns.

---

### Part 3 — Payroll Engine Certification Standards (`s 682A`)

#### 5 Mandatory certification criteria
The Fair Work Ombudsman must certify a payroll calculation engine under subsection 682A(2) of the Act only if the applicant demonstrates that the engine:
(a) **Zero-tolerance rate accuracy:** achieves **100.00% exact pass rate** (0.00% downward variance tolerance on any base rate, penalty rate, overtime rate, or allowance) across all deterministic test vectors for each modern award within its scope of certification;
(b) **Update timeliness:** ingests and deploys updated Authoritative Award Schema releases within **7 business days** of FWC publication (and always prior to the effective date of an Annual Wage Review determination);
(c) **Immutable audit logging:** generates a tamper-evident calculation trace for each pay run recording the exact Authoritative Award Schema version identifier, award classification code, and rule branches applied; and
(d) **Privacy-by-design:** executes certification and regression testing exclusively against synthetic or de-identified test vectors, without transmitting identifiable employee personal information to the Fair Work Ombudsman.

#### 6 Suspension and revocation rubric
(1) The Fair Work Ombudsman must issue a show-cause notice within 2 business days if a certified engine fails a mandatory post-update regression test or is found to have produced systematic underpayments.
(2) Certification is automatically suspended if the provider fails to deploy a verified patch within **7 business days** of notice, and must be revoked if non-compliance persists beyond **21 business days** or involves wilful misrepresentation.
(3) Upon making a decision to refuse, suspend, or revoke certification, or to refuse a binding classification ruling under subsection 682A(4) of the Act, the Fair Work Ombudsman must give written reasons within 5 business days accompanied by an express statement of the applicant's right to apply for merits review by the **Administrative Review Tribunal** under subsection 682A(6) of the Act.

---

### Part 4 — Safe-Harbour Restitution and Statutory Interest (`s 557D`)

#### 7 Statutory interest rate on rectified underpayments
(1) For the purposes of paragraph 557D(1)(d) of the Act, the statutory interest payable to an affected employee on any underpaid amount rectified under the safe-harbour is calculated daily from the date the wages fell due until the date of full payment at an annual rate equal to:
$$\text{Statutory Interest Rate} = \text{RBA Cash Rate Target} + 4.00\text{ percentage points}$$
(2) An employer's safe-harbour protection under section 557D of the Act is **void ab initio** if:
  (a) 100% of the underpaid principal, statutory interest under subrule (1), and consequential superannuation guarantee contribution are not paid within **28 calendar days** of notice; or
  (b) the employer fails to furnish each affected employee with an itemised written reconciliation statement.

#### 8 Binding award-classification rulings for small businesses and public-sector entities
(1) An application under subsection 682A(4) of the Act must describe the duties, industry context, and work location of the role using de-identified role descriptions (no employee names, tax file numbers, or personal contact details).
(2) A binding ruling remains in force for **3 years** unless the underlying modern award coverage clause is varied under Part 2-3 of the Act or the duties of the role materially change.
