"""
Mechanism Template Interfaces & Contracts (Run 2a — Interfaces Only)
====================================================================
Defines the strict input/output contract shared by all mechanism templates.
- Every template input declares: `name`, `unit`, `declared_source_type`,
  `band_required`, and `description`.
- Horizon (10 years) and discounting (OIA 3%/7%/10% real) are CORE conventions;
  templates CANNOT override them.
- No implementation in Run 2a; all runtime functions raise NotImplementedError
  until Run 2b after Calvin approves and freezes the Run 2a tests.
"""

from __future__ import annotations

from dataclasses import dataclass

VALID_SOURCE_TYPES = {"sourced", "convention", "assumption", "derived"}

CORE_HORIZON_YEARS = 10
CORE_DISCOUNT_RATES = (0.03, 0.07, 0.10)  # OIA real 3% / 7% / 10%


@dataclass(frozen=True)
class InputSpec:
    name: str
    unit: str
    declared_source_type: str  # "sourced" | "convention" | "assumption" | "derived"
    band_required: bool
    description: str

    def __post_init__(self) -> None:
        if self.declared_source_type not in VALID_SOURCE_TYPES:
            raise ValueError(
                f"Invalid declared_source_type {self.declared_source_type!r} for {self.name}"
            )


REQUIRED_OUTPUT_KEYS = (
    "template_id",
    "horizon_years",
    "discount_rates",
    "budget_impact",
    "economic_impact",
    "per_clause",
    "micro_diagnostics",
    "closures",
)


def validate_config_provenance(config: dict) -> list[str]:
    """Run 2b: verify every numeric value in a package/template config carries get/convention/assumption provenance."""
    raise NotImplementedError("Run 2b implementation pending")


def check_cross_template_output_closure(template_outputs: list[dict]) -> list[str]:
    """Run 2b: verify each fiscal/economic flow is counted once across multiple templates."""
    raise NotImplementedError("Run 2b implementation pending")


def check_duplicate_provision_text(provisions: list[dict], *, min_chars: int = 40) -> list[str]:
    """Run 2b: detect copy-pasted boilerplate prose repeated across distinct provisions."""
    raise NotImplementedError("Run 2b implementation pending")
