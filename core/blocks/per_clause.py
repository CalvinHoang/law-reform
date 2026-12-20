"""
Block: `per_clause` (`core/blocks/per_clause.py`)
=================================================
Equations:
    For each clause i in `clauses`:
        clause_budget_i = total_budget - budget(all clauses except i)
        clause_gni_i    = total_gni    - gni(all clauses except i)
        clause_mc_i[k]  = total_mc[k]  - gni_mc(all clauses except i)[k]
    interaction_residual_gni = total_gni - sum_i(clause_gni_i)

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Public choice and rents" (M6: losers and per-clause attribution).
"""

from __future__ import annotations

from typing import Callable

from core.templates.base import InputSpec

BLOCK_ID = "per_clause"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("clauses", "clause_list", "sourced", False, "List of clause records with `clause_unit` and `losers`."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "per_clause_hardcodes_fixed_mc_band",
    "per_clause_zeroes_interaction_residual",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "per_clause_hardcodes_fixed_mc_band": ["test_block_per_clause_loo_and_interaction_residual"],
    "per_clause_zeroes_interaction_residual": ["test_block_per_clause_loo_and_interaction_residual"],
}


def run_per_clause_loo(
    clauses: list[dict],
    evaluate_subset: Callable[[set[str]], tuple[float, float]],
    *,
    evaluate_mc_draws: Callable[[set[str]], list[float]] | None = None,
) -> dict:
    """Compute leave-one-out Budget, GNI, paired joint MC P10-P90, and interaction residual."""
    raise NotImplementedError("Run 3a interface only — implemented in Run 3b")
