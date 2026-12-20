"""
Block: `monte_carlo` (`core/blocks/monte_carlo.py`)
===================================================
Equations:
    Given named `Band`s {k: Band(low, central, high)} and an n-by-n positive
    semi-definite correlation matrix R (Cholesky L such that L @ L^T = R):
        z_corr = L @ u,   u ~ N(0, I_n)
        x_k    = Band_k.sample_from_z(z_corr_k)
    Returns P10/P50/P90 both uncorrelated (R = I) and correlated (R), plus an
    OAT uncertainty table built from the exact same `bands` dict so every
    sampled input appears in the table and vice versa.
    Raises ValueError if R is not symmetric positive semi-definite.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Evidence quality" & "Distributions, not averages" (M4).
"""

from __future__ import annotations

from typing import Callable

from core.band import Band
from core.templates.base import CORE_MC_DRAWS, CORE_MC_SEED, InputSpec

BLOCK_ID = "monte_carlo"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("bands", "band_mapping", "derived", True, "Dict of {input_name: Band} where low=P10, central=P50, high=P90."),
    InputSpec("correlations", "correlation_matrix", "assumption", False, "Optional pairwise correlation dict {(a, b): rho} forming a PSD n-by-n matrix."),
    InputSpec("draws", "count", "convention", False, "Monte Carlo draw count (core convention CORE_MC_DRAWS)."),
    InputSpec("seed", "integer", "convention", False, "Deterministic PRNG seed (core convention CORE_MC_SEED)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "monte_carlo_discards_clause_draws",
    "monte_carlo_skips_psd_validation",
    "monte_carlo_ignores_correlations",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "monte_carlo_discards_clause_draws": ["test_block_monte_carlo_psd_oat_coverage_and_seed_stability"],
    "monte_carlo_skips_psd_validation": ["test_block_monte_carlo_psd_oat_coverage_and_seed_stability"],
    "monte_carlo_ignores_correlations": ["test_block_monte_carlo_psd_oat_coverage_and_seed_stability"],
}


def run_monte_carlo(
    bands: dict[str, Band],
    evaluator: Callable[[dict[str, float]], float],
    *,
    correlations: dict[tuple[str, str], float] | None = None,
    draws: int = CORE_MC_DRAWS,
    seed: int = CORE_MC_SEED,
    stability_seeds: tuple[int, ...] | None = None,
) -> dict:
    """
    Run joint Monte Carlo (uncorrelated + correlated) and OAT uncertainty table
    over the exact same `bands` dict.
    """
    raise NotImplementedError("Run 3a interface only — implemented in Run 3b")
