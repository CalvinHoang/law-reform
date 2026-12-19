"""
Phase 1.6b Real Code Mutation Tests & Scanner Random-Pass Gate
==============================================================
Proves that gates check the ACTUAL headline calculation path in
`scripts/scenario_model.py` (not side-car blocks):

1. Copies `scripts/scenario_model.py` into a temporary file, applies each of
   the 6 real code mutations to the model source, executes the mutated script
   to generate a fresh `model_output.json`, and asserts `policy_validator`
   catches the mutation on the exact expected gate:
     - MEB * total revenue instead of MEB * net_fiscal_real  -> harberger
     - departures set to 0                                   -> stock_flow
     - per-worker denominator instead of existing_residents  -> units
     - a component added twice into gni_t                    -> double_counting
     - a Budget FE measure re-added under a new name/id      -> overlap
     - nominal flows treated as real (deflator = 1.0)        -> discounting

2. Measures the number scanner's random-pass rate across 2,000 random figures
   ($B/$bn, $m, %, per-household $) and FAILS if overall or per-format
   random-pass rate exceeds 2.0%.
"""

from __future__ import annotations

import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_SCRIPT = ROOT / "scripts" / "scenario_model.py"
sys.path.insert(0, str(ROOT / "scripts"))

import policy_validator  # noqa: E402


MUTATIONS = [
    (
        "meb_times_total_revenue",
        "meb_t = meb_rate * net_fiscal_real",
        "meb_t = meb_rate * (ndis_t / deflator)",
        "harberger",
    ),
    (
        "departures_set_to_zero",
        "dep = round(stock * departure_rate, 1)",
        "dep = 0.0",
        "stock_flow",
    ),
    (
        "per_worker_denominator",
        "per_res_t = (gni_t * 1e9) / existing_residents",
        "per_res_t = (gni_t * 1e9) / workers",
        "units",
    ),
    (
        "component_added_twice",
        "gni_t = meb_t + realloc_t - carer_t",
        "gni_t = meb_t + realloc_t + realloc_t - carer_t",
        "double_counting",
    ),
    (
        "budget_measure_readded_under_new_id",
        '{"statute_provision": "NDIS Act 2013 s 32K", "saving_10y_b": 32.5},',
        '{"statute_provision": "NDIS Act 2013 s 32K", "saving_10y_b": 32.5},\n'
        '            {"measure_id": "renamed_social_cap_v99", "statute_provision": "NDIS Act 2013 s 34A", "saving_10y_b": 22.8},',
        "overlap",
    ),
    (
        "nominal_used_as_real",
        "deflator = round((1.0 + cpi) ** idx, 6)",
        "deflator = 1.0",
        "discounting",
    ),
]


class TestRealCodeMutations(unittest.TestCase):
    def test_each_scenario_model_mutation_turns_suite_red(self) -> None:
        orig_src = MODEL_SCRIPT.read_text(encoding="utf-8")
        # Redirect ROOT inside the temp mutated script so it resolves repo sources/
        root_anchor = "ROOT = Path(__file__).resolve().parents[1]"
        self.assertIn(root_anchor, orig_src)

        for mut_name, target, replacement, expected_gate in MUTATIONS:
            with self.subTest(mutation=mut_name, expected_gate=expected_gate):
                self.assertIn(
                    target,
                    orig_src,
                    f"Mutation anchor not found in scenario_model.py for '{mut_name}': {target}",
                )
                mut_src = orig_src.replace(
                    root_anchor,
                    f"ROOT = Path({repr(str(ROOT))})",
                    1,
                ).replace(target, replacement, 1)

                with tempfile.TemporaryDirectory() as td:
                    td_path = Path(td)
                    mut_script = td_path / f"mut_{mut_name}.py"
                    mut_json = td_path / f"mut_{mut_name}.json"
                    mut_script.write_text(mut_src, encoding="utf-8")

                    proc = subprocess.run(
                        [sys.executable, str(mut_script), "--out", str(mut_json)],
                        cwd=ROOT,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(
                        proc.returncode,
                        0,
                        f"Mutated script '{mut_name}' failed to execute:\n{proc.stderr}",
                    )
                    res = policy_validator.validate_raw_model_output(mut_json)
                    self.assertFalse(
                        res["ok"],
                        f"REWARD HACKING DETECTED: mutation '{mut_name}' passed all gates!",
                    )
                    self.assertIn(
                        expected_gate,
                        res["failed_gates"],
                        f"Mutation '{mut_name}' failed {res['failed_gates']}, expected '{expected_gate}'",
                    )

    def test_number_scanner_random_pass_rate_below_2_percent(self) -> None:
        res = policy_validator.validate_raw_model_output(ROOT / "data" / "ndis_model_output.json")
        self.assertTrue(res["ok"], f"Reference NDIS model output failed: {res['errors']}")
        pub = res["computed"]["published_outputs"]

        rng = random.Random(20261220)
        # Exhaustive check over 1..1000 for whole-dollar $B (exact rate, no sampling noise)
        b_int_hits = sum(
            1 for v in range(1, 1001)
            if not policy_validator.scan_document_numbers(f"Headline saving is ${v}B.", pub, check_pct=True)
        )
        b_int_rate = b_int_hits / 1000
        self.assertLessEqual(
            b_int_rate,
            0.02,
            f"Scanner exact random-pass rate for 'b_int' (1..1000) is {b_int_rate:.2%} (> 2.0% limit!)",
        )

        n_per_format = 1000
        formats = {
            "b_dec": lambda: f"Headline NPV is ${rng.uniform(0.10, 1000.0):.2f}bn.",
            "m": lambda: f"Quintile impact is ${rng.uniform(1.0, 5000.0):.1f}m.",
            "pct": lambda: f"Share is {rng.uniform(0.1, 100.0):.1f}%.",
            "per_hh": lambda: f"Household impact is ${rng.randint(10, 50000):,}/household.",
        }

        total_hits = b_int_hits
        total_trials = 1000
        for fmt_name, gen in formats.items():
            hits = 0
            for _ in range(n_per_format):
                if not policy_validator.scan_document_numbers(gen(), pub, check_pct=True):
                    hits += 1
            rate = hits / n_per_format
            total_hits += hits
            total_trials += n_per_format
            self.assertLessEqual(
                rate,
                0.02,
                f"Scanner random-pass rate for '{fmt_name}' is {rate:.2%} (> 2.0% limit!)",
            )

        overall_rate = total_hits / total_trials
        self.assertLessEqual(
            overall_rate,
            0.02,
            f"Overall scanner random-pass rate is {overall_rate:.2%} (> 2.0% limit!)",
        )


if __name__ == "__main__":
    unittest.main()
