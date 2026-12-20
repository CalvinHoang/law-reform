"""
Block: `capacity_cap` (`core/blocks/capacity_cap.py`)
=====================================================
General rule-based cap on demand for a capacity-constrained service: a statutory trigger
that, when demand exceeds capacity, removes a set share of the excess (visa grants
throttled above dwelling capacity, enrolments capped above school places, licences
withheld above a water allocation). For a signed demand-change path `d_t` that the rest
of the reform already causes:

    demand_t          = baseline_demand + d_t
    removed_t         = excess_removed_share * max(0, demand_t - capacity)
    cap_change_t      = -removed_t                      (signed change the cap itself causes)
    after_cap_t       = d_t + cap_change_t              (total demand change with the cap)

The cap only bites on the excess: demand at or below capacity is never removed. The
congestion that remains, and the relief from the cap, are measured separately by
`capacity_congestion` on `after_cap_change_path`, so relief from other clauses and relief
from the cap are attributed by leave-one-out rather than assigned by hand.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Map: concept to where it is used" (C3 supply capacity), "Spatial economics"
    (congestion and supply responsiveness), "Public choice" (rules over discretion).
"""

from __future__ import annotations

from core.blocks import InputSpec, check_non_negative, check_share_unit, extract_central

BLOCK_ID = "capacity_cap"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("baseline_demand", "units_per_year", "sourced", False, "Demand on the service without the reform (>= 0)."),
    InputSpec("demand_change_path", "units_per_year_sequence", "derived", False, "Signed demand change from the rest of the reform, one per year."),
    InputSpec("capacity", "units_per_year", "assumption", True, "Capacity above which the cap removes demand (>= 0)."),
    InputSpec("excess_removed_share", "share", "policy", False, "Share of the excess over capacity that the rule removes, in [0, 1]."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "capacity_cap_removes_demand_below_capacity",
    "capacity_cap_ignores_removed_share",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "capacity_cap_removes_demand_below_capacity": ["test_capacity_cap_known_answer_threshold_and_share"],
    "capacity_cap_ignores_removed_share": ["test_capacity_cap_known_answer_threshold_and_share"],
}


def compute_capacity_cap(
    *,
    baseline_demand: float,
    demand_change_path: list[float],
    capacity: float,
    excess_removed_share: float,
) -> dict:
    """Year-by-year demand removed by a rule that cuts a share of the excess over capacity."""
    if not demand_change_path:
        raise ValueError("demand_change_path must be non-empty")
    base = check_non_negative(extract_central(baseline_demand), "baseline_demand")
    cap = check_non_negative(extract_central(capacity), "capacity")
    share = check_share_unit(extract_central(excess_removed_share), "excess_removed_share", allow_one=True)

    cap_change: list[float] = []
    after_cap: list[float] = []
    for d in demand_change_path:
        d_t = extract_central(d)
        excess_t = max(0.0, base + d_t - cap)
        removed_t = share * excess_t
        cap_change.append(-removed_t)
        after_cap.append(d_t - removed_t)
    return {
        "cap_change_path": cap_change,
        "after_cap_change_path": after_cap,
        "steady_removed": -cap_change[-1],
    }
