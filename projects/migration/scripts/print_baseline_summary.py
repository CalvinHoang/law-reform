import json
from pathlib import Path

d = json.loads(Path("projects/migration/data/empirical_baseline.json").read_text(encoding="utf-8"))

print("=== TABLE 3b: MEDIAN INCOME (2023-24, AUSTRALIA) ===")
for r in d["msodc_table_3b_median_income"]:
    if "Capital" not in r["geography"]:
        v = r["values"]
        print(f"R{r['row']:03d} | {r['visa_stream'][:34]:34s} | {r['indicator'][:42]:42s} | <5y={v[0]} | 5-10y={v[1]} | >10y={v[2]} | Tot={v[3]}")

print("\n=== TABLE 3a: ECON PARTICIPATION (2023-24, AUSTRALIA) ===")
for r in d["msodc_table_3a_econ_participation"]:
    if "Capital" not in r["geography"]:
        v = r["values"]
        print(f"R{r['row']:03d} | {r['visa_stream'][:34]:34s} | {r['indicator'][:42]:42s} | %<5y={v[4]} | %5-10y={v[5]} | %>10y={v[6]} | %Tot={v[7]}")

print("\n=== TABLE 5a: MBS HEALTH ACCESS (2024, AUSTRALIA) ===")
for r in d["msodc_table_5a_health_mbs"]:
    if "Capital" not in r["geography"] and any(k in r["indicator"] for k in ["Total MBS", "GP attendances", "Specialist attendances", "GP mental health"]):
        v = r["values"]
        print(f"R{r['row']:03d} | {r['visa_stream'][:34]:34s} | {r['indicator'][:42]:42s} | %<5y={v[4]} | %5-10y={v[5]} | %Tot={v[7]}")

print("\n=== TABLE 6: HOUSING STRESS (2021, AUSTRALIA) ===")
for r in d["msodc_table_6_housing"]:
    if "Capital" not in r["geography"] and any(k in r["indicator"] for k in ["Rent payments more than 30%", "one or more extra bedrooms", "Tenure type: Rented"]):
        v = r["values"]
        print(f"R{r['row']:03d} | {r['visa_stream'][:34]:34s} | {r['indicator'][:44]:44s} | %<5y={v[4]} | %5-10y={v[5]} | %Tot={v[7]}")
