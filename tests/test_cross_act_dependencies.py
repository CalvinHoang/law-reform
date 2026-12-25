"""
Cross-Act External Dependency Verification Tests (`tests/test_cross_act_dependencies.py`)
=========================================================================================
Mandatory regression case:
  - Repealing CCA 2010 Part IVBA while `News Journalism Payments Act 2026` (C2026A00075)
    section 7 relies on Part IVBA / section 52G registration machinery MUST be caught by
    Gate 21 (`check_external_dependencies`).
  - Treating an `incomplete_search` as proof of absence MUST fail Gate 21.
  - Preserving Part IVBA (removing the Part IVBA repeal) with a verified external
    dependency audit MUST pass Gate 21.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.bill_checks import check_external_dependencies, extract_docx_structure  # noqa: E402


def _cca_vol1_structure() -> list[dict]:
    return [
        extract_docx_structure(
            ROOT / "sources" / "raw" / "C2026C00486_cca_2010_vol1.docx",
            volume_id="cca_2010_vol1",
        )
    ]


def test_cca_part_ivba_repeal_catches_news_journalism_payments_act_2026_s7():
    """Mandatory regression: repealing Part IVBA without disposing of C2026A00075 s 7 fails Gate 21."""
    amendments_repealing_ivba = {
        "principal_act": "Competition and Consumer Act 2010",
        "schedules": [
            {
                "schedule_id": "2",
                "title": "Repeal of Part IVBA",
                "is_transitional": False,
                "items": [
                    {
                        "item_num": "1",
                        "target_path": "cca_2010_vol1:Chapter 4/Part IVBA",
                        "target_label": "Part IVBA",
                        "action": "repeal",
                    }
                ],
            }
        ],
    }
    errs = check_external_dependencies(
        amendments_repealing_ivba,
        _cca_vol1_structure(),
        cmap={},
        root=ROOT,
        principal_register_ids={"C2026C00486"},
        require=True,
    )
    assert any("news_journalism_payments_2026" in e and ("Part IVBA" in e or "s 52G" in e) for e in errs), errs


def test_incomplete_search_cannot_authorise_repeal():
    """Never treat failed or incomplete discovery as proof of absence."""
    amendments_small = {
        "principal_act": "Competition and Consumer Act 2010",
        "schedules": [
            {
                "schedule_id": "2",
                "title": "Repeal of spent carbon-tax section",
                "is_transitional": False,
                "items": [
                    {
                        "item_num": "1",
                        "target_path": "cca_2010_vol2:Chapter 4/Part V/Division 2/s 60C",
                        "target_label": "Section 60C",
                        "action": "repeal",
                    }
                ],
            }
        ],
    }
    cmap_incomplete = {
        "external_dependency_audit": {
            "coverage_status": "incomplete_search",
            "searched_corpora": ["sources/manifest.json"],
            "dependencies": [],
        }
    }
    errs = check_external_dependencies(
        amendments_small,
        _cca_vol1_structure(),
        cmap=cmap_incomplete,
        root=ROOT,
        principal_register_ids={"C2026C00486"},
        require=True,
    )
    assert any("incomplete_search" in e for e in errs), errs


def test_preserving_part_ivba_with_verified_audit_passes():
    """Preserving Part IVBA (repealing only spent carbon-tax s 60C) with verified audit passes."""
    amendments_safe = {
        "principal_act": "Competition and Consumer Act 2010",
        "schedules": [
            {
                "schedule_id": "2",
                "title": "Repeal of spent carbon-tax section",
                "is_transitional": False,
                "items": [
                    {
                        "item_num": "1",
                        "target_path": "cca_2010_vol2:Chapter 4/Part V/Division 2/s 60C",
                        "target_label": "Section 60C",
                        "action": "repeal",
                    }
                ],
            }
        ],
    }
    cmap_verified = {
        "external_dependency_audit": {
            "coverage_status": "verified_dependencies",
            "searched_corpora": [
                "sources/manifest.json (all hashed Commonwealth Acts and instruments)",
                "Federal Register of Legislation search for News Journalism Payments Act 2026 (C2026A00075)",
            ],
            "dependencies": [
                {
                    "source_id": "news_journalism_payments_2026",
                    "register_id": "C2026A00075",
                    "provision": "s 7 (and ss 4, 27 referencing CCA Part IVBA, ss 52A, 52G, 52J)",
                    "disposition": "explicitly_not_repealed",
                    "reason": "Part IVBA is preserved intact in this Bill because section 7 of the News Journalism Payments Act 2026 relies on section 52G registration and section 52A definitions.",
                }
            ],
        }
    }
    errs = check_external_dependencies(
        amendments_safe,
        _cca_vol1_structure(),
        cmap=cmap_verified,
        root=ROOT,
        principal_register_ids={"C2026C00486"},
        require=True,
    )
    assert errs == [], errs
