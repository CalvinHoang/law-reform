"""
General Package Gate (`scripts/check_package.py`)
=================================================
Run by an AI agent before reporting any non-legacy package, and in CI for every
non-legacy package under `packages/`.

Fails when ANY of the 6 Step 3(c) gate conditions is violated:
  1. Unwrapped numeric literals: a number in `packages/<x>/*.py` is not entered
     through `get` / `convention` / `assumption` / `derive`.
  2. Theory codes: a mechanism in `config.py` / `config.json` cites no theory code
     or cites a code not present in `references/theory_reference.md`.
  3. Four lenses: `diagnosis.md` is missing any of the four lenses (Price theory,
     Public finance, Public choice, Law & economics) or leaves a lens empty.
  4. Recipe rule (by location): any `.py` file in `packages/<x>/` computes outside
     blocks, recipes, `derive`, or registered `CLAUSE_SAVING_FUNCS`.
  5. Results file: `results.json` lacks either output (`budget_impact` or
     `economic_impact`), the per-clause table with `losers`, or uncertainty ranges
     (`p10`/`p90`).
  8. Freshness (CLI, every package checked): `packages/<x>/model.py` must expose
     `build_results(*, root)`; its fresh payload must equal the committed `results.json`.
  9. Bill/EM from data: `bill.md` / `explanatory_memorandum.md` must be rendered from
     `*.template.md` by `scripts/render_package_docs.py`; a template may hold no bare
     number outside `{{...}}` placeholders except section/provision references, Act
     titles with their year, and register identifiers; rendered files must be fresh.
  10. Bill parts (`scripts/bill_parts.py`): the EM template carries the five generated parts
     ({{part:financial_impact}}, notes_on_clauses, human_rights, scrutiny, delivery_path);
     `bill_parts.json` answers every Bill item, every right and scrutiny matter the text engages,
     and every consent provision the Bill relies on, with no boilerplate or typed figures; a
     schedule needing State agreement is contingent in results.json and has a draft IGA.
  1b, 4b, 11, 12, 13 (`scripts/engine_gates.py`): no self-cancelling derives; registered clause
     functions hold at most one operation; results carry a commencement-aware timeline with
     nothing booked before commencement; every mechanism declares additionality against booked
     Budget measures; no idea card disappears without a logged resolution (redesign before drop).
  14-17 (`scripts/ambition.py`): a sourced cost-driver map before ideation and every structural
     lever covered or ruled out with a reason; no drop for lack of a source and a fidelity note
     when a mechanism falls below its card; a stated reason when the Budget effect is under 5% of
     ten years of program spend; a fresh sized shortlist (`shortlist.md`).
  7. Single writer (run with --all): any module other than `packages/<x>/model.py`
     that names `results.json` and writes files.
  6. Sources & clause map: a cited source is not hashed in `sources/manifest.json`
     (or its SHA-256 fails verification), or a cited statutory section is missing
     from `clause_map.json`.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.blocks.recipe_rule import check_recipe_rule  # noqa: E402
from core.data_entry import check_no_unwrapped_literals  # noqa: E402
from scripts.bill_parts import check_bill_parts  # noqa: E402
from scripts.ambition import check_ambition  # noqa: E402
from scripts.bill_checks import check_bill_integrity  # noqa: E402
from scripts.engine_gates import (  # noqa: E402
    check_additionality,
    check_clause_funcs,
    check_critic_log,
    check_idea_attrition,
    check_options_matrix,
    check_timeline,
    check_two_tier_results,
    find_self_cancelling_derives,
)
from scripts.law_tools import check_complete_volumes  # noqa: E402
from scripts.render_package_docs import check_package_docs  # noqa: E402

THEORY_REF_PATH = ROOT / ".agents" / "skills" / "legislative-fiscal-reform" / "references" / "theory_reference.md"
LEGACY_PACKAGES = {"ndis"}
# Pre-upgrade packages grandfathered before the full-volume/options/critic/Bill-check engine upgrade.
# Every new package must satisfy all upgraded gates (no other packages may be added here).
LEGACY_PRE_UPGRADE_PACKAGES = {"migration"}
# Files that keep the old bare-literal tolerance (0, 1, 100, 1000, 1e9), named one by one.
# Only legacy NDIS. Run 4 item 4: nothing else may be added without Calvin's approval
# (tests/test_single_source_run4.py pins this set).
LEGACY_LITERAL_FILES: dict[str, str] = {
    "packages/ndis/**": (
        "Legacy NDIS package predating the block design; kept as the working reference and "
        "regression check until the NDIS means-test redraft moves it onto blocks."
    ),
}


def is_legacy_literal_file(rel_posix: str) -> bool:
    """True only for files named in LEGACY_LITERAL_FILES."""
    import fnmatch

    return any(fnmatch.fnmatch(rel_posix, pat) for pat in LEGACY_LITERAL_FILES)

FOUR_LENSES: list[tuple[str, re.Pattern[str]]] = [
    ("price_theory", re.compile(r"^#{1,3}\s+.*price\s+theory", re.I | re.M)),
    ("public_finance", re.compile(r"^#{1,3}\s+.*public\s+finance", re.I | re.M)),
    ("public_choice", re.compile(r"^#{1,3}\s+.*public\s+choice", re.I | re.M)),
    ("law_and_economics", re.compile(r"^#{1,3}\s+.*law\s*(?:&|and)\s*economics", re.I | re.M)),
]


def load_valid_theory_codes(theory_ref_path: Path = THEORY_REF_PATH) -> set[str]:
    txt = theory_ref_path.read_text(encoding="utf-8")
    return set(re.findall(r"\b([MCD]\d+)\b", txt))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _extract_lens_body(text: str, pat: re.Pattern[str]) -> str | None:
    m = pat.search(text)
    if not m:
        return None
    rest = text[m.end():]
    nxt = re.search(r"^#{1,3}\s+", rest, re.M)
    body = rest[: nxt.start()] if nxt else rest
    return body.strip()


def _load_mechanisms(pkg_dir: Path) -> tuple[list[dict], list[str]]:
    """Load mechanism list from `config.json` or `config.py` (`MECHANISMS`)."""
    errors: list[str] = []
    cfg_json = pkg_dir / "config.json"
    if cfg_json.exists():
        data = json.loads(cfg_json.read_text(encoding="utf-8"))
        mechs = data.get("mechanisms")
        if not isinstance(mechs, list) or not mechs:
            errors.append(f"{cfg_json.name}: missing non-empty 'mechanisms' list")
            return [], errors
        return mechs, errors

    cfg_py = pkg_dir / "config.py"
    if cfg_py.exists():
        spec = importlib.util.spec_from_file_location(f"_pkg_cfg_{pkg_dir.name}", cfg_py)
        if spec is None or spec.loader is None:
            return [], [f"Could not import {cfg_py}"]
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mechs = getattr(mod, "MECHANISMS", None)
        if not isinstance(mechs, list) or not mechs:
            errors.append(f"{cfg_py.name}: missing non-empty MECHANISMS list")
            return [], errors
        return mechs, errors

    return [], [f"Missing config.py or config.json in {pkg_dir}"]


def _extract_registered_clause_funcs(src: str) -> set[str]:
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == "CLAUSE_SAVING_FUNCS":
                    val = ast.literal_eval(node.value)
                    return set(val)
    return set()


def check_package(
    pkg_name: str,
    *,
    root: Path = ROOT,
    theory_ref_path: Path = THEORY_REF_PATH,
    strict: bool = False,
) -> list[str]:
    """Run Gates 1-6 (and Gates 7-8 when `strict=True`) on `packages/<pkg_name>/`. Returns list of errors."""
    errors: list[str] = []
    pkg_dir = root / "packages" / pkg_name
    if not pkg_dir.exists():
        return [f"Package directory not found: {pkg_dir}"]

    py_files = sorted(p for p in pkg_dir.rglob("*.py") if p.name != "__init__.py")
    if not py_files:
        errors.append(f"No Python modules found in {pkg_dir}")

    # Gate 1 (unwrapped literals) & Gate 4 (package recipe rule by location)
    for p in py_files:
        rel = p.relative_to(root).as_posix()
        src = p.read_text(encoding="utf-8")
        lit_viols = check_no_unwrapped_literals(src)
        for v in lit_viols:
            errors.append(f"[Gate 1: unwrapped literal] {rel}: {v}")
        registered = _extract_registered_clause_funcs(src)
        rec_viols = check_recipe_rule(src, kind="package", clause_saving_funcs=registered)
        for v in rec_viols:
            errors.append(f"[Gate 4: recipe rule] {rel}: {v}")
        for v in check_clause_funcs(src, registered):
            errors.append(f"[Gate 4b: clause functions] {rel}: {v}")
        for v in find_self_cancelling_derives(src):
            errors.append(f"[Gate 1b: self-cancelling derive] {rel}: {v}")

    # Gate 2 (theory codes on every mechanism)
    valid_codes = load_valid_theory_codes(theory_ref_path)
    mechanisms, mech_errs = _load_mechanisms(pkg_dir)
    for e in mech_errs:
        errors.append(f"[Gate 2: theory codes] {e}")
    cited_sections: set[str] = set()
    for idx, m in enumerate(mechanisms):
        mid = m.get("id", f"mechanism[{idx}]")
        codes = m.get("theory_codes")
        if codes is None and "theory_code" in m:
            codes = [m["theory_code"]]
        if not codes or not isinstance(codes, list):
            errors.append(f"[Gate 2: theory codes] Mechanism '{mid}' cites no theory code")
        else:
            for c in codes:
                if str(c) not in valid_codes:
                    errors.append(
                        f"[Gate 2: theory codes] Mechanism '{mid}' cites unknown theory code '{c}' "
                        f"(not in theory_reference.md)"
                    )
        if not m.get("recipe") and not m.get("block"):
            errors.append(f"[Gate 2: theory codes] Mechanism '{mid}' names neither a recipe nor a block")
        for s in m.get("sections", []):
            cited_sections.add(str(s))
        if m.get("section"):
            cited_sections.add(str(m["section"]))

    # Gate 3 (diagnosis.md contains all 4 lenses, each non-empty)
    diag_path = pkg_dir / "diagnosis.md"
    if not diag_path.exists():
        errors.append(f"[Gate 3: diagnosis lenses] Missing {diag_path.name}")
    else:
        diag_txt = diag_path.read_text(encoding="utf-8")
        for lens_name, pat in FOUR_LENSES:
            body = _extract_lens_body(diag_txt, pat)
            if body is None:
                errors.append(f"[Gate 3: diagnosis lenses] diagnosis.md missing required lens '{lens_name}'")
            elif not body:
                errors.append(
                    f"[Gate 3: diagnosis lenses] diagnosis.md lens '{lens_name}' is empty "
                    "(if nothing to say, state that explicitly)"
                )

    # Gate 5 (single results file: two outputs, per-clause losers table, ranges)
    # R08: Conditional legislative packages (`package_mode == "conditional_legislative_package"`)
    # do NOT require fabricated numeric headlines or MC p10/p90, but MUST provide `claims.json`
    # and still pass EVERY legal, OPC Bill, constitutional, and blind-critic gate!
    res_path = pkg_dir / "results.json"
    results_data: dict | None = None
    is_conditional = False
    if not res_path.exists():
        errors.append(f"[Gate 5: results file] Missing {res_path.name}")
    else:
        results_data = json.loads(res_path.read_text(encoding="utf-8"))
        is_conditional = results_data.get("package_mode") == "conditional_legislative_package"
        if not is_conditional:
            if not isinstance(results_data.get("budget_impact"), dict) or not results_data["budget_impact"]:
                errors.append("[Gate 5: results file] results.json missing 'budget_impact' output")
            econ = results_data.get("economic_impact")
            if not isinstance(econ, dict) or not econ:
                errors.append("[Gate 5: results file] results.json missing 'economic_impact' output")
            else:
                mc = econ.get("gni_npv_7pct_mc") or econ.get("ranges")
                if not isinstance(mc, dict) or ("p10" not in mc or "p90" not in mc):
                    errors.append("[Gate 5: results file] results.json missing uncertainty ranges (p10/p90)")
        elif not (pkg_dir / "claims.json").exists():
            errors.append(
                "[Gate 5: results file] conditional_legislative_package requires claims.json documenting "
                "supported components, unresolved effects, and switching conditions"
            )
        per_clause = results_data.get("per_clause")
        if not isinstance(per_clause, list) or not per_clause:
            errors.append("[Gate 5: results file] results.json missing non-empty 'per_clause' table")
        else:
            for c in per_clause:
                if "losers" not in c or not isinstance(c["losers"], list):
                    errors.append(
                        f"[Gate 5: results file] per_clause entry '{c.get('clause_unit', '?')}' missing 'losers' list"
                    )
                for s in c.get("sections", []):
                    cited_sections.add(str(s))

    # Gate 9 (Bill / EM rendered from templates; no typed figures; fresh)
    errors.extend(check_package_docs(pkg_name, root=root))

    # Gates 11-13 & 18-20 (timeline from commencement; additionality against booked measures;
    # two-tier results 0%-unsourced floor; symmetric options matrix; pre-drafting blind critic).
    # Item 6: Required for every non-legacy package outside LEGACY_PRE_UPGRADE_PACKAGES.
    require_upgraded = pkg_name not in LEGACY_PRE_UPGRADE_PACKAGES
    if require_upgraded and not (pkg_dir / "law_index.json").exists():
        errors.append("[Gate 6: full-law index] Missing law_index.json (required for every new package)")
    if results_data is not None:
        if not (is_conditional and (results_data.get("budget_impact") or {}).get("unquantified")):
            errors.extend(check_timeline(results_data))
        errors.extend(check_additionality(mechanisms, results_data, root))
        errors.extend(check_two_tier_results(results_data, require=require_upgraded, conditional=is_conditional))
    errors.extend(check_options_matrix(pkg_dir, mechanisms, root, require=require_upgraded, conditional=is_conditional))
    errors.extend(check_critic_log(pkg_dir, require=require_upgraded))
    claims_path = pkg_dir / "claims.json"
    if claims_path.exists():
        from scripts.research_claims import validate_claim_record

        opt_path = pkg_dir / "options.json"
        opt_data = json.loads(opt_path.read_text(encoding="utf-8")) if opt_path.exists() else None
        errors.extend(
            validate_claim_record(
                json.loads(claims_path.read_text(encoding="utf-8")),
                results_data=results_data,
                options_data=opt_data,
            )
        )
    attr_errs, attr_warn = check_idea_attrition(pkg_dir, mechanisms)
    errors.extend(attr_errs)
    for w in attr_warn:
        print(f"[WARN] {w}")

    # Gates 14-17 (cost-driver map and lever coverage; evidence symmetry and fidelity;
    # ambition flag against program spend; fresh sized shortlist)
    amb_errs, amb_warn = check_ambition(pkg_dir, mechanisms, results_data or {}, root)
    errors.extend(amb_errs)
    for w in amb_warn:
        print(f"[WARN] {w}")

    # Gate 10 (required Bill parts: notes on clauses, human rights statement, scrutiny,
    # delivery path / IGA, financial impact statement) and Gate 21 (verbatim omits,
    # leftover references across all volumes, instrument disclosure)
    errors.extend(check_bill_parts(pkg_name, root=root))
    errors.extend(check_bill_integrity(pkg_dir, root=root, require=require_upgraded))

    # Gate 6 (hashed sources in sources/manifest.json + cited sections in clause_map.json)
    cmap_path = pkg_dir / "clause_map.json"
    manifest_path = root / "sources" / "manifest.json"
    manifest_by_id: dict[str, dict] = {}
    if manifest_path.exists():
        mdata = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_by_id = {s["id"]: s for s in mdata.get("sources", []) if "id" in s}

    if not cmap_path.exists():
        errors.append("[Gate 6: sources & clause map] Missing clause_map.json")
    else:
        cmap = json.loads(cmap_path.read_text(encoding="utf-8"))
        cmap_sections = {str(p.get("section")) for p in cmap.get("provisions", []) if p.get("section") is not None}
        for s in sorted(cited_sections):
            if s not in cmap_sections:
                errors.append(f"[Gate 6: sources & clause map] Cited section '{s}' is not in clause_map.json")

        # Verify every source referenced in clause_map.json or results.json is hashed & verified
        cited_sources: set[str] = set()
        for src in cmap.get("sources", []):
            if isinstance(src, str):
                cited_sources.add(src)
            elif isinstance(src, dict) and src.get("id"):
                cited_sources.add(str(src["id"]))
        if results_data:
            for srec in results_data.get("inputs", {}).get("sourced", {}).values():
                if isinstance(srec, dict):
                    sid = srec.get("provenance", {}).get("source_id")
                    if sid:
                        cited_sources.add(str(sid))
        if not cited_sources:
            errors.append("[Gate 6: sources & clause map] No sources listed in clause_map.json")
        for sid in sorted(cited_sources):
            if sid not in manifest_by_id:
                errors.append(f"[Gate 6: sources & clause map] Source '{sid}' is not hashed in sources/manifest.json")
                continue
            mrec = manifest_by_id[sid]
            raw_rel = mrec.get("local_path")
            expected_sha = mrec.get("sha256")
            if not raw_rel or not expected_sha:
                errors.append(f"[Gate 6: sources & clause map] Source '{sid}' missing local_path or sha256 in manifest")
                continue
            raw_file = root / raw_rel
            if not raw_file.exists():
                errors.append(f"[Gate 6: sources & clause map] Source '{sid}' raw file missing: {raw_rel}")
            elif _sha256_file(raw_file) != expected_sha:
                errors.append(f"[Gate 6: sources & clause map] Source '{sid}' SHA-256 mismatch on disk")
        if pkg_name not in LEGACY_PRE_UPGRADE_PACKAGES:
            for verr in check_complete_volumes(list(manifest_by_id.values()), sorted(cited_sources)):
                errors.append(f"[Gate 6: sources & clause map] {verr}")

    if strict:
        # Gate 7 (OPC Bill & Explanatory Memorandum floor)
        bill_path = pkg_dir / "bill.md"
        em_path = pkg_dir / "explanatory_memorandum.md"
        if not bill_path.exists():
            errors.append("[Gate 7: OPC bill] Missing bill.md")
        else:
            bill_txt = bill_path.read_text(encoding="utf-8")
            required_bill_markers = [
                ("Long Title", r"A Bill for an Act to"),
                ("Enacting Formula", r"The Parliament of Australia enacts:"),
                ("Short title", r"\b1\s+Short title\b"),
                ("Commencement", r"\b2\s+Commencement\b"),
                ("Transitional & Savings schedule", r"Transitional|Savings"),
                ("OPC amendatory operators (Omit/Substitute/Repeal/Insert)", r"(?m)^\s*(?:Omit\b|Repeal\b|Insert\b|Substitute\b|Add:)"),
            ]
            for label, pat in required_bill_markers:
                if not re.search(pat, bill_txt, re.I):
                    errors.append(f"[Gate 7: OPC bill] bill.md missing required OPC element: {label}")
            # Require at least one verbatim Omit/Substitute or quoted Insert clause (prevents summary-only outlines)
            has_verbatim_op = bool(
                re.search(r'Omit\s+"[^"]+"', bill_txt)
                or re.search(r'Insert:\s*\n\s+"', bill_txt)
                or re.search(
                    r"Repeal\s+(?:(?:the\s+)?(?:section|subsection|subparagraph|paragraph|Part|Division|Schedule|definition))",
                    bill_txt,
                    re.I,
                )
            )
            if not has_verbatim_op:
                errors.append("[Gate 7: OPC bill] bill.md lacks verbatim OPC amendatory text (Omit \"...\", quoted Insert:, or Repeal clause)")
            for s in sorted(cited_sections):
                if not re.search(rf"\b{re.escape(s)}\b", bill_txt):
                    errors.append(f"[Gate 7: OPC bill] bill.md does not cite mechanism section '{s}'")

            # Bill-patch compiler check: verify Omit "..." targets exist in extracted Act text(s),
            # catch duplicate-word artifacts (e.g. "Part Part"), and flag multi-schedule collisions on the same subsection.
            act_texts: list[str] = []
            for sid in sorted(manifest_by_id):
                if sid in cited_sources:
                    ext_rel = manifest_by_id[sid].get("extracted_path")
                    if ext_rel and str(ext_rel).endswith(".txt"):
                        ext_file = root / ext_rel
                        if ext_file.exists():
                            act_texts.append(ext_file.read_text(encoding="utf-8", errors="replace"))
            combined_act_txt = re.sub(r"\s+", " ", "\n".join(act_texts))
            if combined_act_txt:
                for m_omit in re.finditer(r'Omit\s+"([^"]+)"(?:\s*,\s*substitute\s+"([^"]*)")?', bill_txt):
                    target_str, repl_str = m_omit.group(1), m_omit.group(2)
                    norm_target = re.sub(r"\s+", " ", target_str).strip()
                    if norm_target and norm_target not in combined_act_txt:
                        errors.append(f'[Gate 7: OPC bill-patch] Omit target "{target_str}" not found verbatim in extracted Act text')
                    elif norm_target and repl_str and repl_str.strip():
                        first_tok = repl_str.strip().split()[-1]
                        # Detect adjacent duplicate-word bug (e.g., Omit "Part IIIA or ", substitute "Part " before "Part IV")
                        if re.search(re.escape(norm_target) + r"\s*" + re.escape(first_tok) + r"\b", combined_act_txt):
                            errors.append(
                                f'[Gate 7: OPC bill-patch] Substitute "{repl_str}" for "{target_str}" creates duplicate token "{first_tok} {first_tok}" in Act text'
                            )
            # Flag same item heading (e.g. "Paragraph 29(1A)(a)") edited multiple times across Schedules
            seen_targets: dict[str, int] = {}
            for m_item in re.finditer(r"(?m)^\s*\d+\s+((?:Paragraph|Subsection|Section|Subparagraph)\s+[^\n]+)$", bill_txt):
                hdr = re.sub(r"\s+", " ", m_item.group(1).strip())
                seen_targets[hdr] = seen_targets.get(hdr, 0) + 1
            for hdr, cnt in sorted(seen_targets.items()):
                if cnt > 1:
                    errors.append(f"[Gate 7: OPC bill-patch] Target '{hdr}' is amended {cnt} times across Schedules (coordinate into one item)")
        if not em_path.exists():
            errors.append("[Gate 7: OPC bill] Missing explanatory_memorandum.md")

        # Gate 8 (single-writer model.py --check freshness & ideas/*.json schema validation)
        model_path = pkg_dir / "model.py"
        if model_path.exists():
            proc = subprocess.run(
                [sys.executable, str(model_path), "--check"],
                cwd=str(root),
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                msg = (proc.stderr or proc.stdout or "").strip().splitlines()
                detail = msg[-1] if msg else f"exit code {proc.returncode}"
                errors.append(f"[Gate 8: freshness & ideas] model.py --check failed: {detail}")

        ideas_dir = pkg_dir / "ideas"
        if ideas_dir.exists():
            sys.path.insert(0, str(root / "scripts"))
            import creativity_metrics  # noqa: PLC0415

            for idea_file in sorted(ideas_dir.glob("*.json")):
                try:
                    card = json.loads(idea_file.read_text(encoding="utf-8"))
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"[Gate 8: freshness & ideas] {idea_file.name}: invalid JSON ({exc})")
                    continue
                for v in creativity_metrics.validate_idea_card(card):
                    errors.append(f"[Gate 8: freshness & ideas] {idea_file.name}: {v}")

    return errors


RESULTS_FILE_NAME = "results.json"


def check_results_freshness(pkg_name: str, *, root: Path = ROOT) -> list[str]:
    """Gate 8 (freshness): regenerate `packages/<x>/results.json` and fail if it differs.

    Every non-legacy package's `model.py` must expose `build_results(*, root) -> dict`,
    the same function its own `main()` writes from. The fresh payload is compared with
    the committed file after a JSON round-trip, so formatting is ignored but every
    value must match.
    """
    pkg_dir = root / "packages" / pkg_name
    model_path = pkg_dir / "model.py"
    res_path = pkg_dir / RESULTS_FILE_NAME
    if not model_path.exists():
        return [f"[Gate 8: freshness] Missing {model_path.relative_to(root).as_posix()}"]
    if not res_path.exists():
        return [f"[Gate 8: freshness] Missing {res_path.relative_to(root).as_posix()}"]
    root_str = str(root)
    added = root_str not in sys.path
    if added:
        sys.path.insert(0, root_str)
    try:
        spec = importlib.util.spec_from_file_location(f"_pkg_model_{pkg_name}_{abs(hash(root_str))}", model_path)
        if spec is None or spec.loader is None:
            return [f"[Gate 8: freshness] Could not import {model_path}"]
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        build = getattr(mod, "build_results", None)
        if not callable(build):
            return [f"[Gate 8: freshness] packages/{pkg_name}/model.py has no build_results(*, root) function"]
        fresh = json.loads(json.dumps(build(root=root)))
    finally:
        if added:
            sys.path.remove(root_str)
    committed = json.loads(res_path.read_text(encoding="utf-8"))
    if fresh != committed:
        diff_keys = sorted(k for k in set(fresh) | set(committed) if fresh.get(k) != committed.get(k))
        return [
            f"[Gate 8: freshness] packages/{pkg_name}/results.json is stale (differs from a fresh run in: "
            f"{', '.join(diff_keys)}); re-run python packages/{pkg_name}/model.py"
        ]
    return []


def _writes_results_file(tree: ast.AST) -> bool:
    """True if the module writes to a path built from `results.json`.

    Tracks names bound to a *path* that mentions `results.json` (not data read from it),
    then flags
    `<target>.write_text/write_bytes(...)`, `open(<target>, "w"...)` and
    `json.dump(obj, <target>)` where the target mentions `results.json` or such a name.
    """
    tainted: set[str] = set()

    def _has_results_path(expr: ast.AST) -> bool:
        return any(
            isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.endswith(RESULTS_FILE_NAME)
            for n in ast.walk(expr)
        )

    changed = True
    while changed:
        changed = False
        for node in ast.walk(tree):
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
                src = ast.unparse(node.value)
                reads_data = any(tok in src for tok in (".read_text(", ".read_bytes(", "json.load", "json.loads"))
                hit = not reads_data and (
                    _has_results_path(node.value) or any(re.search(rf"\b{re.escape(n)}\b", src) for n in tainted)
                )
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in targets:
                    for n in ast.walk(t):
                        if hit and isinstance(n, ast.Name) and n.id not in tainted:
                            tainted.add(n.id)
                            changed = True
            elif isinstance(node, ast.withitem) and node.optional_vars is not None:
                src = ast.unparse(node.context_expr)
                if _has_results_path(node.context_expr) or any(re.search(rf"\b{re.escape(n)}\b", src) for n in tainted):
                    for n in ast.walk(node.optional_vars):
                        if isinstance(n, ast.Name) and n.id not in tainted:
                            tainted.add(n.id)
                            changed = True

    def _mentions(expr: ast.AST) -> bool:
        src = ast.unparse(expr)
        return _has_results_path(expr) or any(re.search(rf"\b{re.escape(n)}\b", src) for n in tainted)

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        if isinstance(f, ast.Attribute) and f.attr in {"write_text", "write_bytes"} and _mentions(f.value):
            return True
        if isinstance(f, ast.Attribute) and f.attr == "dump" and len(node.args) >= 2 and _mentions(node.args[1]):
            return True
        if isinstance(f, ast.Name) and f.id == "open" and node.args and _mentions(node.args[0]):
            modes = list(node.args[1:2]) + [k.value for k in node.keywords if k.arg == "mode"]
            if any(isinstance(m, ast.Constant) and isinstance(m.value, str) and any(c in m.value for c in "wax+") for m in modes):
                return True
    return False


def find_results_file_writers(root: Path = ROOT) -> list[str]:
    """Single-writer rule: only `packages/<x>/model.py` may write a package's results file.

    Flags any other module under `scripts/`, `packages/` or `core/` that writes to a path
    built from `results.json`. Returns the offending paths.
    """
    offenders: list[str] = []
    for sub in ("scripts", "packages", "core"):
        base = root / sub
        if not base.exists():
            continue
        for p in sorted(base.rglob("*.py")):
            rel = p.relative_to(root).as_posix()
            parts = rel.split("/")
            if len(parts) == 3 and parts[0] == "packages" and parts[2] == "model.py":
                continue
            src = p.read_text(encoding="utf-8")
            if RESULTS_FILE_NAME not in src:
                continue
            if _writes_results_file(ast.parse(src)):
                offenders.append(rel)
    return offenders


def discover_non_legacy_packages(root: Path = ROOT) -> list[str]:
    pkg_root = root / "packages"
    if not pkg_root.exists():
        return []
    out: list[str] = []
    for p in sorted(pkg_root.iterdir()):
        if p.is_dir() and not p.name.startswith("_") and p.name not in LEGACY_PACKAGES:
            out.append(p.name)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Package gate for non-legacy packages under packages/<x>/.")
    ap.add_argument("package", nargs="?", help="Package name under packages/<x>/")
    ap.add_argument("--all", action="store_true", help="Check every non-legacy package under packages/")
    ap.add_argument("--strict", action="store_true", help="Also enforce Gate 7 (OPC Bill & EM floor) and Gate 8 (model.py --check freshness & ideas/*.json)")
    args = ap.parse_args()

    if args.all:
        pkgs = discover_non_legacy_packages(ROOT)
        if not pkgs:
            print("PACKAGE GATE OK (0 non-legacy packages present; legacy packages skipped).")
            return 0
    elif args.package:
        pkgs = [args.package]
    else:
        ap.error("Specify a package name or --all")
        return 2

    all_errs: list[str] = []
    for rel in find_results_file_writers(ROOT):
        msg = f"[Gate 7: single writer] {rel} writes a results file; only packages/<x>/model.py may"
        print(f"[FAIL] {msg}")
        all_errs.append(msg)
    for pkg in pkgs:
        errs = check_package(pkg, root=ROOT, strict=args.strict) + check_results_freshness(pkg, root=ROOT)
        if errs:
            print(f"[FAIL] packages/{pkg}:")
            for e in errs:
                print(f"  - {e}")
            all_errs.extend(errs)
        else:
            print(f"PACKAGE GATE OK: packages/{pkg}")

    return 1 if all_errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
