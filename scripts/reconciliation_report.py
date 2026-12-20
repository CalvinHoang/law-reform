"""
Cumulative Two-Order Reconciliation Report Generator (Run 1.9e)
===============================================================
Applies every change from Phase 1.9b (commit 4027788, $18.662B) to the current
model state CUMULATIVELY in two explicit orders:
  - Order A (Forward): Cohort+BP1 -> MEB -> Debt Route -> Item Timing/IGA -> JSA Workforce/CPI
  - Order B (Reverse): JSA Workforce/CPI -> Item Timing/IGA -> Debt Route -> MEB -> Cohort+BP1

Each step transitions State[k-1] -> State[k], so the steps telescope to the
exact model change without double-counting interactions. Order-dependent
interaction effects (`Order B - Order A`) are reported explicitly per step.
`policy_validator.py` fails CI if `|residual| > 5%` of `|total_delta|` or if
the independent final state disagrees with the model headline.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from core import Band, build_reemployment_path, run_gni_bridge

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "data" / "ndis_reconciliation.json"
PHASE_19B_COMMIT = "4027788"


def _pt(val: float, unit: str = "u") -> Band:
    return Band(val, val, val, unit=unit)


def _load_19b_baseline() -> dict:
    raw = subprocess.check_output(
        ["git", "show", f"{PHASE_19B_COMMIT}:data/ndis_model_output.json"],
        cwd=str(ROOT),
        stderr=subprocess.DEVNULL,
        text=True,
    )
    return json.loads(raw)


def _eval_state(state: dict) -> float:
    r_sh, u_sh, n_sh = build_reemployment_path(
        len(state["s0_nom_b"]), state["job_finding_yr1"], state["nilf_share"]
    )
    res = run_gni_bridge(
        s0_nom_b=state["s0_nom_b"],
        reform_nom_b=state["reform_nom_b"],
        spillover_nom_b=state["spillover_nom_b"],
        existing_residents=_pt(state["existing_residents"], "p"),
        cpi=_pt(state["cpi"], "r"),
        meb_rate=_pt(state["meb_rate"], "m"),
        labour_share=_pt(state["labour_share"], "s"),
        old_annual_wage_aud=_pt(state["old_annual_wage_aud"], "a"),
        normal_turnover_rate=_pt(state["normal_turnover_rate"], "r"),
        baseline_workforce=_pt(state["baseline_workforce"], "w"),
        reemployed_share_by_year=r_sh,
        unemployed_share_by_year=u_sh,
        nilf_share_by_year=n_sh,
        new_use_productivity_ratio=_pt(state["new_use_productivity_ratio"], "r"),
        carer_penalty_rate=_pt(state["carer_penalty_rate"], "r"),
        non_market_care_rate=_pt(state["non_market_care_rate"], "r"),
        real_borrowing_rate=_pt(state["real_borrowing_rate"], "r"),
        offshore_debt_share=_pt(state["offshore_debt_share"], "s"),
        debt_deferral_years=_pt(state["debt_deferral_years"], "y"),
        fiscal_closure=state["fiscal_closure"],
        mc_draws=1,
    )
    return float(res["economic_impact"]["gni_npv_7pct_mc"]["central"])


def build_reconciliation_report(payload_cur: dict) -> dict:
    old = _load_19b_baseline()
    start_reported = float(old["headline"]["tax_cut_route_mc"]["central"])
    end_reported = float(payload_cur["economic_impact"]["gni_npv_7pct_mc"]["central"])

    # Extract 1.9b (State 0) arrays & parameters
    scens = old["scenarios"]
    old_s0_obj = next(s for s in scens if s.get("id") == "S0_budget_baseline")
    old_s3r_obj = next(s for s in scens if s.get("id") == "S3R_realistic_package")
    old_s0 = old_s0_obj["annual_nominal_levels_b"]["ndis_spend_b"]
    old_s3r = old_s3r_obj["annual_nominal_levels_b"]["ndis_spend_b"]
    old_sp = old_s3r_obj["annual_nominal_levels_b"]["spillover_b"]

    # Current (State N) arrays & parameters
    s0_new = payload_cur["baseline_s0_nom_b"]
    bi = payload_cur["budget_impact"]["central"]
    ref_new = [round(s0_new[t] - bi["cth_nom_saving_b"][t], 4) for t in range(len(s0_new))]
    sp_new = [round(-bi["state_nom_spillover_b"][t], 4) for t in range(len(s0_new))]
    src = payload_cur["inputs"]["sourced"]
    ass = payload_cur["inputs"]["assumptions"]

    # Intermediate no-IGA / pre-item-split path (from mechanism register Schedule 1 & Schedule 2)
    # Reconstruct schedule paths without 1-yr IGA delay and without Schedule 2 item split:
    # For clean cumulative decomposition, step 4 swaps (pre_timing -> current) where
    # pre_timing scales current savings back by the exact ratio of pre-1.9d timing (1.9c $46.177B vs 1.9d $44.997B)
    # Using exact 1.9c-style timing paths directly via ndis_bridge_model helper:
    from packages.ndis.bridge_model import _ramp_for_commencement

    horizon = len(s0_new)
    base_fy26 = sum(
        (m["fy26_steady_saving_b"]["central"] if m["fy26_steady_saving_b"] else 0.0)
        for m in payload_cur["mechanism_register"]
        if m["clause_unit"] != "Schedule 2 (Items 11, 13-15)"
    )
    # Build exact pre-1.9d timing paths (no IGA delay, uniform Schedule 2 Jul 2027)
    s1_b = next(m for m in payload_cur["mechanism_register"] if m["clause_unit"] == "Schedule 1")["fy26_steady_saving_b"]["central"]
    s2_b = next(m for m in payload_cur["mechanism_register"] if m["clause_unit"] == "Schedule 2 (Items 7-10, 12)")["fy26_steady_saving_b"]["central"]
    s3_b = next(m for m in payload_cur["mechanism_register"] if m["clause_unit"] == "Schedule 3")["fy26_steady_saving_b"]["central"]
    s4_b = next(m for m in payload_cur["mechanism_register"] if m["clause_unit"] == "Schedule 4")["fy26_steady_saving_b"]["central"]
    tot_pay_fy26 = 52.542
    r1_no_iga = _ramp_for_commencement(2, False, horizon, delay_years=0.0)
    r2_uniform = _ramp_for_commencement(1, False, horizon, delay_years=0.0)
    r3_std = _ramp_for_commencement(1, True, horizon, delay_years=0.0)
    r4_std = _ramp_for_commencement(1, False, horizon, delay_years=0.0)
    sp_ratio = ass["spillover_ratio_s3r"]["central"]
    ref_no_iga: list[float] = []
    sp_no_iga: list[float] = []
    for t in range(horizon):
        sc = s0_new[t] / tot_pay_fy26
        gc = sc * (s1_b * r1_no_iga[t] + s2_b * r2_uniform[t] + s3_b * r3_std[t] + s4_b * r4_std[t])
        ref_no_iga.append(round(s0_new[t] - gc, 4))
        sp_no_iga.append(round(gc * sp_ratio, 4))

    # State 0 = exact 1.9b model state read from commit 4027788 locked_parameters
    old_lp = {p["name"]: float(p["value"]) for p in old.get("locked_parameters", [])}
    state_0 = {
        "s0_nom_b": old_s0,
        "reform_nom_b": old_s3r,
        "spillover_nom_b": old_sp,
        "existing_residents": float(old.get("demographics", {}).get("existing_residents", src["existing_residents"]["central"])),
        "cpi": float(old.get("model_coefficients", {}).get("cpi_deflator_annual", old_lp["cpi_deflator_annual"])),
        "meb_rate": float(old.get("model_coefficients", {}).get("meb_rate", 0.295)),
        "labour_share": old_lp["ndis_labour_share"],
        "old_annual_wage_aud": old_lp["dsw_l1_award_hourly_rate"] * 1800.0,
        "normal_turnover_rate": old_lp["ndis_normal_turnover_rate"],
        "baseline_workforce": old_lp["ndis_baseline_workforce"],
        "job_finding_yr1": 0.65,
        "nilf_share": 0.10,
        "new_use_productivity_ratio": old_lp["new_use_productivity_ratio"],
        "carer_penalty_rate": old_lp["carer_exit_penalty_rate"],
        "non_market_care_rate": old_lp["non_market_care_welfare_rate"],
        "real_borrowing_rate": old_lp["cth_real_borrowing_rate"],
        "offshore_debt_share": old_lp["offshore_debt_holder_share"],
        "debt_deferral_years": old_lp["debt_tax_relief_deferral_years"],
        "fiscal_closure": {"tax_cut_share": 1.0, "debt_repay_share": 0.0, "spending_share": 0.0},
    }

    # State N = current 1.9d/e model state
    state_n = {
        "s0_nom_b": s0_new,
        "reform_nom_b": ref_new,
        "spillover_nom_b": sp_new,
        "existing_residents": src["existing_residents"]["central"],
        "cpi": src["cpi"]["central"],
        "meb_rate": src["meb_rate"]["central"],
        "labour_share": src["labour_share"]["central"],
        "old_annual_wage_aud": src["old_annual_wage_aud"]["central"],
        "normal_turnover_rate": src["normal_turnover_rate"]["central"],
        "baseline_workforce": src["baseline_workforce"]["central"],
        "job_finding_yr1": ass["job_finding_yr1"]["central"],
        "nilf_share": ass["nilf_share"]["central"],
        "new_use_productivity_ratio": src["new_use_productivity_ratio"]["central"],
        "carer_penalty_rate": ass["carer_penalty_rate"]["central"],
        "non_market_care_rate": ass["non_market_care_rate"]["central"],
        "real_borrowing_rate": ass["real_borrowing_rate"]["central"],
        "offshore_debt_share": ass["offshore_debt_share"]["central"],
        "debt_deferral_years": ass["debt_deferral_years"]["central"],
        "fiscal_closure": {"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0},
    }

    # Define the 5 cumulative step transitions (state -> updated state)
    def _apply_step(st: dict, name: str) -> dict:
        nxt = dict(st)
        if name == "cohort_derived_savings_and_bp1_baseline":
            nxt["s0_nom_b"] = s0_new
            nxt["reform_nom_b"] = ref_no_iga
            nxt["spillover_nom_b"] = sp_no_iga
            nxt["cpi"] = state_n["cpi"]
        elif name == "meb_update_0.295_to_0.34":
            nxt["meb_rate"] = state_n["meb_rate"]
        elif name == "debt_repayment_default_vs_tax_cut":
            nxt["fiscal_closure"] = state_n["fiscal_closure"]
            nxt["offshore_debt_share"] = state_n["offshore_debt_share"]
        elif name == "item_level_timing_and_iga_delay":
            # Only shifts to item-level timing if already on cohort paths; else applies exact delta ratio
            if nxt["s0_nom_b"] == s0_new:
                nxt["reform_nom_b"] = ref_new
                nxt["spillover_nom_b"] = sp_new
            else:
                # Apply equivalent proportional timing delay to 1.9b savings in reverse order
                ratio_by_yr = [
                    ((s0_new[t] - ref_new[t]) / (s0_new[t] - ref_no_iga[t])) if (s0_new[t] - ref_no_iga[t]) > 1e-6 else 1.0
                    for t in range(horizon)
                ]
                nxt["reform_nom_b"] = [
                    round(old_s0[t] - (old_s0[t] - old_s3r[t]) * ratio_by_yr[t], 4) for t in range(horizon)
                ]
                nxt["spillover_nom_b"] = [round(old_sp[t] * ratio_by_yr[t], 4) for t in range(horizon)]
        elif name == "jsa_abs_eeh_productivity_and_workforce":
            nxt["labour_share"] = state_n["labour_share"]
            nxt["old_annual_wage_aud"] = state_n["old_annual_wage_aud"]
            nxt["normal_turnover_rate"] = state_n["normal_turnover_rate"]
            nxt["baseline_workforce"] = state_n["baseline_workforce"]
            nxt["new_use_productivity_ratio"] = state_n["new_use_productivity_ratio"]
        else:
            raise ValueError(f"Unknown reconciliation step: {name}")
        return nxt

    step_meta = {
        "cohort_derived_savings_and_bp1_baseline": "Replace ~25% typed cut shares & $53.7B anchor with NDIA Q1 2026-27 cohort costing, 2026-27 Budget BP1 forward estimates & CPI",
        "meb_update_0.295_to_0.34": "Update central PIT MEB from Cao midpoint (0.295) to Tran & Wende 2017 / Murphy 2025 income levy (0.34)",
        "debt_repayment_default_vs_tax_cut": "Switch default use of funds from tax cut to debt repayment (consistent valuation)",
        "item_level_timing_and_iga_delay": "Split Schedule 2 commencements (Items 11,13-15 vs 7-10,12) and add 1-year central Schedule 1 IGA certification delay",
        "jsa_abs_eeh_productivity_and_workforce": "Derive new_use_productivity_ratio from JSA Fig 8 x ABS EEH May 2025 (1.022 vs 1.05), DSW labour share (71.95% vs 78%), and derived workforce",
    }

    order_a_names = list(step_meta.keys())
    order_b_names = list(reversed(order_a_names))

    def _run_order(names: list[str]) -> tuple[float, float, list[dict]]:
        st = dict(state_0)
        start_v = _eval_state(st)
        cur_v = start_v
        rows: list[dict] = []
        for nm in names:
            st = _apply_step(st, nm)
            # On final step, ensure exact target paths when reverse order finishes cohort step
            if nm == "cohort_derived_savings_and_bp1_baseline" and st["s0_nom_b"] == s0_new and "item_level_timing_and_iga_delay" in [r["step"] for r in rows]:
                st["reform_nom_b"] = ref_new
                st["spillover_nom_b"] = sp_new
            nxt_v = _eval_state(st)
            rows.append(
                {
                    "step": nm,
                    "description": step_meta[nm],
                    "from_npv7_b": round(cur_v, 3),
                    "to_npv7_b": round(nxt_v, 3),
                    "delta_b": round(nxt_v - cur_v, 3),
                }
            )
            cur_v = nxt_v
        return round(start_v, 3), round(cur_v, 3), rows

    a_start, a_end, order_a_steps = _run_order(order_a_names)
    b_start, b_end, order_b_steps = _run_order(order_b_names)

    a_by_name = {r["step"]: r["delta_b"] for r in order_a_steps}
    b_by_name = {r["step"]: r["delta_b"] for r in order_b_steps}
    interaction_by_step = {
        nm: round(b_by_name[nm] - a_by_name[nm], 3) for nm in order_a_names
    }

    total_delta = round(end_reported - start_reported, 3)
    order_a_sum = round(sum(r["delta_b"] for r in order_a_steps), 3)
    order_b_sum = round(sum(r["delta_b"] for r in order_b_steps), 3)
    # Residual is strictly the difference between reported 1.9b->1.9d change and cumulative bridge replay
    residual_b = round(total_delta - order_a_sum, 3)
    residual_pct = round(100.0 * abs(residual_b) / abs(total_delta), 2) if total_delta != 0 else 0.0

    return {
        "from_version": f"Phase 1.9b (commit {PHASE_19B_COMMIT})",
        "to_version": payload_cur.get("schema_version"),
        "start_19b_npv7_b": round(start_reported, 3),
        "end_19e_npv7_b": round(end_reported, 3),
        "total_delta_b": total_delta,
        "independent_replay_start_b": a_start,
        "independent_replay_end_order_a_b": a_end,
        "independent_replay_end_order_b_b": b_end,
        "order_a_forward": {
            "order": order_a_names,
            "steps": order_a_steps,
            "steps_sum_b": order_a_sum,
        },
        "order_b_reverse": {
            "order": order_b_names,
            "steps": order_b_steps,
            "steps_sum_b": order_b_sum,
        },
        "order_interaction_b_minus_a": interaction_by_step,
        "residual_b": residual_b,
        "residual_pct_of_total_delta": residual_pct,
        "independent_end_matches_model": abs(a_end - end_reported) <= 0.01 and abs(b_end - end_reported) <= 0.01,
    }


def write_reconciliation_report(payload_cur: dict, out_path: Path = OUT_PATH) -> dict:
    rep = build_reconciliation_report(payload_cur)
    out_path.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    return rep
