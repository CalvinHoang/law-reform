"""
Static Citizen Web Page Generator (`scripts/build_site.py`)
===========================================================
Builds a zero-dependency, editorial-publication-style static HTML site
(GitHub Pages ready in `docs/`) directly from `packages/*/results.json`,
`diagnosis.md`, `bill.md`, `explanatory_memorandum.md`, `clause_map.json`,
and `sources/manifest.json`.

Design:
  - Style A (Editorial Publication): warm paper palette, serif headlines,
    clean sans body, tabular monospace figures, hairline rules.
  - Zero external Python or JS dependencies.
  - Interactive Optional Module toggles recalculate Ledger A (10-yr fiscal)
    and Ledger B (10-yr real GNI NPV7) live in the browser.
  - Gracefully handles an empty slate (e.g., before fresh v2 packages are built).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.check_package import LEGACY_PACKAGES, check_package  # noqa: E402

DEFAULT_OUT_DIR = ROOT / "docs"


# ============================================================================
# FORMATTING HELPERS
# ============================================================================
def fmt_b(val: float | None, *, signed: bool = True) -> str:
    if val is None:
        return "—"
    sign = "+" if signed and val > 0 else ("-" if val < 0 else "")
    return f"{sign}${abs(val):,.2f}B"


def fmt_aud(val: float | None, *, signed: bool = True) -> str:
    if val is None:
        return "—"
    sign = "+" if signed and val > 0 else ("-" if val < 0 else "")
    return f"{sign}${abs(val):,.0f}/yr"


def esc(text: Any) -> str:
    return html.escape("" if text is None else str(text), quote=True)


# ============================================================================
# LIGHTWEIGHT PURE-PYTHON MARKDOWN -> HTML RENDERER
# ============================================================================
def _inline_md(text: str) -> str:
    s = html.escape(text, quote=True)
    # Inline code first (protect content)
    code_spans: list[str] = []

    def _stash_code(m: re.Match[str]) -> str:
        code_spans.append(f"<code>{m.group(1)}</code>")
        return f"\x00CODE{len(code_spans) - 1}\x00"

    s = re.sub(r"`([^`]+)`", _stash_code, s)
    # Links [label](url)
    s = re.sub(
        r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
        r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
        s,
    )
    # Bold + italic
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    # Unstash code
    for idx, snippet in enumerate(code_spans):
        s = s.replace(f"\x00CODE{idx}\x00", snippet)
    return s


def render_markdown(md_text: str) -> str:
    """Convert standard Markdown (headings, tables, lists, blockquotes, fenced code) to HTML."""
    lines = md_text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Blank line
        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^[-*_]{3,}$", stripped):
            out.append("<hr>")
            i += 1
            continue

        # Fenced code block (used for OPC Bill statutory text)
        if stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # consume closing fence
            cls = "opc-bill-block" if lang in ("", "text", "opc") else f"code-block lang-{esc(lang)}"
            out.append(f'<pre class="{cls}"><code>{html.escape(chr(10).join(code_lines))}</code></pre>')
            continue

        # Headings
        hm = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if hm:
            lvl = min(len(hm.group(1)) + 1, 5)
            out.append(f"<h{lvl}>{_inline_md(hm.group(2).strip())}</h{lvl}>")
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            bq_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            out.append(f'<blockquote><p>{"<br>".join(_inline_md(x) for x in bq_lines)}</p></blockquote>')
            continue

        # Pipe table
        if "|" in stripped and i + 1 < n and re.match(r"^\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1].strip()):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2  # skip header + separator
            rows: list[list[str]] = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            th_html = "".join(f"<th>{_inline_md(c)}</th>" for c in header_cells)
            tr_html = "".join(
                "<tr>" + "".join(f"<td>{_inline_md(c)}</td>" for c in row) + "</tr>"
                for row in rows
            )
            out.append(f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table></div>')
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^\s*[-*]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*]\s+", "", lines[i]).strip())
                i += 1
            out.append("<ul>" + "".join(f"<li>{_inline_md(it)}</li>" for it in items) + "</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+\.\s+", "", lines[i]).strip())
                i += 1
            out.append("<ol>" + "".join(f"<li>{_inline_md(it)}</li>" for it in items) + "</ol>")
            continue

        # Paragraph
        para_lines: list[str] = [stripped]
        i += 1
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", ">", "```", "- ", "* "))
            and not re.match(r"^\d+\.\s+", lines[i].strip())
            and not re.match(r"^[-*_]{3,}$", lines[i].strip())
        ):
            para_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{_inline_md(' '.join(para_lines))}</p>")

    return "\n".join(out)


# ============================================================================
# SHARED EDITORIAL CSS (STYLE A)
# ============================================================================
CSS = """\
:root {
  --paper: #FAF9F6;
  --surface: #FFFFFF;
  --surface-tint: #F4F1EA;
  --ink: #1A1A18;
  --ink-muted: #5C5A54;
  --rule: #E4E0D8;
  --rule-strong: #C9C3B8;
  --accent: #1B4D3E;
  --accent-soft: #E9F1EE;
  --crimson: #8B2E2E;
  --crimson-soft: #F9ECEC;
  --amber: #8A5A00;
  --amber-soft: #FDF5E6;
  --font-serif: 'Newsreader', 'Iowan Old Style', Georgia, 'Times New Roman', serif;
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --font-mono: 'JetBrains Mono', 'SFMono-Regular', Consolas, Menlo, monospace;
}

* { box-sizing: border-box; }

html, body {
  margin: 0;
  padding: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 16px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}

a {
  color: var(--accent);
  text-decoration-thickness: 1px;
  text-underline-offset: 2px;
}
a:hover { color: #12362B; }

.container {
  max-width: 1080px;
  margin: 0 auto;
  padding: 0 24px 72px;
}

.masthead {
  border-bottom: 1px solid var(--rule-strong);
  padding: 20px 0;
  margin-bottom: 40px;
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}
.masthead-title {
  font-family: var(--font-serif);
  font-size: 1.35rem;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--ink);
  text-decoration: none;
}
.masthead-nav {
  display: flex;
  gap: 20px;
  font-size: 0.9rem;
  color: var(--ink-muted);
}
.masthead-nav a { color: var(--ink-muted); text-decoration: none; }
.masthead-nav a:hover { color: var(--ink); text-decoration: underline; }

.kicker {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--accent);
  margin: 0 0 10px;
}

h1 {
  font-family: var(--font-serif);
  font-size: clamp(2rem, 4vw, 2.75rem);
  font-weight: 500;
  line-height: 1.15;
  letter-spacing: -0.02em;
  margin: 0 0 16px;
}
h2 {
  font-family: var(--font-serif);
  font-size: 1.65rem;
  font-weight: 500;
  line-height: 1.25;
  margin: 44px 0 14px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--rule);
}
h3 {
  font-family: var(--font-serif);
  font-size: 1.25rem;
  font-weight: 600;
  margin: 28px 0 10px;
}

.lead {
  font-size: 1.1rem;
  color: var(--ink-muted);
  max-width: 760px;
  margin: 0 0 20px;
}

.floor-note {
  background: var(--surface-tint);
  border-left: 3px solid var(--accent);
  padding: 14px 18px;
  font-size: 0.92rem;
  color: var(--ink);
  margin: 20px 0 32px;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 16px;
  margin: 24px 0 36px;
}
.kpi-card {
  background: var(--surface);
  border: 1px solid var(--rule);
  padding: 18px 20px;
}
.kpi-label {
  font-size: 0.78rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--ink-muted);
  margin-bottom: 6px;
}
.kpi-value {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 1.7rem;
  font-weight: 600;
  color: var(--ink);
  line-height: 1.2;
}
.kpi-value.pos { color: var(--accent); }
.kpi-value.neg { color: var(--crimson); }
.kpi-sub {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 0.8rem;
  color: var(--ink-muted);
  margin-top: 6px;
}

.num {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  text-align: right;
  white-space: nowrap;
}

.table-wrap {
  width: 100%;
  overflow-x: auto;
  margin: 16px 0 28px;
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.93rem;
  background: var(--surface);
  border: 1px solid var(--rule);
}
th, td {
  padding: 12px 14px;
  border-bottom: 1px solid var(--rule);
  text-align: left;
  vertical-align: top;
}
th {
  font-size: 0.76rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--ink-muted);
  background: var(--surface-tint);
  font-weight: 600;
}
tbody tr:hover { background: #FCFBFA; }

.badge {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  padding: 2px 8px;
  border-radius: 2px;
  border: 1px solid transparent;
  vertical-align: middle;
}
.badge-pass { background: var(--accent-soft); color: var(--accent); border-color: #C5DDD5; }
.badge-warn { background: var(--amber-soft); color: var(--amber); border-color: #EBD4A7; }
.badge-rent { background: var(--surface-tint); color: var(--ink-muted); border-color: var(--rule-strong); }
.badge-adjust { background: var(--amber-soft); color: var(--amber); border-color: #EBD4A7; }
.badge-hardship { background: var(--crimson-soft); color: var(--crimson); border-color: #E5BDBD; }

.module-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 14px;
  margin: 16px 0 28px;
}
.module-card {
  background: var(--surface);
  border: 1px solid var(--rule);
  padding: 16px 18px;
  display: flex;
  gap: 12px;
  align-items: flex-start;
  cursor: pointer;
  transition: border-color 0.15s ease, background 0.15s ease;
}
.module-card:hover { border-color: var(--rule-strong); }
.module-card.active { border-color: var(--accent); background: var(--accent-soft); }
.module-card input[type="checkbox"] {
  margin-top: 4px;
  width: 16px;
  height: 16px;
  accent-color: var(--accent);
  cursor: pointer;
}
.module-title { font-weight: 600; font-size: 0.95rem; margin-bottom: 4px; }
.module-meta {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  color: var(--crimson);
  margin-bottom: 6px;
}
.module-risk { font-size: 0.86rem; color: var(--ink-muted); }

.tornado-row {
  display: grid;
  grid-template-columns: 230px 1fr 90px;
  gap: 12px;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid var(--rule);
  font-size: 0.88rem;
}
.tornado-name { font-family: var(--font-mono); font-size: 0.8rem; color: var(--ink); overflow-wrap: anywhere; }
.tornado-track { background: var(--surface-tint); height: 12px; position: relative; }
.tornado-fill { background: var(--accent); height: 100%; }

.tabs {
  display: flex;
  gap: 4px;
  border-bottom: 1px solid var(--rule-strong);
  margin-top: 36px;
  flex-wrap: wrap;
}
.tab-btn {
  background: transparent;
  border: 1px solid transparent;
  border-bottom: none;
  padding: 10px 16px;
  font-family: var(--font-sans);
  font-size: 0.92rem;
  font-weight: 500;
  color: var(--ink-muted);
  cursor: pointer;
  margin-bottom: -1px;
}
.tab-btn:hover { color: var(--ink); }
.tab-btn.active {
  background: var(--surface);
  color: var(--ink);
  border-color: var(--rule-strong);
  border-bottom: 1px solid var(--surface);
}
.tab-panel {
  display: none;
  background: var(--surface);
  border: 1px solid var(--rule-strong);
  border-top: none;
  padding: 28px 32px;
}
.tab-panel.active { display: block; }

.opc-bill-block {
  background: #FBFBF9;
  border: 1px solid var(--rule);
  border-left: 3px solid var(--ink-muted);
  padding: 18px 20px;
  overflow-x: auto;
  font-family: var(--font-mono);
  font-size: 0.84rem;
  line-height: 1.55;
  white-space: pre-wrap;
}
.code-block {
  background: var(--surface-tint);
  padding: 14px 16px;
  overflow-x: auto;
  font-family: var(--font-mono);
  font-size: 0.84rem;
}
blockquote {
  margin: 16px 0;
  padding: 10px 16px;
  border-left: 3px solid var(--rule-strong);
  background: var(--surface-tint);
  color: var(--ink-muted);
}

.empty-state {
  background: var(--surface);
  border: 1px dashed var(--rule-strong);
  padding: 36px 28px;
  text-align: center;
  margin: 24px 0 36px;
}
.empty-state h3 { margin-top: 0; }

.verify-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 16px;
  margin-top: 16px;
}
.verify-card {
  background: var(--surface);
  border: 1px solid var(--rule);
  padding: 18px 20px;
}
.verify-card h3 { margin-top: 0; font-size: 1.05rem; }
.verify-card p { font-size: 0.9rem; color: var(--ink-muted); margin-bottom: 0; }

footer {
  margin-top: 64px;
  padding-top: 20px;
  border-top: 1px solid var(--rule);
  font-size: 0.84rem;
  color: var(--ink-muted);
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

@media (max-width: 680px) {
  .tab-panel { padding: 18px 16px; }
  .tornado-row { grid-template-columns: 1fr; gap: 4px; }
}
"""


# ============================================================================
# DATA LOADING
# ============================================================================
def discover_packages(root: Path = ROOT) -> list[dict[str, Any]]:
    """Discover all non-legacy packages under `packages/` that have a `results.json`."""
    pkgs_dir = root / "packages"
    if not pkgs_dir.exists():
        return []

    manifest_by_id: dict[str, dict[str, Any]] = {}
    manifest_path = root / "sources" / "manifest.json"
    if manifest_path.exists():
        mdata = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in mdata.get("sources", []):
            sid = entry.get("id")
            if sid:
                manifest_by_id[sid] = entry

    records: list[dict[str, Any]] = []
    for p in sorted(pkgs_dir.iterdir()):
        if not p.is_dir() or p.name.startswith("_") or p.name in LEGACY_PACKAGES:
            continue
        res_path = p / "results.json"
        if not res_path.exists():
            continue
        res = json.loads(res_path.read_text(encoding="utf-8"))
        strict_errs = check_package(p.name, root=root, strict=True)

        # Extract core KPIs with safe defaults
        budget_central = res.get("budget_impact", {}).get("central", {})
        econ = res.get("economic_impact", {})
        econ_central = econ.get("central", {})
        mc = econ.get("gni_npv_7pct_mc", {})
        per_res_series = econ_central.get("gni_per_existing_resident_aud", [])
        yr10_per_res = float(per_res_series[-1]) if per_res_series else 0.0

        # Collect cited sources from clause_map + manifest
        clause_map_path = p / "clause_map.json"
        cited_sources: list[dict[str, Any]] = []
        if clause_map_path.exists():
            cm = json.loads(clause_map_path.read_text(encoding="utf-8"))
            seen_ids: set[str] = set()
            for key in ("source_id", "primary_source_id"):
                sid = cm.get(key)
                if sid and sid in manifest_by_id and sid not in seen_ids:
                    seen_ids.add(sid)
                    cited_sources.append(manifest_by_id[sid])
            for sec in cm.get("sections", []):
                if isinstance(sec, dict):
                    sid = sec.get("source_id")
                    if sid and sid in manifest_by_id and sid not in seen_ids:
                        seen_ids.add(sid)
                        cited_sources.append(manifest_by_id[sid])

        # Also scan config.py for get("source_id", ...)
        cfg_path = p / "config.py"
        if cfg_path.exists():
            cfg_txt = cfg_path.read_text(encoding="utf-8", errors="ignore")
            seen_ids = {s["id"] for s in cited_sources}
            for sid in re.findall(r'source_id\s*=\s*["\']([^"\']+)["\']', cfg_txt):
                if sid in manifest_by_id and sid not in seen_ids:
                    seen_ids.add(sid)
                    cited_sources.append(manifest_by_id[sid])
            for sid in re.findall(r'\bget\(\s*["\']([^"\']+)["\']', cfg_txt):
                if sid in manifest_by_id and sid not in seen_ids:
                    seen_ids.add(sid)
                    cited_sources.append(manifest_by_id[sid])

        is_conditional = res.get("package_mode") == "conditional_legislative_package"

        def _opt_float(d: dict, k: str) -> float | None:
            v = d.get(k)
            if v is None:
                return None if is_conditional else 0.0
            return float(v)

        pmeta = res.get("portfolio_meta") if isinstance(res.get("portfolio_meta"), dict) else {}
        touched_provs: list[str] = []
        if clause_map_path.exists():
            try:
                cm = json.loads(clause_map_path.read_text(encoding="utf-8"))
                statute_key = str(res.get("statute", p.name))
                for sec in cm.get("provisions", []):
                    if sec.get("section") is not None:
                        touched_provs.append(f"{statute_key}:s {sec['section']}")
            except Exception:
                pass

        records.append(
            {
                "id": p.name,
                "dir": p,
                "statute": res.get("statute", p.name),
                "package_mode": res.get("package_mode", "quantified_legislative_package"),
                "is_conditional": is_conditional,
                "portfolio_entry": {
                    "id": p.name,
                    "gni_npv7_b": _opt_float(econ_central, "npv_real_7pct_b"),
                    "exposed_sectors": pmeta.get("exposed_sectors") or [p.name],
                    "populations": pmeta.get("populations") or [],
                    "touched_provisions": pmeta.get("touched_provisions") or touched_provs,
                    "counterfactual": pmeta.get("counterfactual") or "",
                    "price_basis": pmeta.get("price_basis") or "",
                    "horizon": pmeta.get("horizon") or "",
                    "reconciled_with": pmeta.get("reconciled_with") or [],
                },
                "layer_1": res.get("layer_1_summary", {}),
                "fiscal_10yr_b": _opt_float(budget_central, "ten_year_net_nom_b"),
                "gni_npv7_b": _opt_float(econ_central, "npv_real_7pct_b"),
                "gni_npv3_b": _opt_float(econ_central, "npv_real_3pct_b"),
                "gni_npv10_b": _opt_float(econ_central, "npv_real_10pct_b"),
                "gni_p10_b": _opt_float(mc, "p10"),
                "gni_p50_b": _opt_float(mc, "p50"),
                "gni_p90_b": _opt_float(mc, "p90"),
                "yr10_per_resident_aud": yr10_per_res,
                "layer_2_label": econ.get(
                    "layer_2_label",
                    "Conditional legislative package — material economic effects remain unresolved."
                    if is_conditional
                    else "10-year static real GNI estimate (partial sourced subtotal unless lower-bound conditions are demonstrated).",
                ),
                "uncertainty_by_input": econ.get("uncertainty_by_input", []),
                "per_clause": res.get("per_clause", []),
                "optional_modules": res.get("optional_module_ledger", []),
                "strict_ok": len(strict_errs) == 0,
                "strict_errors": strict_errs,
                "diagnosis_md": (p / "diagnosis.md").read_text(encoding="utf-8") if (p / "diagnosis.md").exists() else "",
                "bill_md": (p / "bill.md").read_text(encoding="utf-8") if (p / "bill.md").exists() else "",
                "em_md": (p / "explanatory_memorandum.md").read_text(encoding="utf-8")
                if (p / "explanatory_memorandum.md").exists()
                else "",
                "cited_sources": cited_sources,
            }
        )

    records.sort(key=lambda r: r["gni_npv7_b"] if r["gni_npv7_b"] is not None else -1e9, reverse=True)
    return records


# ============================================================================
# HTML TEMPLATES
# ============================================================================
def _page_shell(*, title: str, rel_root: str, body_html: str, extra_js: str = "") -> str:
    built_at = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return f"""<!DOCTYPE html>
<html lang="en-AU">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)} — Law Reform</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{rel_root}assets/style.css">
</head>
<body>
  <div class="container">
    <header class="masthead">
      <a class="masthead-title" href="{rel_root}index.html">Law Reform</a>
      <nav class="masthead-nav">
        <a href="{rel_root}index.html">Federal Slate</a>
        <a href="{rel_root}index.html#verification">Verification Standard</a>
        <a href="https://github.com/CalvinHoang/law-reform" target="_blank" rel="noopener noreferrer">Source Repository</a>
      </nav>
    </header>
    {body_html}
    <footer>
      <span>Generated deterministically from canonical <code>packages/*/results.json</code> files.</span>
      <span>Built {built_at} · 10-year static real GNI estimate (scope labelled per package)</span>
    </footer>
  </div>
  {f'<script>{extra_js}</script>' if extra_js else ''}
</body>
</html>
"""


def render_index(records: list[dict[str, Any]]) -> str:
    from scripts.portfolio_reconcile import reconcile_portfolio

    quant_records = [r for r in records if not r.get("is_conditional") and r["gni_npv7_b"] is not None]
    strict_count = sum(1 for r in records if r["strict_ok"])

    portfolio_entries = [
        r.get("portfolio_entry")
        or {
            "id": r["id"],
            "gni_npv7_b": r.get("gni_npv7_b"),
            "exposed_sectors": r.get("exposed_sectors") or [],
            "populations": r.get("populations") or [],
            "touched_provisions": r.get("touched_provisions") or [],
            "counterfactual": r.get("counterfactual") or "",
            "price_basis": r.get("price_basis") or "",
            "horizon": r.get("horizon") or "",
            "reconciled_with": r.get("reconciled_with") or [],
        }
        for r in records
    ]
    portfolio = reconcile_portfolio(portfolio_entries) if len(records) > 1 else None

    # Withhold multi-package aggregate totals whenever portfolio reconciliation fails OR any pair
    # of quantified packages lacks explicit cross-package reconciliation, OR when no quantified
    # packages exist (e.g., all conditional).
    unreconciled_multi = False
    if len(records) > 1:
        if portfolio is not None and not portfolio["ok"]:
            unreconciled_multi = True
        elif len(quant_records) > 1:
            rec_pairs = {
                frozenset([str(e["id"]), str(o)])
                for e in portfolio_entries
                for o in (e.get("reconciled_with") or [])
            }
            for i in range(len(quant_records)):
                for j in range(i + 1, len(quant_records)):
                    if frozenset([str(quant_records[i]["id"]), str(quant_records[j]["id"])]) not in rec_pairs:
                        unreconciled_multi = True

    withhold_aggregate = unreconciled_multi or (len(quant_records) == 0)
    allow_interactive_sum = (len(records) == 1 and not withhold_aggregate) or (
        len(records) > 1 and not withhold_aggregate and len(quant_records) == len(records)
    )

    tot_fiscal = None if withhold_aggregate else sum(r["fiscal_10yr_b"] for r in quant_records if r["fiscal_10yr_b"] is not None)
    tot_gni = None if withhold_aggregate else sum(r["gni_npv7_b"] for r in quant_records if r["gni_npv7_b"] is not None)
    tot_p10 = (
        quant_records[0]["gni_p10_b"]
        if (not withhold_aggregate and len(quant_records) == 1)
        else None
    )
    tot_p90 = (
        quant_records[0]["gni_p90_b"]
        if (not withhold_aggregate and len(quant_records) == 1)
        else None
    )
    tot_per_res = None if withhold_aggregate else sum(r["yr10_per_resident_aud"] for r in quant_records if r["yr10_per_resident_aud"] is not None)

    if records:
        rows_html = []
        for r in records:
            if r.get("is_conditional"):
                badge = '<span class="badge badge-warn">Conditional Legislative Package</span>'
            else:
                badge = (
                    '<span class="badge badge-pass">Strict Gates 1–8 ✓</span>'
                    if r["strict_ok"]
                    else '<span class="badge badge-warn">Draft / Pending Strict</span>'
                )
            step = esc(r["layer_1"].get("primary_step", "delete")).upper()
            thesis = esc(r["layer_1"].get("frontier_thesis", ""))
            if len(thesis) > 165:
                thesis = thesis[:162].rstrip() + "…"
            dfisc = f"{r['fiscal_10yr_b']:.6f}" if r["fiscal_10yr_b"] is not None else "0.000000"
            dgni = f"{r['gni_npv7_b']:.6f}" if r["gni_npv7_b"] is not None else "0.000000"
            dp10 = f"{r['gni_p10_b']:.6f}" if r["gni_p10_b"] is not None else "0.000000"
            dp90 = f"{r['gni_p90_b']:.6f}" if r["gni_p90_b"] is not None else "0.000000"
            dres = f"{r['yr10_per_resident_aud']:.6f}" if r["yr10_per_resident_aud"] is not None else "0.000000"
            gni_cell = (
                "<strong>Unresolved (conditional)</strong>"
                if r["gni_npv7_b"] is None
                else f"<strong>{fmt_b(r['gni_npv7_b'])}</strong><div style=\"font-size:0.76rem;color:var(--ink-muted);\">{fmt_b(r['gni_p10_b'])} to {fmt_b(r['gni_p90_b'])}</div>"
            )
            cb_attr = "checked" if (allow_interactive_sum and not r.get("is_conditional")) else "disabled"
            rows_html.append(
                f"""<tr>
                  <td>
                    <input type="checkbox" class="pkg-toggle" {cb_attr}
                      data-fiscal="{dfisc}"
                      data-gni="{dgni}"
                      data-p10="{dp10}"
                      data-p90="{dp90}"
                      data-res="{dres}"
                      aria-label="Include {esc(r['id'])}">
                  </td>
                  <td>
                    <a href="packages/{esc(r['id'])}.html"><strong>{esc(r['statute'])}</strong></a>
                    <div style="font-size:0.84rem;color:var(--ink-muted);margin-top:4px;">{thesis}</div>
                  </td>
                  <td><span class="badge badge-rent">{step}</span></td>
                  <td class="num">{'Unresolved' if r['fiscal_10yr_b'] is None else fmt_b(r['fiscal_10yr_b'])}</td>
                  <td class="num">{gni_cell}</td>
                  <td class="num">{'—' if r['yr10_per_resident_aud'] is None else fmt_aud(r['yr10_per_resident_aud'])}</td>
                  <td>{badge}</td>
                </tr>"""
            )
        agg_f_cls = "pos" if (tot_fiscal is not None and tot_fiscal >= 0) else ("neg" if tot_fiscal is not None else "")
        agg_g_cls = "pos" if (tot_gni is not None and tot_gni >= 0) else ("neg" if tot_gni is not None else "")
        agg_f_txt = "Withheld" if tot_fiscal is None else fmt_b(tot_fiscal)
        agg_g_txt = "Withheld" if tot_gni is None else fmt_b(tot_gni)
        agg_band_txt = (
            "Withheld (unreconciled portfolio)"
            if withhold_aggregate
            else (
                f"P10–P90: {fmt_b(tot_p10)} to {fmt_b(tot_p90)}"
                if (tot_p10 is not None and tot_p90 is not None)
                else "Joint portfolio interval requires joint simulation"
            )
        )
        agg_res_txt = "Withheld" if tot_per_res is None else fmt_aud(tot_per_res)
        portfolio_notice = ""
        if unreconciled_multi:
            reasons = (portfolio or {}).get("conflicts") or [
                "Cross-package overlaps and interactions have not been reconciled; aggregate totals and interactive sums are withheld."
            ]
            portfolio_notice = (
                '<div class="floor-note" id="portfolio-withheld-note">'
                "<strong>Portfolio Aggregation Withheld:</strong> "
                + esc("; ".join(reasons))
                + "</div>"
            )
        slate_section = f"""
        {portfolio_notice}
        <div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-label">10-Yr Net Fiscal (Ledger A)</div>
            <div class="kpi-value {agg_f_cls}" id="agg-fiscal">{agg_f_txt}</div>
            <div class="kpi-sub">Charter of Budget Honesty (nom.)</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">10-Yr Real GNI Estimate (Ledger B)</div>
            <div class="kpi-value {agg_g_cls}" id="agg-gni">{agg_g_txt}</div>
            <div class="kpi-sub" id="agg-band">{agg_band_txt}</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Yr-10 Gain / Existing Resident</div>
            <div class="kpi-value {'pos' if tot_per_res is not None else ''}" id="agg-res">{agg_res_txt}</div>
            <div class="kpi-sub">Real annual GNI level lift</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Strict Gate Status</div>
            <div class="kpi-value">{strict_count} / {len(records)}</div>
            <div class="kpi-sub">OPC Bill + SHA-256 + AST gates</div>
          </div>
        </div>

        <h2>Federal Reform Slate</h2>
        <p style="color:var(--ink-muted);font-size:0.92rem;margin-top:-6px;">
          {'Interactive portfolio totals are disabled until cross-package overlaps are reconciled. ' if not allow_interactive_sum else ''}Click any Act to inspect its OPC Exposure Draft Bill, Optional Module toggles, losers table, and SHA-256 source ledger.
        </p>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th style="width:36px;">On</th>
                <th>Statute &amp; Delete-First Thesis</th>
                <th>Step</th>
                <th class="num">10-Yr Fiscal</th>
                <th class="num">10-Yr GNI NPV7 (P10–P90)</th>
                <th class="num">Yr-10 / Resident</th>
                <th>Verification</th>
              </tr>
            </thead>
            <tbody>
              {''.join(rows_html)}
            </tbody>
          </table>
        </div>
        """
    else:
        slate_section = """
        <div class="empty-state">
          <h3>Fresh v2 Federal Slate In Progress</h3>
          <p class="lead" style="margin:0 auto 12px;">
            The v2 <code>--strict</code> engine and site generator are ready. New Delete-first Federal reform packages will appear here automatically as each package passes Gates 1–8 and Stage 6.5 Dual Blind Review.
          </p>
          <p style="font-family:var(--font-mono);font-size:0.82rem;color:var(--ink-muted);margin:0;">
            Run: <code>python scripts/build_site.py</code> after adding packages under <code>packages/&lt;name&gt;/</code>
          </p>
        </div>
        """

    body = f"""
    <p class="kicker">Australia's Legislative Operating System</p>
    <h1>Delete-First, Enactable Legislative Reforms for Frontier Productivity</h1>
    <p class="lead">
      Every proposal below is drafted to Australian Commonwealth Office of Parliamentary Counsel (OPC) standards, backed by SHA-256 hashed primary Acts and ABS/Budget data, and evaluated on one transparent objective: <strong>real Gross National Income per existing resident</strong>.
    </p>
    <div class="floor-note">
      <strong>Evidentiary Scope:</strong> Dollar figures on this site report 10-year static real GNI per existing resident (7% real discount rate) computed via auditable building blocks. Sourced subtotals are partial estimates unless omitted adverse channels are bounded; unquantified effects remain explicitly unresolved rather than coerced to zero. Compensation and safety floors sit in severable Optional Modules you can toggle on each law's page.
    </div>

    {slate_section}

    <h2 id="verification">How Every Proposal Is Verified</h2>
    <div class="verify-grid">
      <div class="verify-card">
        <h3>1. Zero Typed-In Numbers</h3>
        <p>AST checks fail any model containing bare numeric literals. Every input enters via <code>get()</code> (SHA-256 primary source), <code>convention()</code>, <code>derive()</code>, or an explicitly banded <code>assumption()</code>.</p>
      </div>
      <div class="verify-card">
        <h3>2. Two Separated Ledgers</h3>
        <p>Charter of Budget Honesty fiscal impact (Ledger A) is never confused with real GNI per existing resident (Ledger B). Transfers are never counted as free economic gains.</p>
      </div>
      <div class="verify-card">
        <h3>3. Collision-Audited OPC Bills</h3>
        <p>Every draft Bill is checked against current Federal Register compilations and uncommenced Amending Acts, with verbatim <code>Omit</code>, <code>Substitute</code>, and <code>Repeal</code> clauses.</p>
      </div>
      <div class="verify-card">
        <h3>4. Dual Blind Review</h3>
        <p>Two zero-history adversarial passes—an Economic/Structural Auditor and a Four-Persona Legal Stress Tester—must clear every <code>MUST-FIX</code> loophole before publication.</p>
      </div>
    </div>
    """

    js = "" if not allow_interactive_sum else """
    (function() {
      const toggles = Array.from(document.querySelectorAll('.pkg-toggle'));
      if (!toggles.length) return;
      const fmtB = (v) => (v > 0 ? '+' : v < 0 ? '-' : '') + '$' + Math.abs(v).toLocaleString('en-AU', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + 'B';
      const fmtAud = (v) => (v > 0 ? '+' : v < 0 ? '-' : '') + '$' + Math.round(Math.abs(v)).toLocaleString('en-AU') + '/yr';
      function update() {
        let f = 0, g = 0, res = 0, count = 0;
        let singleP10 = null, singleP90 = null;
        for (const cb of toggles) {
          if (!cb.checked) continue;
          count++;
          f += parseFloat(cb.dataset.fiscal || '0');
          g += parseFloat(cb.dataset.gni || '0');
          res += parseFloat(cb.dataset.res || '0');
          if (count === 1) {
            singleP10 = parseFloat(cb.dataset.p10 || '0');
            singleP90 = parseFloat(cb.dataset.p90 || '0');
          }
        }
        const elF = document.getElementById('agg-fiscal');
        const elG = document.getElementById('agg-gni');
        const elB = document.getElementById('agg-band');
        const elR = document.getElementById('agg-res');
        if (elF) { elF.textContent = fmtB(f); elF.className = 'kpi-value ' + (f >= 0 ? 'pos' : 'neg'); }
        if (elG) { elG.textContent = fmtB(g); elG.className = 'kpi-value ' + (g >= 0 ? 'pos' : 'neg'); }
        if (elB) {
          if (count === 0) {
            elB.textContent = 'No packages selected';
          } else if (count === 1 && singleP10 !== null && singleP90 !== null) {
            elB.textContent = 'P10–P90: ' + fmtB(singleP10) + ' to ' + fmtB(singleP90);
          } else {
            elB.textContent = 'Joint portfolio interval requires joint simulation';
          }
        }
        if (elR) { elR.textContent = fmtAud(res); }
      }
      toggles.forEach(cb => cb.addEventListener('change', update));
    })();
    """
    return _page_shell(title="Federal Reform Slate", rel_root="", body_html=body, extra_js=js)


def render_package_page(r: dict[str, Any]) -> str:
    badge = (
        '<span class="badge badge-pass">Strict Gates 1–8 ✓</span>'
        if r["strict_ok"]
        else '<span class="badge badge-warn">Draft / Pending Strict</span>'
    )
    step = esc(r["layer_1"].get("primary_step", "delete")).upper()
    thesis = esc(r["layer_1"].get("frontier_thesis", ""))

    # Optional modules HTML
    mods = r["optional_modules"]
    if mods:
        mod_cards = []
        for idx, m in enumerate(mods):
            mf = float(m.get("ten_year_fiscal_nom_b", 0.0))
            mg = float(m.get("gni_npv_7pct_b", 0.0))
            mod_cards.append(
                f"""<label class="module-card" for="mod-{idx}">
                  <input type="checkbox" id="mod-{idx}" class="mod-toggle"
                    data-fiscal="{mf:.6f}" data-gni="{mg:.6f}">
                  <div>
                    <div class="module-title">{esc(m.get('module_id', f'Module {idx+1}'))}: {esc(m.get('title', ''))}</div>
                    <div class="module-meta">Fiscal: {fmt_b(mf)} · GNI NPV7: {fmt_b(mg)}</div>
                    <div class="module-risk">{esc(m.get('risk_addressed', ''))}</div>
                  </div>
                </label>"""
            )
        modules_html = f"""
        <h2>Optional Modules (Off by Default)</h2>
        <p style="color:var(--ink-muted);font-size:0.92rem;margin-top:-6px;">
          The core Bill maximises GNI per existing resident. Toggle any severable transition, compensation, or safety schedule below to see its exact fiscal and GNI cost.
        </p>
        <div class="module-list">{''.join(mod_cards)}</div>
        """
    else:
        modules_html = ""

    # Per-clause + losers table
    clause_rows = []
    for c in r["per_clause"]:
        cmc = c.get("gni_npv_7pct_mc", {})
        losers_html = []
        for lsr in c.get("losers", []):
            lcls = str(lsr.get("class", "rent")).lower()
            bcls = "badge-hardship" if "cannot" in lcls else ("badge-adjust" if "adjust" in lcls else "badge-rent")
            losers_html.append(
                f'<div style="margin-bottom:4px;"><span class="badge {bcls}">{esc(lcls)}</span> {esc(lsr.get("group", ""))}</div>'
            )
        clause_rows.append(
            f"""<tr>
              <td><strong>{esc(c.get('clause_unit', ''))}</strong></td>
              <td class="num">{fmt_b(c.get('budget_10yr_net_nom_b'))}</td>
              <td class="num">
                <strong>{fmt_b(c.get('gni_npv_7pct_central_b'))}</strong>
                <div style="font-size:0.76rem;color:var(--ink-muted);">{fmt_b(cmc.get('p10'))} to {fmt_b(cmc.get('p90'))}</div>
              </td>
              <td>{''.join(losers_html) or '—'}</td>
            </tr>"""
        )

    # Top 6 OAT sensitivity drivers (share of squared sensitivity swings)
    from core.band import read_sensitivity_share_pct

    oat = sorted(r["uncertainty_by_input"], key=lambda x: float(x.get("swing_b", 0.0)), reverse=True)[:6]
    max_swing = max((float(x.get("swing_b", 0.0)) for x in oat), default=1.0) or 1.0
    tornado_rows = []
    for item in oat:
        sw = float(item.get("swing_b", 0.0))
        pct_w = min(100.0, (sw / max_swing) * 100.0)
        vshare = read_sensitivity_share_pct(item)
        vshare_str = f"{vshare:.0f}%" if vshare is not None else "—"
        tornado_rows.append(
            f"""<div class="tornado-row">
              <div class="tornado-name">{esc(item.get('input', ''))}</div>
              <div class="tornado-track"><div class="tornado-fill" style="width:{pct_w:.1f}%"></div></div>
              <div class="num">{fmt_b(sw, signed=False)} <span style="color:var(--ink-muted);font-size:0.75rem;" title="Share of squared sensitivity swings">({vshare_str})</span></div>
            </div>"""
        )

    # Cited SHA-256 sources table
    if r["cited_sources"]:
        src_rows = []
        for s in r["cited_sources"]:
            url = s.get("url", "")
            title_cell = (
                f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(s.get("title", s.get("id", "")))}</a>'
                if url
                else esc(s.get("title", s.get("id", "")))
            )
            sha = str(s.get("sha256", ""))
            src_rows.append(
                f"""<tr>
                  <td><code>{esc(s.get('id', ''))}</code></td>
                  <td>{title_cell}</td>
                  <td><code>{esc(sha[:16])}…</code></td>
                </tr>"""
            )
        sources_html = f"""
        <div class="table-wrap">
          <table>
            <thead><tr><th>Source ID</th><th>Primary Document</th><th>SHA-256 (Prefix)</th></tr></thead>
            <tbody>{''.join(src_rows)}</tbody>
          </table>
        </div>
        """
    else:
        sources_html = "<p style='color:var(--ink-muted);'>See <code>sources/manifest.json</code> in the repository for full SHA-256 verification records.</p>"

    f_cls = "pos" if (r["fiscal_10yr_b"] is not None and r["fiscal_10yr_b"] >= 0) else ("neg" if r["fiscal_10yr_b"] is not None else "")
    g_cls = "pos" if (r["gni_npv7_b"] is not None and r["gni_npv7_b"] >= 0) else ("neg" if r["gni_npv7_b"] is not None else "")
    f_disp = "Unresolved (conditional)" if r["fiscal_10yr_b"] is None else fmt_b(r["fiscal_10yr_b"])
    g_disp = "Unresolved (conditional)" if r["gni_npv7_b"] is None else fmt_b(r["gni_npv7_b"])
    f_base = f"{r['fiscal_10yr_b']:.6f}" if r["fiscal_10yr_b"] is not None else "0.000000"
    g_base = f"{r['gni_npv7_b']:.6f}" if r["gni_npv7_b"] is not None else "0.000000"

    body = f"""
    <p class="kicker"><a href="../index.html">← Federal Reform Slate</a> · {step} · {badge}</p>
    <h1>{esc(r['statute'])}</h1>
    <p class="lead">{thesis}</p>
    <div class="floor-note">
      <strong>Layer 2 Accounting Scope:</strong> {esc(r['layer_2_label'])}
    </div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">10-Yr Net Fiscal (Ledger A)</div>
        <div class="kpi-value {f_cls}" id="pkg-fiscal" data-base="{f_base}">{f_disp}</div>
        <div class="kpi-sub" id="pkg-fiscal-delta">Core maximal Bill (0 modules on)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">10-Yr Real GNI NPV7 (Ledger B)</div>
        <div class="kpi-value {g_cls}" id="pkg-gni" data-base="{g_base}">{g_disp}</div>
        <div class="kpi-sub">{'Unresolved pending causal evidence' if r['gni_npv7_b'] is None else f"P10–P90: {fmt_b(r['gni_p10_b'])} to {fmt_b(r['gni_p90_b'])}"}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Yr-10 Gain / Existing Resident</div>
        <div class="kpi-value pos">{'—' if r['yr10_per_resident_aud'] is None else fmt_aud(r['yr10_per_resident_aud'])}</div>
        <div class="kpi-sub">Real annual level lift</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Discount Rate Sensitivity</div>
        <div class="kpi-value" style="font-size:1.15rem;">{fmt_b(r['gni_npv3_b'])} / {fmt_b(r['gni_npv10_b'])}</div>
        <div class="kpi-sub">Real NPV at 3% / 10%</div>
      </div>
    </div>

    {modules_html}

    <h2>Clause Breakdown &amp; Explicit Losers</h2>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Schedule / Clause</th>
            <th class="num">10-Yr Fiscal</th>
            <th class="num">10-Yr GNI NPV7 (P10–P90)</th>
            <th>Who Loses (Explicit)</th>
          </tr>
        </thead>
        <tbody>{''.join(clause_rows)}</tbody>
      </table>
    </div>

    <h2>Top Assumptions Driving Uncertainty</h2>
    <p style="color:var(--ink-muted);font-size:0.9rem;margin-top:-6px;">
      One-at-a-time (OAT) swing in 10-year real GNI NPV7 between each assumption's low and high bound.
    </p>
    <div style="background:var(--surface);border:1px solid var(--rule);padding:12px 18px;">
      {''.join(tornado_rows) or '<p style="color:var(--ink-muted);">No OAT sensitivity rows recorded.</p>'}
    </div>

    <div class="tabs" role="tablist">
      <button class="tab-btn active" data-tab="tab-bill" role="tab">Exposure Draft Bill (OPC)</button>
      <button class="tab-btn" data-tab="tab-em" role="tab">Explanatory Memorandum</button>
      <button class="tab-btn" data-tab="tab-diag" role="tab">Four-Lens Diagnosis</button>
      <button class="tab-btn" data-tab="tab-src" role="tab">Sources &amp; SHA-256 Audit</button>
    </div>
    <div class="tab-panel active" id="tab-bill">{render_markdown(r['bill_md'])}</div>
    <div class="tab-panel" id="tab-em">{render_markdown(r['em_md'])}</div>
    <div class="tab-panel" id="tab-diag">{render_markdown(r['diagnosis_md'])}</div>
    <div class="tab-panel" id="tab-src">
      <h3>SHA-256 Verified Primary Sources</h3>
      {sources_html}
    </div>
    """

    js = """
    (function() {
      const fmtB = (v) => (v > 0 ? '+' : v < 0 ? '-' : '') + '$' + Math.abs(v).toLocaleString('en-AU', {minimumFractionDigits: 2, maximumFractionDigits: 2}) + 'B';
      const modChecks = Array.from(document.querySelectorAll('.mod-toggle'));
      const elF = document.getElementById('pkg-fiscal');
      const elG = document.getElementById('pkg-gni');
      const elSub = document.getElementById('pkg-fiscal-delta');
      if (modChecks.length && elF && elG) {
        const baseF = parseFloat(elF.dataset.base || '0');
        const baseG = parseFloat(elG.dataset.base || '0');
        function recalc() {
          let df = 0, dg = 0, count = 0;
          for (const cb of modChecks) {
            const card = cb.closest('.module-card');
            if (cb.checked) {
              df += parseFloat(cb.dataset.fiscal || '0');
              dg += parseFloat(cb.dataset.gni || '0');
              count++;
              if (card) card.classList.add('active');
            } else if (card) {
              card.classList.remove('active');
            }
          }
          const nf = baseF + df;
          const ng = baseG + dg;
          elF.textContent = fmtB(nf);
          elF.className = 'kpi-value ' + (nf >= 0 ? 'pos' : 'neg');
          elG.textContent = fmtB(ng);
          elG.className = 'kpi-value ' + (ng >= 0 ? 'pos' : 'neg');
          if (elSub) {
            elSub.textContent = count === 0
              ? 'Core maximal Bill (0 modules on)'
              : count + ' optional module(s) on (Δ ' + fmtB(df) + ' fiscal, ' + fmtB(dg) + ' GNI)';
          }
        }
        modChecks.forEach(cb => cb.addEventListener('change', recalc));
      }

      const tabBtns = Array.from(document.querySelectorAll('.tab-btn'));
      const panels = Array.from(document.querySelectorAll('.tab-panel'));
      tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
          tabBtns.forEach(b => b.classList.remove('active'));
          panels.forEach(p => p.classList.remove('active'));
          btn.classList.add('active');
          const target = document.getElementById(btn.dataset.tab);
          if (target) target.classList.add('active');
        });
      });
    })();
    """
    return _page_shell(title=r["statute"], rel_root="../", body_html=body, extra_js=js)


# ============================================================================
# SITE BUILDER ENTRYPOINT
# ============================================================================
def build_site(*, root: Path = ROOT, out_dir: Path = DEFAULT_OUT_DIR) -> list[Path]:
    """Generate the complete static citizen site into `out_dir`."""
    records = discover_packages(root=root)

    assets_dir = out_dir / "assets"
    pkg_out_dir = out_dir / "packages"
    assets_dir.mkdir(parents=True, exist_ok=True)
    pkg_out_dir.mkdir(parents=True, exist_ok=True)

    # Remove stale package HTML files no longer in `packages/`
    active_html = {f"{r['id']}.html" for r in records}
    for old_html in pkg_out_dir.glob("*.html"):
        if old_html.name not in active_html:
            old_html.unlink()

    written: list[Path] = []
    css_path = assets_dir / "style.css"
    css_path.write_text(CSS, encoding="utf-8")
    written.append(css_path)

    index_path = out_dir / "index.html"
    index_path.write_text(render_index(records), encoding="utf-8")
    written.append(index_path)

    for r in records:
        p_path = pkg_out_dir / f"{r['id']}.html"
        p_path.write_text(render_package_page(r), encoding="utf-8")
        written.append(p_path)

    return written


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the static citizen web site from packages/*/results.json.")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory (default: docs/)")
    args = ap.parse_args()

    written = build_site(root=ROOT, out_dir=args.out_dir)
    print(f"SITE BUILT OK ({len(written)} files written to {args.out_dir})")
    for p in written:
        print(f"  - {p.relative_to(ROOT) if p.is_relative_to(ROOT) else p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
