import re
from pathlib import Path

EXT = Path("projects/regulation-awards/sources/extracted")

def show_range(fname, start, end):
    lines = (EXT / fname).read_text(encoding="utf-8").splitlines()
    print(f"\n=== {fname} L{start}-L{end} ===")
    for ln in lines[start-1:end]:
        print(ln)

# 1. Legislation Act 2003: s 15J, s 49-51, s 54
show_range("C2019C00084_legislation_act_2003_comp39.txt", 506, 540)
show_range("C2019C00084_legislation_act_2003_comp39.txt", 993, 1020)
show_range("C2019C00084_legislation_act_2003_comp39.txt", 1057, 1082)

# 2. LEOMR 2015: s 11, s 12 header & 12A check
show_range("F2026C01317_leomr_2015_comp25.txt", 195, 225)
leomr_txt = (EXT / "F2026C01317_leomr_2015_comp25.txt").read_text(encoding="utf-8")
for s in ["12A", "12B", "12C"]:
    print(f"LEOMR check {s}: {len(re.findall(rf'\\b{s}\\b', leomr_txt))} hits")

# 3. Fair Work Act 2009 Vol 1: s 134, s 135A, s 157, s 160, s 190, s 193A
show_range("C2026C00355_fair_work_act_2009_comp73_vol1.txt", 4271, 4315)
show_range("C2026C00355_fair_work_act_2009_comp73_vol1.txt", 4785, 4815)
show_range("C2026C00355_fair_work_act_2009_comp73_vol1.txt", 4850, 4875)
show_range("C2026C00355_fair_work_act_2009_comp73_vol1.txt", 5524, 5560)
show_range("C2026C00355_fair_work_act_2009_comp73_vol1.txt", 5603, 5650)

# 4. Fair Work Act 2009 Vol 2 & 3: s 535, s 557C, s 682
show_range("C2026C00355_fair_work_act_2009_comp73_vol2.txt", 5002, 5028)
show_range("C2026C00355_fair_work_act_2009_comp73_vol3.txt", 1757, 1780)
show_range("C2026C00355_fair_work_act_2009_comp73_vol3.txt", 3309, 3335)
