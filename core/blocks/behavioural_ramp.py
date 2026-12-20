"""
Block: `behavioural_ramp` (`core/blocks/behavioural_ramp.py`)
=============================================================
Equations:
    For t in 0 .. horizon_years - 1:
        w_t = ramp_weights[t]  (default: w_0 = 0.0, w_1 = 0.5, w_t = 1.0 for t >= 2)
        val_t = sr_value + w_t * (lr_value - sr_value)
    Le Chatelier (M2): raises ValueError if |sr_value| > |lr_value|.

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Price theory" (M2: short-run vs long-run behavioural responses, Le Chatelier).
"""

from __future__ import annotations

from core.band import Band
from core.templates.base import InputSpec

BLOCK_ID = "behavioural_ramp"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("sr_value", "elasticity_or_share", "assumption", True, "Short-run (Year 1) behavioural parameter magnitude."),
    InputSpec("lr_value", "elasticity_or_share", "assumption", True, "Long-run (steady-state) behavioural parameter magnitude (|lr| >= |sr|)."),
    InputSpec("horizon_years", "years", "convention", False, "Core modelling horizon in years (> 0)."),
    InputSpec("ramp_weights", "share_sequence", "assumption", False, "Optional monotonic ramp weights in [0, 1]; default reproduces yr0=0, yr1=0.5, yr2+=1."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "behavioural_ramp_applies_lr_year1",
    "behavioural_ramp_skips_le_chatelier_check",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "behavioural_ramp_applies_lr_year1": ["test_block_behavioural_ramp_le_chatelier_and_default_path"],
    "behavioural_ramp_skips_le_chatelier_check": ["test_block_behavioural_ramp_le_chatelier_and_default_path"],
}


def compute_behavioural_ramp(
    sr_value: float | Band,
    lr_value: float | Band,
    horizon_years: int,
    *,
    ramp_weights: tuple[float, ...] | list[float] | None = None,
) -> list[float]:
    """Compute a length-`horizon_years` SR->LR path enforcing Le Chatelier (|sr| <= |lr|)."""
    raise NotImplementedError("Run 3a interface only — implemented in Run 3b")
