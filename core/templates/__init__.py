"""Mechanism templates package (Run 2a-fix interfaces)."""

from .base import (
    CORE_DISCOUNT_RATES,
    CORE_HORIZON_YEARS,
    EVIDENCE_GRADES,
    REQUIRED_OUTPUT_KEYS,
    InputSpec,
    check_cross_template_output_closure,
    check_duplicate_provision_text,
    check_material_evidence_grades,
    check_package_regression,
    check_replication_within_range,
    validate_config_provenance,
)
from .entry_barrier import (
    INPUT_SPECS as ENTRY_BARRIER_INPUT_SPECS,
    MUTATION_SPECS as ENTRY_BARRIER_MUTATION_SPECS,
    MUTATION_TEST_MAP as ENTRY_BARRIER_MUTATION_TEST_MAP,
    run_entry_barrier,
)
from .spending_change import (
    INPUT_SPECS as SPENDING_CHANGE_INPUT_SPECS,
    MUTATION_SPECS as SPENDING_CHANGE_MUTATION_SPECS,
    MUTATION_TEST_MAP as SPENDING_CHANGE_MUTATION_TEST_MAP,
    compute_emtr_and_notches,
    compute_long_run_side_line,
    run_spending_change,
)

__all__ = [
    "CORE_HORIZON_YEARS",
    "CORE_DISCOUNT_RATES",
    "EVIDENCE_GRADES",
    "REQUIRED_OUTPUT_KEYS",
    "InputSpec",
    "check_replication_within_range",
    "check_package_regression",
    "validate_config_provenance",
    "check_cross_template_output_closure",
    "check_duplicate_provision_text",
    "check_material_evidence_grades",
    "ENTRY_BARRIER_INPUT_SPECS",
    "ENTRY_BARRIER_MUTATION_SPECS",
    "ENTRY_BARRIER_MUTATION_TEST_MAP",
    "run_entry_barrier",
    "SPENDING_CHANGE_INPUT_SPECS",
    "SPENDING_CHANGE_MUTATION_SPECS",
    "SPENDING_CHANGE_MUTATION_TEST_MAP",
    "run_spending_change",
    "compute_emtr_and_notches",
    "compute_long_run_side_line",
]
