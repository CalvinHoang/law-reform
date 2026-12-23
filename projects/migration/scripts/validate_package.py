"""Stage 6 Mandatory Gate: Automated Provenance, Collision, Formula, Grep & Bi-Directional Sync Validator.

Exits with code 0 ONLY if every check passes.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "sources" / "manifest.json"
SCENARIO_JSON = ROOT / "data" / "scenario_results.json"
COLLISION_JSON = ROOT / "data" / "collision_audit.json"
VOL1_TXT = ROOT / "sources" / "extracted" / "migration_act_1958_vol1_C2026C00522.txt"

BILL_PATH = ROOT / "reforms" / "migration_productivity_amendment_bill_2027.md"
RULE1_PATH = ROOT / "reforms" / "package" / "01_rule_wage_tier_and_regional_verification.md"
RULE2_PATH = ROOT / "reforms" / "package" / "02_rule_housing_trigger_and_earnings_points.md"
RULE3_PATH = ROOT / "reforms" / "package" / "03_rule_actuarial_fiscal_contribution.md"
EM_PATH = ROOT / "reforms" / "package" / "04_explanatory_memorandum.md"

ALL_DRAFT_FILES = [BILL_PATH, RULE1_PATH, RULE2_PATH, RULE3_PATH, EM_PATH]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    failures = []

    # 1. SHA-256 Provenance Check
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ok_sources = [s for s in m["sources"] if s["status"] == "ok"]
    for s in ok_sources:
        p = ROOT / s["raw_file"]
        if not p.exists():
            failures.append(f"MISSING RAW FILE: {p}")
        else:
            actual = sha256_file(p)
            if actual != s["sha256"]:
                failures.append(f"SHA256 MISMATCH for {s['id']}: expected {s['sha256']} got {actual}")
    print(f"[CHECK 1] SHA-256 Provenance: verified {len(ok_sources)} raw primary sources.")

    # 2. Exact Verbatim Statutory Anchor Check in Migration Act Vol 1
    v1_norm = VOL1_TXT.read_text(encoding="utf-8").replace("\u00a0", " ")
    required_anchors = [
        "section 140GBB or 140GBC",
        "Section 140GBB provides an exemption",
        "The Minister shall make an assessment",
        "85  Limit on visas",
        "87  Limit does not prevent visas for certain persons",
        "93  Determination of applicant’s score",
    ]
    for anc in required_anchors:
        if anc not in v1_norm:
            failures.append(f"VERBATIM ANCHOR NOT FOUND in Vol 1: {anc!r}")
    print(f"[CHECK 2] Verbatim Statutory Anchors: checked {len(required_anchors)} anchors against C2026C00522.")

    # 3. Zero Collision Check on All Proposed New Sections
    coll = json.loads(COLLISION_JSON.read_text(encoding="utf-8"))
    for sec in ["85A", "85B", "93A", "140GBAA", "140GBAB", "140GBAC"]:
        cnt = coll["proposed_section_collision_check"].get(sec, {}).get("collision_count", -1)
        if cnt != 0:
            failures.append(f"PROPOSED SECTION COLLISION: s {sec} has count={cnt}")
    print("[CHECK 3] Zero Collision Audit: all 6 inserted sections (85A, 85B, 93A, 140GBAA, 140GBAB, 140GBAC) have 0 collisions.")

    # 4. Cross-File Adversarial Drafting & Banned Buzzword Grep (case-insensitive across ALL .md files)
    all_md_files = sorted(ROOT.rglob("*.md"))
    banned_patterns = [
        (r"\bAI-assisted\b", "Technology-specific buzzword 'AI-assisted'"),
        (r"\bhardened\b", "Self-praising adjective 'hardened'"),
        (r"\boptimal\b", "Self-praising adjective 'optimal'"),
        (r"\bmathematical optimum\b", "Self-praising phrase 'mathematical optimum'"),
        (r"\bproves\b", "Overclaiming verb 'proves'"),
        (r"\bAAT\b", "Outdated tribunal name 'AAT' (must be 'ART')"),
        (r"CPI\s*\+\s*AWOTE", "Inflation double-counting 'CPI + AWOTE'"),
    ]
    for fp in all_md_files:
        txt = fp.read_text(encoding="utf-8")
        for pat, desc in banned_patterns:
            flags = 0 if pat == r"\bAAT\b" else re.I
            if re.search(pat, txt, flags):
                failures.append(f"BANNED PATTERN ({desc}) in {fp.relative_to(ROOT)}")
    print(f"[CHECK 4] Adversarial Drafting Grep: scanned {len(all_md_files)} markdown files (case-insensitive) for banned terms & inflation double-counting.")

    # 5. Zero Hand-Typed Numbers, S0 == 0 Baseline Check, FIONA Reconciliation & Dimension Check
    sc = json.loads(SCENARIO_JSON.read_text(encoding="utf-8"))
    em_txt = EM_PATH.read_text(encoding="utf-8")
    summary_txt = (ROOT / "data" / "scenario_summary.md").read_text(encoding="utf-8")
    if sc.get("baseline_zero_delta_check") != "PASS":
        failures.append("BASELINE ZERO DELTA CHECK (S0 == 0) FAILED OR MISSING")
    s0_hi_net = sc.get("reconciliation_high_skilled_direct_annual_net_aud")
    if f"{s0_hi_net:,.0f}" not in em_txt or f"{s0_hi_net:,.0f}" not in summary_txt:
        failures.append(f"FIONA RECONCILIATION FIGURE ({s0_hi_net:,.0f}) missing in EM or scenario_summary.md")
    if "Methodological Reconciliation" not in em_txt or "Methodological Reconciliation" not in summary_txt:
        failures.append("FIONA RECONCILIATION SECTION missing in EM or scenario_summary.md")
    s2_c = sc["scenarios"]["S2_WAGE_TIER_FRONTIER"]["theoretical_ceiling"]["central_spillover"]
    s2_r = sc["scenarios"]["S2_WAGE_TIER_FRONTIER"]["friction_adjusted_realistic"]["central_spillover"]
    s2_r_low = sc["scenarios"]["S2_WAGE_TIER_FRONTIER"]["friction_adjusted_realistic"]["low_spillover"]
    s2_r_hi = sc["scenarios"]["S2_WAGE_TIER_FRONTIER"]["friction_adjusted_realistic"]["high_spillover"]
    s4_r = sc["scenarios"]["S4_UNCAPPED_SURGE"]["friction_adjusted_realistic"]["central_spillover"]

    expected_strings = [
        f"+{s2_c['cum_10yr_fiscal_gain_vs_baseline_b']:.2f}B",
        f"+{s2_r['cum_10yr_fiscal_gain_vs_baseline_b']:.2f}B",
        f"+{s2_r['cum_10yr_gdp_per_capita_level_pct_vs_baseline']:.2f}%",
        f"+{s2_r['cum_10yr_housing_congestion_relief_b']:.2f}B",
        f"+{s2_r_low['cum_10yr_fiscal_gain_vs_baseline_b']:.2f}B",
        f"+{s2_r_hi['cum_10yr_fiscal_gain_vs_baseline_b']:.2f}B",
        f"{s4_r['cum_10yr_fiscal_gain_vs_baseline_b']:+.2f}B",
    ]
    for s in expected_strings:
        if s not in em_txt:
            failures.append(f"SCENARIO NUMBER MISMATCH in EM: missing {s!r}")
    if sc["indexation_formula_dimension_check"]["status"] != "PASS":
        failures.append("INDEXATION FORMULA DIMENSION CHECK FAILED")
    print(f"[CHECK 5] Zero Hand-Typed Numbers & Dimension Check: verified {len(expected_strings)} computed figures & AWOTE dimension check.")

    # 6. Bi-Directional EM <-> Bill <-> Rules Sync Check
    bill_txt = BILL_PATH.read_text(encoding="utf-8")
    rules_txt = "\n".join(p.read_text(encoding="utf-8") for p in [RULE1_PATH, RULE2_PATH, RULE3_PATH])

    sync_pairs = [
        ("90 days", bill_txt, em_txt, "90-day STP destruction rule"),
        ("120 penalty units", bill_txt, em_txt, "STP privacy criminal offence"),
        ("1,200 penalty units", bill_txt, rules_txt, "Sponsor body-corporate civil penalty"),
        ("338(9)", bill_txt, rules_txt, "ART merits review wiring"),
        ("Part 6D.11", rules_txt, bill_txt, "Schedule 6D Part 6D.11 alignment"),
        ("Part 175", rules_txt, bill_txt, "Schedule 13 Part 175 alignment"),
        ("Imposition Act 2027", bill_txt, em_txt, "s 55 Constitution contingent Taxing Act"),
        ("quarterly monitoring dashboard", bill_txt, em_txt, "Clause 4 quarterly monitoring"),
    ]
    for token, src_a, src_b, label in sync_pairs:
        if token not in src_a or token not in src_b:
            failures.append(f"BI-DIRECTIONAL SYNC FAILURE ({label}): {token!r} missing in one of the pair")
    print(f"[CHECK 6] Bi-Directional EM <-> Bill <-> Rules Sync: verified {len(sync_pairs)} cross-document safeguards.")

    if failures:
        print("\nVALIDATION FAILED:")
        for f in failures:
            print("  [FAIL]", f)
        sys.exit(1)
    else:
        print("\nALL STAGE 6 VALIDATION GATES PASSED (EXIT 0).")
        sys.exit(0)


if __name__ == "__main__":
    main()
