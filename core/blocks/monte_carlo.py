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

import math
import random
from typing import Callable

from core.band import Band, monte_carlo_summary
from core.blocks import CORE_MC_DRAWS, CORE_MC_SEED, InputSpec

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


def _cholesky_psd(matrix: list[list[float]], *, tol: float = 1e-10) -> list[list[float]]:
    """Compute lower-triangular Cholesky factor L of symmetric PSD matrix; raise ValueError if not PSD."""
    n = len(matrix)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            if abs(matrix[i][j] - matrix[j][i]) > 1e-8:
                raise ValueError("Correlation matrix must be symmetric")
            s = sum(L[i][k] * L[j][k] for k in range(j))
            if i == j:
                diag = matrix[i][i] - s
                if diag < -tol:
                    raise ValueError(f"Correlation matrix is not positive semi-definite (pivot {diag:.6e} at index {i})")
                L[i][j] = math.sqrt(max(0.0, diag))
            else:
                if L[j][j] > 1e-12:
                    L[i][j] = (matrix[i][j] - s) / L[j][j]
                else:
                    if abs(matrix[i][j] - s) > tol:
                        raise ValueError("Correlation matrix is not positive semi-definite (rank deficiency mismatch)")
                    L[i][j] = 0.0
    return L


def _build_corr_matrix(names: list[str], correlations: dict[tuple[str, str], float] | None) -> list[list[float]]:
    n = len(names)
    idx = {name: i for i, name in enumerate(names)}
    mat = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    if not correlations:
        return mat
    for (a, b), rho in correlations.items():
        r = float(rho)
        if r < -1.0 or r > 1.0:
            raise ValueError(f"Correlation ({a}, {b})={r} outside [-1, 1]")
        if a in idx and b in idx and a != b:
            ia, ib = idx[a], idx[b]
            mat[ia][ib] = r
            mat[ib][ia] = r
    return mat


def _sample_draws(
    names: list[str],
    bands: dict[str, Band],
    L: list[list[float]],
    evaluator: Callable[[dict[str, float]], float],
    draws: int,
    seed: int,
) -> list[float]:
    rngs = [random.Random(f"{seed}:{name}") for name in names]
    n = len(names)
    vals: list[float] = []
    for _ in range(draws):
        u = [rngs[i].gauss(0.0, 1.0) for i in range(n)]
        draw_dict: dict[str, float] = {}
        for i, name in enumerate(names):
            z_i = sum(L[i][k] * u[k] for k in range(i + 1))
            draw_dict[name] = bands[name].sample_from_z(z_i)
        vals.append(float(evaluator(draw_dict)))
    return vals


def read_sensitivity_share_pct(row: dict) -> float | None:
    """
    Read normalised squared sensitivity share from an OAT row, preferring the descriptive
    `normalised_squared_sensitivity_share_pct` field and falling back to legacy `variance_share_pct`.
    Returns None if neither field is present (never substitutes 0.0 for missing data).
    """
    if not isinstance(row, dict):
        return None
    for key in ("normalised_squared_sensitivity_share_pct", "variance_share_pct"):
        val = row.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return float(val)
    return None


def run_monte_carlo(
    bands: dict[str, Band],
    evaluator: Callable[[dict[str, float]], float],
    *,
    correlations: dict[tuple[str, str], float] | None = None,
    draws: int = CORE_MC_DRAWS,
    seed: int = CORE_MC_SEED,
    stability_seeds: tuple[int, ...] | None = None,
    include_descriptive_share_field: bool = False,
) -> dict:
    """
    Run joint Monte Carlo (uncorrelated + correlated) and OAT uncertainty table
    over the exact same `bands` dict.
    """
    names = list(bands.keys())
    central_pt = {k: bands[k].central for k in names}
    central_val = float(evaluator(central_pt))

    # Validate correlation matrix PSD before sampling
    corr_mat = _build_corr_matrix(names, correlations)
    L_corr = _cholesky_psd(corr_mat)
    L_id = [[1.0 if i == j else 0.0 for j in range(len(names))] for i in range(len(names))]

    uncorr_draws = _sample_draws(names, bands, L_id, evaluator, draws, seed)
    corr_draws = _sample_draws(names, bands, L_corr, evaluator, draws, seed) if correlations else list(uncorr_draws)

    # OAT uncertainty table built from the EXACT same `bands` dict
    oat_rows: list[dict] = []
    zero_swing_or_unsampled: list[str] = []
    for k in names:
        b = bands[k]
        lo_val = float(evaluator({**central_pt, k: b.low}))
        hi_val = float(evaluator({**central_pt, k: b.high}))
        swing = abs(hi_val - lo_val)
        if b.high > b.low and swing <= 1e-9:
            zero_swing_or_unsampled.append(k)
        kind = b.provenance.get("kind", "assumption") if isinstance(b.provenance, dict) else "assumption"
        oat_rows.append(
            {
                "input": k,
                "kind": kind,
                "npv7_at_low_b": round(lo_val, 3),
                "npv7_at_high_b": round(hi_val, 3),
                "swing_b": round(swing, 3),
                "_var": (swing / 2.0) ** 2,
            }
        )
    tot_var = sum(r["_var"] for r in oat_rows)
    for r in oat_rows:
        share = round(100.0 * r.pop("_var") / tot_var, 1) if tot_var > 0.0 else 0.0
        r["variance_share_pct"] = share
        if include_descriptive_share_field:
            r["normalised_squared_sensitivity_share_pct"] = share
    oat_rows.sort(key=lambda r: r["variance_share_pct"], reverse=True)

    stab_out: list[dict] = []
    if stability_seeds:
        for s in stability_seeds:
            s_draws = _sample_draws(names, bands, L_corr if correlations else L_id, evaluator, draws, int(s))
            stab_out.append({"seed": int(s), **monte_carlo_summary(s_draws, central_val)})

    return {
        "central": round(central_val, 3),
        "uncorrelated": monte_carlo_summary(uncorr_draws, central_val),
        "correlated": monte_carlo_summary(corr_draws, central_val),
        "uncorrelated_draws": uncorr_draws,
        "correlated_draws": corr_draws,
        "uncertainty_by_input": oat_rows,
        "zero_swing_or_unsampled": zero_swing_or_unsampled,
        "seed_stability": stab_out,
    }
