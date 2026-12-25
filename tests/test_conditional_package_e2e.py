"""
End-to-End Conditional Legislative Package & Publication Portfolio Tests
========================================================================
Demonstrates completion through ACTUAL production entry points (`render_package_docs`,
`check_package(..., strict=True)`, `build_site`) rather than isolated helpers:
  1. An entirely qualitative conditional legislative package (`package_mode: "conditional_legislative_package"`)
     with a complete operative OPC Bill (`amendments.json` + `bill.template.md`), Explanatory Memorandum,
     constitutional/human-rights/scrutiny assessment (`bill_parts.json`), pre-drafting blind critic
     records (`critic_objections.json`, `author_responses.json`, `critic_verdicts.json`), `claims.json`
     (all economic effects unresolved — ZERO fabricated GNI/GDP/MC numbers), and hashed `.docx` Act
     passes `check_package(pkg, strict=True, root=tmp_path) == []` AND renders cleanly via `build_site()`.
  2. Mutating the Bill (contradicting `amendments.json` or breaking OPC elements) STILL FAILS
     `check_package(pkg, strict=True, root=tmp_path)` — proving conditional status NEVER weakens
     legislative, OPC, or blind-critic checks.
  3. Publishing multiple unreconciled packages through `build_site()` withholds aggregate benefits,
     uncertainty intervals, and interactive JS totals on `index.html`.
"""

from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _make_docx(path: Path, paras: list[tuple[str, str]]) -> None:
    body = "".join(
        f'<w:p><w:pPr><w:pStyle w:val="{st}"/></w:pPr><w:r><w:t>{txt}</w:t></w:r></w:p>'
        if st
        else f"<w:p><w:r><w:t>{txt}</w:t></w:r></w:p>"
        for st, txt in paras
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("word/document.xml", xml)


def _build_qualitative_conditional_package(tmp_path: Path, pkg_name: str = "synth_licensing") -> Path:
    """Create a complete synthetic qualitative conditional legislative package under tmp_path."""
    from scripts.critic_packet import build_critic_packet
    from scripts.law_tools import extract_docx_structure
    from scripts.render_package_docs import render_package_docs

    # Copy canonical theory_reference.md so Gate 2 & Gate 10 resolve theory codes in tmp_path
    tref_src = ROOT / ".agents" / "skills" / "legislative-fiscal-reform" / "references" / "theory_reference.md"
    tref_dst = tmp_path / ".agents" / "skills" / "legislative-fiscal-reform" / "references" / "theory_reference.md"
    tref_dst.parent.mkdir(parents=True, exist_ok=True)
    tref_dst.write_text(tref_src.read_text(encoding="utf-8"), encoding="utf-8")

    # 1. Hashed primary sources: synthetic principal Act (.docx) + Budget paper (.txt)
    act_docx = tmp_path / "sources" / "raw" / "C2026C99999_synth_act.docx"
    _make_docx(
        act_docx,
        [
            ("ActHead2", "Part II\u2014Permits"),
            ("ActHead5", "10  Mandatory pre-approval permit"),
            ("", "(1) A person must not operate without a permit granted by the Minister."),
            ("", "(2) The Minister may refuse a permit on any ground."),
        ],
    )
    act_txt = tmp_path / "sources" / "extracted" / "synth_act.txt"
    act_txt.parent.mkdir(parents=True, exist_ok=True)
    act_txt.write_text(
        "Part II Permits\n10 Mandatory pre-approval permit\n"
        "(1) A person must not operate without a permit granted by the Minister.\n"
        "(2) The Minister may refuse a permit on any ground.\n",
        encoding="utf-8",
    )
    bp2_raw = tmp_path / "sources" / "raw" / "budget_2026_27_bp2.txt"
    bp2_raw.write_text("Budget Paper No. 2 2026-27\nLine 2: No measure touches synthetic licensing permits.\n", encoding="utf-8")
    bp2_ext = tmp_path / "sources" / "extracted" / "budget_2026_27_bp2.txt"
    bp2_ext.write_text(bp2_raw.read_text(encoding="utf-8"), encoding="utf-8")

    manifest = {
        "sources": [
            {
                "id": "synth_act_2020",
                "title": "Synthetic Licensing Act 2020 (Cth)",
                "register_id": "C2026C99999",
                "total_volumes": 1,
                "volume": 1,
                "local_path": "sources/raw/C2026C99999_synth_act.docx",
                "extracted_path": "sources/extracted/synth_act.txt",
                "sha256": _sha256(act_docx),
            },
            {
                "id": "budget_2026_27_bp2",
                "title": "Budget Paper No. 2 2026-27",
                "local_path": "sources/raw/budget_2026_27_bp2.txt",
                "extracted_path": "sources/extracted/budget_2026_27_bp2.txt",
                "sha256": _sha256(bp2_raw),
            },
        ]
    }
    (tmp_path / "sources" / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    pkg = tmp_path / "packages" / pkg_name
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")

    # 2. law_index.json & clause_map.json
    vs = extract_docx_structure(act_docx, volume_id="synth_act_2020")
    law_index = {
        "act": "Synthetic Licensing Act 2020",
        "structure": [{"kind": "Part", "id": "II", "path": "synth_act_2020:Part II"}],
        "instruments": {"instruments": []},
    }
    (pkg / "law_index.json").write_text(json.dumps(law_index, indent=2), encoding="utf-8")
    (pkg / "clause_map.json").write_text(
        json.dumps(
            {
                "sources": ["synth_act_2020", "budget_2026_27_bp2"],
                "provisions": [{"section": "10", "source_id": "synth_act_2020", "summary": "Mandatory pre-approval permit"}],
                "external_dependency_audit": {
                    "coverage_status": "no_dependencies_found_within_coverage",
                    "searched_corpora": ["sources/manifest.json (synthetic test corpus)"],
                    "dependencies": [],
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 3. exploration_status.json (pending_migration exempts synthetic fixture from explorer cards cleanly)
    (pkg / "exploration_status.json").write_text(
        json.dumps(
            {
                "status": "pending_migration",
                "reason": "Synthetic conditional legislative package test fixture verifying production workflow end-to-end without fabricated economic figures.",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 4. diagnosis.md (all 4 lenses)
    (pkg / "diagnosis.md").write_text(
        "# Four-Lens Diagnosis (Synthetic Fixture)\n\n"
        "## Price theory\nSection 10 creates an entry barrier through discretionary pre-approval permits (M1, M8).\n\n"
        "## Public finance\nPermit administration costs and potential deadweight loss remain unquantified pending microdata (M7).\n\n"
        "## Public choice\nUnbounded ministerial discretion under subsection 10(2) creates capture and discretion-creep risk (D1, D2).\n\n"
        "## Law and economics\nNotify-and-enforce rules lower touchpoints relative to discretionary ex ante permits (D3).\n",
        encoding="utf-8",
    )

    # 5. amendments.json (structured OPC repeal of subsection 10(2) + omit in 10(1))
    amendments = {
        "short_title": "Synthetic Licensing Amendment (Notify-First) Bill 2027",
        "long_title": "A Bill for an Act to amend the Synthetic Licensing Act 2020, and for related purposes.",
        "principal_act": "Synthetic Licensing Act 2020",
        "commencement_rows": [{"provisions": "Schedules 1 and 2", "commencement": "Day after Royal Assent"}],
        "schedules": [
            {
                "schedule_id": "1",
                "title": "Repeal discretionary refusal power",
                "items": [
                    {
                        "item_num": "1",
                        "target_path": "synth_act_2020:Part II/s 10",
                        "target_label": "Subsection 10(2)",
                        "sub_target": {"kind": "subsection", "id": "(2)"},
                        "action": "repeal",
                    }
                ],
            }
        ],
    }
    (pkg / "amendments.json").write_text(json.dumps(amendments, indent=2), encoding="utf-8")

    # 6. config.py & model.py (ZERO bare numeric literals; conditional_legislative_package with NO fabricated GNI/MC!)
    (pkg / "config.py").write_text(
        '"""Synthetic conditional package config."""\n'
        "MECHANISMS = [\n"
        "    {\n"
        '        "id": "synth_s1_repeal_discretion",\n'
        '        "part_id": "Part II",\n'
        '        "clause_unit": "Schedule 1 — Repeal discretionary refusal power",\n'
        '        "block": "compliance_cost",\n'
        '        "theory_codes": ["M1", "D1", "D3"],\n'
        '        "sections": ["10"],\n'
        '        "additionality": {\n'
        '            "booked_sources": ["budget_2026_27_bp2"],\n'
        '            "search_terms": ["licensing permit", "pre-approval"],\n'
        '            "overlap": "none",\n'
        '            "reason": "Checked Budget Paper No. 2 2026-27 line 2; no booked Commonwealth budget measure amends or repeals section 10 of the Synthetic Licensing Act 2020 so zero overlap exists.",\n'
        "        },\n"
        '        "losers": [\n'
        '            {"group": "Incumbent permit holders protected from entry", "class": "rent", "mechanism": "Removal of discretionary refusal power lowers entry barriers"}\n'
        "        ],\n"
        "    }\n"
        "]\n",
        encoding="utf-8",
    )
    (pkg / "model.py").write_text(
        '"""Synthetic conditional package runner (zero fabricated economic numbers)."""\n'
        "from __future__ import annotations\n"
        "import argparse\n"
        "import json\n"
        "import sys\n"
        "from pathlib import Path\n\n"
        "ROOT = Path(__file__).resolve().parents[2]\n"
        f"REPO_ROOT = Path({str(ROOT)!r})\n"
        "for _p in (str(ROOT), str(REPO_ROOT)):\n"
        "    if _p not in sys.path:\n"
        "        sys.path.insert(0, _p)\n\n"
        "from core.data_entry import structural\n\n"
        "CLAUSE_SAVING_FUNCS = ()\n\n"
        "def evaluate_options(*, root: Path = ROOT) -> dict:\n"
        "    opt = {\n"
        '        "identified_floor_npv_7pct_b": None,\n'
        '        "inputs_used": [],\n'
        '        "scenario_or_breakeven": {"switching_note": "Qualitative conditional package; no credible monetary estimate available"},\n'
        "    }\n"
        "    return {\n"
        '        "parts": {"Part II": {"keep": opt, "narrow": opt, "repeal": opt}},\n'
        '        "whole_scheme_redesign": opt,\n'
        "    }\n\n"
        "def build_results(*, root: Path = ROOT) -> dict:\n"
        "    from scripts.bill_parts import annotate_results\n"
        '    zero_share = structural("zero_unsourced_share", value=0, reason="Conditional package has zero unsourced inputs in identified_floor.").central\n'
        "    payload = {\n"
        '        "statute": "Synthetic Licensing Act 2020 (Cth) — Qualitative Conditional Fixture",\n'
        '        "package_mode": "conditional_legislative_package",\n'
        '        "layer_1_summary": {\n'
        '            "primary_step": "delete",\n'
        '            "frontier_thesis": "Delete unbounded ministerial refusal discretion under subsection 10(2) while retaining core statutory notice.",\n'
        "        },\n"
        '        "inputs": {"sourced": {}, "conventions": {}, "structural": {}, "policy": {}, "assumptions": {}},\n'
        '        "budget_impact": {"unquantified": True, "central": {}},\n'
        '        "economic_impact": {\n'
        '            "central": {},\n'
        '            "identified_floor": {\n'
        '                "npv_real_7pct_b": None,\n'
        '                "unsourced_share_pct": zero_share,\n'
        '                "inputs_used": [],\n'
        '                "label": "Unresolved — qualitative conditional legislative package",\n'
        "            },\n"
        '            "scenario_or_breakeven": [{"harm_range_b": None, "note": "Unquantified switching condition"}],\n'
        "        },\n"
        '        "per_clause": [\n'
        "            {\n"
        '                "clause_unit": "Schedule 1 — Repeal discretionary refusal power",\n'
        '                "sections": ["10"],\n'
        '                "budget_10yr_net_nom_b": None,\n'
        '                "gni_npv_7pct_central_b": None,\n'
        '                "losers": [{"group": "Incumbent permit holders", "class": "rent"}],\n'
        "            }\n"
        "        ],\n"
        "    }\n"
        '    pkg_dir = root / "packages" / "' + pkg_name + '"\n'
        '    if (pkg_dir / "bill.template.md").exists():\n'
        "        return annotate_results(payload, pkg_dir, root=root)\n"
        "    return payload\n\n"
        "def main() -> int:\n"
        "    ap = argparse.ArgumentParser()\n"
        '    ap.add_argument("--check", action="store_true")\n'
        "    args = ap.parse_args()\n"
        '    out_path = Path(__file__).resolve().parent / "results.json"\n'
        "    fresh = json.dumps(build_results(root=Path(__file__).resolve().parents[2]), indent=2) + '\\n'\n"
        "    if args.check:\n"
        '        if not out_path.exists() or out_path.read_text(encoding="utf-8") != fresh:\n'
        '            print("STALE")\n'
        "            return 1\n"
        '        print("FRESH")\n'
        "        return 0\n"
        '    out_path.write_text(fresh, encoding="utf-8")\n'
        "    return 0\n\n"
        'if __name__ == "__main__":\n'
        "    raise SystemExit(main())\n",
        encoding="utf-8",
    )

    # 7. claims.json (100% qualitative conditional_legislative_package — ZERO fabricated numbers!)
    claims = {
        "schema_version": "1.0",
        "regime": "Synthetic Licensing Act 2020 (Qualitative Conditional Fixture)",
        "assessment_status": "conditional_legislative_package",
        "preferred_option": "narrow",
        "baseline": {
            "as_of_date": "2026-12-25",
            "description": "Enacted Synthetic Licensing Act 2020 section 10 prior to reform.",
            "enacted_changes": [],
            "booked_measures": [],
        },
        "claims": [
            {
                "claim_id": "SYNTH_C1",
                "provision": "Part II s 10(2)",
                "option": "narrow",
                "baseline": "Enacted section 10",
                "outcome": "gni_per_capita",
                "units": "AUD_billions_npv_7pct",
                "horizon": "10_years",
                "source_locators": [],
                "evidence_class": "unsupported",
                "result_type": "qualitative_or_unresolved",
                "value_status": "unknown",
                "value": None,
                "scope_label": None,
                "upstream_input_ids": [],
                "limitations": "No administrative refusal dataset exists to quantify entry gains.",
                "reversal_test": "Re-evaluate if post-repeal safety or compliance failures exceed entry gains.",
                "missing_reason": "No empirical refusal counts or entry elasticity data are published for this synthetic regime.",
                "next_test": "Track post-commencement entrant counts and enforcement actions over 24 months.",
                "reviewer_decision": "accepted",
                "publishable_wording": "GNI impact of repealing ministerial refusal discretion remains unquantified (qualitative conditional package).",
            }
        ],
    }
    (pkg / "claims.json").write_text(json.dumps(claims, indent=2), encoding="utf-8")

    # 8. options.json & options_computed.json (null floors — zero fabricated numbers!)
    opt_eval = {
        "what_it_costs": "Administrative processing and uncertainty costs of ministerial discretion.",
        "what_it_protects": "Ex ante screening of unqualified applicants under subsection 10(2).",
        "dynamic_effects": "Lower entry barriers and reduced regulatory uncertainty for new entrants.",
        "durability": {"likelihood_to_last": "High — statutory repeal", "reversal_cost": "Medium — requires Act"},
        "identified_floor_npv_7pct_b": None,
        "scenario_or_breakeven": {"switching_note": "Qualitative conditional package; no credible monetary estimate available"},
        "expected_growth_assessment": "Positive directional expectation from removing unbounded discretion, subject to unresolved empirical magnitude.",
    }
    options = {
        "package": pkg_name,
        "regime_scope": {
            "law_kind": "regulatory",
            "primary_base": {"label": "Synthetic Licensing Regime", "value_b": None, "source_id": "synth_act_2020"},
            "booked_measures": [],
        },
        "parts": [
            {
                "part_id": "Part II",
                "index_parts": ["synth_act_2020:Part II"],
                "title": "Part II — Permits",
                "sections": ["10"],
                "options": {"keep": opt_eval, "narrow": opt_eval, "repeal": opt_eval},
                "selected_option": "narrow",
                "selection_reason": "Narrowing repeals unbounded subsection 10(2) discretion while retaining basic statutory notice.",
            }
        ],
        "whole_scheme_redesign": dict(opt_eval, title="Full notify-only licensing registry", selected=False),
        "package_coherence": {
            "overlaps_checked": True,
            "conflicts_checked": True,
            "summary": "Single-provision amendment with no internal conflicts or cross-schedule overlaps.",
        },
    }
    (pkg / "options.json").write_text(json.dumps(options, indent=2), encoding="utf-8")
    (pkg / "options_computed.json").write_text(
        json.dumps(
            {
                "parts": {
                    "Part II": {
                        k: {
                            "identified_floor_npv_7pct_b": None,
                            "inputs_used": [],
                            "scenario_or_breakeven": {"switching_note": "Qualitative conditional package; no credible monetary estimate available"},
                        }
                        for k in ("keep", "narrow", "repeal")
                    }
                },
                "whole_scheme_redesign": {
                    "identified_floor_npv_7pct_b": None,
                    "inputs_used": [],
                    "scenario_or_breakeven": {"switching_note": "Qualitative conditional package; no credible monetary estimate available"},
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 9. bill_parts.json + templates (complete OPC Bill + EM + constitutional/human-rights/scrutiny)
    bill_parts = {
        "notes_on_clauses": {
            "Schedule 1": {
                "overview": "Schedule 1 repeals unbounded ministerial refusal discretion under subsection 10(2) while retaining the statutory notice requirement in subsection 10(1).",
                "items": {
                    "Item 1": {
                        "explanation": "Item 1 repeals subsection 10(2) of the Synthetic Licensing Act 2020 so the Minister can no longer refuse a permit on unbounded discretionary grounds, narrowing executive discretion while keeping subsection 10(1) intact and fully enforceable.",
                        "reason": "Removing unbounded refusal discretion reduces regulatory uncertainty and capture risk without weakening baseline statutory compliance obligations (M1, D1, D3).",
                    }
                },
            }
        },
        "human_rights": {
            "overview": "This Bill is compatible with the human rights and freedoms recognised or declared in the international instruments listed in the Human Rights (Parliamentary Scrutiny) Act 2011 because repealing arbitrary executive refusal discretion strengthens predictability, procedural fairness, and equal treatment for all applicants.",
            "conclusion": "compatible",
            "conclusion_reasoning": "Because Schedule 1 removes unbounded ministerial refusal discretion under subsection 10(2) while preserving the transparent statutory notice rule in subsection 10(1) and full judicial review remedies, the Bill promotes equal treatment and imposes no new limitations on any human right.",
            "schedules": {
                "Schedule 1": {
                    "engaged": [
                        {
                            "right": "work",
                            "effect": "promotes",
                            "analysis": "Repealing unbounded discretionary refusal power under subsection 10(2) lowers arbitrary entry barriers for prospective licensees and promotes equal opportunity to work while retaining statutory compliance obligations under subsection 10(1).",
                        }
                    ]
                }
            },
        },
        "scrutiny": {
            "overview": "No new delegated legislation, strict liability offences, or retrospective burdens are created by Schedule 1.",
            "issues": {
                "broad_discretion": [
                    {
                        "units": ["Schedule 1"],
                        "response": "Schedule 1 reduces rather than expands executive discretion by repealing subsection 10(2), removing the Minister's unbounded refusal power while preserving objective statutory notice under subsection 10(1).",
                    }
                ],
                "review_rights": [
                    {
                        "units": ["Schedule 1"],
                        "response": "Repealing subsection 10(2) removes an arbitrary refusal power without curtailing any existing merits or judicial review right under the ADJR Act 1977 or section 75(v) of the Constitution.",
                    }
                ],
            },
            "review_rights": {
                "Schedule 1": {
                    "decisions": [
                        {
                            "decision": "Repeal of ministerial refusal power under subsection 10(2)",
                            "review": "merits_review",
                            "justification": "Removing unbounded refusal discretion eliminates arbitrary adverse decisions while preserving all existing merits and judicial review pathways for compliance decisions under subsection 10(1).",
                        }
                    ]
                }
            },
        },
        "constitutional_basis": {
            "head_of_power": "Corporations power (s 51(xx)) and trade and commerce power (s 51(i)) of the Constitution.",
            "primary_authority": ["New South Wales v Commonwealth (Work Choices) (2006) 229 CLR 1"],
            "strongest_challenge": "Potential scope limit if applied to purely intrastate non-corporate sole traders.",
            "residual_uncertainty": "Requires AGS constitutional clearance prior to parliamentary introduction.",
        },
        "delivery_path": {
            "dispositions": {},
            "other_intergovernmental_dependencies": [],
            "none_reason": "Purely Commonwealth statutory amendment administered directly by the portfolio department with no State or Territory funding agreements, bilateral schedules, or State delivery dependencies.",
        },
        "financial_impact_statement": "Financial impact is unquantified (qualitative conditional legislative package; see claims.json).",
    }
    (pkg / "bill_parts.json").write_text(json.dumps(bill_parts, indent=2), encoding="utf-8")

    (pkg / "bill.template.md").write_text(
        "# Exposure Draft — Synthetic Licensing Amendment (Notify-First) Bill 2027\n\n"
        "A Bill for an Act to amend the *Synthetic Licensing Act 2020*, and for related purposes.\n\n"
        "**The Parliament of Australia enacts:**\n\n"
        "### Section 1 Short title\n"
        "This Act is the *Synthetic Licensing Amendment (Notify-First) Act 2027*.\n\n"
        "### Section 2 Commencement\n"
        "This Act commences on the day after Royal Assent.\n\n"
        "### Section 3 Schedules\n"
        "Legislation specified in a Schedule is amended or repealed as set out in that Schedule.\n\n"
        "### Transitional and savings provisions\n"
        "Amendments apply prospectively to applications lodged on or after commencement.\n\n"
        "{{part:amendment_schedules}}\n",
        encoding="utf-8",
    )
    (pkg / "explanatory_memorandum.template.md").write_text(
        "# Explanatory Memorandum — Synthetic Licensing Amendment (Notify-First) Bill 2027\n\n"
        "{{part:financial_impact}}\n\n"
        "{{part:delivery_path}}\n\n"
        "{{part:notes_on_clauses}}\n\n"
        "{{part:human_rights}}\n\n"
        "{{part:scrutiny}}\n",
        encoding="utf-8",
    )

    # 10. Generate results.json via model.py and render bill.md / explanatory_memorandum.md
    import importlib.util

    spec = importlib.util.spec_from_file_location("_synth_mod", pkg / "model.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    res_payload = mod.build_results(root=tmp_path)
    (pkg / "results.json").write_text(json.dumps(res_payload, indent=2) + "\n", encoding="utf-8")

    rendered = render_package_docs(pkg_name, root=tmp_path)
    for name, text in rendered.items():
        (pkg / f"{name}.md").write_text(text, encoding="utf-8")

    # 11. Pre-drafting blind critic files matching live critic packet SHA-256
    _, pkt_sha = build_critic_packet(pkg)
    objs = [
        {"id": f"CRIT-{i}", "category": cat, "target": "Part II", "objection": f"Substantive blind critic challenge on {cat}."}
        for i, cat in enumerate(("leading_option", "status_quo", "source_fit", "missed_bigger_reform"), start=1)
    ]
    resps = [
        {"id": f"CRIT-{i}", "author_action": "rebutted_with_evidence", "author_response": f"Detailed statutory and institutional response to CRIT-{i}."}
        for i in range(1, 5)
    ]
    verds = [
        {"id": f"CRIT-{i}", "critic_verdict": "resolved", "critic_verdict_reason": f"Response meets CRIT-{i} under conditional package scope."}
        for i in range(1, 5)
    ]
    (pkg / "critic_objections.json").write_text(
        json.dumps(
            {
                "critic_blind_to_author_argument": True,
                "packet_sha256": pkt_sha,
                "independent_ranking": {"Part II": ["narrow", "repeal", "keep"]},
                "objections": objs,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (pkg / "author_responses.json").write_text(json.dumps({"responses": resps}, indent=2), encoding="utf-8")
    (pkg / "critic_verdicts.json").write_text(
        json.dumps({"packet_sha256": pkt_sha, "published_unresolved_ids": [], "verdicts": verds}, indent=2),
        encoding="utf-8",
    )
    return pkg


def test_e2e_qualitative_conditional_package_passes_strict_and_renders_honestly(tmp_path: Path):
    """End-to-end production test: qualitative conditional package passes check_package(--strict) and build_site()."""
    from scripts.build_site import build_site
    from scripts.check_package import check_package

    pkg = _build_qualitative_conditional_package(tmp_path, "synth_licensing")
    errs = check_package("synth_licensing", root=tmp_path, strict=True)
    assert errs == [], f"Unexpected strict errors on qualitative conditional package: {errs}"

    # Render through actual production build_site()
    out_dir = tmp_path / "docs_out"
    build_site(root=tmp_path, out_dir=out_dir)
    idx_html = (out_dir / "index.html").read_text(encoding="utf-8")
    pkg_html = (out_dir / "packages" / "synth_licensing.html").read_text(encoding="utf-8")
    assert "Conditional Legislative Package" in idx_html
    assert "Unresolved (conditional)" in idx_html
    assert "Unresolved (conditional)" in pkg_html
    assert "$0.00B" not in pkg_html

    # Negative check: breaking bill.md MUST STILL FAIL strict check (conditional never bypasses legal checks!)
    (pkg / "bill.md").write_text("# Broken Bill\nRepeal everything.\n", encoding="utf-8")
    broken_errs = check_package("synth_licensing", root=tmp_path, strict=True)
    assert any("Gate 21" in e or "Gate 7" in e or "Gate 9" in e for e in broken_errs)


def test_build_site_withholds_unreconciled_portfolio_aggregates_and_interactive_js(tmp_path: Path):
    """Publication output must withhold aggregate benefits, P10-P90, and interactive JS sums for unreconciled packages."""
    from scripts.build_site import render_index

    def _pkg_rec(pid: str, gni: float, sectors: list[str], reconciled_with: list[str] | None = None) -> dict:
        return {
            "id": pid,
            "statute": f"Synthetic Act {pid}",
            "is_conditional": False,
            "layer_1": {"primary_step": "delete", "frontier_thesis": "Synthetic thesis."},
            "fiscal_10yr_b": 1.0,
            "gni_npv7_b": gni,
            "gni_npv3_b": gni * 1.2,
            "gni_npv10_b": gni * 0.8,
            "gni_p10_b": gni * 0.5,
            "gni_p50_b": gni,
            "gni_p90_b": gni * 1.5,
            "yr10_per_resident_aud": 50.0,
            "layer_2_label": "Partial estimate.",
            "strict_ok": True,
            "portfolio_entry": {
                "id": pid,
                "gni_npv7_b": gni,
                "exposed_sectors": sectors,
                "populations": [],
                "touched_provisions": [],
                "counterfactual": "enacted_2026",
                "price_basis": "real_2025_26",
                "horizon": "10_years",
                "reconciled_with": reconciled_with or [],
            },
        }

    # Unreconciled overlapping packages -> aggregate totals & interactive JS MUST be withheld!
    html_unrec = render_index([_pkg_rec("a", 2.0, ["transport"]), _pkg_rec("b", 3.0, ["transport"])])
    assert "Portfolio Aggregation Withheld" in html_unrec
    assert "Withheld (unreconciled portfolio)" in html_unrec
    assert "addEventListener('change', update)" not in html_unrec
    assert "+$5.00B" not in html_unrec

    # Explicitly reconciled disjoint packages -> point sum shown, but summed P10-P90 still withheld (both HTML and JS)!
    html_rec = render_index([_pkg_rec("a", 2.0, ["transport"], ["b"]), _pkg_rec("b", 3.0, ["housing"], ["a"])])
    assert "Portfolio Aggregation Withheld" not in html_rec
    assert "+$5.00B" in html_rec
    assert "Joint portfolio interval requires joint simulation" in html_rec
    assert "p10 +=" not in html_rec and "p90 +=" not in html_rec
