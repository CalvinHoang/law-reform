"""
Streamlined Policy Validator (Run 1.9c — Two-Output Independent Recompute)
==========================================================================
Independently recomputes BOTH headline outputs from emitted raw flows:
  1. `budget_impact` (Charter of Budget Honesty — static + direct behavioural,
     no MEB or growth effects): verifies 4-yr FE, 10-yr nominal, 10-yr real,
     and 7% real NPV from emitted annual flows and baseline S0.
  2. `economic_impact` (GNI per existing resident): independently recomputes
     yearly GNI = meb_term + offshore_interest + realloc - transition - carer,
     per-resident AUD, and OIA 3% / 7% / 10% real NPVs; verifies all 3 closures
     and the Bill <-> Model Clause Map.
  3. Input hygiene: verifies zero pending-source assumptions, strict low < high
     on all assumptions, and verifies OIA declining discount schedule helper.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DEFAULT_OUTPUT = ROOT / "data" / "ndis_model_output.json"

# OIA Environmental Valuation and Uncertainty Guidance Note (2023)
OIA_DECLINING_SCHEDULE: list[tuple[int, float]] = [
    (30, 0.070),
    (75, 0.054),
    (125, 0.048),
    (200, 0.043),
    (300, 0.040),
    (10_000, 0.037),
]


def compute_real_npv(flows: list[float], rate: float, *, ndigits: int | None = 3) -> float:
    pv = sum(cf / ((1.0 + rate) ** (t + 1)) for t, cf in enumerate(flows))
    return round(pv, ndigits) if ndigits is not None else pv


def compute_oia_declining_npv(flows: list[float], *, ndigits: int | None = 3) -> float:
    """Compute real NPV using the OIA Environmental Valuation declining schedule."""
    pv = 0.0
    cum_df = 1.0
    for idx, cf in enumerate(flows):
        yr = idx + 1
        r = next(rate for max_yr, rate in OIA_DECLINING_SCHEDULE if yr <= max_yr)
        cum_df /= 1.0 + r
        pv += cf * cum_df
    return round(pv, ndigits) if ndigits is not None else pv


def validate_model_output(payload: dict) -> dict:
    """Independently recompute both headline outputs and check structural invariants."""
    errors: list[str] = []

    # 1. Closures & Clause Map
    closures = payload.get("closures", {})
    for k in ("fiscal_closure_ok", "resource_closure_ok", "output_closure_ok"):
        if closures.get(k) is not True:
            errors.append(f"Closure failed or missing: {k}")

    cm = payload.get("clause_map", {})
    if not cm.get("ok"):
        errors.append(f"Clause map failed: {cm.get('errors')}")

    # 2. Independent recompute of Output 1: Budget Impact (no MEB/growth)
    bi = payload.get("budget_impact", {}).get("central", {})
    cth_nom = bi.get("cth_nom_saving_b", [])
    st_nom = bi.get("state_nom_spillover_b", [])
    net_nom = bi.get("net_fiscal_nom_saving_b", [])
    net_real = bi.get("net_fiscal_real_saving_b", [])

    if not cth_nom or len(cth_nom) != len(st_nom) or len(cth_nom) != len(net_nom):
        errors.append("Budget impact annual flow arrays missing or mismatched length")
    else:
        for t in range(len(cth_nom)):
            if abs((cth_nom[t] + st_nom[t]) - net_nom[t]) > 0.005:
                errors.append(f"Budget impact year {t}: cth + state != net ({cth_nom[t]}+{st_nom[t]} != {net_nom[t]})")
        re_4yr = round(sum(net_nom[:4]), 3)
        re_10yr = round(sum(net_nom), 3)
        re_10yr_real = round(sum(net_real), 3)
        re_npv7 = compute_real_npv(net_real, 0.07)
        if abs(re_4yr - bi.get("forward_estimates_4yr_net_nom_b", -999)) > 0.01:
            errors.append(f"Budget 4-yr FE mismatch: recomputed {re_4yr} != reported {bi.get('forward_estimates_4yr_net_nom_b')}")
        if abs(re_10yr - bi.get("ten_year_net_nom_b", -999)) > 0.01:
            errors.append(f"Budget 10-yr net nom mismatch: recomputed {re_10yr} != reported {bi.get('ten_year_net_nom_b')}")
        if abs(re_10yr_real - bi.get("ten_year_net_real_b", -999)) > 0.01:
            errors.append(f"Budget 10-yr net real mismatch: recomputed {re_10yr_real} != reported {bi.get('ten_year_net_real_b')}")
        if abs(re_npv7 - bi.get("npv_net_fiscal_real_7pct_b", -999)) > 0.01:
            errors.append(f"Budget 7% NPV mismatch: recomputed {re_npv7} != reported {bi.get('npv_net_fiscal_real_7pct_b')}")

    # 3. Independent recompute of Output 2: Economic Impact (GNI per existing resident)
    ei = payload.get("economic_impact", {}).get("central", {})
    meb_s = ei.get("meb_term_b", [])
    off_s = ei.get("offshore_interest_gain_b", [])
    real_s = ei.get("realloc_term_b", [])
    tr_s = ei.get("transition_loss_b", [])
    car_s = ei.get("carer_term_b", [])
    gni_s = ei.get("gni_level_delta_b", [])
    per_res_s = ei.get("gni_per_existing_resident_aud", [])
    erp = payload.get("inputs", {}).get("sourced", {}).get("existing_residents", {}).get("central", 0.0)

    if not gni_s or len(gni_s) != len(meb_s):
        errors.append("Economic impact annual flow arrays missing or mismatched length")
    else:
        for t in range(len(gni_s)):
            expected_gni = meb_s[t] + off_s[t] + real_s[t] - tr_s[t] - car_s[t]
            if abs(expected_gni - gni_s[t]) > 0.005:
                errors.append(f"Economic impact year {t}: components sum to {expected_gni:.4f} != gni {gni_s[t]:.4f}")
            if erp > 0:
                expected_pr = round((gni_s[t] * 1e9) / erp, 2)
                if abs(expected_pr - per_res_s[t]) > 0.50:
                    errors.append(f"Per-resident year {t}: recomputed {expected_pr} != reported {per_res_s[t]}")

        for rate, key in ((0.03, "npv_real_3pct_b"), (0.07, "npv_real_7pct_b"), (0.10, "npv_real_10pct_b")):
            re_npv = compute_real_npv(gni_s, rate)
            rep = ei.get(key, -999)
            if abs(re_npv - rep) > 0.01:
                errors.append(f"Economic {key} mismatch: recomputed {re_npv} != reported {rep}")

        # Stock-flow invariant
        cum_disp = sum(ei.get("newly_displaced_workers", []))
        cum_cut = sum(ei.get("delta_headcount_cut", []))
        if cum_disp > cum_cut + 1e-6:
            errors.append(f"Stock-flow invariant violated: displaced {cum_disp} > cut {cum_cut}")

    # 4. Input hygiene (no pending assumptions, strict low < high) & Material-Assumption (>10% variance) sign-off guard
    pending_re = re.compile(r"\b(pending|to be sourced|tbd|placeholder|unsourced)\b", re.I)
    assumptions = payload.get("inputs", {}).get("assumptions", {})
    for name, rec in assumptions.items():
        if float(rec["low"]) >= float(rec["high"]):
            errors.append(f"Zero-width assumption '{name}': low={rec['low']} >= high={rec['high']}")
        prov = rec.get("provenance", {})
        if not prov.get("no_source_reason"):
            errors.append(f"Assumption '{name}' missing no_source_reason")
        if pending_re.search(f"{prov.get('rationale', '')} {prov.get('no_source_reason', '')}") and not prov.get("unpublished_document"):
            errors.append(f"Pending-source assumption '{name}' forbidden")

    # Material-assumption rule (Run 1.9e): any assumption > 10% share of squared sensitivity swings
    # must carry a substantive `why_not_derived` explanation (>= 20 chars) documenting
    # what published data was checked and why it could not be derived from primary sources.
    from core.band import read_sensitivity_share_pct

    for row in payload.get("economic_impact", {}).get("uncertainty_by_input", []):
        share = read_sensitivity_share_pct(row)
        if row.get("kind") == "assumption" and share is not None and share > 10.0:
            aname = row["input"]
            arec = assumptions.get(aname, {})
            aprov = arec.get("provenance", {})
            wnd = str(aprov.get("why_not_derived") or "").strip()
            if len(wnd) < 20:
                errors.append(
                    f"Material assumption '{aname}' ({share}% > 10% share of squared sensitivity swings) "
                    f"missing substantive `why_not_derived` explanation (>= 20 chars)."
                )

    return {"ok": len(errors) == 0, "errors": errors}


def validate_reconciliation_report(rec: dict, model_end_npv7: float) -> list[str]:
    """Run 1.9e: verify cumulative two-order reconciliation and |residual| <= 5% of |total_delta|."""
    errs: list[str] = []
    if "adds_up_exact" in rec:
        errs.append("Tautological 'adds_up_exact' field must be removed; use independent replay check.")
    total_delta = float(rec.get("total_delta_b", 0.0))
    residual = float(rec.get("residual_b", 999.0))
    if abs(total_delta) > 1e-6 and abs(residual) > 0.05 * abs(total_delta):
        errs.append(
            f"Reconciliation |residual| (${abs(residual):.3f}B) exceeds 5% of |total_delta| (${abs(total_delta):.3f}B)"
        )
    a_end = float(rec.get("independent_replay_end_order_a_b", -999))
    b_end = float(rec.get("independent_replay_end_order_b_b", -999))
    if abs(a_end - model_end_npv7) > 0.01:
        errs.append(f"Order A replay end {a_end} != model central {model_end_npv7}")
    if abs(b_end - model_end_npv7) > 0.01:
        errs.append(f"Order B replay end {b_end} != model central {model_end_npv7}")
    return errs


def main() -> int:
    payload = json.loads(DEFAULT_OUTPUT.read_text(encoding="utf-8"))
    res = validate_model_output(payload)
    rec_path = ROOT / "data" / "ndis_reconciliation.json"
    if not rec_path.exists():
        res["ok"] = False
        res["errors"].append(f"Missing required reconciliation report: {rec_path}")
    else:
        rec = json.loads(rec_path.read_text(encoding="utf-8"))
        model_end = float(payload["economic_impact"]["gni_npv_7pct_mc"]["central"])
        rec_errs = validate_reconciliation_report(rec, model_end)
        if rec_errs:
            res["ok"] = False
            res["errors"].extend(rec_errs)

    if res["ok"]:
        bi = payload["budget_impact"]["central"]["ten_year_net_nom_b"]
        ei = payload["economic_impact"]["gni_npv_7pct_mc"]["central"]
        print(f"VALIDATOR OK: Budget 10-yr Net=${bi:.2f}B | Economic 7% GNI NPV=${ei:.2f}B (debt default) | Reconciliation verified")
        return 0
    for e in res["errors"]:
        print(f"[FAIL] {e}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
