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
    from core.band import midpoint, relative_drift, scale_raw

    errs: list[str] = []
    lo_bound = scale_raw(pc_low_b, 1.0 - tol)
    hi_bound = scale_raw(pc_high_b, 1.0 + tol)
    tol_pct = scale_raw(tol, 100.0)
    if direct_effect_b < lo_bound or direct_effect_b > hi_bound:
        errs.append(
            f"Direct effect ${direct_effect_b:.3f}B outside PC range [${pc_low_b:.3f}B, ${pc_high_b:.3f}B] (±{tol_pct:.0f}%)"
        )
    mid = midpoint(pc_low_b, pc_high_b)
    if relative_drift(mid, direct_effect_b) > tol:
        errs.append(
            f"Direct effect ${direct_effect_b:.3f}B deviates >{tol_pct:.0f}% from PC range midpoint ${mid:.3f}B"
        )
    return errs


def check_package_regression(
    actual_gni_b: float,
    actual_budget_b: float,
    ref_gni_b: float,
    ref_budget_b: float,
    *,
    tol: float = 0.005,
) -> list[str]:
    """Regression check for a reference package on `spending_change` without delivery costs (±0.5%)."""
    from core.band import relative_drift, scale_raw

    errs: list[str] = []
    tol_pct = scale_raw(tol, 100.0)
    if relative_drift(ref_gni_b, actual_gni_b) > tol:
        errs.append(
            f"Package GNI regression failed: actual=${actual_gni_b:.3f}B vs ref=${ref_gni_b:.3f}B (tol={tol_pct:.2f}%)"
        )
    if relative_drift(ref_budget_b, actual_budget_b) > tol:
        errs.append(
            f"Package Budget regression failed: actual=${actual_budget_b:.3f}B vs ref=${ref_budget_b:.3f}B (tol={tol_pct:.2f}%)"
        )
    return errs


check_ndis_regression = check_package_regression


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
    Flag any sourced/derived input contributing >10% share of squared sensitivity swings
    that is missing an `evidence_grade` in {A, B, C, D} or `evidence_basis`.
    Flag only; never alters numbers. Reads `normalised_squared_sensitivity_share_pct`
    with legacy fallback to `variance_share_pct`; skips rows where unavailable.
    """
    from core.blocks.monte_carlo import read_sensitivity_share_pct

    flags: list[str] = []
    sourced = payload.get("inputs", {}).get("sourced", {})
    for row in payload.get("economic_impact", {}).get("uncertainty_by_input", []):
        share = read_sensitivity_share_pct(row)
        if row.get("kind") in {"sourced", "sourced_range", "derived"} and share is not None and share > 10.0:
            name = row["input"]
            prov = sourced.get(name, {}).get("provenance", {})
            grade = prov.get("evidence_grade")
            basis = str(prov.get("evidence_basis") or "").strip()
            if grade not in EVIDENCE_GRADES or len(basis) < 10:
                flags.append(
                    f"Material sourced input '{name}' ({share}% > 10% share of squared sensitivity swings) "
                    f"missing valid evidence_grade in {sorted(EVIDENCE_GRADES)} or evidence_basis."
                )
    return flags


def check_entry_barrier_closures(config: dict, result: dict, *, tol: float = 1e-6) -> dict[str, bool]:
    """
    Independent closure verification for `entry_barrier` outputs against primitive
    `config` inputs (never reuses template intermediates; seeded output corruptions fail).
    """
    from core.blocks.behavioural_ramp import compute_behavioural_ramp
    from core.blocks.discount import compute_present_value
    from core.blocks.harberger_dwl import compute_fiscal_meb_cost, compute_harberger_dwl
    from core.blocks.rationing_cost import compute_rationing_cost
    from core.blocks.rent_split import compute_rent_split

    def _v(x) -> float:
        return float(x["central"]) if isinstance(x, dict) and "central" in x else float(x)

    market_b = _v(config["affected_market_size_b"])
    wedge = _v(config["price_wedge_pct"])
    e_sr = _v(config["demand_elasticity_sr"])
    e_lr = _v(config["demand_elasticity_lr"])
    rent_share = _v(config["rent_share_of_wedge"])
    rent_dissip = _v(config["rent_dissipation_share"])
    cap_gap = _v(config.get("binding_price_cap_gap_pct", 0.0))
    rationing_share = _v(config.get("rationing_cost_share", 0.0))
    direct_budget_cost_b = _v(config.get("direct_budget_cost_b", 0.0))
    meb_rate = _v(config["meb_rate"]) if "meb_rate" in config else 0.0

    horizon = CORE_HORIZON_YEARS
    _, r_cen, _ = CORE_DISCOUNT_RATES

    # 1. Fiscal closure: emitted Budget series & 10-yr total match primitive direct fiscal cost
    bud = result.get("budget_impact", {}).get("central", {})
    bud_series = bud.get("net_fiscal_nom_saving_b", [])
    bud_total = float(bud.get("ten_year_net_nom_b", float("nan")))
    expected_bud_total = sum(-direct_budget_cost_b for _ in range(horizon))
    fiscal_ok = (
        len(bud_series) == horizon
        and abs(sum(bud_series) - bud_total) <= tol
        and abs(bud_total - expected_bud_total) <= tol
    )

    # 2. Resource closure: wedge rectangle partitions exhaustively into resource saving + dissipated + undissipated rent
    md = result.get("micro_diagnostics", {})
    rs = compute_rent_split(wedge, market_b, rent_share, rent_dissip)
    gross_drop = rs["gross_wedge_value"]
    emitted_parts = (
        float(md.get("resource_saving_b", float("nan")))
        + float(md.get("dissipated_rent_gain_b", float("nan")))
        + float(md.get("undissipated_rent_transfer_b", float("nan")))
    )
    resource_ok = abs(emitted_parts - gross_drop) <= tol

    # 3. Output closure: independent recomputation of yearly GNI & 7% NPV from primitive config via core.blocks
    rat_dwl = compute_rationing_cost(cap_gap, market_b, rationing_share)
    fisc_gni = -compute_fiscal_meb_cost(direct_budget_cost_b, meb_rate)
    e_path = compute_behavioural_ramp(e_sr, e_lr, horizon)
    indep_gni: list[float] = [
        rs["resource_saving"]
        + compute_harberger_dwl(e_t, wedge, market_b)
        + rs["dissipated_rent_gain"]
        - rat_dwl
        + fisc_gni
        for e_t in e_path
    ]
    indep_npv7 = compute_present_value(indep_gni, rate=r_cen)

    econ = result.get("economic_impact", {}).get("central", {})
    emitted_gni = econ.get("gni_level_delta_b", [])
    emitted_npv7 = float(econ.get("npv_real_7pct_b", float("nan")))
    output_ok = (
        len(emitted_gni) == horizon
        and all(abs(emitted_gni[t] - indep_gni[t]) <= tol for t in range(horizon))
        and abs(emitted_npv7 - indep_npv7) <= tol
    )

    return {
        "fiscal_closure_ok": fiscal_ok,
        "resource_closure_ok": resource_ok,
        "output_closure_ok": output_ok,
    }
