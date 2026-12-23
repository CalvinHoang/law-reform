"""
Unit tests and seeded failing fixtures for Commit 4:
  - `scripts/bill_checks.py` (Gate 21: verbatim `Omit "..."` verification, leftover
    cross-references across all volumes with reviewed exceptions, subordinate instrument
    disclosure)
  - `scripts/legal/scrutiny_catalogue.json` (`standing_appropriation` triggering ss 53, 56, 83)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.bill_checks import (  # noqa: E402
    check_instrument_disclosures,
    check_leftover_references,
    check_quoted_omits,
)


def test_quoted_omits_checks_verbatim_text_and_allows_valid_opc_phrases():
    vol1 = "50A  Acquisitions that occur outside Australia before 1 January 2026\nText here.\n"
    good_bill = (
        'Omit " before 1 January 2026" from the heading to section 50A. '
        "Retain section 44B to the extent of definitions supporting energy laws."
    )
    # Valid OPC phrase "to the extent of" is NOT banned, and verbatim omit passes
    assert check_quoted_omits(good_bill, [("vol1", vol1)]) == []

    # Seeded failure: hallucinated quoted text fails
    bad_bill = 'Omit " before 31 December 2029" from section 50A.'
    errs = check_quoted_omits(bad_bill, [("vol1", vol1)])
    assert len(errs) == 1
    assert "not found verbatim" in errs[0]


def test_leftover_references_catches_cross_volume_survivors_and_allows_reasoned_exceptions():
    vol1 = (
        "Part IVA—Notification of acquisitions\n"
        "51ABA  Simplified outline of Part IVA\n"
        "This Part deals with mandatory notifications.\n"
        "Part VI—Enforcement and remedies\n"
        "80  Injunctions\n"
        "The Court may grant an injunction for a contravention of Part IVA or section 51ABX.\n"
    )
    vol4 = (
        "150C  Mirror Competition Code\n"
        "This Schedule applies Part IVA and section 51ABX to non-corporate persons.\n"
    )
    bill = (
        "Schedule 1\n"
        "- **Item 1:** Repeal Part IVA.\n"
        "- **Item 2:** Repeal section 51ABX.\n"
    )

    # Seeded failure: surviving references in vol1 s 80 and vol4 s 150C are caught
    errs = check_leftover_references(bill, [("vol1", vol1), ("vol4", vol4)])
    assert any("vol1 section 80" in e for e in errs)
    assert any("vol4 section 150C" in e for e in errs)

    # Adding reasoned exceptions clears those specific hits cleanly
    exceptions = [
        {"target": "Part IVA", "volume": "vol1", "section": "80", "reason": "Confirmed refers to another Act's Part IVA in this synthetic test."},
        {"target": "51ABX", "volume": "vol1", "section": "80", "reason": "Confirmed collision with unrelated historical reference."},
        {"target": "Part IVA", "volume": "vol4", "section": "150C", "reason": "Addressed separately in State application law."},
        {"target": "51ABX", "volume": "vol4", "section": "150C", "reason": "Addressed separately in State application law."},
    ]
    assert check_leftover_references(bill, [("vol1", vol1), ("vol4", vol4)], reference_exceptions=exceptions) == []

    # Exception without a real reason fails
    bad_exc = [{"target": "Part IVA", "volume": "vol1", "section": "80", "reason": "ok"}]
    assert any("substantive reason" in e for e in check_leftover_references(bill, [("vol1", vol1)], reference_exceptions=bad_exc))


def test_instrument_disclosure_catches_undisclosed_codes():
    law_index = {
        "instruments": {
            "instruments": [
                {
                    "id": "F2025L00753",
                    "name": "Competition and Consumer (Notification of Acquisitions) Determination 2025",
                    "matches_target_provisions": True,
                },
                {
                    "id": "F2011L00222",
                    "name": "Unrelated Safety Standard 2011",
                    "matches_target_provisions": False,
                },
            ]
        }
    }
    # Seeded failure: F2025L00753 omitted from EM and bill_parts
    errs = check_instrument_disclosures(law_index, "# EM\nNo instruments mentioned.", {})
    assert len(errs) == 1
    assert "F2025L00753" in errs[0]

    # Disclosing by ID in EM passes
    assert check_instrument_disclosures(law_index, "# EM\nRepeal lapses F2025L00753.", {}) == []


def test_scrutiny_catalogue_triggers_ss_53_56_83_on_crf_appropriation():
    cat = json.loads((ROOT / "scripts" / "legal" / "scrutiny_catalogue.json").read_text(encoding="utf-8"))
    by_id = {i["id"]: i for i in cat["issues"]}
    assert "standing_appropriation" in by_id
    sa = by_id["standing_appropriation"]
    assert "53" in sa["principle"] and "56" in sa["principle"] and "83" in sa["principle"]
    assert any("Consolidated Revenue Fund" in t for t in sa["triggers"])
