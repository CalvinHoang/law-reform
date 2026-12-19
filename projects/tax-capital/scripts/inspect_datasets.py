"""
Inspect all ingested Excel/CSV datasets and ITAA 1997 volume coverage,
and export normalized CSV extracts to sources/extracted/.
"""
import csv
import re
from pathlib import Path
import openpyxl
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "sources" / "raw"
EXT = BASE / "sources" / "extracted"

print("=== 1. ITAA 1997 Volume Division Coverage ===")
for v in ["Vol01", "Vol02", "Vol03", "Vol04", "Vol12"]:
    p = EXT / f"C2026C00558_ITAA1997_{v}.txt"
    txt = p.read_text(encoding="utf-8")
    divs = sorted(set(re.findall(r"Division\s+(\d+[A-Z]?)\b", txt)), key=lambda x: (int(re.match(r"\d+", x).group()), x))
    print(f"  {v}: {len(divs)} divisions | first={divs[:5]} ... last={divs[-5:]}")
    for check in ["8", "40", "115", "118", "995"]:
        m = re.search(rf"^\d+:\s+Division {check}—", txt, re.M)
        if m:
            print(f"    -> CONTAINS Division {check}: {m.group(0)[:80]}")

print("\n=== 2. Budget 2026-27 BP1 Statement 5 Table 1 (Cash Receipts) ===")
bp1_t1 = RAW / "Budget_2026_27_BP1_s5_t1.csv"
with open(bp1_t1, encoding="utf-8-sig") as f:
    for i, row in enumerate(csv.reader(f)):
        if any(c.strip() for c in row):
            print(f"  R{i+1:02d}: {row[:8]}")

print("\n=== 3. ABS Taxation Revenue 2024-25 (55060DO001_202425.xlsx) Sheets ===")
wb1 = openpyxl.load_workbook(RAW / "ABS_55060DO001_202425.xlsx", data_only=True)
print("  Sheets:", wb1.sheetnames)
for sname in wb1.sheetnames:
    ws = wb1[sname]
    # Print title rows
    titles = [ws.cell(r, 1).value for r in range(1, 6) if ws.cell(r, 1).value]
    print(f"  Sheet '{sname}': rows={ws.max_row}, cols={ws.max_column} | {titles[:2]}")

print("\n=== 4. ABS Dwellings Sep 2026 (643201.xlsx) Sheets ===")
wb_dw = openpyxl.load_workbook(RAW / "ABS_643201_Dwellings_Sep2026.xlsx", data_only=True)
print("  Sheets:", wb_dw.sheetnames)
ws_d = wb_dw["Data1"]
# Find Total Value of Dwellings Australia (Series ID or header)
for col in range(1, min(ws_d.max_column + 1, 25)):
    h = ws_d.cell(1, col).value
    if h and ("Total value" in str(h) or "Australia" in str(h) or "Mean price" in str(h)):
        last_val = ws_d.cell(ws_d.max_row, col).value
        last_dt = ws_d.cell(ws_d.max_row, 1).value
        print(f"  Col {col}: {str(h)[:75]} | {last_dt} -> {last_val}")

print("\n=== 5. Treasury TEIS 2024-25 (Treasury_TEIS_2024_25_chart_data.xlsx) Sheets ===")
wb_t = openpyxl.load_workbook(RAW / "Treasury_TEIS_2024_25_chart_data.xlsx", data_only=True)
print("  Sheets:", wb_t.sheetnames)
for sname in wb_t.sheetnames[:15]:
    ws = wb_t[sname]
    t1 = ws.cell(1, 1).value or ws.cell(2, 1).value or ws.cell(1, 2).value
    print(f"  Sheet '{sname}': rows={ws.max_row}, cols={ws.max_column} | {str(t1)[:70]}")

print("\n=== 6. Budget 2026-27 BP1 Statement 2 Nominal GDP ===")
wb_g = openpyxl.load_workbook(RAW / "Budget_2026_27_BP1_s2_nominal_GDP.xlsx", data_only=True)
print("  Sheets:", wb_g.sheetnames)
ws_g = wb_g[wb_g.sheetnames[0]]
for r in range(1, min(ws_g.max_row + 1, 20)):
    vals = [ws_g.cell(r, c).value for c in range(1, min(ws_g.max_column + 1, 10))]
    if any(v is not None for v in vals):
        print(f"  R{r:02d}: {vals}")
