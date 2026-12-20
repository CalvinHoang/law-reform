"""
Mechanism Template Interfaces & Contracts (Run 2a-fix — Interfaces Only)
========================================================================
Defines the strict input/output contract shared by all mechanism templates.
- Every template input declares: `name`, `unit`, `declared_source_type`,
  `band_required`, and `description`.
- Horizon (10 years) and discounting (OIA 3%/7%/10% real) are CORE conventions;
  templates CANNOT override them.
- Fixed evidence-grade rubric for sourced inputs >10% of headline variance:
    A = randomised trial or well-identified natural experiment
    B = structural or calibrated model
    C = administrative data, survey or descriptive
    D = grey literature or advocacy
  Flag only; never changes numbers.
- Template runtime functions raise NotImplementedError until Run 2b.
"""

from __future__ import annotations

from dataclasses import dataclass

VALID_SOURCE_TYPES = {"sourced", "convention", "assumption", "derived"}

CORE_HORIZON_YEARS = 10
CORE_DISCOUNT_RATES = (0.03, 0.07, 0.10)  # OIA real 3% / 7% / 10%

EVIDENCE_GRADES = {
    "A": "randomised trial or well-identified natural experiment",
    "B": "structural or calibrated model",
    "C": "administrative data, survey or descriptive",
    "D": "grey literature or advocacy",
}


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


def check_replication_within_range(
    direct_effect_b: float,
    pc_low_b: float,
    pc_high_b: float,
    *,
    tol: float = 0.30,
) -> list[str]:
    """
    Scale/identity replication check against a published range [pc_low_b, pc_high_b]:
    passes if `direct_effect_b` lies inside `[pc_low_b * (1 - tol), pc_high_b * (1 + tol)]`
    and within `±tol` of the published range midpoint.
    """
    errs: list[str] = []
    if direct_effect_b < pc_low_b * (1.0 - tol) or direct_effect_b > pc_high_b * (1.0 + tol):
        errs.append(
            f"Direct effect ${direct_effect_b:.3f}B outside PC range [${pc_low_b:.3f}B, ${pc_high_b:.3f}B] (±{tol*100:.0f}%)"
        )
    mid = (pc_low_b + pc_high_b) / 2.0
    if abs(direct_effect_b - mid) / mid > tol:
        errs.append(
            f"Direct effect ${direct_effect_b:.3f}B deviates >{tol*100:.0f}% from PC range midpoint ${mid:.3f}B"
        )
    return errs


def check_ndis_regression(
    actual_gni_b: float,
    actual_budget_b: float,
    ref_gni_b: float,
    ref_budget_b: float,
    *,
    tol: float = 0.005,
) -> list[str]:
    """Regression check for NDIS on `spending_change` without delivery costs (±0.5%)."""
    errs: list[str] = []
    if abs(actual_gni_b - ref_gni_b) / abs(ref_gni_b) > tol:
        errs.append(
            f"NDIS GNI regression failed: actual=${actual_gni_b:.3f}B vs ref=${ref_gni_b:.3f}B (tol={tol*100:.2f}%)"
        )
    if abs(actual_budget_b - ref_budget_b) / abs(ref_budget_b) > tol:
        errs.append(
            f"NDIS Budget regression failed: actual=${actual_budget_b:.3f}B vs ref=${ref_budget_b:.3f}B (tol={tol*100:.2f}%)"
        )
    return errs


def validate_config_provenance(config: dict) -> list[str]:
    """Run 2b: verify every numeric value in a package/template config carries get/convention/assumption provenance."""
    raise NotImplementedError("Run 2b implementation pending")


def check_cross_template_output_closure(template_outputs: list[dict]) -> list[str]:
    """Run 2b: verify each fiscal/economic flow is counted once across multiple templates."""
    raise NotImplementedError("Run 2b implementation pending")


def check_duplicate_provision_text(provisions: list[dict], *, min_chars: int = 40) -> list[str]:
    """Run 2b: detect copy-pasted boilerplate prose repeated across distinct provisions."""
    raise NotImplementedError("Run 2b implementation pending")


def check_material_evidence_grades(payload: dict) -> list[str]:
    """
    Run 2b: flag any sourced/derived input contributing >10% of headline variance
    that is missing an `evidence_grade` in {A, B, C, D} or `evidence_basis`.
    Flag only; never alters numbers.
    """
    raise NotImplementedError("Run 2b implementation pending")
