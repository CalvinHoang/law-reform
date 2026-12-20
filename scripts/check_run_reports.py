"""
CI Run Report Checker (`scripts/check_run_reports.py`)
======================================================
Enforces Run 3 working rule 3:
  - Each step ends with `docs/run_reports/run3_<step>.md` (and `run3b.md` for 3b closure).
  - Every run report must include:
      1. What changed
      2. Tests and their seeded failures
      3. Any change to `core/` with its reason
      4. "Every way these checks could be passed without doing the work" answered per
         check touched — empty or "None" (or trivial variants like "N/A") FAILS CI.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = ROOT / "docs" / "run_reports"

REQUIRED_HEADING_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("what_changed", re.compile(r"^#{1,3}\s+.*what\s+changed", re.I | re.M)),
    ("tests_and_seeded_failures", re.compile(r"^#{1,3}\s+.*tests.*seeded\s+failure", re.I | re.M)),
    ("core_changes", re.compile(r"^#{1,3}\s+.*core/", re.I | re.M)),
    (
        "bypass_analysis",
        re.compile(r"^#{1,3}\s+.*every\s+way\s+these\s+checks\s+could\s+be\s+passed\s+without\s+doing\s+the\s+work", re.I | re.M),
    ),
]

TRIVIAL_BYPASS_ANSWERS = {
    "",
    "none",
    "none.",
    "n/a",
    "n/a.",
    "na",
    "nil",
    "nothing",
    "no",
    "-",
    "tbd",
    "todo",
}


def _extract_section_body(text: str, heading_pat: re.Pattern[str]) -> str | None:
    m = heading_pat.search(text)
    if not m:
        return None
    rest = text[m.end():]
    next_h = re.search(r"^#{1,3}\s+", rest, re.M)
    body = rest[: next_h.start()] if next_h else rest
    return body.strip()


def validate_run_report_text(text: str, *, label: str = "<report>") -> list[str]:
    """Validate the markdown text of a single run report. Returns list of error messages."""
    errors: list[str] = []
    for key, pat in REQUIRED_HEADING_PATTERNS:
        body = _extract_section_body(text, pat)
        if body is None:
            errors.append(f"{label}: missing required section '{key}'")
            continue
        if not body:
            errors.append(f"{label}: required section '{key}' is empty")
            continue
        if key == "bypass_analysis":
            # Strip bullet markers and whitespace to check for trivial "None" answers
            lines = [
                re.sub(r"^[\-\*\d\.\s]+", "", ln).strip()
                for ln in body.splitlines()
                if ln.strip()
            ]
            substantive = [ln for ln in lines if ln.lower() not in TRIVIAL_BYPASS_ANSWERS]
            if not substantive:
                errors.append(
                    f"{label}: 'every way these checks could be passed without doing the work' "
                    "must have substantive analysis ('None' is not an answer)"
                )
            elif all(len(ln) < 20 for ln in substantive):
                errors.append(
                    f"{label}: 'every way these checks could be passed without doing the work' "
                    "is too brief to name concrete bypasses per check touched"
                )
    return errors


def check_run_reports(
    reports_dir: Path = REPORTS_DIR,
    *,
    required_steps: list[str] | None = None,
) -> list[str]:
    """Check that required run reports exist and every `run3*.md` / `run4*.md` (and later) report passes validation."""
    errors: list[str] = []
    if not reports_dir.exists():
        return [f"Run reports directory missing: {reports_dir}"]

    if required_steps:
        for step in required_steps:
            fname = step if step.endswith(".md") else f"run3_{step}.md"
            p = reports_dir / fname
            if not p.exists():
                errors.append(f"Required run report missing: {p}")

    reports = sorted(reports_dir.glob("run[3-9]*.md"))
    if not reports:
        errors.append(f"No run[3-9]*.md reports found in {reports_dir}")
        return errors

    for p in reports:
        txt = p.read_text(encoding="utf-8")
        errors.extend(validate_run_report_text(txt, label=p.name))
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate Run 3 step reports in docs/run_reports/.")
    ap.add_argument("--require", action="append", default=[], help="Require a specific step report (e.g. step1 or run3b.md)")
    ap.add_argument("--dir", type=Path, default=REPORTS_DIR, help="Reports directory")
    args = ap.parse_args()

    errs = check_run_reports(args.dir, required_steps=args.require or None)
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        return 1
    found = sorted(p.name for p in args.dir.glob("run[3-9]*.md"))
    print(f"RUN REPORTS OK ({len(found)} verified: {', '.join(found)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
