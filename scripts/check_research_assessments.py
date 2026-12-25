"""
Standalone Research Assessment Verifier (`scripts/check_research_assessments.py`)
=================================================================================
Implements `claim_integrity.md` §4:
  - Discovers all registered assessments in `research/registry.json` AND any additional
    `research/*/claims.json` directories on disk.
  - Requires registered assessments with `require_claims=true` (such as
    `competition_cca_reassessment`) to exist — fails if `claims.json` is deleted.
  - Distinguishes `frozen_baseline`, `in_progress`, and `completed` statuses explicitly.
  - Validates schema, semantics, benchmark SHA-256 digest, resolved dependencies, and
    authoritative reproduced values without conflating with package checks or benchmark
    reproduction (`model.py --check`).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.research_claims import check_research_assessment  # noqa: E402

VALID_REGISTRY_STATUSES = {"frozen_baseline", "in_progress", "completed"}
GATE = "[Research Assessment CI]"


def check_all_research_assessments(*, root: Path = ROOT) -> list[str]:
    """Verify every registered research assessment plus any unregistered `research/*/claims.json`."""
    research_root = root / "research"
    reg_path = research_root / "registry.json"
    errs: list[str] = []
    checked_dirs: set[Path] = set()

    if reg_path.exists():
        try:
            reg_data = json.loads(reg_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            return [f"{GATE} Malformed JSON in {reg_path}: {exc}"]
        for entry in reg_data.get("assessments") or []:
            aid = str(entry.get("id") or "<unnamed>")
            rel = str(entry.get("path") or "")
            status = entry.get("status")
            req_claims = bool(entry.get("require_claims", False))
            if status not in VALID_REGISTRY_STATUSES:
                errs.append(
                    f"{GATE} registry entry '{aid}' has invalid status {status!r}; "
                    f"expected one of {sorted(VALID_REGISTRY_STATUSES)}"
                )
            adir = (root / rel).resolve()
            checked_dirs.add(adir)
            if not adir.exists():
                errs.append(
                    f"{GATE} registered assessment '{aid}' ({status}) directory/claims.json missing: {rel}"
                )
                continue
            claims_file = adir / "claims.json"
            if req_claims and not claims_file.exists():
                errs.append(
                    f"{GATE} registered assessment '{aid}' ({status}) is missing required claims.json at {rel}/claims.json"
                )
                continue
            if claims_file.exists():
                aerrs = check_research_assessment(adir, root=root)
                errs.extend(f"[{aid} ({status})] {e}" for e in aerrs)
            obs_file = adir / "observations.json"
            if obs_file.exists():
                from scripts.research_claims import validate_observations_registry

                try:
                    obs_errs = validate_observations_registry(json.loads(obs_file.read_text(encoding="utf-8")))
                except json.JSONDecodeError as exc:
                    obs_errs = [f"Malformed JSON in {obs_file}: {exc}"]
                errs.extend(f"[{aid} ({status})] {e}" for e in obs_errs)
            analysis_py = adir / "analysis.py"
            if analysis_py.exists():
                from scripts.research_claims import check_research_script_literals

                lit_errs = check_research_script_literals(analysis_py)
                errs.extend(f"[{aid} ({status})] {e}" for e in lit_errs)

    if research_root.exists():
        for claims_file in sorted(research_root.glob("*/claims.json")):
            adir = claims_file.parent.resolve()
            if adir in checked_dirs:
                continue
            checked_dirs.add(adir)
            aerrs = check_research_assessment(adir, root=root)
            errs.extend(f"[{adir.name} (discovered)] {e}" for e in aerrs)

    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify all registered and discovered research assessments.")
    ap.add_argument("--root", default=str(ROOT))
    args = ap.parse_args()
    root = Path(args.root).resolve()
    errs = check_all_research_assessments(root=root)
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        return 1
    print("RESEARCH ASSESSMENTS OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
