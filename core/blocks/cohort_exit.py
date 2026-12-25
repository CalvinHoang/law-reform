"""
Block: `cohort_exit` (`core/blocks/cohort_exit.py`)
===================================================
General block for any reform that removes people from a program (tighter eligibility,
time limits, a narrower scheme boundary, a means test). What happens to people after
they leave depends on who they are, so the cohort is split into tiers (e.g. by support
level, age or income band) and each tier's leavers are split across four destinations
that must add up to one:

    no_further_need   the person no longer needs the service (no cost anywhere)
    funded_alternative a lower-cost service picks them up (state or Commonwealth tier)
    family_care       family members provide the care and give up paid work
    unmet             nobody provides it (a non-market loss, reported only)

For tier i with leavers n_i[t] (persons, or persons x ramp weight) and program cost p_i:

    program_saving_b[t]   = sum_i n_i[t] * p_i                                    / 1e9
    alternative_cost_b[t] = sum_i n_i[t] * s_alt_i * a_i                          / 1e9
    cth_net_saving_b[t]   = program_saving_b[t] - sum_i alt_i[t] * cth_share_i
    state_cost_b[t]       = sum_i alt_i[t] * (1 - cth_share_i)
    measured_services_change_b[t] = alternative_cost_b[t] - program_saving_b[t]
    carer_output_b[t]     = -sum_i n_i[t] * s_family_i * carer_output_loss_i     / 1e9
    unmet_need_welfare_b[t] = -sum_i n_i[t] * s_unmet_i * unmet_welfare_loss_i   / 1e9

Why tiers and destinations instead of one rate per dollar saved: a flat cost-shift or
carer rate charges every dollar the same, so removing people with low needs costs as
much as cutting severe-needs care, and the rate can never honestly be zero. Here the
carer loss is per person who actually moves to family care, and every share may be 0.

Accounting rules (theory reference):
  - Services are in GDP at cost: `measured_services_change_b` goes to the labour
    reallocation step (e.g. `service_reallocation` or the package's worker re-employment
    channel); released workers add GNI only if they move to other work.
  - `carer_output_b` is market output lost when family carers leave paid work: pass it to
    `flows_to_gni` as part of `labour_supply_delta_b`.
  - `unmet_need_welfare_b` is a non-market loss: reported beside GNI, never inside it.
  - The fiscal saving enters `flows_to_gni` as a fiscal flow, where only its excess burden
    is a GNI gain; `state_cost_b` is netted from it on the net fiscal ledger.
  - A tier that sends anyone to an alternative or to family care must give the per-person
    figures for that destination; a missing figure is an error, not a silent zero.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Labour economics" (informal carers), "Constitutional and administrative law,
      federalism and competition policy" (cost shifting), "Objective and accounting
      foundations" (care services in GDP at cost; non-market outcomes reported, not maximised).
"""

from __future__ import annotations

from core.blocks import AUD_PER_BILLION, InputSpec, check_non_negative, check_share_unit, extract_central

BLOCK_ID = "cohort_exit"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("tiers", "tier_list", "assumption", False, "Tier records: persons leaving, program cost per person, destination shares and per-person destination costs."),
    InputSpec("ramp_path", "share_sequence", "assumption", False, "Phase-in weights in [0, 1], one per year."),
)

DESTINATIONS: tuple[str, ...] = (
    "no_further_need_share",
    "funded_alternative_share",
    "family_care_share",
    "unmet_share",
)
PER_PERSON_KEYS: tuple[str, ...] = (
    "alternative_cost_per_person_aud",
    "alternative_cth_share",
    "carer_output_loss_per_person_aud",
    "unmet_welfare_loss_per_person_aud",
)
REQUIRED_KEYS: frozenset[str] = frozenset({"name", "program_cost_per_person_aud"}) | frozenset(DESTINATIONS)
SIZE_KEYS: tuple[str, ...] = ("persons", "persons_path")
ALLOWED_KEYS: frozenset[str] = REQUIRED_KEYS | frozenset(SIZE_KEYS) | frozenset(PER_PERSON_KEYS)
SHARE_TOLERANCE = 1e-9

MUTATION_SPECS: tuple[str, ...] = (
    "cohort_exit_charges_carer_loss_per_dollar_saved",
    "cohort_exit_ignores_alternative_cth_share",
    "cohort_exit_counts_unmet_need_as_market_output",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "cohort_exit_charges_carer_loss_per_dollar_saved": ["test_cohort_exit_known_answer_and_destinations"],
    "cohort_exit_ignores_alternative_cth_share": ["test_cohort_exit_known_answer_and_destinations"],
    "cohort_exit_counts_unmet_need_as_market_output": ["test_cohort_exit_known_answer_and_destinations"],
}


def _tier_path(tier: dict, weights: list[float]) -> list[float]:
    given = [k for k in SIZE_KEYS if k in tier]
    if len(given) != 1:
        raise ValueError(f"tier {tier['name']!r} must give exactly one of {list(SIZE_KEYS)}, got {given}")
    if "persons_path" in tier:
        path = [check_non_negative(extract_central(x), f"{tier['name']}.persons_path") for x in tier["persons_path"]]
        if len(path) != len(weights):
            raise ValueError(f"tier {tier['name']!r}: persons_path has {len(path)} years, ramp_path has {len(weights)}")
        return path
    persons = check_non_negative(extract_central(tier["persons"]), f"{tier['name']}.persons")
    return [persons * w for w in weights]


def _per_person(tier: dict, key: str, needed: bool) -> float:
    if key not in tier:
        if needed:
            raise ValueError(f"tier {tier['name']!r} sends people to a destination that needs {key!r}")
        return 0.0
    return extract_central(tier[key])


def compute_cohort_exit(*, tiers: list[dict], ramp_path: list[float]) -> dict:
    """Fiscal, state, carer and unmet-need effects of removing tiers of people from a program."""
    horizon = len(ramp_path)
    if horizon == 0:
        raise ValueError("ramp_path must be non-empty")
    weights = [check_share_unit(float(w), "ramp_path weight") for w in ramp_path]

    prog = [0.0] * horizon
    alt = [0.0] * horizon
    cth = [0.0] * horizon
    state = [0.0] * horizon
    carer = [0.0] * horizon
    unmet = [0.0] * horizon
    persons_by_dest = {d: [0.0] * horizon for d in DESTINATIONS}
    by_tier: list[dict] = []
    for tier in tiers:
        missing = REQUIRED_KEYS - set(tier)
        if missing:
            raise ValueError(f"tier {tier.get('name', '?')!r} missing keys {sorted(missing)}")
        unknown = set(tier) - ALLOWED_KEYS
        if unknown:
            raise ValueError(f"tier {tier['name']!r} has unknown keys {sorted(unknown)} (allowed: {sorted(ALLOWED_KEYS)})")
        shares = {d: check_share_unit(extract_central(tier[d]), f"{tier['name']}.{d}") for d in DESTINATIONS}
        if abs(sum(shares.values()) - 1.0) > SHARE_TOLERANCE:
            raise ValueError(f"tier {tier['name']!r}: destination shares must add up to 1, got {sum(shares.values())}")
        cost = check_non_negative(extract_central(tier["program_cost_per_person_aud"]), f"{tier['name']}.program_cost_per_person_aud")
        s_alt = shares["funded_alternative_share"]
        s_fam = shares["family_care_share"]
        s_unm = shares["unmet_share"]
        alt_cost = check_non_negative(_per_person(tier, "alternative_cost_per_person_aud", s_alt > 0), f"{tier['name']}.alternative_cost_per_person_aud")
        cth_share = check_share_unit(_per_person(tier, "alternative_cth_share", s_alt > 0), f"{tier['name']}.alternative_cth_share")
        carer_loss = check_non_negative(_per_person(tier, "carer_output_loss_per_person_aud", s_fam > 0), f"{tier['name']}.carer_output_loss_per_person_aud")
        unmet_loss = check_non_negative(_per_person(tier, "unmet_welfare_loss_per_person_aud", False), f"{tier['name']}.unmet_welfare_loss_per_person_aud")

        path = _tier_path(tier, weights)
        tier_prog = tier_alt = tier_state = tier_carer = tier_unmet = 0.0
        for t, n in enumerate(path):
            p_b = n * cost / AUD_PER_BILLION
            a_b = n * s_alt * alt_cost / AUD_PER_BILLION
            c_b = n * s_fam * carer_loss / AUD_PER_BILLION
            u_b = n * s_unm * unmet_loss / AUD_PER_BILLION
            prog[t] += p_b
            alt[t] += a_b
            cth[t] += p_b - a_b * cth_share
            state[t] += a_b * (1.0 - cth_share)
            carer[t] -= c_b
            unmet[t] -= u_b
            for d in DESTINATIONS:
                persons_by_dest[d][t] += n * shares[d]
            tier_prog, tier_alt, tier_state = p_b, a_b, a_b * (1.0 - cth_share)
            tier_carer, tier_unmet = -c_b, -u_b
        by_tier.append(
            {
                "name": tier["name"],
                "persons_final_year": path[-1],
                "destination_shares": shares,
                "final_year_program_saving_b": tier_prog,
                "final_year_alternative_cost_b": tier_alt,
                "final_year_state_cost_b": tier_state,
                "final_year_carer_output_b": tier_carer,
                "final_year_unmet_need_welfare_b": tier_unmet,
            }
        )

    return {
        "program_saving_b": prog,
        "alternative_cost_b": alt,
        "cth_net_saving_b": cth,
        "state_cost_b": state,
        "measured_services_change_b": [a - p for a, p in zip(alt, prog)],
        "carer_output_b": carer,
        "unmet_need_welfare_b": unmet,
        "persons_by_destination": persons_by_dest,
        "by_tier": by_tier,
    }
