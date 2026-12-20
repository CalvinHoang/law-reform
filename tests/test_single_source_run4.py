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


def test_single_writer_seeded_open_and_json_dump_is_caught_but_doc_renderer_is_not(tmp_path: Path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "dumper.py").write_text(
        'import json\nwith open("packages/demo/results.json", "w") as fh:\n    json.dump({}, fh)\n', encoding="utf-8"
    )
    # Reads results.json and writes a different file (like render_package_docs.py): allowed.
    (tmp_path / "scripts" / "renderer.py").write_text(
        'import json\nfrom pathlib import Path\nres = json.loads(Path("packages/demo/results.json").read_text())\n'
        'out = {"bill": str(res)}\nPath("packages/demo/bill.md").write_text(out["bill"])\n',
        encoding="utf-8",
    )
    assert find_results_file_writers(tmp_path) == ["scripts/dumper.py"]


# ---------------------------------------------------------------------------
# Item 5: Bill and EM are rendered from templates; figures come from data.
# ---------------------------------------------------------------------------
def _docs_pkg(tmp_path: Path, template: str) -> Path:
    pkg = tmp_path / "packages" / "demo_docs"
    pkg.mkdir(parents=True)
    (pkg / "results.json").write_text(
        json.dumps(
            {
                "budget_impact": {"central": {"ten_year_net_nom_b": 14.8}},
                "economic_impact": {"uncertainty_by_input": [{"input": "a", "npv7_at_low_b": 1.25}]},
                "inputs": {"policy": {"threshold": {"central": 1.25}}},
            }
        ),
        encoding="utf-8",
    )
    (pkg / "bill.template.md").write_text(template, encoding="utf-8")
    return pkg


CLEAN_TEMPLATE = (
    "# Demo Amendment Bill 2027\n"
    "Amends sections 140E, 140GB and 140GBA and subsection 140GBA(1A) of the Migration Act 1958 (C2026C00522).\n"
    "- Item 1 — Schedule 2 Part 1: threshold {{p:threshold|x2}}; saving {{r:budget_impact.central.ten_year_net_nom_b|sb2}}; "
    "low {{r:economic_impact.uncertainty_by_input[input=a].npv7_at_low_b|b3}}.\n"
)


def test_bill_rendered_from_template_passes_and_is_fresh(tmp_path: Path):
    from scripts.render_package_docs import check_package_docs, render_package_docs

    pkg = _docs_pkg(tmp_path, CLEAN_TEMPLATE)
    text = render_package_docs("demo_docs", root=tmp_path)["bill"]
    assert "threshold 1.25x; saving +$14.80B; low $1.250B" in text
    (pkg / "bill.md").write_text(text, encoding="utf-8")
    assert check_package_docs("demo_docs", root=tmp_path) == []


def test_bill_seeded_typed_figure_in_template_fails(tmp_path: Path):
    from scripts.render_package_docs import check_package_docs

    _docs_pkg(tmp_path, CLEAN_TEMPLATE + "The contribution is $85,000 per grant.\n")
    errs = check_package_docs("demo_docs", root=tmp_path)
    assert any("85,000" in e for e in errs), errs


def test_bill_seeded_hand_edited_or_stale_output_fails(tmp_path: Path):
    from scripts.render_package_docs import check_package_docs, render_package_docs

    pkg = _docs_pkg(tmp_path, CLEAN_TEMPLATE)
    text = render_package_docs("demo_docs", root=tmp_path)["bill"]
    (pkg / "bill.md").write_text(text.replace("+$14.80B", "+$16.00B"), encoding="utf-8")
    assert any("stale or hand-edited" in e for e in check_package_docs("demo_docs", root=tmp_path))


def test_bill_seeded_doc_without_template_and_bad_placeholder_fail(tmp_path: Path):
    from scripts.render_package_docs import check_package_docs

    pkg = _docs_pkg(tmp_path, CLEAN_TEMPLATE)
    (pkg / "explanatory_memorandum.md").write_text("Saving is $14.80B.\n", encoding="utf-8")
    assert any("has no explanatory_memorandum.template.md" in e for e in check_package_docs("demo_docs", root=tmp_path))
    (pkg / "explanatory_memorandum.md").unlink()
    (pkg / "bill.template.md").write_text("Saving {{r:budget_impact.central.no_such_key|sb2}}\n", encoding="utf-8")
    assert any("missing key" in e for e in check_package_docs("demo_docs", root=tmp_path))


def test_migration_bill_and_em_render_policy_from_config():
    """The Bill's policy figures are the config's policy() values; the model uses the same one."""
    from packages.migration.config import load_migration_inputs
    from scripts.render_package_docs import check_package_docs

    assert check_package_docs("migration", root=ROOT) == []
    pol = load_migration_inputs(root=ROOT)["policy"]
    bill = (ROOT / "packages" / "migration" / "bill.md").read_text(encoding="utf-8")
    assert f"${pol['parent_fiscal_contribution_aud'].central:,.0f} for each contributory parent visa grant" in bill
    assert f"{pol['tier1_wage_threshold_awote_multiple'].central:.2f}x" in bill
    res = json.loads((ROOT / "packages" / "migration" / "results.json").read_text(encoding="utf-8"))
    assert "parent_fiscal_bond_aud" not in res["inputs"]["assumptions"]  # no longer a sampled range


# ---------------------------------------------------------------------------
# Item 6: no stray data copies. Every file in data/ has a script that writes it.
# ---------------------------------------------------------------------------
def _writers_of(fname: str) -> list[str]:
    out = []
    for p in sorted((ROOT / "scripts").glob("*.py")):
        src = p.read_text(encoding="utf-8")
        if fname in src and ("write_text" in src or "json.dump(" in src):
            out.append(p.name)
    return out


def test_every_data_file_has_a_writer_script():
    """A file in data/ that no script writes is a stray copy (e.g. the old
    data/ndis_scenario_model.json, last written in Run 1.9e and read by nothing)."""
    for p in sorted((ROOT / "data").glob("*.json")):
        assert _writers_of(p.name), f"data/{p.name} has no writer script: delete it or regenerate it from one"


def test_ndis_reconciliation_files_are_checked_for_freshness():
    for cmd in (["scripts/scenario_model.py", "--check"], ["scripts/reconcile_run3b.py", "--check"]):
        proc = subprocess.run([sys.executable, str(ROOT / cmd[0]), *cmd[1:]], cwd=str(ROOT), capture_output=True, text=True)
        assert proc.returncode == 0, proc.stdout + proc.stderr
