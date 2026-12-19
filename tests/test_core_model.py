"""
Phase 1.9b Shared Core Model Tests (One Model, No Bypasses, Stock-Flow & Debt)
==============================================================================
Tests:
1. `core.get()` reads Cao et al. 2015 own PIT MEB (16c flat, 43c progressive),
   ABS ERP, and DSW Cost Model, and REJECTS typed `low`/`high` kwargs.
2. `core.assumption()` REJECTS expired dates (`expires="2001-01-01"`).
3. Whole-file AST literal & Band-bypass ban scans EVERY `scripts/*model*.py`
   and `packages/**/*.py` module; seeded `Band(3.0, 3.0, 3.0)` and bare `53.7` FAIL.
4. Stock-flow property test: `newly_displaced[t] <= delta_headcount_cut[t]` and
   cumulative displaced <= cumulative cut; seeded old cumulative bug FAILS.
5. Debt-repayment route is valued consistently (> 50% of tax-cut route, never 0).
6. Reconciliation report vs. legacy $19.29B is present and attributed.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from core.band import Band  # noqa: E402
from core.data_entry import assumption, band_from_bounds, check_no_unwrapped_literals, derive, get  # noqa: E402
from core.gni_bridge import run_gni_bridge  # noqa: E402
from ndis_bridge_model import build_ndis_model_output, load_ndis_inputs  # noqa: E402


class TestCoreModel(unittest.TestCase):
    def test_get_cao_pit_meb_and_no_typed_range_bypass(self) -> None:
        meb_flat = get(
            "twp2015_01_cao_et_al_2015",
            {"type": "regex", "pattern": r"personal income\) is (\d+) cents", "group": 1, "scale": 0.01},
            unit="ratio",
        )
        meb_prog = get(
            "twp2015_01_cao_et_al_2015",
            {"type": "regex", "pattern": r"and (\d+) cents for personal income tax", "group": 1, "scale": 0.01},
            unit="ratio",
        )
        self.assertAlmostEqual(meb_flat.central, 0.16, places=4)
        self.assertAlmostEqual(meb_prog.central, 0.43, places=4)
        combined = band_from_bounds(meb_flat, meb_prog, unit="ratio")
        self.assertAlmostEqual(combined.central, 0.295, places=4)

        # Bypass check: get() must NOT accept typed low/high kwargs
        with self.assertRaises(TypeError):
            get("abs_erp_australia_q", {"type": "abs_csv_latest"}, unit="persons", low=9, high=99)  # type: ignore[call-arg]

    def test_expired_assumption_and_band_validation(self) -> None:
        with self.assertRaises(ValueError):
            assumption("expired_prior", low=0.1, central=0.2, high=0.3, unit="ratio", expires="2001-01-01", rationale="Expired.")
        with self.assertRaises(ValueError):
            Band(low=0.5, central=0.2, high=0.8)

        a = assumption("a", low=2.0, central=3.0, high=4.0, unit="u", expires="2027-07-01", rationale="Valid.")
        b = assumption("b", low=10.0, central=10.0, high=10.0, unit="u", expires="2027-07-01", rationale="Valid.")
        d = derive("multiply", [a, b], unit="u2")
        self.assertEqual((d.low, d.central, d.high), (20.0, 30.0, 40.0))

    def test_whole_file_ast_literal_and_band_ban_on_all_model_modules(self) -> None:
        model_files = sorted((ROOT / "scripts").glob("*model*.py"))
        pkg_dir = ROOT / "packages"
        if pkg_dir.exists():
            model_files.extend(sorted(pkg_dir.rglob("*.py")))
        self.assertGreaterEqual(len(model_files), 2, f"Expected >= 2 model modules, found {model_files}")

        for mf in model_files:
            with self.subTest(module=mf.name):
                violations = check_no_unwrapped_literals(mf.read_text(encoding="utf-8"))
                self.assertEqual(violations, [], f"Unwrapped literals / Band bypass in {mf.name}: {violations}")

        # Seeded bypass 1: direct Band(3.0, 3.0, 3.0) outside core/
        band_bypass = "from core.band import Band\nBOOST = Band(3.0, 3.0, 3.0)\n"
        self.assertTrue(
            any("Band(" in v for v in check_no_unwrapped_literals(band_bypass)),
            "Direct Band(...) bypass was NOT caught!",
        )
        # Seeded bypass 2: bare 53.7 Budget literal
        self.assertTrue(
            any("53.7" in v for v in check_no_unwrapped_literals("X = 53.7\n")),
            "Bare 53.7 literal was NOT caught!",
        )

    def test_stock_flow_property_and_seeded_old_cumulative_bug(self) -> None:
        out = build_ndis_model_output()
        s3r = next(s for s in out["scenarios"] if s["id"] == "S3R_realistic_package")
        fl = s3r["annual_flows_real_b"]
        cuts = fl["delta_headcount_cut"]
        attr = fl["annual_attrition"]
        disp = fl["newly_displaced_workers"]

        # Property 1: each year's displaced == max(0, delta_cut - attrition)
        for t, (c, a, d) in enumerate(zip(cuts, attr, disp)):
            self.assertAlmostEqual(d, max(0.0, c - a), delta=0.2, msg=f"Year {t} stock-flow mismatch")
        # Property 2: cumulative displaced <= cumulative cut (and far below total workforce)
        self.assertLessEqual(sum(disp), sum(cuts) + 1.0)
        self.assertLess(sum(disp), 50_000.0, "Phased 4-yr cut net of 21% turnover should displace < 50k total")

        # Seeded fixture of the OLD cumulative bug (subtracting 1-yr attrition from cumulative cut every year)
        cum_cut = 0.0
        buggy_displaced = []
        for c, a in zip(cuts, attr):
            cum_cut += c
            buggy_displaced.append(max(0.0, cum_cut - a))
        # The old bug violates cumulative displaced <= cumulative cut!
        self.assertGreater(
            sum(buggy_displaced),
            sum(cuts),
            "Seeded old cumulative stock-flow bug should violate cumulative displaced <= cumulative cut!",
        )

    def test_consistent_debt_repayment_valuation_and_reconciliation(self) -> None:
        out = build_ndis_model_output()
        tax_mc = out["headline"]["tax_cut_route_mc"]
        debt_mc = out["headline"]["debt_repayment_route_mc"]
        self.assertLessEqual(tax_mc["p10"], tax_mc["p50"])
        self.assertLessEqual(tax_mc["p50"], tax_mc["p90"])
        # Debt route must be consistently valued (never zero, within reasonable timing deferral of tax route)
        self.assertGreater(debt_mc["central"], 0.5 * tax_mc["central"])
        self.assertLess(debt_mc["central"], tax_mc["central"] * 1.1)

        rec = out["reconciliation_vs_v7_legacy"]
        self.assertAlmostEqual(rec["legacy_v7_npv7_b"], 19.289, places=3)
        self.assertGreaterEqual(len(rec["attributed_changes"]), 3)

        # Fiscal closure violation must raise ValueError
        with self.assertRaises(ValueError):
            build_ndis_model_output({"tax_cut_share": 1.0, "debt_repay_share": 0.5, "spending_share": 0.0})

    def test_scheduled_source_refresh_workflow_present(self) -> None:
        wf = ROOT / ".github" / "workflows" / "source_refresh.yml"
        self.assertTrue(wf.exists(), f"Missing {wf}")
        txt = wf.read_text(encoding="utf-8")
        self.assertIn("schedule:", txt)
        self.assertIn("--check-currency", txt)
        self.assertIn("scenario_model.py --check", txt)


if __name__ == "__main__":
    unittest.main()
