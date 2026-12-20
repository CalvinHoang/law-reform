"""
Block: `neutral_case` (`core/blocks/neutral_case.py`)
=====================================================
An unsourced assumption that drives much of the headline should be visible as a choice,
not buried in a range. For each such input this block re-runs the package's own point
evaluation with that one input set to its *neutral* value (the value at which the effect
it stands for is switched off, e.g. 0 for a cost-shift or carer-loss rate) and every
other input at its central value:

    neutral_npv_b[k]        = evaluate(central with input k := neutral_k)
    change_from_central_b[k] = neutral_npv_b[k] - evaluate(central)

The package reports these rows next to its headline (Gate 18 in `scripts/evidence_gate.py`),
so a reader sees how much of the result rests on a guess that has no source.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Evidence quality" (weak foundations are made visible; grades flag, results show).
"""

from __future__ import annotations

from typing import Callable

from core.blocks import InputSpec, extract_central

BLOCK_ID = "neutral_case"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("central_draw", "input_mapping", "derived", False, "Every model input at its central value."),
    InputSpec("neutral_values", "input_mapping", "assumption", False, "For each input to test, the value that switches its effect off."),
)

MUTATION_SPECS: tuple[str, ...] = ("neutral_case_reports_central_instead_of_neutral",)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "neutral_case_reports_central_instead_of_neutral": ["test_neutral_case_known_answer"],
}


def compute_neutral_cases(
    *,
    evaluate: Callable[[dict[str, float]], float],
    central_draw: dict[str, float],
    neutral_values: dict[str, float],
) -> list[dict]:
    """Headline with each listed input moved to its neutral value, one at a time."""
    base = {k: extract_central(v) for k, v in central_draw.items()}
    unknown = sorted(set(neutral_values) - set(base))
    if unknown:
        raise ValueError(f"neutral_values names inputs not in central_draw: {unknown}")
    central_npv = float(evaluate(dict(base)))
    rows: list[dict] = []
    for name in sorted(neutral_values):
        draw = dict(base)
        draw[name] = extract_central(neutral_values[name])
        npv = float(evaluate(draw))
        rows.append(
            {
                "input": name,
                "central_value": base[name],
                "neutral_value": draw[name],
                "neutral_npv_b": round(npv, 3),
                "change_from_central_b": round(npv - central_npv, 3),
            }
        )
    return rows
