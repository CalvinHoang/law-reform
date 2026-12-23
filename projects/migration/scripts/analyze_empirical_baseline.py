"""Stage 3A: Empirical Baseline Extraction from Verified ABS Primary Datasets.

Extracts:
1. Multi-year NOM (arrivals, departures, net) by visa group (2018-19 to 2025-26) from 34070DO004_202526 Table 4.1.
2. State/Territory NOM shares (NSW+VIC vs Rest of Australia) from 34070DO004_202526 Tables 4.2-4.9.
3. Economic participation (2023-24), median personal income (2023-24), health service access (2024),
   and housing affordability/overcrowding by visa stream (Australia) from MSODC01_2026.

Writes structured JSON to projects/migration/data/empirical_baseline.json.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "sources" / "extracted"
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


def parse_num(val: str):
    if val is None:
        return None
    s = str(val).strip().replace(",", "").replace("$", "")
    if not s or s in ("np", "..", "na", "n/a", "-", "–"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def extract_nom_table(csv_name: str):
    p = EXT / csv_name
    rows = list(csv.reader(p.open("r", encoding="utf-8")))
    header_idx = None
    for i, r in enumerate(rows):
        if len(r) > 5 and r[0].strip() == "Direction":
            header_idx = i
            break
    header = rows[header_idx]
    target_years = ["2018-19", "2019-20", "2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
    yr_cols = {}
    for y in target_years:
        for idx, col in enumerate(header):
            if col.strip().startswith(y):
                yr_cols[y] = idx
                break

    records = []
    cur_dir = ""
    cur_grp = ""
    for row_num, r in enumerate(rows[header_idx + 1 :], start=header_idx + 2):
        if not any(c.strip() for c in r):
            continue
        if r[0].strip().startswith("©") or r[0].strip().startswith("Source"):
            break
        if r[0].strip():
            cur_dir = r[0].strip()
        if r[1].strip():
            cur_grp = r[1].strip()
        sub = r[2].strip() if len(r) > 2 else ""
        vals = {y: parse_num(r[col]) for y, col in yr_cols.items() if col < len(r)}
        if any(v is not None for v in vals.values()):
            records.append({
                "row": row_num,
                "direction": cur_dir,
                "group": cur_grp,
                "sub_visa": sub or cur_grp,
                "values": vals,
            })
    return records


def extract_msodc_australia(csv_name: str):
    p = EXT / csv_name
    rows = list(csv.reader(p.open("r", encoding="utf-8")))
    out = []
    for i, r in enumerate(rows, start=1):
        if len(r) >= 4 and r[1].strip().startswith("Australia"):
            out.append({
                "row": i,
                "visa_stream": r[0].strip(),
                "geography": r[1].strip(),
                "indicator": r[2].strip(),
                "values": [c.strip() for c in r[3:11]],
            })
    return out


def main():
    nom_aus = extract_nom_table("abs_34070DO004_202526__table_4_1.csv")
    print("=== 1. ABS 34070DO004 Table 4.1: NOM Arrivals & Departures (Australia, 2022-23 to 2025-26) ===")
    for rec in nom_aus:
        v = rec["values"]
        print(
            f"  R{rec['row']:02d} | {rec['direction'][:10]:10s} | {rec['sub_visa'][:32]:32s} | "
            f"22-23={v.get('2022-23')} | 23-24={v.get('2023-24')} | 24-25={v.get('2024-25')} | 25-26={v.get('2025-26')}"
        )

    # Compute State NOM totals (Arrivals - Departures for Total(i))
    states = [
        ("NSW", "abs_34070DO004_202526__table_4_2.csv"),
        ("VIC", "abs_34070DO004_202526__table_4_3.csv"),
        ("QLD", "abs_34070DO004_202526__table_4_4.csv"),
        ("SA", "abs_34070DO004_202526__table_4_5.csv"),
        ("WA", "abs_34070DO004_202526__table_4_6.csv"),
        ("TAS", "abs_34070DO004_202526__table_4_7.csv"),
        ("NT", "abs_34070DO004_202526__table_4_8.csv"),
        ("ACT", "abs_34070DO004_202526__table_4_9.csv"),
    ]
    state_nom = {}
    print("\n=== 2. State/Territory Net Overseas Migration (Arrivals - Departures, 2023-24 to 2025-26) ===")
    for st, fn in states:
        recs = extract_nom_table(fn)
        arr = next(r["values"] for r in recs if "arrivals" in r["direction"].lower() and r["sub_visa"].startswith("Total"))
        dep = next(r["values"] for r in recs if "departures" in r["direction"].lower() and r["sub_visa"].startswith("Total"))
        net = {y: (arr[y] - dep[y]) if (arr.get(y) is not None and dep.get(y) is not None) else None for y in arr}
        state_nom[st] = {"arrivals": arr, "departures": dep, "net": net}
        print(f"  {st:3s}: 23-24={net.get('2023-24'):,.0f} | 24-25={net.get('2024-25'):,.0f} | 25-26={net.get('2025-26'):,.0f}")

    t3b = extract_msodc_australia("abs_MSODC01_2026__table_3b.csv")
    print("\n=== 3. ABS MSODC01 2026 Table 3b: Median Income (2023-24, Australia) ===")
    print("  Cols: [<5 yrs | 5-10 yrs | >10 yrs | Total]")
    for item in t3b:
        print(f"  R{item['row']:03d} | {item['visa_stream'][:32]:32s} | {item['indicator'][:36]:36s} | {item['values'][:4]}")

    t3a = extract_msodc_australia("abs_MSODC01_2026__table_3a.csv")
    print("\n=== 4. ABS MSODC01 2026 Table 3a: Economic Participation (2023-24, Australia) ===")
    print("  Cols: [No. <5 | 5-10 | >10 | Tot | % <5 | 5-10 | >10 | Tot]")
    for item in t3a:
        print(f"  R{item['row']:03d} | {item['visa_stream'][:32]:32s} | {item['indicator'][:36]:36s} | {item['values'][:8]}")

    t5a = extract_msodc_australia("abs_MSODC01_2026__table_5a.csv")
    print("\n=== 5. ABS MSODC01 2026 Table 5a: Selected Health/MBS Access (2024, Australia) ===")
    for item in t5a:
        if any(k in item["indicator"] for k in ["Total MBS", "GP attendances", "Specialist attendances", "GP mental health"]):
            print(f"  R{item['row']:03d} | {item['visa_stream'][:32]:32s} | {item['indicator'][:36]:36s} | %={item['values'][4:8]}")

    t6 = extract_msodc_australia("abs_MSODC01_2026__table_6.csv")
    print("\n=== 6. ABS MSODC01 2026 Table 6: Housing Stress & Overcrowding (Australia) ===")
    for item in t6:
        if any(k in item["indicator"] for k in ["Rent payments more than 30%", "extra bedrooms", "Tenure type: Rented"]):
            print(f"  R{item['row']:03d} | {item['visa_stream'][:32]:32s} | {item['indicator'][:44]:44s} | %={item['values'][4:8]}")

    out_path = DATA_DIR / "empirical_baseline.json"
    out_path.write_text(
        json.dumps(
            {
                "nom_aus_by_visa": nom_aus,
                "state_nom": state_nom,
                "msodc_table_3b_median_income": t3b,
                "msodc_table_3a_econ_participation": t3a,
                "msodc_table_5a_health_mbs": t5a,
                "msodc_table_6_housing": t6,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()
