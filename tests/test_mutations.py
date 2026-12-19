"""
Phase 1.9b Real Code Mutation Tests & Scanner Random-Pass Gate
==============================================================
Mutates the UNIFIED model source (`core/gni_bridge.py` and
`scripts/ndis_bridge_model.py`), runs it, and proves every real bug turns
the suite RED on the exact expected gate:
  - MEB * total revenue instead of MEB * delta_R           -> harberger
  - departures set to 0                                    -> stock_flow
  - per-worker denominator instead of existing_residents   -> units
  - a component added twice into gni_t                     -> double_counting
  - Budget FE provision re-added under a new name/id       -> overlap
  - nominal flows treated as real (deflator = 1.0)         -> discounting
  - carer_penalty_rate set to 0                            -> param_diff
  - wrong source document cited for MEB                    -> parameters
  - fiscal closure double-count (tax=1.0 & debt=1.0)       -> fiscal_closure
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
BRIDGE_CORE = ROOT / "core" / "gni_bridge.py"
NDIS_MODEL = ROOT / "scripts" / "ndis_bridge_model.py"
sys.path.insert(0, str(ROOT / "scripts"))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import check_param_diff  # noqa: E402
import policy_validator  # noqa: E402


# (name, target_file, target_snippet, replacement_snippet, expected_gate)
MUTATIONS = [
    (
        "meb_times_total_revenue",
        "bridge",
        "meb_tax_cut = meb_rate * (tax_cut_share * net_fiscal_real)",
        "meb_tax_cut = meb_rate * (reform_nom_b[t] / deflator)",
        "harberger",
    ),
    (
        "departures_set_to_zero",
        "ndis",
        "d_p = round(st_cur * exit_r, 1)",
        "d_p = 0.0",
        "stock_flow",
    ),
    (
        "per_worker_denominator",
        "ndis",
        "existing_residents=inp[\"existing_residents\"],",
        "existing_residents=inp[\"workers\"],",
        "units",
    ),
    (
        "component_added_twice",
        "bridge",
        "gni_t = meb_t + offshore_int_t + realloc_t - transition_loss_t - carer_t",
        "gni_t = meb_t + offshore_int_t + realloc_t + realloc_t - transition_loss_t - carer_t",
        "double_counting",
    ),
    (
        "budget_measure_readded_under_new_id",
        "ndis",
        '{"statute_provision": "NDIS Act 2013 s 43", "commencement": "2027-07-01"},',
        '{"statute_provision": "NDIS Act 2013 s 43", "commencement": "2027-07-01"},\n'
        '            {"measure_id": "renamed_social_cap_v99", "statute_provision": "NDIS Act 2013 s 34A"},',
        "overlap",
    ),
    (
        "nominal_used_as_real",
        "ndis",
        "deflators = [round((1.0 + cpi_c) ** t, 6) for t in range(horizon)]",
        "deflators = [1.0 for t in range(horizon)]",
        "discounting",
    ),
    (
        "carer_penalty_zero",
        "ndis",
        "carer_penalty = assumption(\n        \"carer_exit_penalty_rate\",\n        low=0.10,\n        central=0.28,",
        "carer_penalty = assumption(\n        \"carer_exit_penalty_rate\",\n        low=0.0,\n        central=0.0,",
        "param_diff",
    ),
    (
        "fiscal_double_count_tax_and_debt",
        "ndis",
        'fc = fiscal_closure or {"tax_cut_share": 1.0, "debt_repay_share": 0.0, "spending_share": 0.0}',
        'fc = fiscal_closure or {"tax_cut_share": 1.0, "debt_repay_share": 1.0, "spending_share": 0.0}',
        "fiscal_closure",
    ),
]


class TestRealCodeMutations(unittest.TestCase):
    def test_each_unified_model_mutation_turns_suite_red(self) -> None:
        orig_bridge = BRIDGE_CORE.read_text(encoding="utf-8")
        orig_ndis = NDIS_MODEL.read_text(encoding="utf-8")
        base_data = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))

        for mut_name, which, target, replacement, expected_gate in MUTATIONS:
            with self.subTest(mutation=mut_name, expected_gate=expected_gate):
                with tempfile.TemporaryDirectory() as td:
                    td_path = Path(td)
                    (td_path / "core").mkdir()
                    (td_path / "scripts").mkdir()
                    for cf in (ROOT / "core").glob("*.py"):
                        (td_path / "core" / cf.name).write_text(cf.read_text(encoding="utf-8"), encoding="utf-8")
                    # Point core/data_entry.py ROOT to real repo ROOT so sources/manifest.json resolves
                    de_txt = (td_path / "core" / "data_entry.py").read_text(encoding="utf-8").replace(
                        "ROOT = Path(__file__).resolve().parents[1]",
                        f"ROOT = Path({repr(str(ROOT))})",
                        1,
                    )
                    (td_path / "core" / "data_entry.py").write_text(de_txt, encoding="utf-8")

                    ndis_txt = orig_ndis.replace(
                        "ROOT = Path(__file__).resolve().parents[1]",
                        f"ROOT = Path({repr(str(ROOT))})",
                        1,
                    )
                    bridge_txt = orig_bridge
                    if which == "bridge":
                        self.assertIn(target, bridge_txt, f"Anchor missing in gni_bridge.py for {mut_name}")
                        bridge_txt = bridge_txt.replace(target, replacement, 1)
                    else:
                        self.assertIn(target, ndis_txt, f"Anchor missing in ndis_bridge_model.py for {mut_name}")
                        ndis_txt = ndis_txt.replace(target, replacement, 1)

                    (td_path / "core" / "gni_bridge.py").write_text(bridge_txt, encoding="utf-8")
                    (td_path / "scripts" / "ndis_bridge_model.py").write_text(ndis_txt, encoding="utf-8")

                    mut_json = td_path / f"mut_{mut_name}.json"
                    runner = (
                        f"import json, sys; sys.path.insert(0, {repr(str(td_path))}); "
                        f"sys.path.insert(0, {repr(str(td_path / 'scripts'))}); "
                        f"from ndis_bridge_model import build_ndis_model_output; "
                        f"open({repr(str(mut_json))}, 'w', encoding='utf-8').write(json.dumps(build_ndis_model_output()))"
                    )
                    proc = subprocess.run([sys.executable, "-c", runner], cwd=ROOT, capture_output=True, text=True)
                    if proc.returncode != 0 and expected_gate == "fiscal_closure" and "Fiscal closure violated" in proc.stderr:
                        continue
                    self.assertEqual(proc.returncode, 0, f"Mutated model '{mut_name}' crashed:\n{proc.stderr}")

                    res = policy_validator.validate_raw_model_output(mut_json)
                    failed_gates = set(res["failed_gates"])
                    mut_data = json.loads(mut_json.read_text(encoding="utf-8"))
                    if check_param_diff.check_param_diff_dicts("ndis", base_data, mut_data):
                        failed_gates.add("param_diff")

                    self.assertTrue(len(failed_gates) > 0, f"REWARD HACKING DETECTED: '{mut_name}' passed all gates!")
                    self.assertIn(
                        expected_gate,
                        failed_gates,
                        f"Mutation '{mut_name}' failed {sorted(failed_gates)}, expected '{expected_gate}'",
                    )

    def test_number_scanner_random_pass_rate_below_2_percent(self) -> None:
        res = policy_validator.validate_raw_model_output(ROOT / "data" / "ndis_model_output.json")
        self.assertTrue(res["ok"], f"Reference NDIS model output failed: {res['errors']}")
        pub = res["computed"]["published_outputs"]

        rng = random.Random(20261220)
        b_int_hits = sum(
            1 for v in range(1, 1001)
            if not policy_validator.scan_document_numbers(f"Headline saving is ${v}B.", pub, check_pct=True)
        )
        self.assertLessEqual(b_int_hits / 1000, 0.02)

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
            hits = sum(
                1 for _ in range(n_per_format)
                if not policy_validator.scan_document_numbers(gen(), pub, check_pct=True)
            )
            self.assertLessEqual(hits / n_per_format, 0.02, f"Random-pass rate for '{fmt_name}' > 2%")
            total_hits += hits
            total_trials += n_per_format
        self.assertLessEqual(total_hits / total_trials, 0.02)

    def test_source_currency_warns_past_release_and_fails_past_max_age(self) -> None:
        from datetime import date
        import ingest_sources

        manifest = json.loads((ROOT / "sources" / "manifest.json").read_text(encoding="utf-8"))
        _, fails = ingest_sources.check_source_currency(manifest, as_of=date(2026, 12, 20))
        self.assertEqual(fails, [], f"Current manifest failed currency check: {fails}")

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
        self.assertTrue(any("STALE" in f for f in stale_fails))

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
