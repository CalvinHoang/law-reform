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

from core.band import monte_carlo_summary
from core.blocks import InputSpec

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
    tot_bud, tot_gni = evaluate_subset(set())
    tot_draws = evaluate_mc_draws(set()) if evaluate_mc_draws is not None else None

    clauses_out: list[dict] = []
    for c in clauses:
        cu = c["clause_unit"]
        wo_bud, wo_gni = evaluate_subset({cu})
        c_bud = round(tot_bud - wo_bud, 3)
        c_gni = round(tot_gni - wo_gni, 3)
        rec: dict = {
            "clause_unit": cu,
            "budget_10yr_net_nom_b": c_bud,
            "gni_npv_7pct_central_b": c_gni,
            "losers": c.get("losers", []),
        }
        if tot_draws is not None and evaluate_mc_draws is not None:
            wo_draws = evaluate_mc_draws({cu})
            paired = [tot_draws[k] - wo_draws[k] for k in range(len(tot_draws))]
            rec["gni_npv_7pct_mc"] = monte_carlo_summary(paired, c_gni)
        clauses_out.append(rec)

    inter_res = round(tot_gni - sum(c["gni_npv_7pct_central_b"] for c in clauses_out), 6)
    return {
        "clauses": clauses_out,
        "interaction_residual_gni_b": inter_res,
    }


def run_per_clause_loo_cached(
    clauses: list[dict],
    evaluate_all: Callable[[set[str]], tuple[float, float, list[float] | None]],
) -> dict:
    """
    Convenience wrapper around `run_per_clause_loo` that evaluates each leave-one-out
    subset ONCE (returning `(budget, gni, mc_draws)`) and caches it for both central
    and paired MC attribution.
    """
    cache: dict[frozenset[str], tuple[float, float, list[float] | None]] = {}

    def _get(dis: set[str]) -> tuple[float, float, list[float] | None]:
        k = frozenset(dis)
        if k not in cache:
            cache[k] = evaluate_all(dis)
        return cache[k]

    return run_per_clause_loo(
        clauses,
        lambda dis: (_get(dis)[0], _get(dis)[1]),
        evaluate_mc_draws=lambda dis: _get(dis)[2] or [],
    )
