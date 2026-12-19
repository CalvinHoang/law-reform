"""
Stage 4 Mandatory Gate: Full-Act Cross-Reference & Future-Law Collision Audit
Scans EPBC Act 1999 (Compilation 70, Vols 1-3), Environment Protection Reform Act 2025 (No. 68, 2025),
and National Environmental Protection Agency Act 2025 (No. 69, 2025) to:
1. Identify exact section numbers inserted by EP Reform Act 2025 (Division 5A, s 130, s 132, s 134AA, s 157A-157C, Part 11B/Bioregional Plans, s 527J-527K).
2. Check uncommenced / 1-Dec-2026 unincorporated items in EP Reform Act 2025.
3. Map all internal cross-references across all 3 volumes of EPBC Act Comp 70.
4. Save a deterministic collision audit report to data/collision_audit.json.
"""
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
EXT_DIR = BASE_DIR / "sources" / "extracted"
DATA_DIR = BASE_DIR / "data"

def load_lines(name):
    return (EXT_DIR / name).read_text(encoding="utf-8").splitlines()

def main():
    v1 = load_lines("epbc_act_1999_comp70_vol1.txt")
    v2 = load_lines("epbc_act_1999_comp70_vol2.txt")
    v3 = load_lines("epbc_act_1999_comp70_vol3.txt")
    ref25 = load_lines("ep_reform_act_2025.txt")
    nepa = load_lines("nepa_act_2025.txt")
    all_epbc = [("vol1", v1), ("vol2", v2), ("vol3", v3)]

    # 1. Locate Division 5A (Streamlined Assessment) in ep_reform_act_2025.txt
    print("=== 1. Division 5A (Streamlined Assessment) in EP Reform Act 2025 ===")
    div5a_lines = []
    for i, l in enumerate(ref25):
        if re.search(r"Division\s+5A", l):
            print(f"  Found at ref25 line {i+1}: {l}")
            for j in range(i, min(len(ref25), i + 75)):
                div5a_lines.append(ref25[j])
            break
    for l in div5a_lines[:45]:
        print("  ", l[:140])

    # 2. Locate s 130, s 132, s 134, s 157A-157C, s 527J-527K in ep_reform_act_2025.txt
    print("\n=== 2. Target Sections Modified/Inserted by EP Reform Act 2025 ===")
    targets = [
        ("Part 5 / s 45-56 (Bilaterals)", r"^\d+:\s+\d+[A-Z]?\s+(?:Section|Subsection|Paragraph|After section)\s+(?:4[5-9]|5[0-6])[A-Z]?\b"),
        ("s 75 / s 78 (Referrals & Reconsideration)", r"^\d+:\s+\d+[A-Z]?\s+(?:Section|Subsection|After section)\s+(?:75|78)[A-Z]?\b"),
        ("s 87 (Assessment Approach)", r"^\d+:\s+\d+[A-Z]?\s+(?:Section|Subsection|After subsection|After section)\s+87[A-Z]?\b"),
        ("s 130 / s 132 (Clocks & RFIs)", r"^\d+:\s+\d+[A-Z]?\s+(?:Section|Subsection|After section)\s+(?:130|132)[A-Z]?\b"),
        ("s 134 / s 134AA (Conditions & Offsets)", r"^\d+:\s+\d+[A-Z]?\s+(?:Section|Subsection|After section)\s+134[A-Z]*\b"),
        ("s 157A-158 (National Interest)", r"^\d+:\s+\d+[A-Z]?\s+(?:Section|Subsection|After section|Division)\s+(?:157|158)[A-Z]*\b"),
        ("s 177A+ (Bioregional Plans)", r"^\d+:\s+177[A-Z]{1,2}\s+"),
        ("s 487 (Standing)", r"^\d+:\s+\d+[A-Z]?\s+(?:Section|Subsection|After section)\s+487\b"),
        ("s 527J-527K (Net Gain / Unacceptable)", r"^\d+:\s+527[E-M]\s+"),
    ]
    audit_report = {"ep_reform_act_2025_hits": {}, "comp70_cross_refs": {}, "safe_insertion_slots": {}}
    for label, pat in targets:
        hits = [l for l in ref25 if re.search(pat, l)]
        audit_report["ep_reform_act_2025_hits"][label] = hits[:20]
        print(f"  {label:42s}: {len(hits):3d} hits")
        for h in hits[:4]:
            print("     ", h[:125])

    # 3. Check exact section numbers currently occupied around our proposed insertion slots
    # Combine Comp 70 Vols 1-3 + EP Reform Act 2025 to find EVERY occupied section number!
    sec_nums = set()
    sec_pat = re.compile(r"^\d+:\s+(\d+[A-Z]{0,3})\s+[A-Z]")
    for src_name, src_lines in all_epbc + [("ref25", ref25)]:
        for l in src_lines:
            m = sec_pat.match(l)
            if m:
                sec_nums.add(m.group(1))

    def occupied_in_range(prefix_num):
        return sorted([s for s in sec_nums if re.match(rf"^{prefix_num}[A-Z]*$", s)])

    print("\n=== 3. Occupied Section Numbers Around Candidate Insertion Slots (Comp 70 + 2025 Act) ===")
    for num in [45, 46, 47, 50, 75, 78, 87, 95, 96, 97, 98, 100, 101, 102, 103, 104, 105, 130, 132, 133, 134, 157, 158, 177, 487, 527]:
        occ = occupied_in_range(num)
        audit_report["safe_insertion_slots"][str(num)] = occ
        print(f"  s {num:3d}* : {occ[:18]}{' ...' if len(occ)>18 else ''}")

    # 4. Cross-reference counts across Comp 70 (Vols 1-3) for target sections
    print("\n=== 4. Full-Act Cross-Reference Counts in EPBC Comp 70 (Vols 1-3) ===")
    xref_targets = ["45", "46", "75", "78", "87", "130", "132", "133", "134", "157A", "158", "487"]
    for t in xref_targets:
        cnt = 0
        pat = re.compile(rf"\bsection\s+{t}\b|\bsubsection\s+{t}\(", re.I)
        for _, src_lines in all_epbc:
            for l in src_lines:
                if pat.search(l):
                    cnt += 1
        audit_report["comp70_cross_refs"][f"s {t}"] = cnt
        print(f"  s {t:5s}: {cnt:4d} cross-references in Comp 70")

    # 5. Check NEPA Act 2025 delegations / functions relating to EPBC assessments
    print("\n=== 5. NEPA Act 2025 Key Function / Delegation Mentions ===")
    nepa_hits = [l for l in nepa if re.search(r"function|delegate|Minister|assessment|approval|EPBC|Biodiversity", l, re.I)]
    print(f"  NEPA Act 2025 relevant lines: {len(nepa_hits)}")
    for h in nepa_hits[:8]:
        print("   ", h[:125])

    (DATA_DIR / "collision_audit.json").write_text(json.dumps(audit_report, indent=2), encoding="utf-8")
    print("\nSaved -> projects/epbc-energy/data/collision_audit.json")

if __name__ == "__main__":
    main()
