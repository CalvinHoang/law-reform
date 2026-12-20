"""
Thin CLI entrypoint for NDIS model output generation & freshness checks (Run 1.9d).
- `python scripts/scenario_model.py` regenerates `data/ndis_model_output.json`
  and `data/ndis_reconciliation.json`.
- `python scripts/scenario_model.py --check` regenerates in-memory and fails if
  committed `data/ndis_model_output.json` differs.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ndis_bridge_model import build_ndis_model_output, write_ndis_model_output
from scripts.reconciliation_report import write_reconciliation_report


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate or freshness-check NDIS model output.")
    ap.add_argument("--out", default=str(ROOT / "data" / "ndis_model_output.json"))
    ap.add_argument("--check", action="store_true", help="Fail if committed JSON differs from a fresh run.")
    args = ap.parse_args()

    out_path = Path(args.out)
    if args.check:
        fresh = build_ndis_model_output()
        if not out_path.exists():
            print(f"[FAIL] Missing committed model output: {out_path}")
            return 1
        committed = json.loads(out_path.read_text(encoding="utf-8"))
        if committed != fresh:
            print("[FAIL] Committed model output differs from fresh run of ndis_bridge_model.py!")
            return 1
        print(f"MODEL OUTPUT FRESHNESS CHECK PASSED ({out_path.relative_to(ROOT)} matches unified model).")
        return 0

    out = write_ndis_model_output(out_path)
    rec = write_reconciliation_report(out)
    bi = out["budget_impact"]["central"]
    ei = out["economic_impact"]["gni_npv_7pct_mc"]
    print(f"Wrote {out_path} | Budget 10-yr Net=${bi['ten_year_net_nom_b']:.2f}B | Economic 7% GNI NPV=${ei['central']:.2f}B (P10=${ei['p10']:.2f}B, P90=${ei['p90']:.2f}B)")
    print(f"Reconciliation written: ${rec['start_19b_npv7_b']:.3f}B -> ${rec['end_19e_npv7_b']:.3f}B (residual=${rec['residual_b']:+.3f}B, {rec['residual_pct_of_total_delta']:.2f}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
