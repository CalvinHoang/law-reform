# Stage 4 Full-Act & Future-Law Collision Audit Report

## 1. Numbering & Future-Law Collision Checks

| Proposed Target / Test | Status | Hits | Notes |
|---|---|---:|---|
| ITAA97 Subdivision 40-BB (s 40-150 to 40-160) | **COLLISION_DETECTED** | 4 | `000878: Note 4:Subdivisions 40BA and 40BB of the Income Tax (Transitional Provis` |
| ITAA97 s 118-112 (High-Value Main Residence CGT Cap) | **CLEAR** | 0 | `No collision in Principal Act or uncommenced 2027 Acts` |
| ITRA86 s 12AB (COLLISION TEST - taken by C2026A00113) | **COLLISION_DETECTED** | 1 | `000034: 12AB  Rate of tax on minimum tax income of minimum tax trusts` |
| ITRA86 s 12AC (Proposed Personal Bracket Indexation) | **CLEAR** | 0 | `No collision in Principal Act or uncommenced 2027 Acts` |
| FFRA09 Part 3D (s 15F, s 15G) | **COLLISION_DETECTED** | 2 | `000339: 15F  Amount of financial assistance` |

## 2. Uncommenced Future-Law Reconciliation (`1 January 2027`)
- `C2026A00112` (*Treasury Laws Amendment (Tax Reform No. 3) Act 2026*, assented 2 Dec 2026, Sch 4 & 5 commence 1 Jan 2027): Touches `s 102-6`, `s 115-102`, `s 26-159`, and inserts `Subdivision 960-V` (`s 960-580` *residential dwelling*, `s 960-590` *new residential dwelling*). Does NOT touch `Division 40` or `s 118-112`. Our Bill explicitly reuses `s 960-580` (*residential dwelling*) to exclude residential dwellings from Productive Capital Immediate Expensing (`Subdivision 40-BB`) and commences AFTER 1 Jan 2027 (1 July 2027).
- `C2026A00113` (*Income Tax Rates Amendment (Minimum Tax on Discretionary Trusts) Act 2026*, assented 2 Dec 2026, commences 1 Jan 2027): Inserts **`s 12AB`** and replaces **`s 28`** of *Income Tax Rates Act 1986*. **COLLISION AVOIDED:** Our Bill inserts **`s 12AC`** (after `s 12AB`) and commences on 1 July 2027 (after `C2026A00113` has commenced).
- `C2009A00011` (*Federal Financial Relations Act 2009*, Comp. 14 `C2024C00843`): 0 uncommenced future amendments. `Part 3D` (`s 15F`, `s 15G`) is completely clear.
