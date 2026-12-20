"""
Mechanism Template Interfaces, Contracts & Shared Governance Checks (Run 2b)
============================================================================
- Horizon (10 years) and discounting (OIA 3%/7%/10% real) are CORE conventions;
  templates CANNOT override them.
- Fixed evidence-grade rubric for sourced inputs >10% of headline variance:
    A = randomised trial or well-identified natural experiment
    B = structural or calibrated model
    C = administrative data, survey or descriptive
    D = grey literature or advocacy
  Flag only; never changes numbers.
"""

from __future__ import annotations

from dataclasses import dataclass

VALID_SOURCE_TYPES = {"sourced", "convention", "assumption", "derived"}

CORE_HORIZON_YEARS = 10
CORE_DISCOUNT_RATES = (0.03, 0.07, 0.10)  # OIA real 3% / 7% / 10%
CORE_MC_DRAWS = 400
CORE_MC_SEED = 20261220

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
    """Scale/identity replication check against a published range [pc_low_b, pc_high_b]."""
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


def validate_config_provenance(config: dict, *, _prefix: str = "") -> list[str]:
    """
    Verify every numeric value in a package/template config dict is wrapped in a
    get/convention/assumption/derived record with `provenance.kind` in VALID_SOURCE_TYPES.
    """
    errors: list[str] = []
    for k, v in config.items():
        path = f"{_prefix}.{k}" if _prefix else k
        if isinstance(v, bool) or v is None or isinstance(v, str):
            continue
        if isinstance(v, (int, float)):
            errors.append(f"Unwrapped numeric literal in config at '{path}': {v!r} (must use get/convention/assumption record)")
        elif isinstance(v, dict):
            prov = v.get("provenance")
            if isinstance(prov, dict) and prov.get("kind") in VALID_SOURCE_TYPES and "central" in v:
                continue
            errors.extend(validate_config_provenance(v, _prefix=path))
        elif isinstance(v, list):
            for idx, item in enumerate(v):
                if isinstance(item, (int, float)) and not isinstance(item, bool):
                    errors.append(f"Unwrapped numeric literal in config list at '{path}[{idx}]': {item!r}")
                elif isinstance(item, dict):
                    errors.extend(validate_config_provenance(item, _prefix=f"{path}[{idx}]"))
    return errors


def check_cross_template_output_closure(template_outputs: list[dict]) -> list[str]:
    """Verify each fiscal/economic flow ID is counted once across multiple templates."""
    seen: dict[str, str] = {}
    errors: list[str] = []
    for out in template_outputs:
        tid = str(out.get("template_id", "unknown"))
        for fid in out.get("flow_ids", []):
            if fid in seen:
                errors.append(
                    f"Cross-template output closure violated: flow_id '{fid}' counted in both '{seen[fid]}' and '{tid}'"
                )
            else:
                seen[fid] = tid
    return errors


def check_duplicate_provision_text(provisions: list[dict], *, min_chars: int = 40) -> list[str]:
    """Detect copy-pasted boilerplate prose repeated across distinct provisions."""
    seen: dict[str, str] = {}
    errors: list[str] = []
    for rec in provisions:
        prov_id = str(rec.get("provision", "unknown"))
        for k, v in rec.items():
            if k == "provision" or not isinstance(v, str):
                continue
            norm = " ".join(v.strip().lower().split())
            if len(norm) < min_chars:
                continue
            key = f"{k}:{norm}"
            if key in seen and seen[key] != prov_id:
                errors.append(
                    f"Duplicate boilerplate in field '{k}' across provisions '{seen[key]}' and '{prov_id}'"
                )
            else:
                seen[key] = prov_id
    return errors


def check_material_evidence_grades(payload: dict) -> list[str]:
    """
    Flag any sourced/derived input contributing >10% of headline variance that
    is missing an `evidence_grade` in {A, B, C, D} or `evidence_basis`.
    Flag only; never alters numbers.
    """
    flags: list[str] = []
    sourced = payload.get("inputs", {}).get("sourced", {})
    for row in payload.get("economic_impact", {}).get("uncertainty_by_input", []):
        if row.get("kind") in {"sourced", "sourced_range", "derived"} and float(row.get("variance_share_pct", 0.0)) > 10.0:
            name = row["input"]
            prov = sourced.get(name, {}).get("provenance", {})
            grade = prov.get("evidence_grade")
            basis = str(prov.get("evidence_basis") or "").strip()
            if grade not in EVIDENCE_GRADES or len(basis) < 10:
                flags.append(
                    f"Material sourced input '{name}' ({row['variance_share_pct']}% > 10% variance) "
                    f"missing valid evidence_grade in {sorted(EVIDENCE_GRADES)} or evidence_basis."
                )
    return flags
