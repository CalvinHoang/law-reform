"""Real Code Mutation Tests: AST literal ban and two-output validator on a synthetic recipe run."""

from __future__ import annotations

import copy

import pytest

from core.data_entry import check_no_unwrapped_literals
from core.templates.spending_change import run_spending_change
from scripts.policy_validator import validate_model_output

from test_templates_run2a import _synthetic_spending_change_config

MODEL_SRC = '''
from core import band_from_bounds, convention, get


def build(a, b, c):
    meb_rate = band_from_bounds(convention("meb"), convention("meb_lo"), convention("meb_hi"))
    gross_cut = a + b + c
    return gross_cut, meb_rate
'''


@pytest.fixture(scope="module")
def model_json() -> dict:
    payload = run_spending_change(_synthetic_spending_change_config())
    payload["clause_map"] = {"ok": True, "errors": []}
    payload["economic_impact"]["uncertainty_by_input"] = []
    payload["inputs"] = {
        "sourced": {"existing_residents": {"central": 28_000_000.0}},
        "assumptions": {
            "carer_penalty_rate": {
                "low": 0.20,
                "central": 0.28,
                "high": 0.36,
                "provenance": {"rationale": "Synthetic test band", "no_source_reason": "Synthetic fixture"},
            }
        },
    }
    res = validate_model_output(payload)
    assert res["ok"], res["errors"]
    return payload


def test_mutation_hardcoded_multiplier_in_model_caught_by_ast():
    assert not check_no_unwrapped_literals(MODEL_SRC)
    mutated = MODEL_SRC.replace("gross_cut = a + b + c", "gross_cut = (a + b + c) * 2.5")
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


def test_mutation_budget_impact_inflated_caught_by_validator(model_json):
    mut = copy.deepcopy(model_json)
    mut["budget_impact"]["central"]["ten_year_net_nom_b"] += 5.0
    res = validate_model_output(mut)
    assert not res["ok"]
    assert any("Budget 10-yr net nom mismatch" in e for e in res["errors"])


def test_mutation_gni_double_count_caught_by_validator(model_json):
    mut = copy.deepcopy(model_json)
    mut["economic_impact"]["central"]["gni_level_delta_b"][3] += 2.0
    res = validate_model_output(mut)
    assert not res["ok"]
    assert any("components sum to" in e for e in res["errors"])


def test_mutation_per_worker_denominator_caught_by_validator(model_json):
    mut = copy.deepcopy(model_json)
    mut["economic_impact"]["central"]["gni_per_existing_resident_aud"][5] *= 1.9
    res = validate_model_output(mut)
    assert not res["ok"]
    assert any("Per-resident year 5" in e for e in res["errors"])


def test_mutation_zero_width_or_pending_assumption_caught_by_validator(model_json):
    mut = copy.deepcopy(model_json)
    mut["inputs"]["assumptions"]["carer_penalty_rate"]["low"] = 0.28
    mut["inputs"]["assumptions"]["carer_penalty_rate"]["high"] = 0.28
    res = validate_model_output(mut)
    assert not res["ok"]
    assert any("Zero-width assumption" in e for e in res["errors"])

    mut2 = copy.deepcopy(model_json)
    mut2["inputs"]["assumptions"]["carer_penalty_rate"]["provenance"]["rationale"] = "Pending source download"
    res2 = validate_model_output(mut2)
    assert not res2["ok"]
    assert any("Pending-source assumption" in e for e in res2["errors"])
