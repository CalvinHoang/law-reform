"""
Run 3b Code-Generated 3-Step Cumulative Reconciliation (`scripts/reconcile_run3b.py`)
=====================================================================================
Executes three distinct cumulative runs of the NDIS reference package against the
frozen `e160e65` reference figures (Budget $42.299B, GNI $5.443B; no-delivery
$44.997B / $5.949B; clause-fixed P10 $1.731B, P50 $5.419B, P90 $8.686B):

  Step (i)   Blocks swapped in with legacy inline discounting (clause inputs held fixed).
  Step (ii)  Discounting merged into `core/blocks/discount.py` (clause inputs held fixed).
  Step (iii) 5 clause-level NDIS inputs restored to shared `core/blocks/monte_carlo.py`.

Writes `data/ndis_reconciliation_run3b.json`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.blocks.discount import compute_present_value
from core.templates.spending_change import run_spending_change
from packages.ndis.config import build_ndis_spending_change_config

OUT_PATH = ROOT / "data" / "ndis_reconciliation_run3b.json"

FROZEN_E160E65_REF = {
    "commit": "e160e65",
    "with_delivery_budget_10yr_net_nom_b": 42.299,
    "with_delivery_gni_npv_7pct_central_b": 5.443,
    "with_delivery_gni_mc_clause_fixed": {"p10": 1.731, "p50": 5.419, "p90": 8.686},
    "without_delivery_budget_10yr_net_nom_b": 44.997,
    "without_delivery_gni_npv_7pct_central_b": 5.949,
}

RESTORED_CLAUSE_INPUTS = (
    "sch1_cohort_response",
    "sch1_iga_delay_years",
    "sch2_cohort_response",
    "sch3_casemix_efficiency",
    "sch4_intermediary_pricing",
)


def _legacy_inline_npv(flows: list[float], rate: float) -> float:
    """Pre-3b inline discounting formula (before merging into `core/blocks/discount.py`)."""
    return round(sum(cf / ((1.0 + rate) ** (t + 1)) for t, cf in enumerate(flows)), 3)


def build_run3b_reconciliation() -> dict:
    # Step (i): Blocks swapped in, clause inputs held fixed, legacy inline discounting
    cfg_fixed = build_ndis_spending_change_config(include_delivery_costs=True)
    cfg_fixed.pop("clause_bands", None)
    cfg_fixed.pop("clause_saving_recompute_fn", None)
    run_step1_base = run_spending_change(cfg_fixed)
    flows_1 = run_step1_base["economic_impact"]["central"]["gni_level_delta_b"]
    step1_gni_legacy = _legacy_inline_npv(flows_1, 0.07)
    step1_bud = run_step1_base["budget_impact"]["central"]["ten_year_net_nom_b"]
    step1_mc_fixed = run_step1_base["economic_impact"]["gni_npv_7pct_mc_clause_fixed"]

    # Step (ii): Discounting merged into `core/blocks/discount.py` (clause inputs still fixed)
    run_step2 = run_spending_change(cfg_fixed)
    flows_2 = run_step2["economic_impact"]["central"]["gni_level_delta_b"]
    step2_gni_merged = round(compute_present_value(flows_2, rate=0.07), 3)
    step2_bud = run_step2["budget_impact"]["central"]["ten_year_net_nom_b"]
    step2_mc_fixed = run_step2["economic_impact"]["gni_npv_7pct_mc_clause_fixed"]

    # Step (iii): All 5 clause-level NDIS inputs restored to shared `core/blocks/monte_carlo.py`
    cfg_full = build_ndis_spending_change_config(include_delivery_costs=True)
    run_step3 = run_spending_change(cfg_full)
    step3_bud = run_step3["budget_impact"]["central"]["ten_year_net_nom_b"]
    step3_gni = run_step3["economic_impact"]["central"]["npv_real_7pct_b"]
    step3_mc_fixed = run_step3["economic_impact"]["gni_npv_7pct_mc_clause_fixed"]
    step3_mc_uncorr = run_step3["economic_impact"]["gni_npv_7pct_mc_uncorrelated"]
    step3_mc_corr = run_step3["economic_impact"]["gni_npv_7pct_mc_correlated"]
    oat_by_name = {r["input"]: r for r in run_step3["economic_impact"]["uncertainty_by_input"]}

    # No-delivery check for completeness
    run_nodeliv = run_spending_change(build_ndis_spending_change_config(include_delivery_costs=False))

    steps = [
        {
            "step": "step_i_blocks_swapped_legacy_discounting",
            "description": "Blocks swapped into spending_change with legacy inline discounting; 5 clause inputs held fixed at central.",
            "budget_10yr_net_nom_b": step1_bud,
            "gni_npv_7pct_central_b": step1_gni_legacy,
            "delta_gni_vs_prev_b": round(step1_gni_legacy - FROZEN_E160E65_REF["with_delivery_gni_npv_7pct_central_b"], 6),
            "gni_mc_clause_fixed": step1_mc_fixed,
        },
        {
            "step": "step_ii_discounting_merged",
            "description": "All discounting merged into core/blocks/discount.py; 5 clause inputs held fixed at central.",
            "budget_10yr_net_nom_b": step2_bud,
            "gni_npv_7pct_central_b": step2_gni_merged,
            "delta_gni_vs_prev_b": round(step2_gni_merged - step1_gni_legacy, 6),
            "gni_mc_clause_fixed": step2_mc_fixed,
        },
        {
            "step": "step_iii_five_clause_inputs_restored_to_mc",
            "description": "5 clause-level NDIS inputs restored to shared core/blocks/monte_carlo.py (central unchanged; P10-P90 widens).",
            "budget_10yr_net_nom_b": step3_bud,
            "gni_npv_7pct_central_b": step3_gni,
            "delta_gni_vs_prev_b": round(step3_gni - step2_gni_merged, 6),
            "gni_mc_clause_fixed": step3_mc_fixed,
            "gni_mc_uncorrelated": step3_mc_uncorr,
            "gni_mc_correlated": step3_mc_corr,
            "width_clause_fixed_b": round(step3_mc_fixed["p90"] - step3_mc_fixed["p10"], 3),
            "width_uncorrelated_b": round(step3_mc_uncorr["p90"] - step3_mc_uncorr["p10"], 3),
            "width_correlated_b": round(step3_mc_corr["p90"] - step3_mc_corr["p10"], 3),
            "restored_clause_inputs_oat": {k: oat_by_name[k] for k in RESTORED_CLAUSE_INPUTS},
            "seed_stability": run_step3["economic_impact"]["seed_stability"],
        },
    ]

    return {
        "schema_version": "run3b_reconciliation_v1",
        "frozen_reference": FROZEN_E160E65_REF,
        "steps": steps,
        "without_delivery_check": {
            "budget_10yr_net_nom_b": run_nodeliv["budget_impact"]["central"]["ten_year_net_nom_b"],
            "gni_npv_7pct_central_b": run_nodeliv["economic_impact"]["central"]["npv_real_7pct_b"],
            "delta_budget_vs_e160e65_b": round(
                run_nodeliv["budget_impact"]["central"]["ten_year_net_nom_b"]
                - FROZEN_E160E65_REF["without_delivery_budget_10yr_net_nom_b"],
                6,
            ),
            "delta_gni_vs_e160e65_b": round(
                run_nodeliv["economic_impact"]["central"]["npv_real_7pct_b"]
                - FROZEN_E160E65_REF["without_delivery_gni_npv_7pct_central_b"],
                6,
            ),
        },
        "cumulative_central_delta_b": round(
            step3_gni - FROZEN_E160E65_REF["with_delivery_gni_npv_7pct_central_b"], 6
        ),
    }


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Regenerate (or --check) data/ndis_reconciliation_run3b.json.")
    ap.add_argument("--check", action="store_true", help="Fail if the committed file differs from a fresh run.")
    args = ap.parse_args()
    rec = build_run3b_reconciliation()
    if args.check:
        committed = json.loads(OUT_PATH.read_text(encoding="utf-8")) if OUT_PATH.exists() else None
        if committed != json.loads(json.dumps(rec)):
            print(f"[FAIL] {OUT_PATH.relative_to(ROOT)} is missing or differs from a fresh run; re-run scripts/reconcile_run3b.py")
            return 1
        print(f"FRESH: {OUT_PATH.relative_to(ROOT)}")
        return 0
    OUT_PATH.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    s1, s2, s3 = rec["steps"]
    print(f"Wrote {OUT_PATH}")
    print(
        f"  Step (i):   Budget=${s1['budget_10yr_net_nom_b']:.3f}B | GNI=${s1['gni_npv_7pct_central_b']:.3f}B | "
        f"Clause-fixed P10=${s1['gni_mc_clause_fixed']['p10']:.3f}B P90=${s1['gni_mc_clause_fixed']['p90']:.3f}B"
    )
    print(
        f"  Step (ii):  Budget=${s2['budget_10yr_net_nom_b']:.3f}B | GNI=${s2['gni_npv_7pct_central_b']:.3f}B | "
        f"delta_vs_i={s2['delta_gni_vs_prev_b']:+.6f}B"
    )
    print(
        f"  Step (iii): Budget=${s3['budget_10yr_net_nom_b']:.3f}B | GNI=${s3['gni_npv_7pct_central_b']:.3f}B | "
        f"Uncorr P10=${s3['gni_mc_uncorrelated']['p10']:.3f}B P90=${s3['gni_mc_uncorrelated']['p90']:.3f}B | "
        f"Corr P10=${s3['gni_mc_correlated']['p10']:.3f}B P90=${s3['gni_mc_correlated']['p90']:.3f}B"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
