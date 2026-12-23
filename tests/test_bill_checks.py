"""
Unit tests and seeded failing fixtures for Commit D (Items 15-19):
  - Item 15: Heading + "Repeal the Part / Division / section / subsection / definition",
    section lists/ranges, and hyphenated Part/section numbers (`Part 3-2`, `section 6-5`).
  - Item 16: Repealing a Part automatically repeals all sections inside it, catching
    surviving references to those sections across all volumes.
  - Item 17: `Omit "..."` must match verbatim INSIDE the specific provision being amended,
    not merely anywhere else in the Act.
  - Item 18: Computes affected instruments directly from parsed repeals (no `--provisions`
    needed), flags general-power regulations/codes (e.g. s 172) for review, and fails when
    `law_index.json` is missing.
  - Item 19: Fails when zero extracted Act volumes load (never silently skips checks).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.bill_checks import (  # noqa: E402
    check_bill_integrity,
    check_instrument_disclosures,
    check_leftover_references,
    check_quoted_omits,
    expand_repealed_targets,
    parse_bill_items,
)


def test_item15_heading_repeal_the_part_and_hyphenated_part_3_2():
    """Item 15: Recognises 'Repeal the Part.' and hyphenated 'Part 3-2' / 'section 6-5'."""
    bill = (
        "## Schedule 1 — Repeals\n"
        "- **Item 1 — Part 3-2 (Capital gains):**\n"
        "  Repeal the Part.\n"
        "- **Item 2 — Section 6-5 (Ordinary income):**\n"
        "  Repeal the section.\n"
    )
    items = parse_bill_items(bill)
    assert items[0]["repealed_parts"] == ["Part 3-2"]  # NOT "Part 3"!
    assert items[1]["repealed_sections"] == ["6-5"]


def test_item16_repealing_part_expands_to_its_sections_and_catches_survivors():
    """Item 16: Repealing Part IVA automatically catches references to s 51ABX in other sections/volumes."""
    vol1 = (
        "Part IVA—Notification of acquisitions\n"
        "51ABA\tSimplified outline\n"
        "Outline of Part IVA.\n"
        "51ABX\tRequirements for notifications\n"
        "A party must lodge a notification.\n"
        "Part VI—Enforcement\n"
        "80\tInjunctions\n"
        "The Court may grant an injunction relating to section 51ABX.\n"
    )
    vol4 = (
        "Schedule 1—Mirror Competition Code\n"
        "150C\tApplication of merger rules\n"
        "A notice under section 51ABX applies here.\n"
    )
    # Bill ONLY says "Repeal the Part." on Part IVA (does NOT list 51ABX explicitly!)
    bill = (
        "## Schedule 1 — Repeal of Part IVA\n"
        "- **Item 1 — Part IVA (Notification of acquisitions):**\n"
        "  Repeal the Part.\n"
    )
    rep_parts, rep_secs, _, _ = expand_repealed_targets(bill, [("vol1", vol1), ("vol4", vol4)])
    assert "Part IVA" in rep_parts
    assert {"51ABA", "51ABX"}.issubset(rep_secs)

    errs = check_leftover_references(bill, [("vol1", vol1), ("vol4", vol4)])
    assert any("51ABX" in e and "vol1 section 80" in e for e in errs)
    assert any("51ABX" in e and "vol4 section 150C" in e for e in errs)


def test_item17_omit_must_match_inside_amended_provision_not_elsewhere():
    """Item 17: Omit text present in s 10 but NOT in amended s 50A MUST fail."""
    vol1 = (
        "10\tUnrelated section\n"
        "This section mentions before 1 January 2026 in passing.\n"
        "50A\tAcquisitions outside Australia\n"
        "This section has no cutoff date.\n"
    )
    bill = (
        "## Schedule 1\n"
        "- **Item 1 — Section 50A (Acquisitions outside Australia):**\n"
        '  Omit "before 1 January 2026".\n'
    )
    errs = check_quoted_omits(bill, [("vol1", vol1)])
    assert len(errs) == 1
    assert "inside amended section(s) ['50A']" in errs[0]


def test_item18_instruments_derived_from_repeals_and_flags_s172_general_codes():
    """Item 18: Works without --provisions and flags general-power codes (e.g. s 172)."""
    law_index = {
        "instruments": {
            "instruments": [
                {
                    "id": "F2025L00753",
                    "name": "Competition and Consumer (Notification of Acquisitions) Determination 2025",
                    "affecting_provisions": ["s 51ABP, 51ABX"],
                    # Note: NO matches_target_provisions flag!
                },
                {
                    "id": "F2019L01610",
                    "name": "Competition and Consumer (Industry Codes—Dairy) Regulations 2019",
                    "affecting_provisions": ["s 172"],
                },
            ]
        }
    }
    vol1 = "Part IVA—Notification\n51ABX\tNotifications\nText.\n"
    bill = "## Schedule 1\n- **Item 1 — Part IVA:**\n  Repeal the Part.\n"

    errs = check_instrument_disclosures(
        law_index, "# EM\nNothing disclosed.", {}, bill_text=bill, volume_texts=[("vol1", vol1)], require_index=True
    )
    assert any("F2025L00753" in e for e in errs)
    assert any("F2019L01610" in e and "general power" in e for e in errs)

    # Disclosing F2025L00753 and reviewing F2019L01610 clears both
    ok = check_instrument_disclosures(
        law_index,
        "# EM\nRepeal lapses F2025L00753.",
        {"reviewed_general_power_instruments": ["F2019L01610"]},
        bill_text=bill,
        volume_texts=[("vol1", vol1)],
        require_index=True,
    )
    assert ok == []

    # Missing law_index.json fails when require_index=True
    assert any("Missing law_index.json" in e for e in check_instrument_disclosures(None, "", {}, require_index=True))


def test_item19_zero_loaded_act_volumes_fails_instead_of_skipping(tmp_path: Path):
    """Item 19: If no Act text loads, Gate 21 MUST fail instead of returning []."""
    pkg = tmp_path / "packages" / "empty_act"
    pkg.mkdir(parents=True)
    (pkg / "bill.md").write_text("## Schedule 1\n- **Item 1 — Part IVA:**\n  Repeal the Part.\n", encoding="utf-8")
    (pkg / "clause_map.json").write_text(json.dumps({"sources": [], "provisions": []}), encoding="utf-8")
    (tmp_path / "sources").mkdir(parents=True)
    (tmp_path / "sources" / "manifest.json").write_text(json.dumps({"sources": []}), encoding="utf-8")

    errs = check_bill_integrity(pkg, root=tmp_path, require=True)
    assert len(errs) == 1
    assert "No extracted Act text loaded" in errs[0]
