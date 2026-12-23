"""
Unit and seeded-failure tests for Gates 7 & 8 (`--strict` mode) in `scripts/check_package.py`.
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_package import check_package  # noqa: E402


def _make_valid_strict_package(tmp_root: Path, pkg: str = "demo_strict") -> Path:
    raw_dir = tmp_root / "sources" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_file = raw_dir / "act.txt"
    raw_file.write_text("10 Sample section\n", encoding="utf-8")
    digest = hashlib.sha256(raw_file.read_bytes()).hexdigest()
    (tmp_root / "sources" / "manifest.json").write_text(
        json.dumps({"sources": [{"id": "demo_act", "local_path": "sources/raw/act.txt", "sha256": digest}]}),
        encoding="utf-8",
    )

    pkg_dir = tmp_root / "packages" / pkg
    (pkg_dir / "ideas").mkdir(parents=True, exist_ok=True)
    (pkg_dir / "clause_map.json").write_text(
        json.dumps({"sources": ["demo_act"], "provisions": [{"section": "10", "heading": "Sample"}]}),
        encoding="utf-8",
    )
    (pkg_dir / "diagnosis.md").write_text(
        "# Diagnosis\n\n## Price theory\nM1.\n\n## Public finance\nM7.\n\n## Public choice\nD1.\n\n## Law & economics\nD3.\n",
        encoding="utf-8",
    )
    (pkg_dir / "config.py").write_text(
        'MECHANISMS = [{"id": "m1", "clause_unit": "Sch 1", "sections": ["10"], "recipe": "core/templates/entry_barrier.py", "theory_codes": ["M1"]}]\n',
        encoding="utf-8",
    )
    res_payload = {
        "budget_impact": {"central": {"ten_year_net_nom_b": 1.0}},
        "economic_impact": {"central": {"npv_real_7pct_b": 2.0}, "gni_npv_7pct_mc": {"p10": 1.0, "p50": 2.0, "p90": 3.0}},
        "per_clause": [{"clause_unit": "Sch 1", "sections": ["10"], "losers": [{"group": "Incumbents", "class": "rent"}]}],
    }
    (pkg_dir / "results.json").write_text(json.dumps(res_payload, indent=2) + "\n", encoding="utf-8")
    (pkg_dir / "model.py").write_text(
        "import sys\nif '--check' in sys.argv:\n    sys.exit(0)\n",
        encoding="utf-8",
    )
    (pkg_dir / "bill.md").write_text(
        "# Bill\n\n```text\nA Bill for an Act to amend the Demo Act\n\nThe Parliament of Australia enacts:\n\n"
        "1  Short title\nThis Act is the Demo Amendment Act 2027.\n\n"
        "2  Commencement\nSchedule 1 commences on 1 July 2027.\n\n"
        "3  Schedules\n\nSchedule 1—Main amendments\n1  Section 10\nRepeal the section.\n\n"
        "Schedule 2—Transitional and savings provisions\n1  Existing applications preserved.\n```\n",
        encoding="utf-8",
    )
    (pkg_dir / "explanatory_memorandum.md").write_text("# EM\nMatches results.json.\n", encoding="utf-8")
    (pkg_dir / "ideas" / "delete_s10.json").write_text(
        json.dumps(
            {
                "idea_id": "delete_s10",
                "provision": "Demo Act s 10",
                "step": "delete",
                "mechanism": "Repeal section 10 licensing barrier.",
                "second_order_channel": "Unlocks dynamic market entry.",
                "rough_gni_sign": "positive",
                "gni_low_b": 1.0,
                "gni_high_b": 5.0,
                "biggest_uncertainty": "Entry elasticity.",
            }
        ),
        encoding="utf-8",
    )
    return pkg_dir


class TestCheckPackageStrictGates(unittest.TestCase):
    def test_valid_strict_package_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            _make_valid_strict_package(Path(td))
            errs = check_package("demo_strict", root=Path(td), strict=True)
            strict_errs = [e for e in errs if "Gate 7: OPC" in e or "Gate 8" in e]
            self.assertEqual(strict_errs, [], strict_errs)

    def test_gate7_rejects_outline_bill_missing_transitional_and_opc_operators(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pkg_dir = _make_valid_strict_package(Path(td))
            (pkg_dir / "bill.md").write_text("# Outline Bill\nSummary of section 10 reform.\n", encoding="utf-8")
            errs = check_package("demo_strict", root=Path(td), strict=True)
            self.assertTrue(any("Gate 7: OPC bill" in e and "Transitional" in e for e in errs), errs)
            self.assertTrue(any("Gate 7: OPC bill" in e and "verbatim OPC" in e for e in errs), errs)

    def test_gate8_rejects_stale_model_and_malformed_idea_card(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            pkg_dir = _make_valid_strict_package(Path(td))
            (pkg_dir / "model.py").write_text("import sys\nif '--check' in sys.argv:\n    sys.exit(1)\n", encoding="utf-8")
            (pkg_dir / "ideas" / "bad.json").write_text(json.dumps({"idea_id": "x"}), encoding="utf-8")
            errs = check_package("demo_strict", root=Path(td), strict=True)
            self.assertTrue(any("Gate 8" in e and "model.py --check failed" in e for e in errs), errs)
            self.assertTrue(any("Gate 8" in e and "bad.json" in e for e in errs), errs)


    def test_gate7_bill_patch_compiler_catches_missing_omit_duplicate_word_and_multi_schedule_collision(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp_root = Path(td)
            pkg_dir = _make_valid_strict_package(tmp_root)
            ext_dir = tmp_root / "sources" / "extracted"
            ext_dir.mkdir(parents=True, exist_ok=True)
            ext_file = ext_dir / "demo_act.txt"
            ext_file.write_text("10 Sample section\nPart IIIA or Part IV applies.\n", encoding="utf-8")
            mpath = tmp_root / "sources" / "manifest.json"
            mdata = json.loads(mpath.read_text(encoding="utf-8"))
            mdata["sources"][0]["extracted_path"] = "sources/extracted/demo_act.txt"
            mpath.write_text(json.dumps(mdata), encoding="utf-8")

            (pkg_dir / "bill.md").write_text(
                "# Bill\n\n```text\nA Bill for an Act to amend the Demo Act\n\nThe Parliament of Australia enacts:\n\n"
                "1  Short title\nThis Act is the Demo Amendment Act 2027.\n\n"
                "2  Commencement\nSchedule 1 commences on 1 July 2027.\n\n"
                "Schedule 1—Main\n"
                "1  Paragraph 10(1)(a)\nOmit \"Part IIIA or \", substitute \"Part \".\n"
                "2  Section 10\nOmit \"nonexistent statutory phrase\", substitute \"x\".\n\n"
                "Schedule 2—Second\n"
                "1  Paragraph 10(1)(a)\nRepeal the paragraph.\n\n"
                "Schedule 3—Transitional and savings provisions\n1  Preserved.\n```\n",
                encoding="utf-8",
            )
            errs = check_package("demo_strict", root=tmp_root, strict=True)
            self.assertTrue(any('duplicate token "Part Part"' in e for e in errs), errs)
            self.assertTrue(any('not found verbatim' in e for e in errs), errs)
            self.assertTrue(any("amended 2 times across Schedules" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
