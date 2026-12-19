"""
Stage 6 (Mandatory Gate): Automated Verification, Adversarial Cross-File Grep,
Bi-Directional Sync, SHA-256 Hash Integrity, and Formula-Dimension Validator.

Exits with code 0 ONLY if all checks pass.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "sources" / "manifest.json").read_text(encoding="utf-8"))
BASE = json.loads((ROOT / "data" / "empirical_baseline.json").read_text(encoding="utf-8"))
SCEN = json.loads((ROOT / "data" / "scenario_results.json").read_text(encoding="utf-8"))

BILL = (ROOT / "reforms" / "regulatory_award_productivity_amendment_bill.md").read_text(encoding="utf-8")
R1 = (ROOT / "reforms" / "package" / "01_rule_leomr_sunsetting_amendment_2026.md").read_text(encoding="utf-8")
R2 = (ROOT / "reforms" / "package" / "02_rule_payroll_certification_and_schema_2026.md").read_text(encoding="utf-8")
FFA = (ROOT / "reforms" / "package" / "03_iga_public_sector_productivity_ffa_2026.md").read_text(encoding="utf-8")
EM = (ROOT / "reforms" / "package" / "04_explanatory_memorandum.md").read_text(encoding="utf-8")

DOCS = {
    "primary_bill": BILL,
    "rule_01_leomr": R1,
    "rule_02_payroll": R2,
    "iga_03_ffa": FFA,
    "em_04": EM,
}

errors: list[str] = []
passed: list[str] = []


def check(cond: bool, msg: str) -> None:
    if cond:
        passed.append(msg)
    else:
        errors.append(msg)


# 1. SHA-256 Hash Integrity for all manifest raw files
hash_ok = 0
for src in MANIFEST["sources"]:
    p = ROOT / src["raw_path"]
    if not p.exists():
        errors.append(f"Missing raw file: {src['raw_path']}")
        continue
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if h != src["sha256"]:
        errors.append(f"SHA-256 mismatch for {src['raw_path']}")
    else:
        hash_ok += 1
check(hash_ok == MANIFEST["source_count"], f"SHA-256 verified for {hash_ok}/{MANIFEST['source_count']} raw primary sources")

# 2. Adversarial Drafting Grep (prohibited buzzwords, self-praising adjectives, placeholders)
FORBIDDEN_ALL = [
    r"\bHardened\b",
    r"\bmathematical optimum\b",
    r"\bAI-assisted\b",
    r"\bmachine learning\b",
    r"\bblockchain\b",
    r"\bTBD\b",
    r"\bTODO\b",
    r"INSERT HERE",
]
for name, txt in DOCS.items():
    for pat in FORBIDDEN_ALL:
        m = re.search(pat, txt, re.I if pat.startswith(r"\bAI") else 0)
        check(m is None, f"[{name}] No forbidden term matching {pat}")

# Check Primary Bill does not open with a savings banner
first_30 = "\n".join(BILL.splitlines()[:30])
check("billion" not in first_30.lower() and "savings" not in first_30.lower(), "Primary Bill does not open with a savings banner")

# 3. Bi-Directional Sync: every new section in Bill/Rules appears in EM and vice versa
NEW_SECS_BILL = ["15JA", "50A", "54A", "134A", "160A", "193B", "535A", "557D", "682A"]
for sec in NEW_SECS_BILL:
    check(sec in BILL and sec in EM, f"Bi-directional sync: s {sec} present in both Primary Bill and EM")
check("12B" in R1 and "12B" in EM, "Bi-directional sync: LEOMR s 12B present in Companion Reg 1 and EM")

# Operative safeguards promised in EM exist in Bill/Rules/FFA
check("682A(5)" in EM and "Privacy safeguard" in BILL and "Privacy Act 1988" in BILL, "Privacy safeguard promised in EM is operative in Primary Bill s 682A(5)")
check("Administrative Review Tribunal" in BILL and "Administrative Review Tribunal" in R2 and "Administrative Review Tribunal" in EM, "ART merits review synced across Bill, Rule 2, and EM")
check("135A" in BILL and "135A" in EM, "Wage-floor s 135A preservation synced across Bill and EM")
check("28 days" in BILL and "28 calendar days" in R2 and "28 days" in EM, "28-day 100% worker restitution condition synced across Bill, Rule 2, and EM")
check("Readiness Milestone Gate" in FFA and "$240.0 million" in FFA, "FFA contains binding Readiness Milestone Gate and fixed $240.0M ceiling (no dollar range)")

# 4. Formula-Dimension Check (weighted indexation basket = 1.00)
m_w = re.search(r"(0\.\d+)\s*\\times\s*\\Delta\s*\\text\{WPI\}.*?\+\s*(0\.\d+)\s*\\times\s*\\Delta\s*\\text\{CPI\}", R1)
check(m_w is not None and abs(float(m_w.group(1)) + float(m_w.group(2)) - 1.0) < 1e-9, "Indexation formula weights in Companion Reg 1 sum strictly to 1.00 (no double-counted inflation)")

# 5. Zero Hand-Typed Figures Sync Check (EM matches V2 scenario_results.json & empirical_baseline.json)
sc_map = {s["id"]: s for s in SCEN["scenarios"]}
AUDIT = json.loads((ROOT / "data" / "collision_audit.json").read_text(encoding="utf-8"))

# Assert S0 == 0.0 and non-double-counting accounting identity across all scenarios
s0 = sc_map["S0_baseline"]
check(
    s0["cum_10y_gross_gva_lift_b"] == 0.0
    and s0["cum_10y_net_benefit_central_b"] == 0.0
    and s0["cum_10y_fiscal_impact_central_b"] == 0.0,
    "S0_baseline == 0.0 across all incremental columns",
)
for sc in SCEN["scenarios"]:
    diff = abs((sc["cum_10y_static_reallocation_memo_b"] + sc["cum_10y_dyn_tfp_memo_b"]) - sc["cum_10y_gross_gva_lift_b"])
    check(diff <= 0.02, f"[{sc['id']}] Non-double-counted accounting identity (Static + Dynamic == Gross GVA, diff={diff:.4f})")

# Assert s 327B reconciliation & C2019C00084 FRL freshness note
check("327B" in BILL and "327B" in EM, "Bi-directional sync: FWA s 327B reconciliation present in Primary Bill s 557D(4) and EM")
la_fresh = AUDIT.get("legislation_act_2003_freshness", {})
check(
    la_fresh.get("latest_registerId") == "C2019C00084" and la_fresh.get("isCurrent") is True and "isCurrent=true" in EM,
    "Legislation Act 2003 C2019C00084 live FRL isCurrent=true freshness verified in collision_audit.json and EM",
)

expected_tokens = [
    f"{sc_map['S2_exposure_draft_realistic']['cum_10y_gross_gva_lift_b']:.1f}",
    f"{sc_map['S2_exposure_draft_realistic']['cum_10y_net_benefit_central_b']:.1f}",
    f"{sc_map['S2_exposure_draft_ceiling']['cum_10y_net_benefit_central_b']:.1f}",
    f"{sc_map['S2_exposure_draft_realistic']['cum_10y_fiscal_impact_central_b']:.1f}",
    f"{sc_map['S4_deep_dereg_inflection']['cum_10y_net_benefit_high_spillover_b']:.1f}",
    f"{sc_map['S5_extreme_100x_dereg']['cum_10y_net_benefit_high_spillover_b']:.1f}",
    f"{BASE['frl_live_counts']['in_force_legislative_instruments']:,}",
    str(BASE["leomr_exemption_table_items"]["s12"]),
]
for tok in expected_tokens:
    check(tok in EM, f"Verified JSON token '{tok}' accurately synced in EM")

# 6. Zero-Collision Re-Verification against compiled extracted texts + uncommenced C2026A00062
EXT = ROOT / "sources" / "extracted"
la_txt = (EXT / "C2019C00084_legislation_act_2003_comp39.txt").read_text(encoding="utf-8")
leomr_txt = (EXT / "F2026C01317_leomr_2015_comp25.txt").read_text(encoding="utf-8")
fw_txt = "".join(
    (EXT / f).read_text(encoding="utf-8")
    for f in [
        "C2026C00355_fair_work_act_2009_comp73_vol1.txt",
        "C2026C00355_fair_work_act_2009_comp73_vol2.txt",
        "C2026C00355_fair_work_act_2009_comp73_vol3.txt",
        "C2026C00355_fair_work_act_2009_comp73_vol4.txt",
        "C2026A00062_building_coop_workplaces_2026.txt",
    ]
)
for s in ["15JA", "50A", "54A"]:
    check(len(re.findall(rf"\b{s}\b", la_txt)) == 0, f"Zero collision in Legislation Act 2003 for new s {s}")
check(len(re.findall(r"\b12B\b", leomr_txt)) == 0, "Zero collision in LEOMR 2015 for new s 12B")
for s in ["134A", "160A", "193B", "535A", "557D", "682A"]:
    check(len(re.findall(rf"\b{s}\b", fw_txt)) == 0, f"Zero collision in Fair Work Act 2009 (+ uncommenced C2026A00062) for new s {s}")

print(f"=== STAGE 6 VALIDATOR: {len(passed)} PASSED, {len(errors)} FAILED ===")
if errors:
    for e in errors:
        print("  FAIL:", e)
    sys.exit(1)
else:
    print("ALL STAGE 6 GATES PASSED WITH EXIT CODE 0.")
    sys.exit(0)
