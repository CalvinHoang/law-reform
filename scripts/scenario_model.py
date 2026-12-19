"""
NDIS Scenario Model Runner (scripts/scenario_model.py) — Phase 1.9b
===================================================================
Thin CLI entrypoint for the unified NDIS model (`scripts/ndis_bridge_model.py`
+ `core/`). Contains ZERO duplicate arithmetic and ZERO unwrapped literals.

Usage:
    python scripts/scenario_model.py            # write data/ndis_model_output.json
    python scripts/scenario_model.py --check    # verify committed JSON matches code
    python scripts/scenario_model.py --out PATH # write to custom path (mutation tests)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from ndis_bridge_model import build_ndis_model_output  # noqa: E402

RAW_MODEL_OUT = ROOT / "data" / "ndis_model_output.json"


def main() -> int:
    parser = argparse.ArgumentParser(description="Unified NDIS Model Runner (Phase 1.9b)")
    parser.add_argument("--check", action="store_true", help="Verify data/ndis_model_output.json matches freshly regenerated output")
    parser.add_argument("--out", help="Optional path to write model output JSON")
    args = parser.parse_args()

    output = build_ndis_model_output()
    serialized = json.dumps(output, indent=2) + "\n"

    if args.out:
        Path(args.out).write_text(serialized, encoding="utf-8")
        return 0

    if args.check:
        if not RAW_MODEL_OUT.exists():
            print(f"[FAIL] Missing {RAW_MODEL_OUT}")
            return 1
        committed = RAW_MODEL_OUT.read_text(encoding="utf-8").replace("\r\n", "\n")
        if committed != serialized:
            print("[FAIL] data/ndis_model_output.json is stale; re-run python scripts/scenario_model.py")
            return 1
        print("MODEL OUTPUT FRESHNESS CHECK PASSED (data/ndis_model_output.json matches unified model).")
        return 0

    RAW_MODEL_OUT.write_text(serialized, encoding="utf-8")
    hl = output["headline"]
    print(f"Wrote {RAW_MODEL_OUT}")
    print(f"  Tax-cut route MC (7% real NPV): {hl['tax_cut_route_mc']}")
    print(f"  Debt-repay route MC (7% real NPV): {hl['debt_repayment_route_mc']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
