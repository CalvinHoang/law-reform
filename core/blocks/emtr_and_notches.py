"""
Block: `emtr_and_notches` (`core/blocks/emtr_and_notches.py`)
=============================================================
Equations:
    Direct income-taper mode (`support_spending_aud` omitted):
        max_continuous_emtr = base_income_tax_mtr + taper_rate
    Co-payment-on-spending mode (`support_spending_aud` supplied):
        extra_mtr = min(taper_rate * S, taper_band_cap_aud) / (taper_end_aud - taper_start_aud)
        max_continuous_emtr = base_income_tax_mtr + extra_mtr
        notch_drop = min(new_rate * S, new_cap_aud) - min(prev_rate * S, prev_cap_aud)

Theory reference:
    `.agents/skills/legislative-fiscal-reform/references/theory_reference.md`
    — "Public finance" (C1: effective marginal tax rates and discrete notches).
"""

from __future__ import annotations

from core.templates.base import InputSpec

BLOCK_ID = "emtr_and_notches"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("base_income_tax_mtr", "rate", "sourced", False, "Baseline marginal income tax + Medicare levy rate in [0, 1]."),
    InputSpec("taper_start_aud", "AUD", "sourced", False, "Income threshold where taper begins (>= 0)."),
    InputSpec("taper_end_aud", "AUD", "sourced", False, "Income threshold where taper ends (>= taper_start_aud)."),
    InputSpec("taper_rate", "rate", "sourced", False, "Withdrawal rate per dollar of income or co-payment share in [0, 1]."),
    InputSpec("support_spending_aud", "AUD", "sourced", False, "Optional annual support spending S for co-payment-on-spending schedules."),
)

MUTATION_SPECS: tuple[str, ...] = (
    "emtr_adds_copay_share_directly_to_mtr",
    "emtr_uses_cap_diff_instead_of_spending_notch",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "emtr_adds_copay_share_directly_to_mtr": ["test_block_emtr_and_notches_direct_and_copayment_modes"],
    "emtr_uses_cap_diff_instead_of_spending_notch": ["test_block_emtr_and_notches_direct_and_copayment_modes"],
}


def compute_emtr_and_notches(means_test_schedule: dict) -> dict:
    """Compute EMTRs and discrete notches for any income-taper or co-payment-on-spending schedule."""
    raise NotImplementedError("Run 3a interface only — implemented in Run 3b")
