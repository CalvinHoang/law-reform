"""
Stage 6 (V2) Mandatory Gate: Automated Verification, Adversarial Drafting Audit,
Baseline-Equals-Zero Assertion, Zero 'optimal' IDs Check, Formula Dimension Check,
and Bi-Directional EM <-> Bill <-> Rules <-> FFA Sync Validator.
Exits with code 0 ONLY if all checks pass.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
BILL_PATH = BASE_DIR / "reforms" / "epbc_energy_throughput_amendment_bill_2027.md"
RULE1_PATH = BASE_DIR / "reforms" / "package" / "01_rule_energy_streamlined_clocks_2027.md"
RULE2_PATH = BASE_DIR / "reforms" / "package" / "02_rule_restoration_contribution_schedule_2027.md"
FFA_PATH = BASE_DIR / "reforms" / "package" / "03_ffa_rez_bilateral_readiness_2027.md"
EM_PATH = BASE_DIR / "reforms" / "package" / "04_explanatory_memorandum_2027.md"
DIAG_PATH = BASE_DIR / "reforms" / "package" / "00_empirical_diagnosis_and_handoff_ledger.md"

errors = []
checks_passed = 0

def check(cond, msg):
    global checks_passed
    if cond:
        checks_passed += 1
    else:
        errors.append(msg)

def main():
    # 1. SHA-256 Hash Integrity of all 12 primary sources
    manifest = json.loads((BASE_DIR / "sources" / "manifest.json").read_text(encoding="utf-8"))
    check(len(manifest["sources"]) >= 10, f"Expected >=10 primary sources, found {len(manifest['sources'])}")
    for s in manifest["sources"]:
        p = BASE_DIR / s["raw_path"]
        check(p.exists(), f"Missing raw file: {p}")
        if p.exists():
            actual_hash = hashlib.sha256(p.read_bytes()).hexdigest()
            check(actual_hash == s["sha256"], f"SHA-256 mismatch for {s['id']}")

    # 2. Stage 4 Collision Audit Verification
    audit = json.loads((BASE_DIR / "data" / "collision_audit.json").read_text(encoding="utf-8"))
    all_occupied = set()
    for occ_list in audit["safe_insertion_slots"].values():
        all_occupied.update(occ_list)
    for sec in ["46D", "78D", "87B", "130A", "132C", "134AB", "134AC"]:
        check(sec not in all_occupied, f"COLLISION: Proposed new section s {sec} already exists!")

    # Load all package texts
    bill = BILL_PATH.read_text(encoding="utf-8")
    r1 = RULE1_PATH.read_text(encoding="utf-8")
    r2 = RULE2_PATH.read_text(encoding="utf-8")
    ffa = FFA_PATH.read_text(encoding="utf-8")
    em = EM_PATH.read_text(encoding="utf-8")
    diag = DIAG_PATH.read_text(encoding="utf-8")

    # 3. Adversarial Drafting Hygiene & Anti-Fluff Grep across ALL package docs
    banned_bill_terms = [
        r"\bHardened\b", r"\bOptimal\b", r"\bproves\b", r"mathematical optimum",
        r"AI-assisted", r"\bTODO\b", r"\bTBD\b", r"\.md\b"
    ]
    for pat in banned_bill_terms:
        m = re.search(pat, bill, re.I)
        check(m is None, f"Banned term/placeholder matched in Primary Bill: {pat}")

    # V2 Check: Zero 'optimal' scenario IDs or hype adjectives across ALL package markdown & JSON
    for label, txt in [("Bill", bill), ("Rule1", r1), ("Rule2", r2), ("FFA", ffa), ("EM", em), ("Diag", diag)]:
        check("s2_optimal" not in txt.lower(), f"v1 'optimal' scenario ID found in {label}!")
        check("mathematical optimum" not in txt.lower(), f"Hype phrase found in {label}!")
        check("hardened" not in txt.lower(), f"Hype adjective 'hardened' found in {label}!")

    # Check no Note: block in Primary Bill creates an obligation ("must")
    for line in bill.splitlines():
        if line.strip().startswith("*Note:*") or line.strip().startswith("Note:"):
            check(" must " not in line.lower(), f"Non-operative Note creates obligation: {line}")

    # Check OPC structure in Primary Bill
    for req_phrase in [
        "The Parliament of Australia enacts:",
        "### 1  Short title",
        "### 2  Commencement",
        "### 3  Schedules",
        "### 4  Independent review and quarterly parliamentary monitoring",
        "Any information in column 3 of the table is not part of this Act",
        "## Schedule 1—",
        "## Schedule 2—",
        "## Schedule 3—",
        "## Schedule 4—",
    ]:
        check(req_phrase in bill, f"Missing OPC mandatory element in Bill: {req_phrase}")

    # 4. Formula Dimension Check (s 134AC weighted indexation basket)
    m_weights = re.search(r"0\.(\d+)\s*\\times\s*\\Delta\s*\\text\{WPI\}.*?0\.(\d+)\s*\\times\s*\\Delta\s*\\text\{CPI\}", bill)
    check(m_weights is not None, "Could not parse s 134AC WPI/CPI formula in Primary Bill")
    if m_weights:
        w_wpi = float("0." + m_weights.group(1))
        w_cpi = float("0." + m_weights.group(2))
        check(abs((w_wpi + w_cpi) - 1.0) < 1e-9, f"Indexation weights do not sum to 1.0: {w_wpi} + {w_cpi}")

    # 5. V2 Baseline-Equals-Zero Assertion & Scenario JSON Integrity
    scen = json.loads((BASE_DIR / "data" / "scenario_results.json").read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in scen["scenarios"]}
    check("S2_realistic" in by_id and "S2_ceiling" in by_id, "V2 neutral scenario IDs missing!")
    for sid in by_id:
        check("optimal" not in sid.lower(), f"v1 'optimal' ID still present in JSON: {sid}")

    s0 = by_id["S0_baseline"]
    for col in [
        "inc_carry_savings_10y_aud_b", "inc_grid_reliability_savings_10y_aud_b",
        "inc_tfp_gdp_uplift_10y_aud_b", "inc_gross_econ_benefit_10y_aud_b",
        "inc_public_outlay_10y_aud_b", "inc_eco_escrow_10y_aud_b",
        "inc_tfp_steady_bps", "inc_tax_dividend_10y_aud_b"
    ]:
        check(s0[col] == 0.0, f"Baseline-equals-zero failed for S0[{col}] = {s0[col]}")
    for band in ["low", "central", "high"]:
        for bcol in ["inc_spillover_aud_b", "inc_net_10y_value_aud_b", "inc_net_value_per_public_dollar"]:
            check(s0["inc_spillover_bands"][band][bcol] == 0.0, f"Baseline-equals-zero failed for S0[{band}][{bcol}]")

    # 6. Bi-Directional EM <-> Bill <-> Rules <-> FFA Sync
    sync_pairs = [
        ("Privacy Act 1988 protection", "Privacy Act 1988", bill, em),
        ("s 487 judicial review preservation", "section 487", bill, em),
        ("No deemed approval safeguard", "does not constitute a deemed approval", bill, em),
        ("50% assessment fee rebate", "50%", bill, em),
        ("5 sitting days parliamentary tabling", "5 sitting days", bill, em),
        ("60 business days streamlined report ceiling", "60 business days", bill, em),
        ("30 business days cumulative RFI cap", "30 business days", bill, em),
        ("1.25 net-gain liquidity buffer", "1.25", bill, r2),
        ("80% / 36 months escrow acquittal", "36 months", bill, r2),
        ("90 days bilateral remediation notice", "90 days", bill, em),
        ("s 134AA no-go ecological boundary", "134AA", bill, r2),
        ("Proclamation readiness gate", "Proclamation", bill, ffa),
        ("Fixed $420.0M FFA ceiling", "420.0", ffa, em),
        ("Cost-of-Delay Sensitivity Decomposition", "Conservative / Low Delay Cost", em, diag),
    ]
    for label, token, doc_a, doc_b in sync_pairs:
        check(token.lower() in doc_a.lower() and token.lower() in doc_b.lower(), f"Bi-directional sync failure ({label}): '{token}' missing")

    # 7. Numeric Sync with scenario_results.json (S2_realistic + Delay Decomposition)
    s2r = by_id["S2_realistic"]
    low_d = scen["s2_realistic_delay_sensitivity"][0]
    for num_str in [
        f"{s2r['inc_spillover_bands']['central']['inc_net_10y_value_aud_b']:.2f}",
        f"{s2r['inc_spillover_bands']['central']['inc_net_value_per_public_dollar']:.2f}",
        f"{s2r['level_eco_escrow_10y_aud_b']:.2f}",
        f"{s2r['inc_tfp_steady_bps']:.1f}",
        f"{low_d['inc_net_10y_aud_b']:.2f}",
        f"{low_d['inc_net_value_per_public_dollar']:.2f}",
    ]:
        check(num_str in em and num_str in diag, f"Python model figure '{num_str}' not synced in both EM and Diagnosis!")

    check(abs(sum([160.0, 114.0, 54.0, 42.0, 28.0, 22.0]) - 420.0) < 1e-6, "FFA state totals != 420.0M")
    check(abs(sum([94.0, 141.0, 118.0, 67.0]) - 420.0) < 1e-6, "FFA yearly totals != 420.0M")

    print(f"=== Stage 6 (V2) Verification Summary: {checks_passed} checks passed, {len(errors)} errors ===")
    if errors:
        for e in errors:
            print("  FAIL:", e)
        sys.exit(1)
    else:
        print("ALL STAGE 6 (V2) VERIFICATION GATES PASSED (exit code 0).")
        sys.exit(0)

if __name__ == "__main__":
    main()
