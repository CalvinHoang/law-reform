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

A demand change that is already a year-by-year path (e.g. the total after a capacity cap)
is given as `demand_change_path` instead of `demand_change` and `ramp_path`:

    demand_t         = baseline_demand + demand_change_path[t]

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
    InputSpec("demand_change_path", "units_per_year_sequence", "derived", False, "Alternative to demand_change and ramp_path: signed demand change per year."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "capacity_congestion_clamps_added_congestion_to_zero",
    "capacity_congestion_ignores_capacity_threshold",
    "capacity_congestion_uses_steady_change_for_every_year",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "capacity_congestion_clamps_added_congestion_to_zero": ["test_capacity_congestion_known_answer_threshold_and_sign"],
    "capacity_congestion_ignores_capacity_threshold": ["test_capacity_congestion_known_answer_threshold_and_sign"],
    "capacity_congestion_uses_steady_change_for_every_year": ["test_capacity_congestion_demand_change_path"],
}


def _excess(demand: float, capacity: float) -> float:
    return max(0.0, demand - capacity)


def compute_capacity_congestion(
    *,
    baseline_demand: float,
    capacity: float,
    cost_per_excess_unit_aud: float,
    demand_change: float | None = None,
    ramp_path: list[float] | None = None,
    demand_change_path: list[float] | None = None,
) -> dict:
    """Year-by-year congestion relief (signed) from a demand change against a capacity threshold.

    Give either `demand_change` with `ramp_path`, or `demand_change_path` alone.
    """
    base = check_non_negative(extract_central(baseline_demand), "baseline_demand")
    cap = check_non_negative(extract_central(capacity), "capacity")
    cost = check_non_negative(extract_central(cost_per_excess_unit_aud), "cost_per_excess_unit_aud")
    if demand_change_path is not None:
        if demand_change is not None or ramp_path is not None:
            raise ValueError("give demand_change_path alone, or demand_change with ramp_path, not both")
        if not demand_change_path:
            raise ValueError("demand_change_path must be non-empty")
        changes = [extract_central(d) for d in demand_change_path]
    else:
        if demand_change is None or ramp_path is None:
            raise ValueError("give demand_change with ramp_path, or demand_change_path")
        if not ramp_path:
            raise ValueError("ramp_path must be non-empty")
        delta = extract_central(demand_change)
        weights = [check_share_unit(float(w), "ramp_path weight", allow_one=True) for w in ramp_path]
        changes = [w * delta for w in weights]

    base_excess = _excess(base, cap)
    relief_b: list[float] = []
    excess_path: list[float] = []
    for change_t in changes:
        ex_t = _excess(base + change_t, cap)
        excess_path.append(ex_t)
        relief_b.append((base_excess - ex_t) * cost / AUD_PER_BILLION)
    return {
        "relief_b": relief_b,
        "baseline_excess": base_excess,
        "excess_path": excess_path,
        "steady_excess_change": excess_path[-1] - base_excess,
    }
