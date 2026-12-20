"""Mechanism templates package (Run 2a interfaces)."""

from .base import (
    CORE_DISCOUNT_RATES,
    CORE_HORIZON_YEARS,
    REQUIRED_OUTPUT_KEYS,
    InputSpec,
    check_cross_template_output_closure,
    check_duplicate_provision_text,
    validate_config_provenance,
)
from .entry_barrier import (
    INPUT_SPECS as ENTRY_BARRIER_INPUT_SPECS,
    MUTATION_SPECS as ENTRY_BARRIER_MUTATION_SPECS,
    run_entry_barrier,
)
from .spending_change import (
    INPUT_SPECS as SPENDING_CHANGE_INPUT_SPECS,
    MUTATION_SPECS as SPENDING_CHANGE_MUTATION_SPECS,
    compute_emtr_and_notches,
    run_spending_change,
)

__all__ = [
    "CORE_HORIZON_YEARS",
    "CORE_DISCOUNT_RATES",
    "REQUIRED_OUTPUT_KEYS",
    "InputSpec",
    "validate_config_provenance",
    "check_cross_template_output_closure",
    "check_duplicate_provision_text",
    "ENTRY_BARRIER_INPUT_SPECS",
    "ENTRY_BARRIER_MUTATION_SPECS",
    "run_entry_barrier",
    "SPENDING_CHANGE_INPUT_SPECS",
    "SPENDING_CHANGE_MUTATION_SPECS",
    "run_spending_change",
    "compute_emtr_and_notches",
]
