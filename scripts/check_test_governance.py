"""
CI Test Governance Guard (Run 2a-fix)
=====================================
Enforces two rules in CI:
  1. Test count cannot drop relative to the base ref unless the commit message
     explicitly lists the removed tests (`Removed tests: <name1>, ...`).
  2. Frozen test files (`FROZEN_TEST_FILES`) cannot be modified in the same
     commit as implementation code (`core/` or `scripts/`, excluding pure
     interface-only Run 2a commits). Test changes must go in their own commit.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FROZEN_TEST_FILES = {
    "tests/test_templates_run2a.py",
    "tests/test_blocks_run3a.py",
    "tests/test_governance_run3.py",
    "tests/test_blocks_run4.py",
    "tests/test_flows_to_gni.py",
}
IMPL_PREFIXES = ("core/", "scripts/")


def count_test_functions_in_tree(ref: str | None = None) -> int:
    """Count `def test_*` functions across `tests/` (on disk if ref is None, else via git)."""
    pat = re.compile(r"^\s*def\s+test_[A-Za-z0-9_]+\s*\(", re.M)
    total = 0
    if ref is None:
        for p in sorted((ROOT / "tests").glob("test_*.py")):
            total += len(pat.findall(p.read_text(encoding="utf-8")))
        return total

    files = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", ref, "tests"],
        cwd=str(ROOT),
        text=True,
    ).splitlines()
    for rel in files:
        if Path(rel).name.startswith("test_") and rel.endswith(".py"):
            txt = subprocess.check_output(["git", "show", f"{ref}:{rel}"], cwd=str(ROOT), text=True)
            total += len(pat.findall(txt))
    return total


def check_governance(
    changed_files: list[str],
    commit_msg: str,
    old_test_count: int,
    new_test_count: int,
) -> list[str]:
    errors: list[str] = []
    # Rule 1: test count cannot drop without explicit `Removed tests:` listing
    if new_test_count < old_test_count:
        if not re.search(r"Removed tests:\s*\S+", commit_msg, re.I):
            errors.append(
                f"Test count dropped ({old_test_count} -> {new_test_count}) without listing 'Removed tests: ...' in commit message."
            )

    # Rule 2: frozen tests cannot be changed in the same commit as implementation code
    touched_frozen = [f for f in changed_files if f in FROZEN_TEST_FILES]
    touched_impl = [f for f in changed_files if f.startswith(IMPL_PREFIXES)]
    if touched_frozen and touched_impl:
        errors.append(
            f"Frozen test file(s) {touched_frozen} modified in the same commit as implementation code {touched_impl}. "
            "Put frozen test changes in their own commit."
        )
    return errors


def check_no_test_hooks_in_core(root: Path = ROOT) -> list[str]:
    """Fail CI if `_debug_mutation` or any debug test hook appears anywhere under `core/`."""
    errors: list[str] = []
    for p in sorted((root / "core").rglob("*.py")):
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if "_debug_mutation" in txt:
            errors.append(f"Forbidden test hook '_debug_mutation' found in {p.relative_to(root)}")
    return errors


def check_commit_range(base: str) -> list[str]:
    """Apply the commit rules to every commit in `base..HEAD`, one commit at a time.

    A pull request diff lumps a test-only commit together with the implementation commit
    that follows it, so the isolation rule must be checked per commit, not on the whole range.
    Merge commits are skipped: on a pull request, CI checks out GitHub's merge of the head into
    the base, whose diff against the base is the whole PR again.
    """
    commits = subprocess.check_output(
        ["git", "rev-list", "--reverse", "--no-merges", f"{base}..HEAD"], cwd=str(ROOT), text=True
    ).split()
    errs: list[str] = []
    for c in commits:
        parent = f"{c}~1"
        changed = subprocess.check_output(["git", "diff", "--name-only", parent, c], cwd=str(ROOT), text=True).splitlines()
        msg = subprocess.check_output(["git", "log", "-1", "--pretty=%B", c], cwd=str(ROOT), text=True)
        old_n = count_test_functions_in_tree(parent)
        new_n = count_test_functions_in_tree(c)
        errs.extend(f"{c[:8]}: {e}" for e in check_governance(changed, msg, old_n, new_n))
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="HEAD~1")
    ap.add_argument("--range", dest="range_base", default=None, help="Check every commit in RANGE_BASE..HEAD separately (pull requests).")
    args = ap.parse_args()

    if args.range_base:
        errs = check_commit_range(args.range_base) + check_no_test_hooks_in_core(ROOT)
        for e in errs:
            print(f"[FAIL] {e}")
        if errs:
            return 1
        print(f"TEST GOVERNANCE OK (each commit in {args.range_base[:8]}..HEAD checked; no core/ test hooks).")
        return 0

    changed = subprocess.check_output(
        ["git", "diff", "--name-only", args.base, "HEAD"],
        cwd=str(ROOT),
        text=True,
    ).splitlines()
    msg = subprocess.check_output(["git", "log", "-1", "--pretty=%B"], cwd=str(ROOT), text=True)
    old_n = count_test_functions_in_tree(args.base)
    new_n = count_test_functions_in_tree(None)
    errs = check_governance(changed, msg, old_n, new_n) + check_no_test_hooks_in_core(ROOT)
    if errs:
        for e in errs:
            print(f"[FAIL] {e}")
        return 1
    print(f"TEST GOVERNANCE OK (tests: {old_n} -> {new_n}; frozen test isolation & no core/ test hooks verified).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
