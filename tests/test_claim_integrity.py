"""
Regression & Acceptance Tests for `claim_integrity.md` §§1-4
============================================================
Committed test-first (Standing Rule #3).
Covers:
  §1 Authoritative calculation & real CCA data cases:
     - CCA_S1_FEES: valid conversion (0.0000568 B -> 56,800 AUD), plus 4 mutations:
       old value 0.0000568 paired with AUD_per_filing, value 999, hours unit, nonexistent input ID.
     - CCA_S2_BREAKEVEN: requires gva_transport_b, ncc_total_resourcing_b, ncc_part_iiia_share,
       type2_access_harm_b; dropping either assumption fails; rejects non-conditional label;
       rejects cross-ledger subtraction without documented fiscal-to-income bridge or hypothetical tag.
     - Missing local results.json NEVER silently disables validation of quantified claims.
     - Stale benchmark_ref SHA-256 hash fails.
  §2 Safe summaries (`summarize_claims_safely` & `compute_additive_subtotal`):
     - Default summary returns IDs and counts by status (no indiscriminate sum!).
     - Compatible disjoint flows sum cleanly; proven_zero preserved; unknown harm tracked separately.
     - Incompatible CCA claims (fee + GVA + switching share) are rejected by compute_additive_subtotal.
  §3 Sensitivity description (`normalised_squared_sensitivity_share_pct` + legacy fallback):
     - Both new and legacy fields read cleanly; zero total swing handled without error;
       missing field returns None (never 0.0); materiality cutoffs (>10%) work on both formats.
  §4 Standalone CI assessment checker & critic digest:
     - Missing registered CCA claims.json fails; malformed JSON fails; changed denominator fails;
       valid qualitative-only assessment passes without results.json.
     - Critic digest invalidates verdict when harm/exposure/calculation premise changes,
       and stays UNCHANGED when author `preferred_option` changes.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")).hexdigest()


def _make_mini_results(tmp_path: Path) -> tuple[Path, str]:
    res = {
        "inputs": {
            "sourced": {
                "merger_phase1_fee_b": {
                    "low": 0.0000568,
                    "central": 0.0000568,
                    "high": 0.0000568,
                    "unit": "AUD_billions_per_event",
                    "provenance": {"kind": "sourced", "source_id": "f2025l00753_es"},
                },
                "gva_transport_b": {
                    "low": 134.591,
                    "central": 134.591,
                    "high": 134.591,
                    "unit": "AUD_billions_per_year",
                    "provenance": {"kind": "sourced", "source_id": "abs_5204_table5_gva_by_industry"},
                },
                "ncc_total_resourcing_b": {
                    "low": 0.003254,
                    "central": 0.003254,
                    "high": 0.003254,
                    "unit": "AUD_billions_per_year",
                    "provenance": {"kind": "sourced", "source_id": "budget_2026_27_bp4_tables"},
                },
            },
            "assumptions": {
                "ncc_part_iiia_share": {
                    "low": 0.55,
                    "central": 0.75,
                    "high": 0.90,
                    "unit": "share_of_ncc_budget",
                    "provenance": {"kind": "assumption", "name": "ncc_part_iiia_share"},
                },
                "type2_access_harm_b": {
                    "low": 0.03,
                    "central": 0.08,
                    "high": 0.18,
                    "unit": "AUD_billions_per_year",
                    "provenance": {"kind": "assumption", "name": "type2_access_harm_b"},
                },
            },
            "conventions": {},
            "structural": {},
            "policy": {},
        }
    }
    bench_dir = tmp_path / "research" / "bench"
    bench_dir.mkdir(parents=True, exist_ok=True)
    res_path = bench_dir / "results.json"
    res_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res_path, _sha256(res_path)


def _valid_fee_claim(**overrides) -> dict:
    c = {
        "claim_id": "CCA_S1_FEES",
        "provision": "Schedule 1 — Part IVA",
        "option": "repeal",
        "baseline": "Current enacted Part IVA as of 2026-12-25",
        "outcome": "budget",
        "units": "AUD_per_filing",
        "horizon": "annual_statutory_schedule",
        "source_locators": [{"source_id": "f2025l00753_es", "locator": "Phase 1 fee $56,800"}],
        "evidence_class": "measured",
        "evidence_grade": "C",
        "result_type": "measured_component",
        "value_status": "quantified",
        "value": 56800.0,
        "scope_label": "partial — statutory Phase 1 filing fee per event only",
        "upstream_input_ids": ["merger_phase1_fee_b"],
        "context_input_ids": ["merger_phase2_fee_b", "accc_total_resourcing_b"],
        "calculation": {
            "transform": "unit_scale",
            "input_ids": ["merger_phase1_fee_b"],
            "scale": 1_000_000_000.0,
            "source_unit": "AUD_billions_per_event",
            "target_unit": "AUD_per_filing",
            "display_decimals": 0,
            "price_basis": "nominal_2025_26",
            "population": "per_notified_merger",
        },
        "limitations": "Fee rate only; annual volume unverified.",
        "reversal_test": "Verify against 2026-27 ACCC register.",
        "reviewer_decision": "accepted",
        "publishable_wording": "Statutory Phase 1 filing fee is $56,800 AUD per filing.",
    }
    c.update(overrides)
    return c


def _valid_breakeven_claim(**overrides) -> dict:
    # (0.08 - 0.003254 * 0.75) / 134.591 = 0.00057626...
    c = {
        "claim_id": "CCA_S2_BREAKEVEN",
        "provision": "Schedule 2 — Part IIIA",
        "option": "repeal",
        "baseline": "Current enacted Part IIIA as of 2026-12-25",
        "outcome": "real_gdp_level",
        "units": "share_of_exposed_value_added",
        "horizon": "annual_steady_state",
        "source_locators": [{"source_id": "abs_5204_table5_gva_by_industry", "locator": "Transport GVA $134.591B"}],
        "evidence_class": "unsupported",
        "result_type": "threshold_or_bound",
        "value_status": "quantified",
        "value": 0.00057626,
        "breakeven_share": 0.00057626,
        "is_conditional": True,
        "scope_label": "conditional hypothetical arithmetic threshold on full transport GVA",
        "upstream_input_ids": [
            "gva_transport_b",
            "ncc_total_resourcing_b",
            "ncc_part_iiia_share",
            "type2_access_harm_b",
        ],
        "calculation": {
            "transform": "breakeven_share",
            "input_ids": [
                "gva_transport_b",
                "ncc_total_resourcing_b",
                "ncc_part_iiia_share",
                "type2_access_harm_b",
            ],
            "exposure_id": "gva_transport_b",
            "harm_id": "type2_access_harm_b",
            "direct_benefit_input_ids": ["ncc_total_resourcing_b", "ncc_part_iiia_share"],
            "hypothetical_arithmetic_only": True,
            "fiscal_to_income_bridge_note": "Hypothetical arithmetic illustration only; treats NCC budget saving 1:1 with real resource benefit.",
            "display_decimals": 6,
            "price_basis": "real_2025_26",
            "population": "transport_sector_envelope",
        },
        "limitations": "Assumes full transport GVA and hypothetical 1:1 NCC budget-to-resource conversion.",
        "reversal_test": "Recalculate once exposed asset base and real resource benefit are measured.",
        "reviewer_decision": "accepted",
        "publishable_wording": "Hypothetical threshold: requires 0.06% of full transport GVA to offset assumed $80m harm.",
    }
    c.update(overrides)
    return c


def _wrap_record(claims: list[dict], res_rel: str, res_sha: str, **overrides) -> dict:
    rec = {
        "schema_version": "1.0",
        "regime": "Synthetic CCA Reassessment",
        "assessment_status": "research_only",
        "preferred_option": "unresolved",
        "benchmark_ref": {
            "path": res_rel,
            "revision": "6c47bc3",
            "sha256": res_sha,
        },
        "baseline": {
            "as_of_date": "2026-12-25",
            "description": "Enacted CCA 2010 baseline as of 2026-12-25.",
        },
        "claims": claims,
    }
    rec.update(overrides)
    return rec


# ---------------------------------------------------------------------------
# §1 — Authoritative calculations & required real-data mutations
# ---------------------------------------------------------------------------
def test_s1_fee_valid_conversion_and_four_required_mutations(tmp_path: Path):
    from scripts.research_claims import validate_claim_record

    _, sha = _make_mini_results(tmp_path)
    rel = "research/bench/results.json"

    # Valid conversion: 0.0000568 B * 1e9 = 56,800 AUD_per_filing
    ok_rec = _wrap_record([_valid_fee_claim()], rel, sha)
    assert validate_claim_record(ok_rec, root=tmp_path) == []

    # Mutation 1: old unscaled value 0.0000568 paired with AUD_per_filing
    m1 = _valid_fee_claim(value=0.0000568)
    assert validate_claim_record(_wrap_record([m1], rel, sha), root=tmp_path)

    # Mutation 2: arbitrary value 999
    m2 = _valid_fee_claim(value=999.0)
    assert validate_claim_record(_wrap_record([m2], rel, sha), root=tmp_path)

    # Mutation 3: incompatible hours unit
    m3 = _valid_fee_claim(units="hours_per_deal")
    m3["calculation"] = dict(m3["calculation"], target_unit="hours_per_deal")
    assert validate_claim_record(_wrap_record([m3], rel, sha), root=tmp_path)

    # Mutation 4: nonexistent input ID
    m4 = _valid_fee_claim(upstream_input_ids=["does_not_exist"])
    m4["calculation"] = dict(m4["calculation"], input_ids=["does_not_exist"])
    assert validate_claim_record(_wrap_record([m4], rel, sha), root=tmp_path)


def test_s2_breakeven_requires_assumptions_conditional_status_and_bridge(tmp_path: Path):
    from scripts.research_claims import validate_claim_record

    _, sha = _make_mini_results(tmp_path)
    rel = "research/bench/results.json"

    # Valid conditional hypothetical breakeven passes
    ok = _wrap_record([_valid_breakeven_claim()], rel, sha)
    assert validate_claim_record(ok, root=tmp_path) == []

    # Dropping ncc_part_iiia_share from upstream_input_ids MUST fail
    drop_share = _valid_breakeven_claim(
        upstream_input_ids=["gva_transport_b", "ncc_total_resourcing_b", "type2_access_harm_b"]
    )
    assert validate_claim_record(_wrap_record([drop_share], rel, sha), root=tmp_path)

    # Dropping type2_access_harm_b from upstream_input_ids MUST fail
    drop_harm = _valid_breakeven_claim(
        upstream_input_ids=["gva_transport_b", "ncc_total_resourcing_b", "ncc_part_iiia_share"]
    )
    assert validate_claim_record(_wrap_record([drop_harm], rel, sha), root=tmp_path)

    # Calling a threshold backed by unsupported assumptions `measured` MUST fail
    bad_class = _valid_breakeven_claim(evidence_class="measured")
    assert validate_claim_record(_wrap_record([bad_class], rel, sha), root=tmp_path)

    # Cross-ledger subtraction without fiscal_to_income_bridge_note / hypothetical flag MUST fail
    no_bridge = _valid_breakeven_claim()
    no_bridge["calculation"] = {
        k: v
        for k, v in no_bridge["calculation"].items()
        if k not in ("hypothetical_arithmetic_only", "fiscal_to_income_bridge_note")
    }
    assert validate_claim_record(_wrap_record([no_bridge], rel, sha), root=tmp_path)

    # Missing benchmark_ref & missing local results.json MUST fail for quantified claims
    no_ref = _wrap_record([_valid_fee_claim()], rel, sha)
    del no_ref["benchmark_ref"]
    assert validate_claim_record(no_ref, root=tmp_path)


# ---------------------------------------------------------------------------
# §2 — Safe summaries & additive subtotal compatibility
# ---------------------------------------------------------------------------
def test_safe_summaries_refuse_incompatible_cca_claims_and_sum_compatible_flows():
    from scripts.research_claims import compute_additive_subtotal, summarize_claims_safely

    # Default summary returns IDs and counts only (NO indiscriminate sum!)
    fee = _valid_fee_claim()
    gva = _valid_fee_claim(
        claim_id="CCA_S2_BASE",
        outcome="real_gdp_level",
        units="AUD_billions_per_year",
        value=134.591,
        is_baseline_envelope=True,
    )
    be = _valid_breakeven_claim()
    summary = summarize_claims_safely([fee, gva, be])
    assert "quantified_sum_excluding_missing" not in summary
    assert summary["counts_by_status"]["quantified"] == 3

    # Attempting to sum the 3 incompatible CCA claims MUST fail
    bad_sub = compute_additive_subtotal([fee, gva, be])
    assert bad_sub["ok"] is False and bad_sub["subtotal"] is None and bad_sub["errors"]

    # Compatible disjoint flows + proven zero + unknown harm
    f1 = _valid_fee_claim(
        claim_id="F1",
        outcome="gni_per_capita",
        units="AUD_billions_npv_7pct",
        horizon="10_years",
        value=0.30,
        additive_group="gni_repeal_10yr",
    )
    f2 = _valid_fee_claim(
        claim_id="F2",
        outcome="gni_per_capita",
        units="AUD_billions_npv_7pct",
        horizon="10_years",
        value=0.20,
        additive_group="gni_repeal_10yr",
    )
    z0 = _valid_fee_claim(
        claim_id="F0",
        outcome="gni_per_capita",
        units="AUD_billions_npv_7pct",
        horizon="10_years",
        value_status="proven_zero",
        value=0.0,
        additive_group="gni_repeal_10yr",
    )
    unk = _valid_fee_claim(
        claim_id="F_HARM",
        outcome="gni_per_capita",
        units="AUD_billions_npv_7pct",
        horizon="10_years",
        evidence_class="unsupported",
        result_type="qualitative_or_unresolved",
        value_status="unknown",
        value=None,
        is_adverse_channel=True,
        additive_group="gni_repeal_10yr",
    )
    ok_sub = compute_additive_subtotal([f1, f2, z0, unk], group_id="gni_repeal_10yr")
    assert ok_sub["ok"] is True
    assert ok_sub["subtotal"] == pytest.approx(0.50)
    assert ok_sub["proven_zero_ids"] == ["F0"]
    assert ok_sub["missing_ids"] == ["F_HARM"]
    assert ok_sub["can_claim_lower_bound"] is False


# ---------------------------------------------------------------------------
# §3 — Sensitivity description (new field + legacy fallback + zero swing + None)
# ---------------------------------------------------------------------------
def test_sensitivity_share_supports_new_and_legacy_fields_zero_swing_and_missing():
    from core.band import Band, read_sensitivity_share_pct
    from core.blocks.monte_carlo import run_monte_carlo
    from core.templates.base import check_material_evidence_grades
    from scripts.policy_validator import validate_model_output

    # New field preferred over legacy; missing returns None (never 0.0!)
    assert read_sensitivity_share_pct({"normalised_squared_sensitivity_share_pct": 42.5}) == 42.5
    assert read_sensitivity_share_pct({"variance_share_pct": 18.0}) == 18.0
    assert read_sensitivity_share_pct({"input": "x", "swing_b": 1.0}) is None

    # Zero total swing produces 0.0 cleanly with descriptive field
    bands = {
        "a": Band(1.0, 2.0, 3.0, unit="u", provenance={"kind": "assumption"}),
        "b": Band(1.0, 2.0, 3.0, unit="u", provenance={"kind": "assumption"}),
    }
    mc_zero = run_monte_carlo(
        bands,
        lambda d: 5.0,
        draws=50,
        seed=42,
        include_descriptive_share_field=True,
    )
    for row in mc_zero["uncertainty_by_input"]:
        assert row["normalised_squared_sensitivity_share_pct"] == 0.0
        assert row["variance_share_pct"] == 0.0

    # Materiality cutoff (>10%) works on new field and uses "share of squared sensitivity swings"
    payload_new = {
        "inputs": {"sourced": {"x": {"provenance": {}}}, "assumptions": {}},
        "economic_impact": {
            "uncertainty_by_input": [
                {"input": "x", "kind": "sourced", "normalised_squared_sensitivity_share_pct": 25.0}
            ]
        },
    }
    flags = check_material_evidence_grades(payload_new)
    assert len(flags) == 1 and "squared sensitivity swings" in flags[0]

    val_res = validate_model_output(
        {
            "inputs": {
                "assumptions": {
                    "a": {
                        "low": 0.1,
                        "central": 0.2,
                        "high": 0.3,
                        "provenance": {
                            "expires": "2030-12-31",
                            "rationale": "Substantive rationale for test.",
                            "no_source_reason": "No published primary study covers this margin.",
                        },
                    }
                }
            },
            "economic_impact": {
                "uncertainty_by_input": [
                    {"input": "a", "kind": "assumption", "normalised_squared_sensitivity_share_pct": 22.0}
                ]
            },
        }
    )
    assert not val_res["ok"]
    assert any("squared sensitivity swings" in e for e in val_res["errors"])


# ---------------------------------------------------------------------------
# §4 — Standalone CI assessment verifier & critic digest sensitivity
# ---------------------------------------------------------------------------
def test_standalone_ci_assessment_checker_edge_cases(tmp_path: Path):
    from scripts.check_research_assessments import check_all_research_assessments

    res_path, sha = _make_mini_results(tmp_path)
    rel = "research/bench/results.json"

    # Register one required assessment
    reg = {
        "assessments": [
            {"id": "bench", "path": "research/bench", "status": "frozen_baseline", "require_claims": False},
            {"id": "cca_re", "path": "research/cca_re", "status": "in_progress", "require_claims": True},
        ]
    }
    (tmp_path / "research" / "registry.json").write_text(json.dumps(reg), encoding="utf-8")

    # 1. Deleted/missing claims.json for registered assessment MUST fail
    errs_missing = check_all_research_assessments(root=tmp_path)
    assert any("cca_re" in e and "claims.json" in e for e in errs_missing)

    # 2. Malformed JSON MUST fail
    cca_dir = tmp_path / "research" / "cca_re"
    cca_dir.mkdir(parents=True)
    (cca_dir / "claims.json").write_text("{not valid json", encoding="utf-8")
    errs_bad = check_all_research_assessments(root=tmp_path)
    assert any("malformed" in e.lower() or "json" in e.lower() for e in errs_bad)

    # 3. Valid quantified claim passes
    (cca_dir / "claims.json").write_text(json.dumps(_wrap_record([_valid_fee_claim()], rel, sha)), encoding="utf-8")
    assert check_all_research_assessments(root=tmp_path) == []

    # 4. Stale benchmark hash / changed denominator fails
    res_data = json.loads(res_path.read_text(encoding="utf-8"))
    res_data["inputs"]["sourced"]["gva_transport_b"]["central"] = 999.0
    res_path.write_text(json.dumps(res_data), encoding="utf-8")
    errs_stale = check_all_research_assessments(root=tmp_path)
    assert any("sha256" in e.lower() or "hash" in e.lower() or "digest" in e.lower() for e in errs_stale)

    # 5. Valid qualitative-only assessment passes without results.json
    qual_dir = tmp_path / "research" / "qual_only"
    qual_dir.mkdir(parents=True)
    qual_claim = _valid_fee_claim(
        claim_id="Q1",
        evidence_class="unsupported",
        result_type="qualitative_or_unresolved",
        value_status="unknown",
        value=None,
        source_locators=[],
        upstream_input_ids=[],
        scope_label=None,
        missing_reason="No Australian data identifies this mechanism.",
        next_test="Collect administrative cohort data.",
    )
    qual_claim.pop("calculation", None)
    qual_rec = _wrap_record([qual_claim], rel, sha)
    qual_rec.pop("benchmark_ref", None)
    (qual_dir / "claims.json").write_text(json.dumps(qual_rec), encoding="utf-8")
    # Restore bench hash and verify both cca_re and qual_only pass
    _, new_sha = _make_mini_results(tmp_path)
    (cca_dir / "claims.json").write_text(json.dumps(_wrap_record([_valid_fee_claim()], rel, new_sha)), encoding="utf-8")
    assert check_all_research_assessments(root=tmp_path) == []


def test_critic_digest_changes_on_premise_edit_but_not_on_author_preference(tmp_path: Path):
    from scripts.critic_packet import build_critic_packet

    pkg = tmp_path / "pkg_c"
    pkg.mkdir()
    opt_eval = {
        "what_it_costs": "Direct compliance cost of administering the regime.",
        "what_it_protects": "Consumer protection baseline.",
        "dynamic_effects": "Entry and innovation effects.",
        "durability": {"likelihood_to_last": "High — statutory rule", "reversal_cost": "Medium"},
        "identified_floor_npv_7pct_b": 0.1,
        "scenario_or_breakeven": {"breakeven_wedge_pct": 0.002},
        "expected_growth_assessment": "Positive expected growth.",
    }
    options = {
        "package": "pkg_c",
        "regime_scope": {"law_kind": "regulatory", "primary_base": {"label": "Base", "value_b": 10.0, "source_id": "s1"}, "booked_measures": []},
        "parts": [
            {
                "part_id": "Part IIIA",
                "title": "Part IIIA",
                "sections": ["44G"],
                "options": {"keep": opt_eval, "narrow": opt_eval, "repeal": opt_eval},
                "selected_option": "narrow",
                "selection_reason": "Narrowing reduces litigation while preserving core access.",
            }
        ],
        "whole_scheme_redesign": dict(opt_eval, title="Redesign", selected=False),
        "package_coherence": {"overlaps_checked": True, "conflicts_checked": True, "summary": "Checked overlaps."},
    }
    (pkg / "options.json").write_text(json.dumps(options), encoding="utf-8")
    rec1 = _wrap_record([_valid_breakeven_claim()], "research/bench/results.json", "0" * 64, preferred_option="unresolved")
    (pkg / "claims.json").write_text(json.dumps(rec1), encoding="utf-8")
    packet1, sha1 = build_critic_packet(pkg)
    assert "preferred_option" not in (packet1.get("claims") or {})

    # Editing author's preferred_option MUST leave blind packet SHA-256 unchanged!
    rec_pref = dict(rec1, preferred_option="repeal")
    (pkg / "claims.json").write_text(json.dumps(rec_pref), encoding="utf-8")
    _, sha_pref = build_critic_packet(pkg)
    assert sha_pref == sha1

    # Editing a calculation premise / harm / exposure MUST invalidate packet SHA-256!
    be2 = _valid_breakeven_claim()
    be2["calculation"] = dict(be2["calculation"], harm_id="different_harm_input")
    rec_prem = dict(rec1, claims=[be2])
    (pkg / "claims.json").write_text(json.dumps(rec_prem), encoding="utf-8")
    _, sha_prem = build_critic_packet(pkg)
    assert sha_prem != sha1


def test_benchmark_json_digest_is_identical_across_lf_and_crlf(tmp_path: Path):
    """Cross-platform regression: Windows CRLF vs Linux LF line endings produce the same benchmark digest."""
    from scripts.research_claims import _sha256_benchmark_json, validate_claim_record

    res_path, _ = _make_mini_results(tmp_path)
    lf_bytes = res_path.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")
    crlf_bytes = lf_bytes.replace(b"\n", b"\r\n")

    res_path.write_bytes(lf_bytes)
    sha_lf = _sha256_benchmark_json(res_path)

    res_path.write_bytes(crlf_bytes)
    sha_crlf = _sha256_benchmark_json(res_path)

    assert sha_lf == sha_crlf
    rec = _wrap_record([_valid_fee_claim()], "research/bench/results.json", sha_lf)
    assert validate_claim_record(rec, root=tmp_path) == []


def test_evidence_exhaustion_taxonomy_rejects_premature_unresolved_exits():
    """Workstream 5: reject uncollected public evidence without access barrier and missing switching bounds."""
    from scripts.research_claims import validate_claim_record

    base = {
        "schema_version": "1.0",
        "regime": "Test Regime",
        "assessment_status": "conditional_legislative_package",
        "preferred_option": "narrow",
        "baseline": {"as_of_date": "2026-12-25", "description": "Current law."},
        "claims": [],
    }
    # 1. available_uncollected without access_barrier MUST FAIL
    rec_uncollected = {
        **base,
        "claims": [
            {
                "claim_id": "C_UNCOLL",
                "provision": "s 10",
                "option": "narrow",
                "baseline": "2026-12-25",
                "outcome": "gni_per_capita",
                "units": "AUD_billions_npv_7pct",
                "horizon": "10_year_real_npv",
                "source_locators": [],
                "evidence_class": "unsupported",
                "result_type": "qualitative_or_unresolved",
                "value_status": "unknown",
                "value": None,
                "limitations": "Not yet fetched.",
                "reversal_test": "Check register data.",
                "missing_reason": "Public register counts were not collected yet.",
                "next_test": "Download the public register counts.",
                "evidence_gap_type": "available_uncollected",
                "exhaustion_log": ["Checked summary press release only"],
                "reviewer_decision": "pending",
                "publishable_wording": "Effect is unquantified.",
            }
        ],
    }
    errs1 = validate_claim_record(rec_uncollected)
    assert any("available_uncollected" in e for e in errs1), errs1

    # 2. amenable_to_bounds_or_switching without switching_or_bound_analysis MUST FAIL
    rec_no_switch = {
        **base,
        "claims": [
            {
                **rec_uncollected["claims"][0],
                "claim_id": "C_NOSWITCH",
                "evidence_gap_type": "amenable_to_bounds_or_switching",
            }
        ],
    }
    errs2 = validate_claim_record(rec_no_switch)
    assert any("switching_or_bound_analysis" in e for e in errs2), errs2

    # 3. genuinely_unavailable with exhaustion_log + why_no_switching_bound PASSES cleanly
    rec_ok = {
        **base,
        "claims": [
            {
                **rec_uncollected["claims"][0],
                "claim_id": "C_OK",
                "evidence_gap_type": "genuinely_unavailable",
                "exhaustion_log": ["Checked ACCC public register, ABS Cat 8165.0, and Treasury 2026 consultation papers"],
                "why_no_switching_bound": "Both private compliance hours and vertical foreclosure probabilities lack empirical bounds.",
            }
        ],
    }
    assert validate_claim_record(rec_ok) == []
