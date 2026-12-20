"""
Run 4 — results file as the single source of truth (`tests/test_single_source_run4.py`)
=======================================================================================
Item 2: one writer per results file. Only `packages/<x>/model.py` writes `results.json`;
the legacy-claims reconciliation is part of that run rather than a second script
editing the file.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from scripts.check_package import find_results_file_writers

ROOT = Path(__file__).resolve().parents[1]


def test_only_package_model_writes_results_file():
    assert find_results_file_writers(ROOT) == []


def test_single_writer_seeded_second_writer_is_caught(tmp_path: Path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "packages" / "demo").mkdir(parents=True)
    (tmp_path / "packages" / "demo" / "model.py").write_text(
        'from pathlib import Path\nPath("results.json").write_text("{}")\n', encoding="utf-8"
    )
    (tmp_path / "scripts" / "reconcile_demo.py").write_text(
        'import json\nfrom pathlib import Path\nout = Path("packages/demo/results.json")\nout.write_text(json.dumps({}))\n',
        encoding="utf-8",
    )
    (tmp_path / "scripts" / "reader.py").write_text(
        'import json\nfrom pathlib import Path\nx = json.loads(Path("results.json").read_text())\n', encoding="utf-8"
    )
    assert find_results_file_writers(tmp_path) == ["scripts/reconcile_demo.py"]


def test_migration_results_include_reconciliation_from_the_model_run():
    """The reconciliation is produced by model.py's own run, so a fresh run carries it."""
    from packages.migration.model import build_results

    payload = build_results(root=ROOT)
    assert "reconciliation_from_legacy_claims" in payload
    committed = json.loads((ROOT / "packages" / "migration" / "results.json").read_text(encoding="utf-8"))
    assert committed["reconciliation_from_legacy_claims"] == payload["reconciliation_from_legacy_claims"]


def test_reconcile_script_is_read_only():
    res_path = ROOT / "packages" / "migration" / "results.json"
    before = res_path.read_bytes()
    proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "reconcile_migration.py")], cwd=str(ROOT), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert res_path.read_bytes() == before


# ---------------------------------------------------------------------------
# Item 3: CI regenerates every non-legacy package's results file and diffs it.
# ---------------------------------------------------------------------------
def _make_fresh_pkg(tmp_path: Path, committed: dict, model_src: str) -> None:
    pkg = tmp_path / "packages" / "demo_fresh"
    pkg.mkdir(parents=True)
    (pkg / "model.py").write_text(model_src, encoding="utf-8")
    (pkg / "results.json").write_text(json.dumps(committed, indent=2) + "\n", encoding="utf-8")


DEMO_MODEL = (
    "import json\n"
    "from pathlib import Path\n"
    "def build_results(*, root):\n"
    "    inp = json.loads((Path(root) / 'inputs.json').read_text())\n"
    "    return {'total': inp['a'] + inp['b']}\n"
)


def test_freshness_passes_when_committed_matches_fresh_run(tmp_path: Path):
    from scripts.check_package import check_results_freshness

    (tmp_path / "inputs.json").write_text(json.dumps({"a": 2, "b": 3}), encoding="utf-8")
    _make_fresh_pkg(tmp_path, {"total": 5}, DEMO_MODEL)
    assert check_results_freshness("demo_fresh", root=tmp_path) == []


def test_freshness_seeded_stale_results_file_fails(tmp_path: Path):
    """Seeded failure: an input changed but results.json was not regenerated."""
    from scripts.check_package import check_results_freshness

    (tmp_path / "inputs.json").write_text(json.dumps({"a": 2, "b": 4}), encoding="utf-8")
    _make_fresh_pkg(tmp_path, {"total": 5}, DEMO_MODEL)
    errs = check_results_freshness("demo_fresh", root=tmp_path)
    assert errs and "stale" in errs[0] and "total" in errs[0]


def test_freshness_seeded_model_without_build_results_fails(tmp_path: Path):
    from scripts.check_package import check_results_freshness

    _make_fresh_pkg(tmp_path, {"total": 5}, "def run():\n    return {}\n")
    errs = check_results_freshness("demo_fresh", root=tmp_path)
    assert errs and "build_results" in errs[0]


def test_every_non_legacy_package_results_file_is_fresh():
    from scripts.check_package import check_results_freshness, discover_non_legacy_packages

    pkgs = discover_non_legacy_packages(ROOT)
    assert pkgs, "expected at least one non-legacy package"
    for pkg in pkgs:
        assert check_results_freshness(pkg, root=ROOT) == [], pkg


# ---------------------------------------------------------------------------
# Item 4/5: policy parameters are a data-entry category of their own.
# ---------------------------------------------------------------------------
def test_policy_parameter_entry_and_seeded_failures():
    import pytest

    from core.data_entry import policy

    p = policy("demo_threshold", value=1.25, unit="multiple_of_awote", enacted_by="Schedule 1 item 1", rationale="Bill sets it.")
    assert p.low == p.central == p.high == pytest.approx(1.25)
    assert p.provenance["kind"] == "policy" and p.provenance["enacted_by"] == "Schedule 1 item 1"
    with pytest.raises(ValueError):
        policy("demo_threshold", value=1.25, unit="x", enacted_by="", rationale="Bill sets it.")
    with pytest.raises(ValueError):
        policy("demo_threshold", value=1.25, unit="x", enacted_by="Schedule 1 item 1", rationale="")


def test_migration_former_silent_figures_now_enter_through_config():
    """The debt-repayment closure, LMT frequency and the flows_to_gni debt parameters
    are entered in config, and the results file records them."""
    res = json.loads((ROOT / "packages" / "migration" / "results.json").read_text(encoding="utf-8"))
    pol = res["inputs"]["policy"]
    assert pol["fiscal_closure_debt_repay_share"]["provenance"]["kind"] == "policy"
    shares = sum(pol[k]["central"] for k in ("fiscal_closure_tax_cut_share", "fiscal_closure_debt_repay_share", "fiscal_closure_spending_share"))
    assert abs(shares - 1.0) < 1e-12
    for k in ("lmt_rounds_per_nomination", "real_borrowing_rate", "offshore_debt_share", "debt_deferral_years"):
        assert res["inputs"]["assumptions"][k]["provenance"]["kind"] == "assumption", k


# ---------------------------------------------------------------------------
# Item 4: no bare numbers in package code (legacy NDIS exempt by name only).
# ---------------------------------------------------------------------------
def test_literal_ban_legacy_list_is_exactly_ndis():
    from scripts.check_package import LEGACY_LITERAL_FILES, is_legacy_literal_file

    assert set(LEGACY_LITERAL_FILES) == {"packages/ndis/**"}
    assert all(len(r) >= 20 for r in LEGACY_LITERAL_FILES.values())
    assert is_legacy_literal_file("packages/ndis/bridge_model.py")
    assert not is_legacy_literal_file("packages/migration/model.py")
    assert not is_legacy_literal_file("packages/ndis_v2/model.py")


def test_literal_ban_seeded_bare_zero_one_and_unit_scaling_fail():
    """Seeded failures: the untraced figures the old 0/1/100/1000/1e9 exemption let through."""
    from core.data_entry import check_no_unwrapped_literals

    seeded = {
        "closure": 'fc = {"tax_cut_share": 0.0, "debt_repay_share": 1.0, "spending_share": 0.0}\n',
        "frequency": 'cfg = {"frequency_per_year": 1.0}\n',
        "zero_series": "s = [0.0 for _ in range(10)]\n",
        "clamp": "x = max(0.0, a - b)\n",
        "unit_scaling": "y = x / 1e9\n",
        "percent": "p = share * 100\n",
        "seed_offset": "seeds = (SEED + 1, SEED + 100)\n",
    }
    for label, src in seeded.items():
        assert check_no_unwrapped_literals(src), f"strict literal ban missed {label}: {src!r}"


def test_literal_ban_allows_only_non_economic_syntax():
    from core.data_entry import check_no_unwrapped_literals

    clean = (
        "import json, sys\n"
        "sys.path.insert(0, 'x')\n"
        "first = series[0]\n"
        "last = series[-1]\n"
        "years = list(range(1, 11))\n"
        "r = round(v, 3)\n"
        "out = json.dumps(d, indent=2)\n"
        "rows = list(enumerate(xs, start=1))\n"
        "a = assumption('x', low=0.1, central=0.2, high=0.3, unit='u', expires='2027-01-01', rationale='r', no_source_reason='nnnnnnnnnn')\n"
        "b = policy('y', value=1.25, unit='x', enacted_by='Sch 1 item 1', rationale='set by Bill')\n"
        "def main():\n"
        "    if bad:\n"
        "        return 1\n"
        "    return 0\n"
    )
    assert check_no_unwrapped_literals(clean) == []
    # ...but a literal exit-like return outside main() is still a number in the model
    assert check_no_unwrapped_literals("def share():\n    return 1\n")
