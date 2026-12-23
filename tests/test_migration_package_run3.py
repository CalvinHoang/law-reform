"""
Step 5 Proof-on-Unseen-Law Tests (`tests/test_migration_package_run3.py`)
=========================================================================
Verifies the end-to-end `packages/migration/` proof:
  1. `scripts/check_package.py migration` passes with zero errors.
  2. Nothing in `core/` names `migration`.
  3. `packages/migration/results.json` contains both outputs, per-clause losers,
     correlated Monte Carlo ranges, and multi-step reconciliation from old S2 claims
     (`$31.19B`, `+3.93%`) with residual <= 5% and `per-capita GDP -> GNI per existing
     resident` as its own explicit step.
  4. `hand_coded_report` is non-empty and honest about what remains to generalise.
"""

from __future__ import annotations

import json
from pathlib import Path

from scripts.check_package import check_package

ROOT = Path(__file__).resolve().parents[1]


def test_migration_package_passes_package_gate():
    errs = check_package("migration", root=ROOT)
    assert errs == [], f"packages/migration failed check_package: {errs}"


def test_nothing_in_core_names_migration():
    hits: list[str] = []
    for p in sorted((ROOT / "core").rglob("*.py")):
        txt = p.read_text(encoding="utf-8", errors="ignore").lower()
        if "migration" in txt:
            hits.append(p.relative_to(ROOT).as_posix())
    assert not hits, f"core/ files must never name 'migration': {hits}"


def test_migration_results_outputs_reconciliation_and_hand_coded_report():
    res = json.loads((ROOT / "packages" / "migration" / "results.json").read_text(encoding="utf-8"))
    assert "budget_impact" in res and "economic_impact" in res
    mc = res["economic_impact"]["gni_npv_7pct_mc"]
    assert mc["p10"] < mc["central"] < mc["p90"]
    # At least one declared correlation, and every one names two inputs that are actually sampled
    # (the housing/temporary-reduction pair was dropped with its parameter when s 85A became
    # the computed source of the cut; that correlation is now inside the model).
    corrs = res["economic_impact"]["declared_correlations"]
    assert len(corrs) >= 1
    sampled = {row["input"] for row in res["economic_impact"]["uncertainty_by_input"]}
    for pair in corrs:
        a, b = pair.split("__")
        assert a in sampled and b in sampled, f"correlation {pair} names an input that is not sampled"
    assert len(res["per_clause"]) == 3
    for c in res["per_clause"]:
        assert c["losers"], f"Clause {c['clause_unit']} missing losers"

    rec = res["reconciliation_from_legacy_claims"]
    assert rec["fiscal_bridge"]["within_5pct_tolerance"] is True
    assert rec["fiscal_bridge"]["residual_pct"] <= 5.0
    assert rec["economic_bridge"]["within_5pct_tolerance"] is True
    assert rec["economic_bridge"]["residual_pct"] <= 5.0
    econ_step_names = [s["step"] for s in rec["economic_bridge"]["steps"]]
    assert "E1_per_capita_gdp_to_gni_per_existing_resident" in econ_step_names

    assert isinstance(res.get("hand_coded_report"), list) and len(res["hand_coded_report"]) >= 1
