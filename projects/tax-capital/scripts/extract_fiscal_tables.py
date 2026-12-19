"""
Extract exact verified numbers from:
- ABS 55060DO001 Table_1 (Commonwealth) & Table_10 (Total All States & Local)
- Budget 2026-27 BP1 Statement 5 Table 1 (2021-22 to 2029-30)
- Budget 2026-27 BP1 Statement 2 Nominal GDP (2020-21 to 2036-37)
- Treasury TEIS 2024-25 Revenue Forgone Estimates (exact columns & key expenditures)
- ABS 643201 Total Value of Dwellings (Sep Qtr 2026)
Saves projects/tax-capital/data/verified_fiscal_baseline.json.
"""
import csv
import json
from pathlib import Path
import openpyxl

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "sources" / "raw"
EXT = BASE / "sources" / "extracted"
DATA = BASE / "data"

wb_abs = openpyxl.load_workbook(RAW / "ABS_55060DO001_202425.xlsx", data_only=True)

# Dump Table_10 (Total All States State & Local Government)
ws10 = wb_abs["Table_10"]
t10_rows = []
print("=== ABS Table_10: Total All States State and Local Government ===")
for r in range(1, ws10.max_row + 1):
    vals = [ws10.cell(r, c).value for c in range(1, 13)]
    if any(v is not None for v in vals):
        t10_rows.append((r, vals))
        lbl = str(vals[0] or "")
        if r <= 6 or any(k in lbl.lower() for k in [
            "payroll", "land tax", "municipal", "stamp dut", "conveyanc", "financial",
            "property", "insurance", "motor", "gambling", "total taxation"
        ]):
            print(f"  T10 R{r:02d}: {vals[0]!r:52s} | 21-22={vals[7]} 22-23={vals[8]} 23-24={vals[9]} 24-25={vals[10]}")

with open(EXT / "ABS_55060_Table10_AllStates.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    for r, vals in t10_rows:
        w.writerow([f"R{r}"] + ["" if x is None else x for x in vals])

# Also check ABS_55060DO002_202425.xlsx Contents (to see if it separates State vs Local or has conveyancing stamp duty)
wb_abs2 = openpyxl.load_workbook(RAW / "ABS_55060DO002_202425.xlsx", data_only=True)
print("\n=== ABS 55060DO002 Sheets & Contents ===")
ws_c2 = wb_abs2["Contents"]
for r in range(1, ws_c2.max_row + 1):
    vals = [ws_c2.cell(r, c).value for c in range(1, 5) if ws_c2.cell(r, c).value is not None]
    if vals:
        print(f"  R{r:02d}: {vals}")

# Check Table_10 rows 15-45 specifically to find Stamp duties on conveyances
print("\n=== ABS Table_10 Rows 15-50 (All State/Local tax lines) ===")
for r, vals in t10_rows:
    if 15 <= r <= 50:
        print(f"  T10 R{r:02d}: {str(vals[0]):55s} | 22-23={vals[8]} 23-24={vals[9]} 24-25={vals[10]}")

# Budget 2026-27 BP1 Statement 5 Table 1
print("\n=== Budget 2026-27 BP1 Statement 5 Table 1 (Last 9 columns) ===")
with open(RAW / "Budget_2026_27_BP1_s5_t1.csv", encoding="utf-8-sig") as f:
    bp1 = list(csv.reader(f))
print("  Headers:", bp1[0][-9:])
for i, row in enumerate(bp1[1:], 2):
    if row and any(k in row[0].lower() for k in ["individuals", "company", "superannuation", "goods and services", "taxation receipts", "total receipts", "income taxation"]):
        print(f"  BP1 R{i:02d} {row[0][:42]:42s}: {row[-9:]}")

# Treasury TEIS 2024-25: exact headers and key expenditures (including rental/negative gearing & company/depreciation)
wb_t = openpyxl.load_workbook(RAW / "Treasury_TEIS_2024_25_chart_data.xlsx", data_only=True)
ws_rev = wb_t["Revenue forgone estimates"]
print("\n=== Treasury TEIS 2024-25 Header & Key Expenditures ===")
hdr = [ws_rev.cell(1, c).value for c in range(1, ws_rev.max_column + 1)]
print("  Header:", hdr)
for r in range(2, ws_rev.max_row + 1):
    vals = [ws_rev.cell(r, c).value for c in range(1, ws_rev.max_column + 1)]
    name = str(vals[1] or "")
    code = str(vals[0] or "")
    # Print top items (> $1,000m in 2024-25 col index 6) or matching key topics
    v2425 = vals[6] if len(vals) > 6 else None
    is_big = isinstance(v2425, (int, float)) and abs(v2425) >= 1500
    is_key = any(k in name.lower() for k in ["rental", "negative", "depreciation", "instant asset", "main residence", "capital gains tax discount", "company", "small business"])
    if is_big or is_key:
        print(f"  TEIS R{r:03d} [{code:4s}] {name[:54]:54s} | 23-24={vals[5]} 24-25={vals[6]} 25-26={vals[7]} 26-27={vals[8]} 27-28={vals[9]}")
