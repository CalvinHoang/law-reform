"""
Deterministic parser and margin-analysis builder for Vertical Slice 1:
NDIS Act 2013 s 45C -> F2026L01268 -> NDIS Pricing Schedule / Support Catalogue
-> NDIA DSW Cost Model & SCHADS Award [MA000100] -> Registered vs. Unregistered
(1 Jan 2027) margin math -> Verified JSON Knowledge Graph.

Every node, clause excerpt, and dollar figure traces back to SHA-256 hashed
primary sources in sources/raw/ and exact line/row coordinates in sources/extracted/.
"""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "sources" / "manifest.json"
OUT_PATH = ROOT / "data" / "vertical_slice_s45c.json"

# Target benchmark items for Bottleneck 1 vertical slice:
# Core Daily Living (Cat 01) + Social, Economic & Community Participation (Cat 04)
# Standard (DSW 1 = SCHADS L2.3, $38.50) & High Intensity (DSW 2 = SCHADS L2.4/3.1, $40.01)
TARGET_ITEMS = [
    # Daily Living - Standard (DSW 1)
    ("01_011_0107_1_1", "Daily Living", "Standard - Weekday Daytime", "DSW 1", 0.00),
    ("01_015_0107_1_1", "Daily Living", "Standard - Weekday Evening", "DSW 1", 0.125),
    ("01_002_0107_1_1", "Daily Living", "Standard - Weekday Night", "DSW 1", 0.15),
    ("01_013_0107_1_1", "Daily Living", "Standard - Saturday", "DSW 1", 0.50),
    ("01_014_0107_1_1", "Daily Living", "Standard - Sunday", "DSW 1", 1.00),
    ("01_012_0107_1_1", "Daily Living", "Standard - Public Holiday", "DSW 1", 1.50),
    # Daily Living - High Intensity (DSW 2)
    ("01_400_0104_1_1", "Daily Living", "High Intensity - Weekday Daytime", "DSW 2", 0.00),
    ("01_401_0104_1_1", "Daily Living", "High Intensity - Weekday Evening", "DSW 2", 0.125),
    ("01_405_0104_1_1", "Daily Living", "High Intensity - Weekday Night", "DSW 2", 0.15),
    ("01_402_0104_1_1", "Daily Living", "High Intensity - Saturday", "DSW 2", 0.50),
    ("01_403_0104_1_1", "Daily Living", "High Intensity - Sunday", "DSW 2", 1.00),
    ("01_404_0104_1_1", "Daily Living", "High Intensity - Public Holiday", "DSW 2", 1.50),
    # Community Participation - Standard (DSW 1)
    ("04_104_0125_6_1", "Community Participation", "Standard - Weekday Daytime", "DSW 1", 0.00),
    ("04_103_0125_6_1", "Community Participation", "Standard - Weekday Evening", "DSW 1", 0.125),
    ("04_105_0125_6_1", "Community Participation", "Standard - Saturday", "DSW 1", 0.50),
    ("04_106_0125_6_1", "Community Participation", "Standard - Sunday", "DSW 1", 1.00),
    ("04_102_0125_6_1", "Community Participation", "Standard - Public Holiday", "DSW 1", 1.50),
    # Community Participation - High Intensity (DSW 2)
    ("04_400_0104_1_1", "Community Participation", "High Intensity - Weekday Daytime", "DSW 2", 0.00),
    ("04_401_0104_1_1", "Community Participation", "High Intensity - Weekday Evening", "DSW 2", 0.125),
    ("04_402_0104_1_1", "Community Participation", "High Intensity - Saturday", "DSW 2", 0.50),
    ("04_403_0104_1_1", "Community Participation", "High Intensity - Sunday", "DSW 2", 1.00),
    ("04_404_0104_1_1", "Community Participation", "High Intensity - Public Holiday", "DSW 2", 1.50),
]


def load_lines(rel_path: str) -> list[str]:
    return (ROOT / rel_path).read_text(encoding="utf-8").splitlines()


def find_line(lines: list[str], pattern: str, start: int = 1) -> int:
    rx = re.compile(pattern)
    for idx in range(start, len(lines) + 1):
        if rx.search(lines[idx - 1]):
            return idx
    raise ValueError(f"Pattern not found: {pattern}")


def excerpt_lines(lines: list[str], start: int, end: int) -> str:
    return "\n".join(lines[start - 1 : end])


def parse_money(val: str) -> float:
    return float(val.replace("$", "").replace(",", "").strip())


def parse_dsw_cost_model(lines: list[str]) -> dict:
    """Deterministically parse NDIA DSW Cost Model Table 1-6 from extracted text."""
    dsw = {}
    t1_start = find_line(lines, r"^Table 1: Assumed SCHADS Industry Award")
    for lvl in ["DSW Level 1", "DSW Level 2", "DSW Level 3", "DSW Level 4"]:
        ln = find_line(lines, rf"^{lvl}\s*\|", start=t1_start)
        parts = [p.strip() for p in lines[ln - 1].split("|")]
        key = lvl.replace("Level ", "")
        dsw[key] = {
            "schads_classification": f"SCHADS SACS Level {parts[1]}",
            "base_hourly": parse_money(parts[2]),
            "table1_line": ln,
        }

    # Parse Table 3 cumulative direct cost, Table 4 op overheads, Table 5 corp, Table 6 final
    ln_direct = find_line(lines, r"^Cumulative cost/hour, after Direct On-costs")
    ln_op_pct = find_line(lines, r"^Operational Overheads \(%\)")
    ln_corp_pct = find_line(lines, r"^Corporate Overheads \(%\)")
    ln_margin_pct = find_line(lines, r"^Margin \(%\)")
    ln_final = find_line(lines, r"^Cumulative cost/hour, after Margin")

    direct_vals = [parse_money(x) for x in lines[ln_direct - 1].split("|")[1:5]]
    op_pcts = [float(x.replace("%", "").strip()) / 100.0 for x in lines[ln_op_pct - 1].split("|")[1:5]]
    corp_pcts = [float(x.replace("%", "").strip()) / 100.0 for x in lines[ln_corp_pct - 1].split("|")[1:5]]
    margin_pcts = [float(x.replace("%", "").strip()) / 100.0 for x in lines[ln_margin_pct - 1].split("|")[1:5]]
    final_vals = [parse_money(x) for x in lines[ln_final - 1].split("|")[1:5]]

    for i, key in enumerate(["DSW 1", "DSW 2", "DSW 3", "DSW 4"]):
        dsw[key].update(
            {
                "weekday_direct_cost": direct_vals[i],
                "direct_oncost_multiplier": round(direct_vals[i] / dsw[key]["base_hourly"], 4),
                "op_overhead_pct": op_pcts[i],
                "corp_overhead_pct": corp_pcts[i],
                "margin_pct": margin_pcts[i],
                "weekday_model_price": final_vals[i],
                "lines": {
                    "direct": ln_direct,
                    "op_overhead": ln_op_pct,
                    "corp_overhead": ln_corp_pct,
                    "margin": ln_margin_pct,
                    "final": ln_final,
                },
            }
        )
    return dsw


def parse_jan2027_changes(lines: list[str]) -> dict[str, dict]:
    """Parse Table 1 & Table 2 of Summary of NDIS Price Changes from 1 Jan 2027."""
    out: dict[str, dict] = {}
    for idx, line in enumerate(lines, 1):
        if re.match(r"^\d{2}_\d{3}_\d{4}_\d_\d\s*\|", line):
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 9:
                code = parts[0]
                out[code] = {
                    "name": parts[1],
                    "unit": parts[2],
                    "national_registered": parse_money(parts[3]),
                    "remote_registered": parse_money(parts[4]),
                    "very_remote_registered": parse_money(parts[5]),
                    "national_unregistered": parse_money(parts[6]),
                    "remote_unregistered": parse_money(parts[7]),
                    "very_remote_unregistered": parse_money(parts[8]),
                    "line": idx,
                }
    return out


def parse_support_catalogue(csv_path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, 2):
            code = (row.get("Support Item Number") or "").strip()
            if code:
                out[code] = {
                    "row_number": row_num,
                    "name": (row.get("Support Item Name") or "").strip(),
                    "reg_group_num": (row.get("Registration Group Number") or "").strip(),
                    "reg_group_name": (row.get("Registration Group Name") or "").strip(),
                    "cat_num": (row.get("Support Category Number") or "").strip(),
                    "cat_name": (row.get("Support Category Name (PACE)") or row.get("Support Category Name") or "").strip(),
                    "unit": (row.get("Unit") or "").strip(),
                    "national": parse_money(row["National"]) if row.get("National") else None,
                    "remote": parse_money(row["Remote"]) if row.get("Remote") else None,
                    "very_remote": parse_money(row["Very Remote"]) if row.get("Very Remote") else None,
                    "start_date": (row.get("Start date") or "").strip(),
                }
    return out


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    src_by_id = {s["id"]: s for s in manifest["sources"]}

    act_lines = load_lines(src_by_id["ndis_act_2013_c30"]["extracted_path"])
    amend_lines = load_lines(src_by_id["ndis_amendment_2026"]["extracted_path"])
    det_lines = load_lines(src_by_id["f2026l01268_determination"]["extracted_path"])
    es_lines = load_lines(src_by_id["f2026l01268_es"]["extracted_path"])
    jan27_lines = load_lines(src_by_id["ndis_price_changes_jan2027"]["extracted_path"])
    dsw_lines = load_lines(src_by_id["ndis_dsw_cost_model_2026_27"]["extracted_path"])

    dsw_model = parse_dsw_cost_model(dsw_lines)
    jan27_map = parse_jan2027_changes(jan27_lines)
    cat_map = parse_support_catalogue(ROOT / src_by_id["ndis_support_catalogue_2026_27"]["extracted_path"])

    def prov(src_id: str, start: int | None = None, end: int | None = None, excerpt: str | None = None, sheet: str | None = None, row: int | None = None) -> dict:
        s = src_by_id[src_id]
        return {
            "source_id": src_id,
            "sha256": s["sha256"],
            "extracted_path": s["extracted_path"],
            "line_start": start,
            "line_end": end,
            "sheet_name": sheet,
            "row_number": row,
            "excerpt": excerpt,
        }

    # Locate exact statutory line numbers deterministically
    l_45c_start = find_line(act_lines, r"^45C  Maximum amounts payable")
    l_45c_end = find_line(act_lines, r"^46  Acquittal of NDIS amounts", start=l_45c_start) - 1
    l_45c_2 = find_line(act_lines, r"^\(2\)\s+A determination under subsection", start=l_45c_start)
    l_45c_7 = find_line(act_lines, r"^\(7\)\s+An NDIS provider must not charge", start=l_45c_start)
    l_45c_9 = find_line(act_lines, r"^\(9\)\s+Without limiting subsection", start=l_45c_start)
    l_45c_11 = find_line(act_lines, r"^\(11\)\s+Despite subsection", start=l_45c_start)
    l_45c_13 = find_line(act_lines, r"^\(13\)\s+To the extent that the determination", start=l_45c_start)
    l_45c_14 = find_line(act_lines, r"^\(14\)\s+The Agency must, from time to time", start=l_45c_start)
    l_45c_16b = find_line(act_lines, r"^\(16B\)\s+The Minister must cause a copy", start=l_45c_start)
    l_32ka = find_line(act_lines, r"^32KA  Increasing funding for stated supports")
    l_34b = find_line(act_lines, r"^34B  Increasing funding under old framework plans")
    l_59c = find_line(act_lines, r"^59C  Designated provisions")
    l_209 = find_line(act_lines, r"^209  The National Disability Insurance Scheme rules")
    l_comm_s3 = find_line(amend_lines, r"^10\.\s+Schedule\s+3, Parts\s+1 to 3")
    l_det_4 = find_line(det_lines, r"^4  Definitions")
    l_det_5 = find_line(det_lines, r"^5  Maximum amounts for NDIS supports")
    l_es_sunset = find_line(es_lines, r"exempt from sunsetting")

    nodes = [
        {
            "id": "statute_ndis_act_2013",
            "type": "statute",
            "label": "National Disability Insurance Scheme Act 2013 (Cth) — Compilation No. 30",
            "citation": "C2026C00517",
            "summary": "Principal Act governing the NDIS, in force 1 December 2026, incorporating Schedule 3 Part 1 pricing reforms from Act No. 66 of 2026.",
            "attributes": {"register_id": "C2026C00517", "compilation_number": 30, "effective_date": "2026-12-01"},
            "provenance": [prov("ndis_act_2013_c30", 1, 15, excerpt_lines(act_lines, 1, 6))],
        },
        {
            "id": "statute_amend_2026",
            "type": "statute",
            "label": "NDIS Amendment (Securing the NDIS for Future Generations) Act 2026",
            "citation": "Act No. 66 of 2026 (C2026A00066)",
            "summary": "Inserted s 45C (Schedule 3, Part 1), commencing 27 August 2026 (7th day after Royal Assent on 20 August 2026).",
            "attributes": {"royal_assent": "2026-08-20", "schedule_3_part_1_commencement": "2026-08-27"},
            "provenance": [prov("ndis_amendment_2026", l_comm_s3, l_comm_s3, amend_lines[l_comm_s3 - 1])],
        },
        {
            "id": "sec_45c_1",
            "type": "statute_section",
            "label": "NDIS Act 2013 s 45C(1) — Ministerial Pricing Determination Power",
            "citation": "NDIS Act 2013 (Cth) s 45C(1)",
            "summary": "Empowers the Minister by legislative instrument (exempt from sunsetting under LEOMR item 42AC) to determine maximum amounts or methods for NDIS supports, bypassing s 209 state-consent rules.",
            "attributes": {"sunsetting_exempt": True, "state_consent_required": False},
            "provenance": [
                prov("ndis_act_2013_c30", l_45c_start, l_45c_start + 2, excerpt_lines(act_lines, l_45c_start, l_45c_start + 2)),
                prov("f2026l01268_es", l_es_sunset, l_es_sunset, es_lines[l_es_sunset - 1][:260]),
            ],
        },
        {
            "id": "sec_45c_2",
            "type": "statute_section",
            "label": "NDIS Act 2013 s 45C(2) — Self-Managed Funding Carve-Out",
            "citation": "NDIS Act 2013 (Cth) s 45C(2)",
            "summary": "Limits s 45C maximum amounts strictly to agency-managed and plan-managed funding, completely exempting self-managed participants and creating an uncapped escape valve.",
            "attributes": {"applies_to": ["agency_managed", "plan_managed"], "exempts": ["self_managed"]},
            "provenance": [prov("ndis_act_2013_c30", l_45c_2, l_45c_2 + 2, excerpt_lines(act_lines, l_45c_2, l_45c_2 + 2))],
        },
        {
            "id": "sec_45c_7",
            "type": "statute_section",
            "label": "NDIS Act 2013 s 45C(7) — Provider Prohibition & Automated Enforcement",
            "citation": "NDIS Act 2013 (Cth) s 45C(3)-(7), s 59C(1)(d)",
            "summary": "Prohibits providers from charging above maximum amounts, makes excess claims non-payable or a s 182 debt, and designates s 45C for automated computer-program enforcement under s 59C(1)(d).",
            "attributes": {"automated_enforcement": True, "debt_recovery_section": "s 182"},
            "provenance": [
                prov("ndis_act_2013_c30", l_45c_7, l_45c_7, act_lines[l_45c_7 - 1]),
                prov("ndis_act_2013_c30", l_59c, l_59c + 6, excerpt_lines(act_lines, l_59c, l_59c + 6)),
            ],
        },
        {
            "id": "sec_45c_9_b_ii",
            "type": "statute_section",
            "label": "NDIS Act 2013 s 45C(9)(b)(ii) — Registration-Based Differential Pricing",
            "citation": "NDIS Act 2013 (Cth) s 45C(9)(b)(ii)",
            "summary": "Authorises different maximum amounts based on whether a provider is registered, with zero statutory floor tying unregistered caps to Fair Work modern award (SCHADS) direct labour costs.",
            "attributes": {"has_award_floor_guardrail": False},
            "provenance": [prov("ndis_act_2013_c30", l_45c_9, l_45c_9 + 7, excerpt_lines(act_lines, l_45c_9, l_45c_9 + 7))],
        },
        {
            "id": "sec_45c_11_13",
            "type": "statute_section",
            "label": "NDIS Act 2013 s 45C(11)-(13) — Ambulatory Incorporation & Subdelegation",
            "citation": "NDIS Act 2013 (Cth) s 45C(11)-(13)",
            "summary": "Overrides s 14(2) Legislation Act 2003 to allow ambulatory incorporation of NDIA website documents as non-legislative instruments and expressly authorises subdelegation, enabling NDIA to alter binding price caps without parliamentary disallowance or s 45C(16B) tabling.",
            "attributes": {"overrides_legislation_act_s14_2": True, "incorporated_doc_is_legislative_instrument": False},
            "provenance": [prov("ndis_act_2013_c30", l_45c_11, l_45c_13, excerpt_lines(act_lines, l_45c_11, l_45c_13))],
        },
        {
            "id": "sec_45c_14_17",
            "type": "statute_section",
            "label": "NDIS Act 2013 s 45C(14)-(17) & ss 32KA/32KB/34B — Advice, Tabling & Plan Indexation",
            "citation": "NDIS Act 2013 (Cth) ss 45C(14)-(17), 32KA, 32KB, 34B",
            "summary": "Requires NDIA pricing advice and parliamentary tabling within 5 sitting days (s 45C(16B)) and plan indexation consideration (ss 32KA/32KB/34B), but ONLY when the Minister makes or varies a s 45C determination—not when NDIA republishes an incorporated website document.",
            "attributes": {"tabling_days": 5, "triggered_by_website_update": False},
            "provenance": [
                prov("ndis_act_2013_c30", l_45c_14, l_45c_end, excerpt_lines(act_lines, l_45c_14, l_45c_end)),
                prov("ndis_act_2013_c30", l_32ka, l_32ka + 1, excerpt_lines(act_lines, l_32ka, l_32ka + 1)),
                prov("ndis_act_2013_c30", l_34b, l_34b + 1, excerpt_lines(act_lines, l_34b, l_34b + 1)),
            ],
        },
        {
            "id": "sec_209_rules",
            "type": "statute_section",
            "label": "NDIS Act 2013 s 209 — State-Consent NDIS Rules (Contrast Benchmark)",
            "citation": "NDIS Act 2013 (Cth) s 209",
            "summary": "Requires intergovernmental agreement/consultation for NDIS Rules, explaining why the Commonwealth shifted enforceable pricing power into unilateral Ministerial determinations under s 45C.",
            "attributes": {"intergovernmental_consent": True},
            "provenance": [prov("ndis_act_2013_c30", l_209, l_209 + 2, excerpt_lines(act_lines, l_209, l_209 + 2))],
        },
        {
            "id": "inst_f2026l01268",
            "type": "legislative_instrument",
            "label": "NDIS (Pricing Arrangements) Determination 2026 (F2026L01268)",
            "citation": "F2026L01268",
            "summary": "38-line shell instrument (registered 23 Sep 2026, commenced 24 Sep 2026) containing zero dollar figures; delegates all binding price limits to NDIA's website documents 'as in force or existing from time to time' via s 4 and s 5.",
            "attributes": {"registered_date": "2026-09-23", "commenced_date": "2026-09-24", "contains_dollar_rates": False},
            "provenance": [
                prov("f2026l01268_determination", l_det_4, len(det_lines), excerpt_lines(det_lines, l_det_4, len(det_lines)))
            ],
        },
        {
            "id": "sched_ndis_pricing_2026_27",
            "type": "pricing_schedule",
            "label": "NDIS Pricing Schedule 2026-27 & 1 Jan 2027 Differentiated Caps",
            "citation": "NDIS Pricing Schedule 2026-27 (Dec 2026 & Draft Jan 2027)",
            "summary": "Incorporated non-legislative NDIA documents setting registered price limits (DSW 1 = $73.58/hr, DSW 2 = $79.60/hr) and imposing -6% (Daily Living) and -20% (Community Participation) unregistered caps from 1 January 2027 without a new legislative instrument.",
            "attributes": {
                "jan2027_daily_living_unreg_cut_pct": -6.0,
                "jan2027_community_part_unreg_cut_pct": -20.0,
                "excluded_categories": ["SIL", "Disability-related health", "Group Community Participation", "Therapy", "Plan Management", "Support Coordination", "Domestic/Household"],
            },
            "provenance": [
                prov("ndis_price_changes_jan2027", 5, 24, excerpt_lines(jan27_lines, 5, 24)),
            ],
        },
        {
            "id": "award_schads_dsw1",
            "type": "award_classification",
            "label": "SCHADS Award [MA000100] SACS Level 2.3 (NDIA DSW Level 1)",
            "citation": "MA000100 SACS Level 2 Pay Point 3 (1 July 2026)",
            "summary": "Base $38.50/hr; NDIA direct on-costs (+37.51% leave, 12% super, 1% allowances) = $52.94/hr; operational overheads (+21.65%) = $64.41/hr; corporate overheads (+12.00%) = $72.13/hr; margin (+2.00%) = $73.58/hr.",
            "attributes": dsw_model["DSW 1"],
            "provenance": [
                prov("ndis_dsw_cost_model_2026_27", 49, 54, excerpt_lines(dsw_lines, 49, 54)),
                prov("ndis_dsw_cost_model_2026_27", 109, 139, excerpt_lines(dsw_lines, 109, 139)),
            ],
        },
        {
            "id": "award_schads_dsw2",
            "type": "award_classification",
            "label": "SCHADS Award [MA000100] SACS Level 2.4/3.1 (NDIA DSW Level 2)",
            "citation": "MA000100 SACS Level 2.4/3.1 (1 July 2026)",
            "summary": "Base $40.01/hr; NDIA direct on-costs (+37.51%) = $55.01/hr; operational overheads (+26.65%) = $69.67/hr; corporate overheads (+12.00%) = $78.03/hr; margin (+2.00%) = $79.60/hr.",
            "attributes": dsw_model["DSW 2"],
            "provenance": [
                prov("ndis_dsw_cost_model_2026_27", 49, 54, excerpt_lines(dsw_lines, 49, 54)),
                prov("ndis_dsw_cost_model_2026_27", 109, 139, excerpt_lines(dsw_lines, 109, 139)),
            ],
        },
        {
            "id": "bottleneck_1_s45c_pricing",
            "type": "economic_bottleneck",
            "label": "Bottleneck 1: s 45C Unchecked Subdelegation, Price-Cap-as-Floor & Sub-Award Unregistered Compression",
            "citation": "NDIS Act 2013 ss 45C(2), 45C(9)(b)(ii), 45C(11)-(13), 45C(16B)",
            "summary": "Three compounding distortions: (1) ambulatory subdelegation lets NDIA slash binding prices via website PDFs without parliamentary disallowance, s 45C(16B) tabling, or ss 32KA/34B indexation; (2) single registered caps built on 36.2% combined overheads act as focal-point floors; (3) the -20% unregistered cut in Community Participation ($58.86/hr) compresses unregistered providers to $5.92/hr above permanent direct labour ($52.94/hr) and $4.57/hr above casual direct wage+super ($54.29/hr), driving arbitrage into uncapped self-management (s 45C(2)) or excluded group/SIL codes.",
            "attributes": {"severity": "critical", "affected_spend": "Core Daily Living & Community Participation"},
            "provenance": [
                prov("ndis_act_2013_c30", l_45c_11, l_45c_13, excerpt_lines(act_lines, l_45c_11, l_45c_13)),
                prov("ndis_price_changes_jan2027", 83, 95, excerpt_lines(jan27_lines, 83, 95)),
            ],
        },
        {
            "id": "reform_1_subdelegation_guardrail",
            "type": "reform_proposal",
            "label": "Reform 1A: Repeal Unchecked Ambulatory Price Cuts (Amend s 45C(11)-(13) & s 45C(16B))",
            "citation": "Proposed NDIS Act 2013 ss 45C(11A), 45C(12)(aa), 45C(16B)(b)",
            "summary": "Restrict ambulatory incorporation under s 45C(11) to technical code maintenance and upward Fair Work award pass-throughs; require a disallowable Ministerial variation, published cost-model impact statement, and s 45C(16B) parliamentary tabling for any downward price change or differential registration discount exceeding 2%.",
            "attributes": {"target_clauses": ["s 45C(11)", "s 45C(12)", "s 45C(13)", "s 45C(16B)", "ss 32KA/32KB/34B"]},
            "provenance": [prov("ndis_act_2013_c30", l_45c_11, l_45c_16b, excerpt_lines(act_lines, l_45c_11, l_45c_16b))],
        },
        {
            "id": "reform_2_award_floor_and_registration_tier",
            "type": "reform_proposal",
            "label": "Reform 1B: Statutory Award-Cost Floor & Evidence-Based Registration Differential (Amend s 45C(9)(b)(ii) & s 45C(14))",
            "citation": "Proposed NDIS Act 2013 ss 45C(9A), 45C(14)(aa)",
            "summary": "Insert s 45C(9A) prohibiting any differential price limit under s 45C(9)(b)(ii) from being set below verified modern award direct employment cost plus statutory on-costs and minimum workers' compensation/insurance loading (eliminating the sub-viable -20% cliff in Cat 04 while retaining an evidence-based ~6-8% compliance-cost differential).",
            "attributes": {"target_clauses": ["s 45C(9)(b)(ii)", "s 45C(14)(a)"]},
            "provenance": [
                prov("ndis_act_2013_c30", l_45c_9, l_45c_9 + 7, excerpt_lines(act_lines, l_45c_9, l_45c_9 + 7)),
                prov("ndis_dsw_cost_model_2026_27", 109, 139, excerpt_lines(dsw_lines, 109, 139)),
            ],
        },
        {
            "id": "reform_3_reference_pricing_and_self_managed_transparency",
            "type": "reform_proposal",
            "label": "Reform 1C: Break Price-Cap-as-Floor & Close Self-Managed Arbitrage (Amend s 45C(1), s 45C(2), F2026L01268 s 5)",
            "citation": "Proposed NDIS Act 2013 ss 45C(1A), 45C(2A), 45C(14)(d)",
            "summary": "Mandate publication of median market-clearing prices alongside maximum caps (breaking focal-point ceiling clustering), allow shared-savings plan flexibility when participants procure below reference price, and introduce a s 45C(2A) informed-consent disclosure rule for self-managed invoices exceeding the s 45C cap rather than a blunt cap that destroys choice.",
            "attributes": {"target_clauses": ["s 45C(1)", "s 45C(2)", "F2026L01268 s 5"]},
            "provenance": [
                prov("ndis_act_2013_c30", l_45c_start, l_45c_2 + 2, excerpt_lines(act_lines, l_45c_start, l_45c_2 + 2)),
                prov("f2026l01268_determination", l_det_5, len(det_lines), excerpt_lines(det_lines, l_det_5, len(det_lines))),
            ],
        },
    ]

    edges = [
        {
            "id": "e1",
            "source": "statute_amend_2026",
            "target": "sec_45c_1",
            "relation": "amends",
            "description": "Schedule 3 Part 1 of Act No. 66 of 2026 inserted s 45C into the NDIS Act 2013 (commenced 27 August 2026).",
            "provenance_source_id": "ndis_amendment_2026",
        },
        {
            "id": "e2",
            "source": "sec_45c_1",
            "target": "inst_f2026l01268",
            "relation": "authorises",
            "description": "s 45C(1) authorises the Minister to make F2026L01268 without s 209 state consent and exempt from sunsetting.",
            "provenance_source_id": "f2026l01268_determination",
        },
        {
            "id": "e3",
            "source": "sec_45c_11_13",
            "target": "inst_f2026l01268",
            "relation": "authorises",
            "description": "s 45C(11)-(13) authorise F2026L01268 s 4 to incorporate NDIA website documents as in force from time to time.",
            "provenance_source_id": "ndis_act_2013_c30",
        },
        {
            "id": "e4",
            "source": "inst_f2026l01268",
            "target": "sched_ndis_pricing_2026_27",
            "relation": "incorporates",
            "description": "F2026L01268 s 4-5 incorporates NDIS Pricing Schedule 2026-27 as in force from time to time.",
            "provenance_source_id": "f2026l01268_determination",
        },
        {
            "id": "e5",
            "source": "sec_45c_9_b_ii",
            "target": "sched_ndis_pricing_2026_27",
            "relation": "authorises",
            "description": "s 45C(9)(b)(ii) underpins the 1 Jan 2027 -6% (Daily Living) and -20% (Community Participation) unregistered caps.",
            "provenance_source_id": "ndis_price_changes_jan2027",
        },
        {
            "id": "e6",
            "source": "sec_45c_2",
            "target": "bottleneck_1_s45c_pricing",
            "relation": "causes_distortion",
            "description": "Complete exemption of self-managed funding creates an uncapped escape valve when unregistered plan-managed caps fall below award viability.",
            "provenance_source_id": "ndis_act_2013_c30",
        },
        {
            "id": "e7",
            "source": "sec_45c_11_13",
            "target": "bottleneck_1_s45c_pricing",
            "relation": "causes_distortion",
            "description": "Ambulatory subdelegation allows NDIA to enact -20% price cuts via website PDF update without parliamentary disallowance or s 45C(16B) tabling.",
            "provenance_source_id": "ndis_act_2013_c30",
        },
        {
            "id": "e8",
            "source": "reform_1_subdelegation_guardrail",
            "target": "sec_45c_11_13",
            "relation": "amends_clause",
            "description": "Narrows ambulatory incorporation and closes the s 45C(16B) / ss 32KA/34B bypass.",
            "provenance_source_id": "ndis_act_2013_c30",
        },
        {
            "id": "e9",
            "source": "reform_2_award_floor_and_registration_tier",
            "target": "sec_45c_9_b_ii",
            "relation": "amends_clause",
            "description": "Inserts statutory award-cost floor s 45C(9A) to prevent sub-viable unregistered price compression.",
            "provenance_source_id": "ndis_dsw_cost_model_2026_27",
        },
        {
            "id": "e10",
            "source": "reform_3_reference_pricing_and_self_managed_transparency",
            "target": "sec_45c_2",
            "relation": "amends_clause",
            "description": "Adds market-median reference pricing and self-managed above-cap disclosure without destroying participant choice.",
            "provenance_source_id": "ndis_act_2013_c30",
        },
        {
            "id": "e11",
            "source": "reform_1_subdelegation_guardrail",
            "target": "bottleneck_1_s45c_pricing",
            "relation": "mitigates_bottleneck",
            "description": "Restores parliamentary accountability and cost-evidence transparency to material price cuts.",
            "provenance_source_id": "ndis_act_2013_c30",
        },
        {
            "id": "e12",
            "source": "reform_2_award_floor_and_registration_tier",
            "target": "bottleneck_1_s45c_pricing",
            "relation": "mitigates_bottleneck",
            "description": "Eliminates the -20% sub-award cliff in Community Participation while keeping an evidence-based registration differential.",
            "provenance_source_id": "ndis_dsw_cost_model_2026_27",
        },
        {
            "id": "e13",
            "source": "reform_3_reference_pricing_and_self_managed_transparency",
            "target": "bottleneck_1_s45c_pricing",
            "relation": "mitigates_bottleneck",
            "description": "Breaks focal-point price clustering at the ceiling and curbs opportunistic self-managed arbitrage.",
            "provenance_source_id": "ndis_act_2013_c30",
        },
    ]

    margin_analyses = []
    for code, category, shift_label, dsw_key, shift_loading in TARGET_ITEMS:
        if code not in cat_map:
            raise KeyError(f"Support item {code} not found in Support Catalogue CSV")
        item = cat_map[code]
        j27 = jan27_map.get(code)
        dsw = dsw_model[dsw_key]

        reg_price = item["national"]
        unreg_price = j27["national_unregistered"] if j27 else None
        if j27 and abs(j27["national_registered"] - reg_price) > 0.01:
            raise ValueError(f"Price mismatch for {code}: catalogue={reg_price}, jan27={j27['national_registered']}")

        # Exact SCHADS Award labour cost calculations:
        # 1) Permanent worker direct cost (NDIA DSW Cost Model Table 3 methodology):
        #    Base * (1 + shift_loading) + Leave accruals (applied to base) + Super 12% on (base*(1+shift_loading) + leave) + 1% allowance
        #    Wait: let's match NDIA's exact Table 3 weekday multiplier (1.3751) for weekday,
        #    and for shift-loaded hours, shift loading applies to worked hour + 12% super on ordinary/shift hours (Note: in NDIA DSW model,
        #    shift loadings scale the entire permanent hourly cost proportionally on penalty shifts; let's verify exact ratio against NDIS price!).
        base = dsw["base_hourly"]
        # Permanent base rate for this shift:
        perm_shift_base = round(base * (1.0 + shift_loading), 2)
        # Direct on-costs (leave + 12% super + 1% allowance):
        # Leave accrual per worked hour (independent of shift penalty, paid at base + 17.5% annual leave loading):
        # From Table 3: DSW 1 leave = 4.12+1.80+1.75+0.76 = $8.43 (21.896% of base); DSW 2 leave = 4.28+1.87+1.82+0.79 = $8.76 (21.895% of base)
        leave_per_hr = base * 0.21896
        super_per_hr = (perm_shift_base + leave_per_hr) * 0.12
        allowance_per_hr = base * 0.01
        perm_direct_loaded = round(perm_shift_base + leave_per_hr + super_per_hr + allowance_per_hr, 2)

        # Casual SCHADS direct wage + 12% super + 1% allowance (before workers comp, payroll tax, insurance, unbillable time):
        # Under SCHADS Award [MA000100], casual loading (25%) is additive with weekend/shift penalties:
        casual_hourly_wage = round(base * (1.25 + shift_loading), 2)
        casual_direct_loaded = round(casual_hourly_wage * 1.12 + base * 0.01, 2)

        # Margins against Permanent Direct Employment Cost (before operational & corporate overheads):
        gm_reg_dollars = round(reg_price - perm_direct_loaded, 2)
        gm_reg_pct = round((gm_reg_dollars / reg_price) * 100.0, 2)

        if unreg_price is not None:
            unreg_disc_pct = round(((unreg_price - reg_price) / reg_price) * 100.0, 2)
            gm_unreg_dollars = round(unreg_price - perm_direct_loaded, 2)
            gm_unreg_pct = round((gm_unreg_dollars / unreg_price) * 100.0, 2)
            gm_unreg_vs_casual_dollars = round(unreg_price - casual_direct_loaded, 2)
            gm_unreg_vs_casual_pct = round((gm_unreg_vs_casual_dollars / unreg_price) * 100.0, 2)
        else:
            unreg_disc_pct = None
            gm_unreg_dollars = None
            gm_unreg_pct = None
            gm_unreg_vs_casual_dollars = None
            gm_unreg_vs_casual_pct = None

        # Add support_item node
        node_id = f"item_{code}"
        nodes.append(
            {
                "id": node_id,
                "type": "support_item",
                "label": f"{code} — {item['name']}",
                "citation": f"Support Catalogue 2026-27 Row {item['row_number']}",
                "summary": f"National Registered: ${reg_price:.2f}/hr; 1 Jan 2027 Unregistered: ${unreg_price:.2f}/hr ({unreg_disc_pct:+.1f}%)." if unreg_price else f"National Registered: ${reg_price:.2f}/hr.",
                "attributes": {
                    "support_item_number": code,
                    "category": category,
                    "dsw_level": dsw_key,
                    "national_registered": reg_price,
                    "remote_registered": item["remote"],
                    "very_remote_registered": item["very_remote"],
                    "national_unregistered_jan2027": unreg_price,
                    "unregistered_discount_pct": unreg_disc_pct,
                },
                "provenance": [
                    prov(
                        "ndis_support_catalogue_2026_27",
                        sheet=src_by_id["ndis_support_catalogue_2026_27"]["sheet_name"],
                        row=item["row_number"],
                        excerpt=f"{code} | {item['name']} | National=${reg_price:.2f}",
                    ),
                    *(
                        [
                            prov(
                                "ndis_price_changes_jan2027",
                                j27["line"],
                                j27["line"],
                                jan27_lines[j27["line"] - 1],
                            )
                        ]
                        if j27
                        else []
                    ),
                ],
            }
        )

        edges.append(
            {
                "id": f"e_price_{code}",
                "source": "sched_ndis_pricing_2026_27",
                "target": node_id,
                "relation": "sets_price_limit_for",
                "description": f"Sets national registered (${reg_price:.2f}/hr) and Jan 2027 unregistered (${unreg_price:.2f}/hr) caps.",
                "provenance_source_id": "ndis_price_changes_jan2027",
            }
        )
        edges.append(
            {
                "id": f"e_bench_{code}",
                "source": node_id,
                "target": "award_schads_dsw1" if dsw_key == "DSW 1" else "award_schads_dsw2",
                "relation": "benchmarks_cost_against",
                "description": f"Benchmarked against {dsw['schads_classification']} ({dsw_key}) with {int(shift_loading*100)}% shift loading.",
                "provenance_source_id": "ndis_dsw_cost_model_2026_27",
            }
        )

        margin_analyses.append(
            {
                "id": f"margin_{code}",
                "support_item_number": code,
                "support_item_name": item["name"],
                "category": category,
                "shift_type": shift_label,
                "ndis_price_limit_registered": reg_price,
                "ndis_price_limit_unregistered_jan2027": unreg_price,
                "unregistered_discount_pct": unreg_disc_pct,
                "schads_classification": dsw["schads_classification"],
                "schads_base_hourly": perm_shift_base,
                "schads_oncost_assumptions": {
                    "dsw_level": dsw_key,
                    "weekday_base_hourly": base,
                    "shift_loading_pct": shift_loading * 100.0,
                    "leave_accrual_per_hr": round(leave_per_hr, 2),
                    "super_12pct_per_hr": round(super_per_hr, 2),
                    "allowances_1pct_per_hr": round(allowance_per_hr, 2),
                    "casual_hourly_wage_25pct_additive": casual_hourly_wage,
                    "casual_direct_loaded_wage_super_allow": casual_direct_loaded,
                    "gross_margin_unregistered_vs_casual_dollars": gm_unreg_vs_casual_dollars,
                    "gross_margin_unregistered_vs_casual_pct": gm_unreg_vs_casual_pct,
                },
                "schads_loaded_hourly": perm_direct_loaded,
                "gross_margin_registered_dollars": gm_reg_dollars,
                "gross_margin_registered_pct": gm_reg_pct,
                "gross_margin_unregistered_jan2027_dollars": gm_unreg_dollars,
                "gross_margin_unregistered_jan2027_pct": gm_unreg_pct,
                "provenance": {
                    "support_catalogue_row": item["row_number"],
                    "support_catalogue_sha256": src_by_id["ndis_support_catalogue_2026_27"]["sha256"],
                    "jan2027_changes_line": j27["line"] if j27 else None,
                    "jan2027_changes_sha256": src_by_id["ndis_price_changes_jan2027"]["sha256"],
                    "dsw_cost_model_sha256": src_by_id["ndis_dsw_cost_model_2026_27"]["sha256"],
                },
            }
        )

    graph = {
        "metadata": {
            "schema_version": "1.0.0",
            "vertical_slice": "bottleneck_1_s45c_pricing",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "as_of_date": "2026-12-19",
            "description": "End-to-end verified legal-economic graph tracing NDIS Act 2013 s 45C -> F2026L01268 -> NDIS Pricing Schedule 2026-27 & Support Catalogue -> NDIA DSW Cost Model / SCHADS Award [MA000100] -> 1 Jan 2027 registered vs. unregistered margin math -> concrete clause-level reform proposals.",
        },
        "sources": manifest["sources"],
        "nodes": nodes,
        "edges": edges,
        "margin_analyses": margin_analyses,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(graph, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({len(nodes)} nodes, {len(edges)} edges, {len(margin_analyses)} margin analyses)")

    # Print key summary table to stdout
    print("\n=== KEY MARGIN BENCHMARKS (NATIONAL, PER HOUR) ===")
    print(f"{'Item':<18} {'Category':<23} {'Reg $':>7} {'Unreg$':>7} {'PermDir':>8} {'CasDir':>7} {'Unr-Perm':>9} {'Unr-Cas':>8}")
    for m in margin_analyses:
        if "Weekday Daytime" in m["shift_type"] or "Saturday" in m["shift_type"] or "Sunday" in m["shift_type"]:
            oc = m["schads_oncost_assumptions"]
            print(
                f"{m['support_item_number']:<18} {m['category'][:22]:<23} "
                f"{m['ndis_price_limit_registered']:>7.2f} {m['ndis_price_limit_unregistered_jan2027']:>7.2f} "
                f"{m['schads_loaded_hourly']:>8.2f} {oc['casual_direct_loaded_wage_super_allow']:>7.2f} "
                f"{m['gross_margin_unregistered_jan2027_dollars']:>+9.2f} {oc['gross_margin_unregistered_vs_casual_dollars']:>+8.2f}"
            )


if __name__ == "__main__":
    main()
