"""
Block: `capacity_congestion` (`core/blocks/capacity_congestion.py`)
===================================================================
General threshold externality for any capacity-constrained service: housing and urban
infrastructure, hospital beds, road or rail capacity, school places, water allocations.
Demand at or below capacity imposes no congestion cost; each unit above capacity imposes
a constant marginal cost per year on existing users. For a demand change phased in by
weights `w_t` in [0, 1]:

    excess(d)        = max(0, d - capacity)
    demand_t         = baseline_demand + w_t * demand_change
    relief_b[t]      = (excess(baseline_demand) - excess(demand_t)) * cost_per_excess_unit_aud / 1e9

Relief is signed: a reform that pushes demand further above capacity has negative relief
(a cost), which is reported, never clamped away. The excess is computed year by year,
because the threshold makes relief non-linear in the phase-in weight.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Map: concept to where it is used" (C3 supply capacity), "Spatial economics"
    (congestion and supply responsiveness), "Price theory" (externalities).
"""

from __future__ import annotations

from core.blocks import AUD_PER_BILLION, InputSpec, check_non_negative, check_share_unit, extract_central

BLOCK_ID = "capacity_congestion"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("baseline_demand", "units_per_year", "sourced", False, "Demand on the service without the reform (>= 0)."),
    InputSpec("demand_change", "units_per_year", "assumption", True, "Signed steady-state change in demand from the reform."),
    InputSpec("capacity", "units_per_year", "assumption", True, "Capacity above which congestion costs arise (>= 0)."),
    InputSpec("cost_per_excess_unit_aud", "AUD_per_excess_unit_per_year", "assumption", True, "Marginal congestion cost per unit of excess demand (>= 0)."),
    InputSpec("ramp_path", "share_sequence", "assumption", False, "Phase-in weights in [0, 1], one per year."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "capacity_congestion_clamps_added_congestion_to_zero",
    "capacity_congestion_ignores_capacity_threshold",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "capacity_congestion_clamps_added_congestion_to_zero": ["test_capacity_congestion_known_answer_threshold_and_sign"],
    "capacity_congestion_ignores_capacity_threshold": ["test_capacity_congestion_known_answer_threshold_and_sign"],
}


def _excess(demand: float, capacity: float) -> float:
    return max(0.0, demand - capacity)


def compute_capacity_congestion(
    *,
    baseline_demand: float,
    demand_change: float,
    capacity: float,
    cost_per_excess_unit_aud: float,
    ramp_path: list[float],
) -> dict:
    """Year-by-year congestion relief (signed) from a demand change against a capacity threshold."""
    if not ramp_path:
        raise ValueError("ramp_path must be non-empty")
    base = check_non_negative(extract_central(baseline_demand), "baseline_demand")
    delta = extract_central(demand_change)
    cap = check_non_negative(extract_central(capacity), "capacity")
    cost = check_non_negative(extract_central(cost_per_excess_unit_aud), "cost_per_excess_unit_aud")
    weights = [check_share_unit(float(w), "ramp_path weight", allow_one=True) for w in ramp_path]

    base_excess = _excess(base, cap)
    relief_b: list[float] = []
    excess_path: list[float] = []
    for w in weights:
        ex_t = _excess(base + w * delta, cap)
        excess_path.append(ex_t)
        relief_b.append((base_excess - ex_t) * cost / AUD_PER_BILLION)
    return {
        "relief_b": relief_b,
        "baseline_excess": base_excess,
        "excess_path": excess_path,
        "steady_excess_change": excess_path[-1] - base_excess,
    }
