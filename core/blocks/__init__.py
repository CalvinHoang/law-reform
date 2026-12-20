"""
General Economic Building Blocks (`core/blocks/`)
=================================================
Law-agnostic pure economic primitives. Every recipe in `core/templates/`
composes these blocks without inline multiplication, division, exponentiation,
discounting, sampling, or ramp logic.
"""

from __future__ import annotations

# Named unit-conversion constants permitted inside recipes under the Recipe Rule
AUD_PER_BILLION: float = 1e9
AUD_PER_MILLION: float = 1e6
PERCENT_SCALE: float = 100.0
FORTNIGHTS_PER_YEAR: float = 26.0

ALLOWED_UNIT_CONSTANTS: frozenset[str] = frozenset(
    {
        "AUD_PER_BILLION",
        "AUD_PER_MILLION",
        "PERCENT_SCALE",
        "FORTNIGHTS_PER_YEAR",
    }
)
