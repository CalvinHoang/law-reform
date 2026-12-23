"""
Block: `clause_flows` (`core/blocks/clause_flows.py`)
=====================================================
Sums the annual flow series contributed by the clauses that are switched on in a run:

    total[key][t] = sum_{clause in enabled} clause[key][t]    (a clause without `key` adds nothing)

General to any package that switches clauses off for leave-one-out attribution
(`per_clause`): a disabled clause is simply absent from the list, so the package never
writes a zero series by hand.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Map: concept to where it is used" (M6 losers and per-clause attribution).
"""

from __future__ import annotations

from core.blocks import InputSpec

BLOCK_ID = "clause_flows"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("contributions", "series_dict_list", "sourced", False, "One dict of annual series per enabled clause."),
    InputSpec("keys", "series_names", "sourced", False, "Series names to total."),
    InputSpec("horizon", "years", "convention", False, "Length every series must have (> 0)."),
)

MUTATION_SPECS: tuple[str, ...] = ("clause_flows_drops_all_but_first_contribution",)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "clause_flows_drops_all_but_first_contribution": ["test_combine_clause_flows_sums_enabled_clauses"],
}


def combine_clause_flows(contributions: list[dict[str, list[float]]], *, keys: list[str], horizon: int) -> dict[str, list[float]]:
    """Total each named annual series across enabled clauses; validates every series' length."""
    if horizon <= 0:
        raise ValueError("horizon must be > 0")
    unknown = sorted({k for c in contributions for k in c} - set(keys))
    if unknown:
        raise ValueError(f"contribution keys {unknown} are not among the totals {sorted(keys)}")
    totals: dict[str, list[float]] = {k: [0.0] * horizon for k in keys}
    for contrib in contributions:
        for k, series in contrib.items():
            if len(series) != horizon:
                raise ValueError(f"series {k!r} has length {len(series)}, expected {horizon}")
            totals[k] = [a + float(b) for a, b in zip(totals[k], series)]
    return totals
