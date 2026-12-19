"""
Stage 6 Mandatory Automated Verification Gate:
  1. Re-verifies SHA-256 hashes of all raw primary sources against sources/manifest.json.
  2. Dimension-checks the s 12AC CPI indexation formula (deflation floor, rounding, no CPI+WPI double-counting).
  3. Runs adversarial drafting discipline & cross-file grep across Bill, Rules, FFA Schedule, and EM.
  4. Verifies Bi-Directional EM <-> Bill <-> Rules <-> FFA Sync and 1:1 numerical sync with scenario_results.json.
Exits 0 iff ALL checks pass.
"""
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MANIFEST_PATH = BASE / "sources" / "manifest.json"
SCENARIO_PATH = BASE / "data" / "scenario_results.json"

BILL_PATH  = BASE / "reforms" / "treasury_laws_amendment_capital_productivity_bill_2027.md"
RULES_PATH = BASE / "reforms" / "package" / "01_rule_capital_and_indexation_rules_2027.md"
FFA_PATH   = BASE / "reforms" / "package" / "02_iga_ffa_tax_reform_schedule_2027.md"
EM_PATH    = BASE / "reforms" / "package" / "03_explanatory_memorandum.md"

failures = []

def check(name, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail else ""))
    if not cond:
        failures.append(f"{name}: {detail}")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def round_100_half_up(val: Decimal) -> int:
    return int((val / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * 100)


def main():
    print("=== 1. SHA-256 Provenance & Hash Integrity ===")
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    verified = [s for s in manifest["sources"] if s.get("status") == "verified"]
    check("Manifest source count >= 20", len(verified) >= 20, f"verified={len(verified)}")
    hash_mismatches = 0
    for s in verified:
        p = BASE / s["local_path"]
        if not p.exists() or sha256_file(p) != s["sha256"]:
            hash_mismatches += 1
    check("All SHA-256 hashes match files on disk", hash_mismatches == 0, f"mismatches={hash_mismatches}")

    print("\n=== 2. Formula Dimension Check (s 12AC ITRA 1986) ===")
    # Test deflation (CPI drops 2%), normal inflation (+2.5%), exact $50 midpoint rounding
    def s12ac_next(prev_thresh, cpi_prev, cpi_prev2):
        ratio = max(Decimal("1.000"), Decimal(str(cpi_prev)) / Decimal(str(cpi_prev2)))
        return round_100_half_up(Decimal(str(prev_thresh)) * ratio)

    t_defl = s12ac_next(45000, 98.0, 100.0)
    t_infl = s12ac_next(45000, 102.5, 100.0)   # 46125 -> 46100
    t_mid  = s12ac_next(10000, 100.5, 100.0)   # 10050 -> 10100 (half-up)
    check("s 12AC deflation floor preserves nominal threshold", t_defl == 45000, f"got {t_defl}")
    check("s 12AC 2.5% CPI rounds $45,000 -> $46,100", t_infl == 46100, f"got {t_infl}")
    check("s 12AC $50 midpoint rounds upwards", t_mid == 10100, f"got {t_mid}")

    bill  = BILL_PATH.read_text(encoding="utf-8")
    rules = RULES_PATH.read_text(encoding="utf-8")
    ffa   = FFA_PATH.read_text(encoding="utf-8")
    em    = EM_PATH.read_text(encoding="utf-8")

    print("\n=== 3. Adversarial Drafting Discipline & Cross-File Grep ===")
    for label, text in [("Bill", bill), ("Rules", rules), ("FFA", ffa), ("EM", em)]:
        bad_placeholders = re.findall(r"\b(?:TODO|TBD|INSERT HERE|TO BE CONFIRMED)\b", text)
        check(f"{label}: zero placeholder tags", len(bad_placeholders) == 0, f"found={bad_placeholders}")

    banned_bill_words = re.findall(r"\b(?:Hardened|mathematical optimum|AI-assisted|blockchain|machine learning)\b", bill, re.I)
    check("Bill: zero banned self-praising or tech-buzzword terms", len(banned_bill_words) == 0, f"found={banned_bill_words}")

    # Check Bill does not reference external .md files in operative text
    md_refs_in_bill = re.findall(r"[a-zA-Z0-9_\-]+\.md", bill)
    check("Bill: zero external .md file references in statutory text", len(md_refs_in_bill) == 0, f"found={md_refs_in_bill}")

    # Check fixed statutory ceiling in s 15H (not a range)
    check("Bill s 15H: fixed statutory ceiling ($42.4 billion)", "must not exceed **$42.4 billion**" in bill)

    # Check collision-resolved numbering across package
    check("Bill uses Subdivision 40-BD (not 40-BB)", "Subdivision 40-BD" in bill and "40-155" in bill)
    check("Bill inserts s 12AC after s 12AB", "After section 12AB" in bill and "12AC  Annual CPI indexation" in bill)
    check("Bill inserts Part 3D starting at s 15G and s 15H", "Part 3D—Tax reform" in bill and "15G  Payments" in bill and "15H  Amount" in bill)

    print("\n=== 4. Bi-Directional EM <-> Bill <-> Rules <-> FFA Sync ===")
    sync_checks = [
        ("Part IVC review in Subdiv 40-BD", "40-155(4)" in em and "Part IVC of the *Taxation Administration Act 1953*" in bill),
        ("Part IVC review in s 118-112", "118-112(5)" in em and "118-112" in bill and "Part IVC" in bill),
        ("1 July 2027 market-value cost-base reset", "118-112(2)(b)" in em and "market value* on that day" in bill),
        ("Maintenance-of-Effort & suspension", "15G(5)" in em and "Maintenance-of-Effort condition" in bill and "Maintenance-of-Effort" in ffa),
        ("Privacy de-identification guardrail", "15G(6)" in em and "de-identified, aggregate statistical form" in bill and "section 11" in ffa and "### 11  Privacy-preserving" in rules),
        ("Independent 3-yr review & annual dashboard", "Clause 4" in em and "### 4  Independent review" in bill),
        ("Constitutional s 55 split flag in EM & Bill", "section 55 of the Constitution" in em and "s 55 of the Constitution" in bill),
        ("No CPI+WPI double counting in Rules", "must **not** be added to or combined with the CPI ratio" in rules),
    ]
    for name, ok in sync_checks:
        check(f"Sync: {name}", ok)

    print("\n=== 5. Numerical & Harberger Sync Check (scenario_results.json <-> EM & FFA) ===")
    res = json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))
    s0  = next(s for s in res["scenarios"] if s["name"] == "S0_Baseline")["cumulative_10yr"]
    s3c = next(s for s in res["scenarios"] if s["name"] == "S3_Integrated_Ceiling")["cumulative_10yr"]
    s3r = next(s for s in res["scenarios"] if s["name"] == "S3_Integrated_Realistic")["cumulative_10yr"]
    check("S0_Baseline welfare gain == 0.0 and static net == 0.0", s0["welfare_gain_central_bn"] == 0.0 and s0["consolidated_static_net_bn"] == 0.0)
    check("Harberger triangle calibration (S3 Ceiling < $400B, not overstated linear MEB)", 250.0 < s3c["welfare_gain_central_bn"] < 400.0, f"got ${s3c['welfare_gain_central_bn']:.1f}B")
    check("EM matches S3 Ceiling welfare gain", f"${s3c['welfare_gain_central_bn']:.1f}B" in em, f"expected ${s3c['welfare_gain_central_bn']:.1f}B")
    check("EM matches S3 Realistic welfare gain", f"${s3r['welfare_gain_central_bn']:.1f}B" in em, f"expected ${s3r['welfare_gain_central_bn']:.1f}B")
    check("FFA matches S3 Ceiling 10-yr grant ceiling", f"${s3c['ffa_transition_grants_bn']:.1f} billion" in ffa, f"expected ${s3c['ffa_transition_grants_bn']:.1f} billion")
    check("EM matches static revenue neutrality (-0.001% GDP)", f"{s3c['consolidated_net_pct_gdp']:+.3f}%" in em, f"expected {s3c['consolidated_net_pct_gdp']:+.3f}%")
    check("State repeal conditionality explicitly stated in EM & FFA", "conditional ceiling" in em and "conditional ceiling" in ffa)

    print("\n" + "=" * 60)
    if failures:
        print(f"VALIDATION FAILED ({len(failures)} failures):")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    else:
        print("ALL STAGE 6 VALIDATION GATES PASSED (0 failures). Exit code 0.")
        sys.exit(0)


if __name__ == "__main__":
    main()
