"""
Block: `structural_levers` (`core/blocks/structural_levers.py`)
===============================================================
Three general blocks for the large structural levers of a spending program, so packages can
model them instead of falling back to red-tape savings that existing blocks happen to fit.

1. Growth cap with an automatic trigger (`compute_growth_cap`)
       c        = first year with in_force > 0
       cap_t    = baseline_c * (1 + cap_growth)^(t - c)               for t >= c
       excess_t = max(0, baseline_t - cap_t)
       saving_t = in_force_t * enforcement_share * excess_t           (0 before c)
   `baseline_path` must be the Budget's forward path (booked measures included), so a cap at
   or above the booked path saves nothing. `enforcement_share` is the part of the excess the
   trigger (price, budget or eligibility adjustment) actually removes.

2. Scheme-boundary shift with a lower-tier offset (`compute_boundary_shift`)
       program_saving_t = persons_t * program_cost_per_person / 1e9
       alternative_t    = persons_t * alternative_uptake * alternative_cost_per_person / 1e9
       cth_net_t        = program_saving_t - alternative_t * alternative_cth_share
       state_cost_t     = alternative_t * (1 - alternative_cth_share)
       measured_services_change_t = alternative_t - program_saving_t
   Services are in GDP at cost, so the change in measured services is reported for the GNI
   bridge (workers released only add GNI if they move to other work).

3. Price-setting by formula or tender (`compute_price_setting`)
       volume_factor  = max(0, 1 - supply_elasticity * price_cut)
       new_spend_t    = spend_t * (1 - price_cut) * volume_factor
       saving_t       = spend_t - new_spend_t
       provider_transfer_t = spend_t * volume_factor * price_cut      (rent moved from providers)
       unmet_service_t     = spend_t * (1 - volume_factor)            (supply withdrawn, at old prices)
   The saving splits into a transfer from providers and a loss of supplied services; only the
   first is free of a real cost to participants, so both are reported.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Public finance" (M7: excess burden of the tax saved), "Price theory" (M2, M3: supply
    response and incidence), "Industrial organisation" (pricing and tendering).
"""

from __future__ import annotations

from core.band import Band
from core.blocks import AUD_PER_BILLION, InputSpec, check_non_negative, check_share_unit, extract_central

BLOCK_ID = "structural_levers"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("baseline_path", "AUD_billions_per_year", "sourced", False, "Booked forward path of program spend."),
    InputSpec("cap_growth", "annual_rate", "policy", False, "Statutory growth cap."),
    InputSpec("enforcement_share", "share", "assumption", True, "Share of the excess the trigger removes."),
    InputSpec("persons_path", "persons_per_year", "assumption", True, "Persons moved out of the program each year."),
    InputSpec("program_cost_per_person_aud", "AUD_per_person_year", "sourced", True, "Program cost per person moved."),
    InputSpec("alternative_cost_per_person_aud", "AUD_per_person_year", "assumption", True, "Cost of the lower tier per user."),
    InputSpec("alternative_uptake_share", "share", "assumption", True, "Share of moved persons who use the lower tier."),
    InputSpec("alternative_cth_share", "share", "policy", False, "Commonwealth share of the lower tier's cost."),
    InputSpec("price_cut", "share", "policy", False, "Cut in the regulated price."),
    InputSpec("supply_elasticity", "elasticity", "assumption", True, "Supply response to the price cut (>= 0)."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "growth_cap_ignores_enforcement",
    "boundary_shift_drops_alternative_cost",
    "price_setting_ignores_supply_response",
)


def _first_in_force(in_force: list[float]) -> int:
    return next((t for t, s in enumerate(in_force) if s > 0), len(in_force))


def compute_growth_cap(
    *,
    baseline_path: list[float],
    cap_growth: float | Band,
    in_force: list[float],
    enforcement_share: float | Band,
) -> dict[str, list[float]]:
    """Saving from a statutory growth cap anchored at the booked path in the year it commences."""
    g = extract_central(cap_growth)
    e = check_share_unit(extract_central(enforcement_share), "enforcement_share")
    if g <= -1.0:
        raise ValueError("cap_growth must exceed -100%")
    if len(baseline_path) != len(in_force) or not baseline_path:
        raise ValueError("baseline_path and in_force must be the same non-zero length")
    shares = [check_share_unit(float(s), f"in_force[{t}]") for t, s in enumerate(in_force)]
    c = _first_in_force(shares)
    cap, excess, saving = [], [], []
    for t, base in enumerate(baseline_path):
        check_non_negative(float(base), f"baseline_path[{t}]")
        if t < c:
            cap.append(float(base))
            excess.append(0.0)
            saving.append(0.0)
            continue
        cap_t = baseline_path[c] * (1.0 + g) ** (t - c)
        ex = max(0.0, float(base) - cap_t)
        cap.append(cap_t)
        excess.append(ex)
        saving.append(shares[t] * e * ex)
    return {"cap_path": cap, "excess_path": excess, "saving_path": saving}


def compute_boundary_shift(
    *,
    persons_path: list[float],
    program_cost_per_person_aud: float | Band,
    alternative_cost_per_person_aud: float | Band,
    alternative_uptake_share: float | Band,
    alternative_cth_share: float | Band,
) -> dict[str, list[float]]:
    """Fiscal and measured-service effects of moving a cohort from a program to a lower tier."""
    pc = check_non_negative(extract_central(program_cost_per_person_aud), "program_cost_per_person_aud")
    ac = check_non_negative(extract_central(alternative_cost_per_person_aud), "alternative_cost_per_person_aud")
    up = check_share_unit(extract_central(alternative_uptake_share), "alternative_uptake_share")
    cs = check_share_unit(extract_central(alternative_cth_share), "alternative_cth_share")
    prog, alt, cth, state, services = [], [], [], [], []
    for t, n in enumerate(persons_path):
        n = check_non_negative(float(n), f"persons_path[{t}]")
        p_b = n * pc / AUD_PER_BILLION
        a_b = n * up * ac / AUD_PER_BILLION
        prog.append(p_b)
        alt.append(a_b)
        cth.append(p_b - a_b * cs)
        state.append(a_b * (1.0 - cs))
        services.append(a_b - p_b)
    return {
        "program_saving_b": prog,
        "alternative_cost_b": alt,
        "cth_net_saving_b": cth,
        "state_cost_b": state,
        "measured_services_change_b": services,
    }


def compute_price_setting(
    *,
    affected_spend_path: list[float],
    price_cut: float | Band,
    supply_elasticity: float | Band,
) -> dict[str, list[float]]:
    """Saving from a regulated price cut, split into a transfer from providers and withdrawn supply."""
    p = check_share_unit(extract_central(price_cut), "price_cut")
    if p >= 1.0:
        raise ValueError("price_cut must be below 1")
    eps = check_non_negative(extract_central(supply_elasticity), "supply_elasticity")
    vol = max(0.0, 1.0 - eps * p)
    saving, transfer, unmet = [], [], []
    for t, s in enumerate(affected_spend_path):
        s = check_non_negative(float(s), f"affected_spend_path[{t}]")
        new = s * (1.0 - p) * vol
        saving.append(s - new)
        transfer.append(s * vol * p)
        unmet.append(s * (1.0 - vol))
    return {"saving_path": saving, "provider_transfer_path": transfer, "unmet_service_path": unmet}
