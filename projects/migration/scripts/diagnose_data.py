"""Diagnostic script to inspect primary ABS datasets (NOM 2025-26 & Migrant Settlement Outcomes 2026)."""
import csv
from pathlib import Path

EXT = Path(__file__).resolve().parent.parent / "sources" / "extracted"

def show_csv(name: str, max_rows: int = 45):
    p = EXT / name
    print(f"\n================ {name} ================")
    with p.open("r", encoding="utf-8") as f:
        for i, row in enumerate(csv.reader(f)):
            if i >= max_rows:
                break
            non_empty = [c.strip() for c in row if c.strip()]
            if non_empty:
                print(f"R{i+1:03d}: " + " | ".join(row[:12]))

show_csv("abs_34070DO004_202526__contents.csv", 25)
show_csv("abs_34070DO004_202526__table_4_1.csv", 35)
show_csv("abs_MSODC01_2026__table_3b.csv", 60)
show_csv("abs_MSODC01_2026__table_3a.csv", 60)
show_csv("abs_MSODC01_2026__table_5a.csv", 45)
show_csv("abs_MSODC01_2026__table_6.csv", 45)
