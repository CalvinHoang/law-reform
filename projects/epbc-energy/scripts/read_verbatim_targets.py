"""
Dump exact verbatim text of the target EPBC Act sections (Comp 70 + EP Reform Act 2025 amendments)
so every amendment anchor in Stage 5 is 100% verbatim-verified.
"""
import re
from pathlib import Path

EXT = Path(__file__).resolve().parent.parent / "sources" / "extracted"
v1 = (EXT / "epbc_act_1999_comp70_vol1.txt").read_text(encoding="utf-8").splitlines()
ref25 = (EXT / "ep_reform_act_2025.txt").read_text(encoding="utf-8").splitlines()

def show_block(lines, pat, count=22, label=""):
    print(f"\n================ {label} ================")
    for i, l in enumerate(lines):
        if re.search(pat, l):
            for j in range(i, min(len(lines), i + count)):
                print(lines[j][:145])
            return
    print("  [NOT FOUND]")

# 1. Division 5A in ref25
show_block(ref25, r"Division\s+5A—", 40, "EP Reform Act 2025: Division 5A (Streamlined Assessment)")
# 2. s 130 in v1 and ref25
show_block(v1, r"^\d+:\s+130\s+Timing of decision", 30, "Comp 70 Vol 1: s 130 Timing of decision")
show_block(ref25, r"^\d+:\s+531\s+Subsection\s+130\(1\)", 25, "EP Reform Act 2025 Sch 2: s 130/132 NEPA amendments")
# 3. s 132 in v1
show_block(v1, r"^\d+:\s+132\s+Requesting further information", 20, "Comp 70 Vol 1: s 132 Requesting further information")
# 4. s 134(3) & s 134AA in ref25
show_block(ref25, r"^\d+:\s+230\s+", 30, "EP Reform Act 2025: s 134 Restoration Contributions")
# 5. s 157C (National interest) in ref25
show_block(ref25, r"^\d+:\s+157C\s+", 28, "EP Reform Act 2025: s 157C National Interest")
# 6. s 46 / s 46C (Bilateral approval agreements) in ref25
show_block(ref25, r"^\d+:\s+46C\s+", 22, "EP Reform Act 2025: s 46C Bilateral Agreements")
# 7. s 78A in v1
show_block(v1, r"^\d+:\s+78A\s+", 20, "Comp 70 Vol 1: s 78A Reconsideration request")
