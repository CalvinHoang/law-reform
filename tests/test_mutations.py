"""Real Code Mutation Tests (Run 1.9c — Replaces Legacy Flag-Based Seeded Fixtures)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from core.data_entry import check_no_unwrapped_literals
from scripts.policy_validator import validate_model_output

ROOT = Path(__file__).resolve().parents[1]
MODEL_SRC = (ROOT / "packages" / "ndis" / "bridge_model.py").read_text(encoding="utf-8")
MODEL_JSON = json.loads((ROOT / "data" / "ndis_model_output.json").read_text(encoding="utf-8"))


def test_mutation_hardcoded_multiplier_in_model_caught_by_ast():
    mutated = MODEL_SRC.replace(
        "gross_cut = c1 + c2a + c2b + c3 + c4",
        "gross_cut = (c1 + c2a + c2b + c3 + c4) * 2.5",
    )
    assert mutated != MODEL_SRC
    violations = check_no_unwrapped_literals(mutated)
    assert violations, "Hardcoded 2.5 multiplier escaped AST literal ban!"


def test_mutation_direct_band_bypass_caught_by_ast():
    mutated = MODEL_SRC.replace(
        "meb_rate = band_from_bounds(",
        "BOOST = Band(3.0, 3.0, 3.0)\n    meb_rate = band_from_bounds(",
    )
    violations = check_no_unwrapped_literals(mutated)
    assert any("Band(...)" in v for v in violations)


def test_mutation_budget_impact_inflated_caught_by_validator():
    mut = copy.deepcopy(MODEL_JSON)
    mut["budget_impact"]["central"]["ten_year_net_nom_b"] += 5.0
    res = validate_model_output(mut)
    assert not res["ok"]
    assert any("Budget 10-yr net nom mismatch" in e for e in res["errors"])


def test_mutation_gni_double_count_caught_by_validator():
    mut = copy.deepcopy(MODEL_JSON)
    mut["economic_impact"]["central"]["gni_level_delta_b"][3] += 2.0
    res = validate_model_output(mut)
    assert not res["ok"]
    assert any("components sum to" in e for e in res["errors"])


def test_mutation_per_worker_denominator_caught_by_validator():
    mut = copy.deepcopy(MODEL_JSON)
    # Divide by employed (~14.7m) instead of existing residents (~28m) -> roughly doubles per-resident AUD
    mut["economic_impact"]["central"]["gni_per_existing_resident_aud"][5] *= 1.9
    res = validate_model_output(mut)
    assert not res["ok"]
    assert any("Per-resident year 5" in e for e in res["errors"])


def test_mutation_zero_width_or_pending_assumption_caught_by_validator():
    mut = copy.deepcopy(MODEL_JSON)
    mut["inputs"]["assumptions"]["carer_penalty_rate"]["low"] = 0.28
    mut["inputs"]["assumptions"]["carer_penalty_rate"]["high"] = 0.28
    res = validate_model_output(mut)
    assert not res["ok"]
    assert any("Zero-width assumption" in e for e in res["errors"])

    mut2 = copy.deepcopy(MODEL_JSON)
    mut2["inputs"]["assumptions"]["carer_penalty_rate"]["provenance"]["rationale"] = "Pending source download"
    res2 = validate_model_output(mut2)
    assert not res2["ok"]
    assert any("Pending-source assumption" in e for e in res2["errors"])
