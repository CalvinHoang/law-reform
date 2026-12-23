"""
Block: `population_flows` (`core/blocks/population_flows.py`)
=============================================================
General cohort-flow aggregator for any reform that changes how many people (or
entities) are in a cohort: visa streams, pension or payment eligibility, school or
university intakes, licensing caps. Each cohort is a signed steady-state change in
annual persons, with per-person annual flows on separate channels:

    fiscal_nom_b[t]          = sum_c persons_c * net_fiscal_per_person_aud_c          * w_t / 1e9
    resident_spillover_b[t]  = sum_c persons_c * resident_spillover_per_person_aud_c  * w_t / 1e9
    own_income_b[t]          = sum_c persons_c * own_income_per_person_aud_c          * w_t / 1e9
    population_delta[t]      = sum_{c: adds_to_population} persons_c                  * w_t

where `w_t` is the phase-in path (e.g. from `behavioural_ramp`), each weight in [0, 1].
A cohort whose size is already a year-by-year path (e.g. arrivals removed by a capacity
cap, which is non-linear in the phase-in) gives `persons_path` instead of `persons`; that
path is used as given and is not multiplied by `w_t` again.

Accounting rules (theory reference):
  - Income accruing to the cohort itself (`own_income`) is reported separately and is
    never an existing-resident gain; only `resident_spillover` (e.g. complementarity with
    existing workers) is. `flows_to_gni` takes these channels separately.
  - A cohort that pays or receives something without changing the resident population
    (e.g. a charge on an existing flow of applicants) has `adds_to_population=False`.
  - A channel a cohort does not declare has no flow; the declared channels are reported
    per cohort so an omission is visible in the results file.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Objective and accounting foundations" (per existing resident), "Public finance"
    (net fiscal balance), "Labour economics" (spillovers to existing workers).
"""

from __future__ import annotations

from core.blocks import AUD_PER_BILLION, InputSpec, check_share_unit, extract_central

BLOCK_ID = "population_flows"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("cohorts", "cohort_list", "assumption", False, "Cohort records: persons (signed, per year) and per-person annual channel flows."),
    InputSpec("ramp_path", "share_sequence", "assumption", False, "Phase-in weights in [0, 1], one per year."),
)

CHANNELS: tuple[str, ...] = (
    "net_fiscal_per_person_aud",
    "resident_spillover_per_person_aud",
    "own_income_per_person_aud",
)
REQUIRED_KEYS: frozenset[str] = frozenset({"name", "adds_to_population"})
SIZE_KEYS: tuple[str, ...] = ("persons", "persons_path")
ALLOWED_KEYS: frozenset[str] = REQUIRED_KEYS | frozenset(SIZE_KEYS) | frozenset(CHANNELS)

MUTATION_SPECS: tuple[str, ...] = (
    "population_flows_counts_non_resident_cohort_in_population",
    "population_flows_counts_own_income_as_resident_spillover",
    "population_flows_ramps_a_persons_path_twice",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "population_flows_counts_non_resident_cohort_in_population": ["test_population_flows_known_answer_and_properties"],
    "population_flows_counts_own_income_as_resident_spillover": ["test_population_flows_known_answer_and_properties"],
    "population_flows_ramps_a_persons_path_twice": ["test_population_flows_persons_path_cohort"],
}


def compute_population_flows(*, cohorts: list[dict], ramp_path: list[float]) -> dict:
    """Aggregate signed cohort changes into annual fiscal, spillover, own-income and population series."""
    horizon = len(ramp_path)
    if horizon == 0:
        raise ValueError("ramp_path must be non-empty")
    weights = [check_share_unit(float(w), "ramp_path weight", allow_one=True) for w in ramp_path]

    steady_fiscal_aud = 0.0
    steady_spill_aud = 0.0
    steady_own_aud = 0.0
    steady_pop = 0.0
    path_fiscal_b = [0.0] * horizon
    path_spill_b = [0.0] * horizon
    path_own_b = [0.0] * horizon
    path_pop = [0.0] * horizon
    by_cohort: list[dict] = []
    for c in cohorts:
        missing = REQUIRED_KEYS - set(c)
        if missing:
            raise ValueError(f"cohort {c.get('name', '?')!r} missing keys {sorted(missing)}")
        unknown = set(c) - ALLOWED_KEYS
        if unknown:
            raise ValueError(f"cohort {c['name']!r} has unknown keys {sorted(unknown)} (allowed: {sorted(ALLOWED_KEYS)})")
        if not isinstance(c["adds_to_population"], bool):
            raise ValueError(f"cohort {c['name']!r}: adds_to_population must be True or False")
        given = [k for k in SIZE_KEYS if k in c]
        if len(given) != 1:
            raise ValueError(f"cohort {c['name']!r} must give exactly one of {list(SIZE_KEYS)}, got {given}")
        if "persons_path" in c:
            path = [extract_central(x) for x in c["persons_path"]]
            if len(path) != horizon:
                raise ValueError(f"cohort {c['name']!r}: persons_path has {len(path)} years, ramp_path has {horizon}")
            fiscal_pp = extract_central(c.get("net_fiscal_per_person_aud", 0.0))
            spill_pp = extract_central(c.get("resident_spillover_per_person_aud", 0.0))
            own_pp = extract_central(c.get("own_income_per_person_aud", 0.0))
            for t, n_t in enumerate(path):
                path_fiscal_b[t] += n_t * fiscal_pp / AUD_PER_BILLION
                path_spill_b[t] += n_t * spill_pp / AUD_PER_BILLION
                path_own_b[t] += n_t * own_pp / AUD_PER_BILLION
                if c["adds_to_population"]:
                    path_pop[t] += n_t
            by_cohort.append(
                {
                    "name": c["name"],
                    "persons_path": path,
                    "adds_to_population": c["adds_to_population"],
                    "channels_declared": sorted(k for k in CHANNELS if k in c),
                    "steady_fiscal_nom_b": path[-1] * fiscal_pp / AUD_PER_BILLION,
                    "steady_resident_spillover_b": path[-1] * spill_pp / AUD_PER_BILLION,
                    "steady_own_income_b": path[-1] * own_pp / AUD_PER_BILLION,
                }
            )
            continue
        persons = extract_central(c["persons"])
        fiscal_aud = persons * extract_central(c.get("net_fiscal_per_person_aud", 0.0))
        spill_aud = persons * extract_central(c.get("resident_spillover_per_person_aud", 0.0))
        own_aud = persons * extract_central(c.get("own_income_per_person_aud", 0.0))
        steady_fiscal_aud += fiscal_aud
        steady_spill_aud += spill_aud
        steady_own_aud += own_aud
        if c["adds_to_population"]:
            steady_pop += persons
        by_cohort.append(
            {
                "name": c["name"],
                "persons": persons,
                "adds_to_population": c["adds_to_population"],
                "channels_declared": sorted(k for k in CHANNELS if k in c),
                "steady_fiscal_nom_b": fiscal_aud / AUD_PER_BILLION,
                "steady_resident_spillover_b": spill_aud / AUD_PER_BILLION,
                "steady_own_income_b": own_aud / AUD_PER_BILLION,
            }
        )

    return {
        "fiscal_nom_b": [steady_fiscal_aud / AUD_PER_BILLION * w + p for w, p in zip(weights, path_fiscal_b)],
        "resident_spillover_b": [steady_spill_aud / AUD_PER_BILLION * w + p for w, p in zip(weights, path_spill_b)],
        "own_income_b": [steady_own_aud / AUD_PER_BILLION * w + p for w, p in zip(weights, path_own_b)],
        "population_delta": [steady_pop * w + p for w, p in zip(weights, path_pop)],
        "by_cohort": by_cohort,
    }
