"""
Gate 18 (`scripts/evidence_gate.py`): an unsourced assumption carrying more than 10% of the
headline's variance must be reported at its neutral value, or say why it has none.
Labelling a guess (`why_not_derived`) is no longer enough on its own.
"""

from __future__ import annotations

import pytest

from core.data_entry import assumption
from scripts.evidence_gate import check_neutral_cases


def _results(prov: dict, share: float = 40.0, cases: list[dict] | None = None, kind: str = "assumption") -> dict:
    return {
        "inputs": {"assumptions": {"offset_rate": {"central": 0.25, "provenance": prov}}},
        "economic_impact": {
            "uncertainty_by_input": [{"input": "offset_rate", "kind": kind, "variance_share_pct": share}],
            "neutral_cases": cases or [],
        },
    }


BASE_PROV = {"kind": "assumption", "no_source_reason": "No study.", "why_not_derived": "Checked every survey; none measures it."}


def test_gate18_fails_on_labelled_guess_without_neutral():
    errs = check_neutral_cases(_results(dict(BASE_PROV)))
    assert errs and "offset_rate" in errs[0]


def test_gate18_needs_a_matching_neutral_case_row():
    prov = dict(BASE_PROV, neutral=0.0)
    assert check_neutral_cases(_results(prov))  # declared but not reported
    wrong = [{"input": "offset_rate", "neutral_value": 0.1, "neutral_npv_b": 4.0}]
    assert check_neutral_cases(_results(prov, cases=wrong))  # reported at a different value
    right = [{"input": "offset_rate", "neutral_value": 0.0, "neutral_npv_b": 4.0}]
    assert check_neutral_cases(_results(prov, cases=right)) == []


def test_gate18_accepts_reason_and_ignores_immaterial_or_sourced_inputs():
    reason = dict(BASE_PROV, no_neutral_reason="A capacity threshold, not an add-on effect.")
    assert check_neutral_cases(_results(reason)) == []
    assert check_neutral_cases(_results(dict(BASE_PROV), share=9.9)) == []
    assert check_neutral_cases(_results(dict(BASE_PROV), kind="sourced")) == []


def test_assumption_records_neutral_and_rejects_both_or_thin_reason():
    kw = dict(low=0.0, central=0.1, high=0.3, unit="share", expires="2099-12-31", rationale="Cost shifted to states.",
              no_source_reason="No study of this cohort.")
    assert assumption("offset_rate", neutral=0.0, **kw).provenance["neutral"] == 0.0
    with pytest.raises(ValueError):
        assumption("offset_rate", neutral=0.0, no_neutral_reason="Threshold, not an add-on effect.", **kw)
    with pytest.raises(ValueError):
        assumption("offset_rate", no_neutral_reason="short", **kw)
