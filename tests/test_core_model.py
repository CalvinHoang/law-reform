"""
Phase 1.9 Shared Core Model Tests (Band, get/assumption, AST Literal Ban, 3 Closures)
=====================================================================================
Tests:
1. `core.get()` reads directly from SHA-256-verified primary sources (ABS ERP,
   Cao et al. 2015 MEB, DSW Cost Model) and fails on unknown source or bad regex.
2. `core.assumption()` enforces [low <= central <= high], ISO expiry, and rationale.
3. `core.Band` rejects invalid ordering.
4. Whole-file AST literal ban passes on `scripts/ndis_bridge_model.py` and FAILS
   on a seeded bare `53.7` literal.
5. `core.run_gni_bridge()` enforces Fiscal, Resource, and Output closures and
   produces deterministic Monte Carlo P10 <= P50 <= P90.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from core.band import Band  # noqa: E402
from core.data_entry import assumption, check_no_unwrapped_literals, get  # noqa: E402
from core.gni_bridge import run_gni_bridge  # noqa: E402
from ndis_bridge_model import load_ndis_bridge_inputs, run_ndis_shared_bridge  # noqa: E402


class TestCoreModel(unittest.TestCase):
    def test_get_reads_hashed_primary_sources(self) -> None:
        erp = get("abs_erp_australia_q", {"type": "abs_csv_latest", "scale": 1.0}, unit="persons")
        self.assertGreater(erp.central, 25_000_000)
        self.assertEqual(erp.provenance["kind"], "sourced")
        self.assertEqual(erp.provenance["source_id"], "abs_erp_australia_q")

        meb = get(
            "twp2015_01_cao_et_al_2015",
            {"type": "regex", "pattern": r"marginal excess burden for the labour income tax of (\d+) cents", "group": 1, "scale": 0.01},
            unit="ratio",
            low=0.15,
            high=0.35,
        )
        self.assertAlmostEqual(meb.central, 0.24, places=4)

        with self.assertRaises(KeyError):
            get("nonexistent_source", {"type": "abs_csv_latest"}, unit="x")

    def test_assumption_and_band_validation(self) -> None:
        b = assumption("test_a", low=0.1, central=0.2, high=0.3, unit="ratio", expires="2027-07-01", rationale="Valid prior.")
        self.assertEqual(b.provenance["kind"], "assumption")

        with self.assertRaises(ValueError):
            Band(low=0.5, central=0.2, high=0.8)
        with self.assertRaises(ValueError):
            assumption("bad_date", low=0.1, central=0.2, high=0.3, unit="ratio", expires="not-a-date", rationale="Valid prior.")
        with self.assertRaises(ValueError):
            assumption("no_rationale", low=0.1, central=0.2, high=0.3, unit="ratio", expires="2027-07-01", rationale="")

    def test_whole_file_ast_literal_ban_on_ndis_bridge_model(self) -> None:
        bridge_path = ROOT / "scripts" / "ndis_bridge_model.py"
        src = bridge_path.read_text(encoding="utf-8")
        violations = check_no_unwrapped_literals(src)
        self.assertEqual(violations, [], f"Unwrapped numeric literals in ndis_bridge_model.py: {violations}")

        # Seeded failing fixture: inject a bare 53.7 Budget literal outside get()/assumption()
        seeded_bad = src + "\nUNWRAPPED_BUDGET_LITERAL = 53.7\n"
        bad_violations = check_no_unwrapped_literals(seeded_bad)
        self.assertTrue(
            any("53.7" in v for v in bad_violations),
            f"Seeded unwrapped literal 53.7 was NOT caught: {bad_violations}",
        )

    def test_shared_gni_bridge_closures_and_monte_carlo(self) -> None:
        s0 = [53.7, 53.8, 54.3, 54.8, 57.8]
        ref = [53.7, 48.0, 42.0, 38.0, 36.0]
        sp = [0.0, 1.0, 2.0, 2.5, 2.8]
        fc = {"tax_cut_share": 1.0, "debt_repay_share": 0.0, "spending_share": 0.0}

        r1 = run_ndis_shared_bridge(s0, ref, sp, fc)
        r2 = run_ndis_shared_bridge(s0, ref, sp, fc)
        self.assertEqual(r1["gni_npv_7pct_mc"], r2["gni_npv_7pct_mc"], "Monte Carlo must be deterministic")
        mc = r1["gni_npv_7pct_mc"]
        self.assertLessEqual(mc["p10"], mc["p50"])
        self.assertLessEqual(mc["p50"], mc["p90"])
        self.assertTrue(all(r1["closures"].values()))

        # Fiscal closure violation must raise ValueError
        with self.assertRaises(ValueError):
            run_ndis_shared_bridge(s0, ref, sp, {"tax_cut_share": 1.0, "debt_repay_share": 0.5, "spending_share": 0.0})

        # Resource closure violation must raise ValueError
        inp = load_ndis_bridge_inputs()
        with self.assertRaises(ValueError):
            run_gni_bridge(
                s0_nom_b=s0,
                reform_nom_b=ref,
                spillover_nom_b=sp,
                existing_residents=inp["existing_residents"],
                cpi=inp["cpi"],
                meb_rate=inp["meb_rate"],
                labour_share=inp["labour_share"],
                old_annual_wage_aud=inp["old_annual_wage"],
                normal_turnover_rate=inp["normal_turnover"],
                baseline_workforce=inp["baseline_workforce"],
                reemployed_share_by_year=[0.9] * 5,
                unemployed_share_by_year=[0.2] * 5,  # 0.9 + 0.2 + 0.1 = 1.2 != 1.0
                nilf_share_by_year=[0.1] * 5,
                new_use_productivity_ratio=inp["new_use_prod_ratio"],
                carer_penalty_rate=inp["carer_penalty"],
                non_market_care_rate=inp["non_market_care"],
                fiscal_closure=fc,
            )

    def test_scheduled_source_refresh_workflow_present(self) -> None:
        wf = ROOT / ".github" / "workflows" / "source_refresh.yml"
        self.assertTrue(wf.exists(), f"Missing {wf}")
        txt = wf.read_text(encoding="utf-8")
        self.assertIn("schedule:", txt)
        self.assertIn("--check-currency", txt)
        self.assertIn("scenario_model.py --check", txt)


if __name__ == "__main__":
    unittest.main()
