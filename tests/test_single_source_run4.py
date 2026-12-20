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
