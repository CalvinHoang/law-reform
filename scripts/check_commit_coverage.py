"""
Commit-Message Coverage Guard (scripts/check_commit_coverage.py)
================================================================
Prevents false "Covered by:" claims in commit messages:
1. Parses `Covered by: ...` from the commit message.
2. Verifies every named test file exists on disk.
3. Verifies that for every changed code/prompt/schema artefact in the commit,
   at least one named test file actually references that artefact (basename or
   module stem).

Usage:
    python scripts/check_commit_coverage.py [--commit HEAD]
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COVERED_RX = re.compile(r"Covered by:\s*(.+)", re.I)
FILE_TOKEN_RX = re.compile(r"([A-Za-z0-9_./-]+\.(?:py|yml|yaml))")


def _artefact_tokens(rel_path: str) -> list[str]:
    p = Path(rel_path)
    tokens = [p.name]
    if p.suffix == ".py":
        tokens.append(p.stem)
    return tokens


def validate_commit_coverage(
    commit_msg: str,
    changed_files: list[str],
    root: Path = ROOT,
) -> list[str]:
    """Return violations if commit's 'Covered by:' names missing tests or unreferenced artefacts."""
    violations: list[str] = []
    m = COVERED_RX.search(commit_msg)
    if not m:
        return ["Commit message missing 'Covered by:' line"]

    claimed_paths = FILE_TOKEN_RX.findall(m.group(1))
    test_files = [c for c in claimed_paths if c.startswith("tests/") and c.endswith(".py")]
    if not test_files:
        return [f"'Covered by:' must name at least one tests/*.py file (got: {claimed_paths})"]

    corpus = ""
    for tf in test_files:
        tpath = root / tf
        if not tpath.exists():
            violations.append(f"Named test file does not exist: {tf}")
        else:
            corpus += "\n" + tpath.read_text(encoding="utf-8", errors="ignore")

    if violations:
        return violations

    # Check every changed non-test, non-data artefact is referenced by at least one named test
    artefacts = [
        f
        for f in changed_files
        if not f.startswith("tests/")
        and not f.startswith("data/")
        and not f.startswith("sources/")
        and not f.endswith(".jsonl")
        and not f.endswith("__init__.py")
        and f != ".gitattributes"
    ]
    for art in artefacts:
        tokens = _artefact_tokens(art)
        if not any(tok in corpus for tok in tokens):
            violations.append(
                f"Changed artefact '{art}' is NOT referenced by any test in Covered by: {test_files}"
            )
    return violations


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify commit 'Covered by:' references changed artefacts")
    parser.add_argument("--commit", default="HEAD", help="Git commit ref to inspect (default HEAD)")
    args = parser.parse_args()

    msg_proc = subprocess.run(
        ["git", "log", "-1", "--pretty=%B", args.commit],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    files_proc = subprocess.run(
        ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", args.commit],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
    )
    if msg_proc.returncode != 0 or files_proc.returncode != 0:
        print(f"[FAIL] Could not inspect git commit {args.commit}")
        return 1

    changed = [ln.strip() for ln in files_proc.stdout.splitlines() if ln.strip()]
    violations = validate_commit_coverage(msg_proc.stdout, changed, ROOT)
    if violations:
        for v in violations:
            print(f"[FAIL] {v}")
        return 1

    print(f"COMMIT COVERAGE GUARD PASSED ({args.commit}, {len(changed)} changed file(s)).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
