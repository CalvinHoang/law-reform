"""
Tests for Static Citizen Web Page Generator (`tests/test_build_site.py`)
========================================================================
Verifies:
  1. Empty-slate rendering produces valid HTML with placeholder banner and CSS.
  2. Populated package rendering emits index + per-package page with live
     Optional Module toggles, OPC Bill block, tornado drivers, losers, and
     SHA-256 source ledger.
  3. Markdown renderer handles OPC fenced code blocks, tables, lists, and
     escapes raw HTML to prevent XSS.
  4. Rebuilding cleans up stale `packages/<removed>.html` files.
"""

from __future__ import annotations

import json
from pathlib import Path

from scripts.build_site import build_site, render_markdown


def _write_synthetic_package(root: Path, pkg_name: str = "demo_act") -> None:
    (root / "sources").mkdir(parents=True, exist_ok=True)
    (root / "sources" / "manifest.json").write_text(
        json.dumps(
            {
                "sources": [
                    {
                        "id": "demo_primary_act",
                        "title": "Demo Act 2020 (Cth)",
                        "url": "https://www.legislation.gov.au/C2020A00001",
                        "sha256": "a" * 64,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    pkg_dir = root / "packages" / pkg_name
    pkg_dir.mkdir(parents=True, exist_ok=True)
    (pkg_dir / "clause_map.json").write_text(
        json.dumps({"primary_source_id": "demo_primary_act", "sections": [{"section": "10", "source_id": "demo_primary_act"}]}),
        encoding="utf-8",
    )
    (pkg_dir / "diagnosis.md").write_text(
        "# Diagnosis\n\n## Price Theory\nWedge.\n\n## Public Finance\nMEB.\n\n## Public Choice\nCapture.\n\n## Law and Economics\nLitigation.\n",
        encoding="utf-8",
    )
    (pkg_dir / "bill.md").write_text(
        "# Exposure Draft Bill\n\n```text\n1  Section 10\nRepeal the section.\n```\n",
        encoding="utf-8",
    )
    (pkg_dir / "explanatory_memorandum.md").write_text("# Explanatory Memorandum\n\nExplains Schedule 1.\n", encoding="utf-8")
    (pkg_dir / "results.json").write_text(
        json.dumps(
            {
                "package_id": pkg_name,
                "statute": "Demo Act 2020 (Cth)",
                "layer_1_summary": {
                    "primary_step": "delete",
                    "frontier_thesis": "Deleting section 10 removes entry gatekeeping.",
                },
                "budget_impact": {"central": {"ten_year_net_nom_b": 1.5}},
                "economic_impact": {
                    "central": {
                        "npv_real_3pct_b": 12.0,
                        "npv_real_7pct_b": 10.0,
                        "npv_real_10pct_b": 8.5,
                        "gni_per_existing_resident_aud": [50.0, 60.0],
                    },
                    "gni_npv_7pct_mc": {"p10": 5.0, "p50": 9.8, "central": 10.0, "p90": 16.0},
                    "uncertainty_by_input": [
                        {"input": "demo_wedge_pct", "swing_b": 8.0, "variance_share_pct": 75.0},
                    ],
                },
                "per_clause": [
                    {
                        "clause_unit": "Schedule 1 (Repeal s 10)",
                        "budget_10yr_net_nom_b": 1.5,
                        "gni_npv_7pct_central_b": 10.0,
                        "gni_npv_7pct_mc": {"p10": 5.0, "p50": 9.8, "p90": 16.0},
                        "losers": [{"group": "Licensed gatekeepers", "class": "rent"}],
                    }
                ],
                "optional_module_ledger": [
                    {
                        "module_id": "Module A",
                        "title": "12-Month Transition Support",
                        "default_state": "off",
                        "ten_year_fiscal_nom_b": -0.25,
                        "gni_npv_7pct_b": -0.08,
                        "risk_addressed": "Short-run adjustment friction.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )


def test_build_site_empty_slate(tmp_path: Path):
    (tmp_path / "packages").mkdir()
    out_dir = tmp_path / "site_out"
    written = build_site(root=tmp_path, out_dir=out_dir)

    assert (out_dir / "index.html").exists()
    assert (out_dir / "assets" / "style.css").exists()
    assert len(written) == 2
    idx_html = (out_dir / "index.html").read_text(encoding="utf-8")
    assert "Law Reform" in idx_html
    assert "Fresh v2 Federal Slate In Progress" in idx_html


def test_build_site_populated_package_renders_modules_bill_and_sources(tmp_path: Path):
    _write_synthetic_package(tmp_path, "demo_act")
    out_dir = tmp_path / "site_out"
    build_site(root=tmp_path, out_dir=out_dir)

    idx_html = (out_dir / "index.html").read_text(encoding="utf-8")
    assert "Demo Act 2020 (Cth)" in idx_html
    assert "+$10.00B" in idx_html
    assert "packages/demo_act.html" in idx_html

    pkg_html = (out_dir / "packages" / "demo_act.html").read_text(encoding="utf-8")
    assert "Module A: 12-Month Transition Support" in pkg_html
    assert 'class="mod-toggle"' in pkg_html
    assert "Licensed gatekeepers" in pkg_html
    assert "demo_wedge_pct" in pkg_html
    assert "Repeal the section." in pkg_html
    assert "demo_primary_act" in pkg_html
    assert "aaaaaaaaaaaaaaaa" in pkg_html


def test_build_site_removes_stale_package_html(tmp_path: Path):
    _write_synthetic_package(tmp_path, "demo_act")
    out_dir = tmp_path / "site_out"
    stale = out_dir / "packages" / "removed_pkg.html"
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_text("stale", encoding="utf-8")

    build_site(root=tmp_path, out_dir=out_dir)
    assert not stale.exists()
    assert (out_dir / "packages" / "demo_act.html").exists()


def test_render_markdown_escapes_html_and_formats_opc_blocks():
    md = "# Title <script>alert(1)</script>\n\n```text\n1  Section 5\nOmit \"old\", substitute \"new\".\n```\n"
    rendered = render_markdown(md)
    assert "<script>" not in rendered
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in rendered
    assert 'class="opc-bill-block"' in rendered
    assert "Omit &quot;old&quot;, substitute &quot;new&quot;." in rendered


def test_render_markdown_pipe_table_and_lists():
    md = "| Col A | Col B |\n|---|---|\n| 1 | **two** |\n\n- item one\n- item two\n"
    rendered = render_markdown(md)
    assert "<table>" in rendered
    assert "<strong>two</strong>" in rendered
    assert "<ul><li>item one</li><li>item two</li></ul>" in rendered
