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

from core.blocks import check_non_negative, check_share_unit
from core.blocks import InputSpec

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
    base_mtr = check_share_unit(float(means_test_schedule["base_income_tax_mtr"]), "base_income_tax_mtr")
    taper_rate = check_share_unit(float(means_test_schedule["taper_rate"]), "taper_rate")
    taper_start = check_non_negative(float(means_test_schedule["taper_start_aud"]), "taper_start_aud")
    taper_end = check_non_negative(float(means_test_schedule.get("taper_end_aud", taper_start + 1.0)), "taper_end_aud")
    notches = means_test_schedule.get("cliff_notches", [])
    has_spending = "support_spending_aud" in means_test_schedule and means_test_schedule["support_spending_aud"] is not None

    if has_spending:
        spending = check_non_negative(float(means_test_schedule["support_spending_aud"]), "support_spending_aud")
        band_width = taper_end - taper_start
        taper_cap = means_test_schedule.get("taper_band_cap_aud")
        end_copay = taper_rate * spending
        if taper_cap is not None and end_copay > float(taper_cap):
            end_copay = float(taper_cap)
        extra_mtr = (end_copay / band_width) if band_width > 0.0 else 0.0
        max_emtr = base_mtr + extra_mtr

        notch_incomes: list[float] = []
        notch_drops: list[float] = []
        for n in notches:
            if "prev_rate" in n and "new_rate" in n:
                prev_c = check_share_unit(float(n["prev_rate"]), "prev_rate") * spending
                if n.get("prev_cap_aud") is not None and prev_c > float(n["prev_cap_aud"]):
                    prev_c = float(n["prev_cap_aud"])
                new_c = check_share_unit(float(n["new_rate"]), "new_rate") * spending
                if n.get("new_cap_aud") is not None and new_c > float(n["new_cap_aud"]):
                    new_c = float(n["new_cap_aud"])
                drop = new_c - prev_c
            else:
                drop = float(n.get("benefit_drop_aud", 0.0))
            if drop > 0.0:
                notch_incomes.append(float(n["income_aud"]))
                notch_drops.append(round(drop, 2))
        max_drop = max(notch_drops, default=0.0)
        return {
            "base_income_tax_mtr": base_mtr,
            "support_spending_aud": round(spending, 2),
            "taper_band_aud": [taper_start, taper_end],
            "extra_emtr_from_taper": round(extra_mtr, 6),
            "max_continuous_emtr": round(max_emtr, 6),
            "notch_incomes_aud": notch_incomes,
            "notch_drops_aud": notch_drops,
            "max_notch_drop_aud": max_drop,
        }

    max_emtr = base_mtr + taper_rate if taper_end > taper_start else base_mtr
    notch_incomes = [float(n["income_aud"]) for n in notches if float(n.get("benefit_drop_aud", 0.0)) > 0.0]
    max_drop = max((float(n.get("benefit_drop_aud", 0.0)) for n in notches), default=0.0)
    out = {
        "base_income_tax_mtr": base_mtr,
        "taper_band_aud": [taper_start, taper_end],
        "max_continuous_emtr": max_emtr,
        "notch_incomes_aud": notch_incomes,
        "max_notch_drop_aud": max_drop,
    }
    if "annual_payment_aud" in means_test_schedule and means_test_schedule["annual_payment_aud"] is not None:
        ann_pay = check_non_negative(float(means_test_schedule["annual_payment_aud"]), "annual_payment_aud")
        if taper_rate > 0.0:
            cutoff = taper_start + (ann_pay / taper_rate)
            out["implied_income_cutoff_aud"] = cutoff
            if "taper_end_aud" not in means_test_schedule:
                out["taper_band_aud"] = [taper_start, cutoff]
    return out
