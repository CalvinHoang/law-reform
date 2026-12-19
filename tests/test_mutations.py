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

import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL_SCRIPT = ROOT / "scripts" / "scenario_model.py"
sys.path.insert(0, str(ROOT / "scripts"))

import check_param_diff  # noqa: E402
import policy_validator  # noqa: E402


MUTATIONS = [
    (
        "meb_times_total_revenue",
        "meb_t = meb_rate * (tax_cut_share * net_fiscal_real)",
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
        "yf = compute_headline_year_flows(s0_ndis, ndis_t, spill_t, idx, existing_residents, params_map, fiscal_closure)",
        "yf = compute_headline_year_flows(s0_ndis, ndis_t, spill_t, idx, workers, params_map, fiscal_closure)",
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
    (
        "realloc_rate_x10",
        '"name": "labour_reallocation_rate",\n        "value": 0.04,',
        '"name": "labour_reallocation_rate",\n        "value": 0.40,',
        "param_diff",
    ),
    (
        "carer_penalty_zero",
        '"name": "carer_exit_penalty_rate",\n        "value": 0.28,',
        '"name": "carer_exit_penalty_rate",\n        "value": 0.0,',
        "param_diff",
    ),
    (
        "wrong_source_doc_for_meb",
        '"source_id": "twp2015_01_cao_et_al_2015",',
        '"source_id": "f2026l01268_es",',
        "parameters",
    ),
    (
        "fiscal_double_count_tax_and_debt",
        'fiscal_closure = {"tax_cut_share": 1.0, "debt_repay_share": 0.0, "spending_share": 0.0}',
        'fiscal_closure = {"tax_cut_share": 1.0, "debt_repay_share": 1.0, "spending_share": 0.0}',
        "fiscal_closure",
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
                    if proc.returncode != 0 and expected_gate == "fiscal_closure" and "Fiscal closure violated" in proc.stderr:
                        # Caught immediately at runtime inside core/gni_bridge.py!
                        continue
                    self.assertEqual(
                        proc.returncode,
                        0,
                        f"Mutated script '{mut_name}' failed to execute:\n{proc.stderr}",
                    )
                    res = policy_validator.validate_raw_model_output(mut_json)
                    failed_gates = set(res["failed_gates"])
                    base_data = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))
                    mut_data = json.loads(mut_json.read_text(encoding="utf-8"))
                    if check_param_diff.check_param_diff_dicts("ndis", base_data, mut_data):
                        failed_gates.add("param_diff")

                    self.assertTrue(
                        len(failed_gates) > 0,
                        f"REWARD HACKING DETECTED: mutation '{mut_name}' passed all gates!",
                    )
                    self.assertIn(
                        expected_gate,
                        failed_gates,
                        f"Mutation '{mut_name}' failed {sorted(failed_gates)}, expected '{expected_gate}'",
                    )

    def test_headline_function_has_no_unlocked_numeric_literals(self) -> None:
        """Phase 1.6c AST literal lock + seeded hardcoded 0.04 fixture."""
        orig_src = MODEL_SCRIPT.read_text(encoding="utf-8")
        violations = policy_validator.check_headline_no_magic_literals(orig_src)
        self.assertEqual(
            violations,
            [],
            f"Unlocked numeric literals found in compute_headline_year_flows: {violations}",
        )

        # Seeded fixture: inject a hardcoded 0.04 directly into the headline calculation
        seeded_src = orig_src.replace(
            "realloc_t = realloc_rate * max(0.0, net_fiscal_real)",
            "realloc_t = 0.04 * max(0.0, net_fiscal_real)",
            1,
        )
        self.assertNotEqual(seeded_src, orig_src)
        seeded_violations = policy_validator.check_headline_no_magic_literals(seeded_src)
        self.assertTrue(
            any("0.04" in v for v in seeded_violations),
            f"Seeded hardcoded 0.04 in headline loop was NOT caught: {seeded_violations}",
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

    def test_source_currency_warns_past_release_and_fails_past_max_age(self) -> None:
        from datetime import date
        import ingest_sources

        manifest = json.loads((ROOT / "sources" / "manifest.json").read_text(encoding="utf-8"))
        # Current manifest passes as of 2026-12-20
        warns, fails = ingest_sources.check_source_currency(manifest, as_of=date(2026, 12, 20))
        self.assertEqual(fails, [], f"Current manifest failed currency check: {fails}")

        # Seeded stale source past max_age_months must FAIL
        stale_manifest = {
            "sources": [
                {
                    "id": "stale_wage_survey",
                    "release_cadence": "annual",
                    "reference_period": "2023-01-01",
                    "next_expected_release": "2024-01-01",
                    "max_age_months": 18,
                }
            ]
        }
        _, stale_fails = ingest_sources.check_source_currency(stale_manifest, as_of=date(2026, 12, 20))
        self.assertTrue(any("STALE" in f for f in stale_fails), f"Expected stale failure, got: {stale_fails}")

        # Source past next_expected_release but within max_age_months must WARN (not fail)
        warn_manifest = {
            "sources": [
                {
                    "id": "due_soon_survey",
                    "release_cadence": "annual",
                    "reference_period": "2026-01-01",
                    "next_expected_release": "2026-11-01",
                    "max_age_months": 18,
                }
            ]
        }
        w_list, f_list = ingest_sources.check_source_currency(warn_manifest, as_of=date(2026, 12, 20))
        self.assertEqual(f_list, [])
        self.assertEqual(len(w_list), 1)


if __name__ == "__main__":
    unittest.main()
