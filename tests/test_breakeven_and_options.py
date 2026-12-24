"""
Unit tests, seeded mutations, and gate fixtures for Commit 2:
  - `core/blocks/breakeven.py` (known-answer, properties, unit checks, seeded mutations)
  - Gate 18 `check_two_tier_results` (0% unsourced share in `identified_floor`)
  - Gate 19 `check_options_matrix` (symmetric keep/narrow/repeal + whole_scheme_redesign +
    two-way durability + works for both spending and regulatory laws)
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.band import Band  # noqa: E402
from core.blocks.breakeven import compute_breakeven, compute_breakeven_band  # noqa: E402
from scripts.engine_gates import check_options_matrix, check_two_tier_results  # noqa: E402

TOL = 1e-12


def _mutation_fails_test(rel_path: str, before: str, after: str, test_name: str) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "repo"
        shutil.copytree(
            ROOT,
            dst,
            ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "projects", "sources", "docs"),
        )
        target = dst / rel_path
        src = target.read_text(encoding="utf-8")
        assert before in src, f"mutation snippet not found in {rel_path}: {before!r}"
        target.write_text(src.replace(before, after, 1), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "tests/test_breakeven_and_options.py", "-k", test_name],
            cwd=str(dst),
            capture_output=True,
            text=True,
            timeout=120,
        )
        return proc.returncode == 1 and "failed" in proc.stdout.lower(), proc.stdout + proc.stderr


# ============================================================================
# 1. core/blocks/breakeven.py
# ============================================================================
def test_breakeven_known_answer_and_properties():
    # Sourced saving = $0.02B/yr, bounded harm = $0.08B/yr -> gap = $0.06B/yr on $40B base -> 0.15% wedge
    out = compute_breakeven(
        identified_net_flow_b=0.02,
        harm_b=0.08,
        exposed_base_b=40.0,
        benchmark_wedge_pct=0.005,
    )
    assert out["already_net_positive"] is False
    assert out["net_gap_to_cover_b"] == pytest.approx(0.06, abs=TOL)
    assert out["breakeven_wedge_pct"] == pytest.approx(0.0015, abs=TOL)
    assert out["plausibility_ratio"] == pytest.approx(0.3, abs=TOL)
    assert out["within_benchmark"] is True

    # Already net positive when sourced flow >= harm
    pos = compute_breakeven(identified_net_flow_b=0.10, harm_b=0.05, exposed_base_b=20.0)
    assert pos["already_net_positive"] is True
    assert pos["breakeven_wedge_pct"] == pytest.approx(0.0, abs=TOL)
    assert pos["plausibility_ratio"] is None

    # Band evaluation across low/central/high harm
    hb = Band(0.02, 0.06, 0.14, unit="AUD_billions_per_year")
    banded = compute_breakeven_band(0.02, hb, 40.0, benchmark_wedge_pct=0.002)
    assert banded["low_harm"]["already_net_positive"] is True
    assert banded["central_harm"]["breakeven_wedge_pct"] == pytest.approx(0.001, abs=TOL)
    assert banded["central_harm"]["within_benchmark"] is True
    assert banded["high_harm"]["breakeven_wedge_pct"] == pytest.approx(0.003, abs=TOL)
    assert banded["high_harm"]["within_benchmark"] is False

    # Unit & boundary checks
    with pytest.raises(ValueError):
        compute_breakeven(0.01, -0.02, 10.0)
    with pytest.raises(ValueError):
        compute_breakeven(0.01, 0.02, 0.0)
    with pytest.raises(ValueError):
        compute_breakeven(0.01, 0.02, 10.0, benchmark_wedge_pct=1.5)
    with pytest.raises(ValueError):
        compute_breakeven(0.01, 0.02, 10.0, benchmark_wedge_pct=0.0)


def test_breakeven_seeded_mutations_fail_known_answer():
    rel = "core/blocks/breakeven.py"
    name = "test_breakeven_known_answer_and_properties"
    mutations = [
        ("    net_gap_b = harm - ident", "    net_gap_b = -ident"),
        ("    net_gap_b = harm - ident", "    net_gap_b = harm + ident"),
        ("        breakeven_wedge = net_gap_b / base", "        breakeven_wedge = net_gap_b * base"),
    ]
    for before, after in mutations:
        ok, log = _mutation_fails_test(rel, before, after, name)
        assert ok, f"Seeded mutation ({before!r} -> {after!r}) did NOT fail test:\n{log}"


# ============================================================================
# 2. Gate 18 — Two-tier results (0% unsourced share in identified_floor)
# ============================================================================
def _sample_two_tier_results(*, include_unsourced_in_floor: bool = False, unsourced_pct: float = 0.0) -> dict:
    inputs_used = ["oia_hourly_wage", "filing_fee_b"]
    if include_unsourced_in_floor:
        inputs_used.append("guessed_wedge_pct")
    return {
        "inputs": {
            "sourced": {
                "oia_hourly_wage": {"central": 91.54, "provenance": {"kind": "sourced", "source_id": "oia_rbm"}},
                "filing_fee_b": {"central": 0.0000568, "provenance": {"kind": "sourced", "source_id": "fee_inst"}},
            },
            "conventions": {"oia_r_central": {"central": 0.07}},
            "structural": {},
            "policy": {},
            "assumptions": {
                "guessed_wedge_pct": {
                    "low": 0.003,
                    "central": 0.007,
                    "high": 0.012,
                    "provenance": {"kind": "assumption", "no_source_reason": "Unobserved macro wedge"},
                }
            },
        },
        "economic_impact": {
            "identified_floor": {
                "npv_real_7pct_b": 0.18,
                "unsourced_share_pct": unsourced_pct,
                "inputs_used": inputs_used,
            },
            "scenario_or_breakeven": [
                {
                    "part_id": "part_a",
                    "harm_b": 0.06,
                    "breakeven_wedge_pct": 0.0015,
                }
            ],
        },
    }


def test_two_tier_results_gate_passes_when_floor_is_100pct_sourced():
    assert check_two_tier_results(_sample_two_tier_results(), require=True) == []


def test_two_tier_results_seeded_failures():
    # Seeded failure 1: unsourced assumption leaks into identified_floor
    errs1 = check_two_tier_results(_sample_two_tier_results(include_unsourced_in_floor=True), require=True)
    assert any("unsourced assumption 'guessed_wedge_pct'" in e for e in errs1)

    # Seeded failure 2: unsourced_share_pct > 0
    errs2 = check_two_tier_results(_sample_two_tier_results(unsourced_pct=5.0), require=True)
    assert any("must be strictly 0.0" in e for e in errs2)

    # Seeded failure 3: scenario_or_breakeven omits harm/breakeven accounting
    bad = _sample_two_tier_results()
    bad["economic_impact"]["scenario_or_breakeven"] = [{"part_id": "part_a", "optimistic_upside_b": 5.0}]
    errs3 = check_two_tier_results(bad, require=True)
    assert any("explicit harm or breakeven accounting" in e for e in errs3)

    # Seeded failure 4 (Item 8): scenario_or_breakeven left out completely
    bad4 = _sample_two_tier_results()
    del bad4["economic_impact"]["scenario_or_breakeven"]
    errs4 = check_two_tier_results(bad4, require=True)
    assert any("scenario_or_breakeven is required" in e for e in errs4)

    # Seeded failure 5 (Item 8): identified_floor described as "worst case"
    bad5 = _sample_two_tier_results()
    bad5["economic_impact"]["identified_floor"]["label"] = "Worst-case floor for the reform"
    errs5 = check_two_tier_results(bad5, require=True)
    assert any("worst case" in e for e in errs5)


# ============================================================================
# 3. Gate 19 — Symmetric options matrix (spending & regulatory laws)
# ============================================================================
def _opt_eval(floor_b: float, *, dropped_reason: str | None = None, include_durability: bool = True) -> dict:
    d = {
        "what_it_costs": "Direct compliance hours, agency outlays, and delayed capital reallocation.",
        "what_it_protects": "Prevents unpoliced concentration or service failure in core segments.",
        "dynamic_effects": "Affects investment hurdle rates, entry, competition, and innovation incentives.",
        "identified_floor_npv_7pct_b": floor_b,
        "scenario_or_breakeven": {"breakeven_wedge_pct": 0.0015, "harm_b": 0.05},
        "expected_growth_assessment": "Evaluates expected GNI per existing resident including upside and durability; GDP and productivity rise via faster resource reallocation.",
    }
    if include_durability:
        d["durability"] = {
            "likelihood_to_last": "High if anchored in primary legislation without broad instrument creep.",
            "reversal_cost": "Moderate transition cost if reversed by a future Parliament.",
        }
    if dropped_reason is not None:
        d["dropped_reason"] = dropped_reason
    return d


def _build_options_payload(law_kind: str, selected_option: str) -> dict:
    return {
        "package": f"sample_{law_kind}",
        "regime_scope": {
            "law_kind": law_kind,
            "primary_base": {"label": "Annual exposed base or program spend", "value_b": 48.0, "source_id": "bp1"},
            "booked_measures": [],
        },
        "parts": [
            {
                "part_id": "core_regime",
                "title": "Primary statutory regime",
                "sections": ["10", "11"],
                "options": {
                    "keep": _opt_eval(0.0),
                    "narrow": _opt_eval(0.12),
                    "repeal": _opt_eval(0.20),
                },
                "selected_option": selected_option,
                "selection_reason": f"Selected '{selected_option}' based on expected GNI growth including durability and harm bounds.",
            }
        ],
        "whole_scheme_redesign": {
            "title": "Clean-sheet market/cash-transfer redesign of the whole scheme",
            "selected": False,
            **_opt_eval(0.25),
        },
        "package_coherence": {
            "overlaps_checked": True,
            "conflicts_checked": True,
            "summary": "Checked all selected parts for base overlaps, double-counting, and statutory conflicts.",
        },
    }


def test_options_matrix_passes_for_both_spending_and_regulatory_laws(tmp_path: Path):
    # Spending law (NDIS-like) where narrow wins, and regulatory law where keep/repeal wins
    for law_kind, winner in (("spending", "narrow"), ("regulatory", "repeal"), ("regulatory", "keep")):
        pkg = tmp_path / f"pkg_{law_kind}_{winner}"
        pkg.mkdir()
        (pkg / "options.json").write_text(
            json.dumps(_build_options_payload(law_kind, winner), indent=2), encoding="utf-8"
        )
        mechs = [] if winner == "keep" else [{"id": "m1", "part_id": "core_regime"}]
        assert check_options_matrix(pkg, mechanisms=mechs) == []


def test_options_matrix_seeded_failures(tmp_path: Path):
    # 1. Missing two-way durability on `keep`
    p1 = tmp_path / "no_dur"
    p1.mkdir()
    bad1 = _build_options_payload("regulatory", "repeal")
    bad1["parts"][0]["options"]["keep"] = _opt_eval(0.0, include_durability=False)
    (p1 / "options.json").write_text(json.dumps(bad1), encoding="utf-8")
    assert any("durability" in e for e in check_options_matrix(p1))

    # 2. Missing whole_scheme_redesign
    p2 = tmp_path / "no_wsr"
    p2.mkdir()
    bad2 = _build_options_payload("spending", "narrow")
    del bad2["whole_scheme_redesign"]
    (p2 / "options.json").write_text(json.dumps(bad2), encoding="utf-8")
    assert any("whole_scheme_redesign" in e for e in check_options_matrix(p2))

    # 3. Dropping an option solely for thin evidence / lack of source
    p3 = tmp_path / "thin_drop"
    p3.mkdir()
    bad3 = _build_options_payload("regulatory", "narrow")
    bad3["parts"][0]["options"]["repeal"] = _opt_eval(0.0, dropped_reason="Dropped due to lack of a source for dynamic gains.")
    (p3 / "options.json").write_text(json.dumps(bad3), encoding="utf-8")
    assert any("thin evidence" in e for e in check_options_matrix(p3))

    # 4. Mechanism drafts changes for a part where options.json selected `keep`
    p4 = tmp_path / "drafted_keep"
    p4.mkdir()
    (p4 / "options.json").write_text(json.dumps(_build_options_payload("regulatory", "keep")), encoding="utf-8")
    errs4 = check_options_matrix(p4, mechanisms=[{"id": "m_rogue", "part_id": "core_regime"}])
    assert any("selected 'keep'" in e for e in errs4)

    # 5. Item 9: Mechanism missing part_id fails
    errs5 = check_options_matrix(p4, mechanisms=[{"id": "m_no_part_id"}])
    assert any("missing required `part_id`" in e for e in errs5)

    # 6. Item 9: whole_scheme_redesign.selected=true while all parts select keep
    p6 = tmp_path / "contradict_wsr"
    p6.mkdir()
    bad6 = _build_options_payload("regulatory", "keep")
    bad6["whole_scheme_redesign"]["selected"] = True
    (p6 / "options.json").write_text(json.dumps(bad6), encoding="utf-8")
    assert any("contradiction" in e for e in check_options_matrix(p6))

    # 7. Item 7: Typed $999B floor fails against calculated options_computed.json
    p7 = tmp_path / "typed_999b"
    p7.mkdir()
    bad7 = _build_options_payload("regulatory", "repeal")
    bad7["parts"][0]["options"]["repeal"]["identified_floor_npv_7pct_b"] = 999.0
    (p7 / "options.json").write_text(json.dumps(bad7), encoding="utf-8")
    computed7 = {
        "parts": {
            "core_regime": {
                "keep": {"identified_floor_npv_7pct_b": 0.0, "inputs_used": ["oia_r_central"]},
                "narrow": {"identified_floor_npv_7pct_b": 0.12, "inputs_used": ["oia_r_central"]},
                "repeal": {"identified_floor_npv_7pct_b": 0.20, "inputs_used": ["oia_r_central"]},
            }
        },
        "whole_scheme_redesign": {"identified_floor_npv_7pct_b": 0.25, "inputs_used": ["oia_r_central"]},
    }
    (p7 / "options_computed.json").write_text(json.dumps(computed7), encoding="utf-8")
    assert any("999.0" in e and "calculated value" in e for e in check_options_matrix(p7))

    # 8. Item 7: Winning option at -$500B with no breakeven/upside justification fails
    p8 = tmp_path / "neg_500b"
    p8.mkdir()
    bad8 = _build_options_payload("regulatory", "repeal")
    bad8["parts"][0]["options"]["repeal"]["identified_floor_npv_7pct_b"] = -500.0
    bad8["parts"][0]["options"]["repeal"]["scenario_or_breakeven"] = {"note": "no breakeven"}
    (p8 / "options.json").write_text(json.dumps(bad8), encoding="utf-8")
    assert any("-500.0" in e and "upside_justification" in e for e in check_options_matrix(p8))

    # 9. Item 10: Part in law_index.json neither compared nor listed in uncompared_parts fails
    p9 = tmp_path / "missing_part_coverage"
    p9.mkdir()
    (p9 / "options.json").write_text(json.dumps(_build_options_payload("regulatory", "repeal")), encoding="utf-8")
    (p9 / "law_index.json").write_text(
        json.dumps({"structure": [{"kind": "Part", "id": "IV"}, {"kind": "Part", "id": "V"}]}),
        encoding="utf-8",
    )
    errs9 = check_options_matrix(p9)
    assert any("'Part IV'" in e and "uncompared_parts" in e for e in errs9)
    assert any("'Part V'" in e and "uncompared_parts" in e for e in errs9)

    # 10. Item 6: Unknown input "guess" in options_computed.json inputs_used fails!
    p10 = tmp_path / "bad_guess_input"
    p10.mkdir()
    (p10 / "options.json").write_text(json.dumps(_build_options_payload("regulatory", "repeal")), encoding="utf-8")
    (p10 / "results.json").write_text(
        json.dumps({"inputs": {"sourced": {"real_rate": {"central": 1.0}}, "conventions": {}, "structural": {}, "policy": {}, "assumptions": {}}}),
        encoding="utf-8",
    )
    computed10 = {
        "parts": {
            "core_regime": {
                "keep": {"identified_floor_npv_7pct_b": 0.0, "inputs_used": ["real_rate"]},
                "narrow": {"identified_floor_npv_7pct_b": 0.12, "inputs_used": ["real_rate"]},
                "repeal": {"identified_floor_npv_7pct_b": 0.20, "inputs_used": ["guess"]},
            }
        },
        "whole_scheme_redesign": {"identified_floor_npv_7pct_b": 0.25, "inputs_used": ["real_rate"]},
    }
    (p10 / "options_computed.json").write_text(json.dumps(computed10), encoding="utf-8")
    errs10 = check_options_matrix(p10)
    assert any("unknown input 'guess'" in e for e in errs10)
