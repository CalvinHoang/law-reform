"""
Seeded Acceptance Fixtures for Research Claims & Lineage (`implementation.md` §3)
=================================================================================
Committed test-first (Standing Rule #3: fixtures before gates).
Covers all 9 acceptance cases in `.agents/skills/legislative-fiscal-reform/references/research/implementation.md`:
  1. No credible quantitative effect for any option -> research report succeeds with explicit gaps; no synthetic floor or forced numeric winner.
  2. Verified zero incremental fee vs unknown uptake -> preserve 0.0 for proven_zero and None for unknown (never coerce to 0 in sums/displays).
  3. Unsupported response present in derived provenance but omitted from `inputs_used` -> reject downstream central claim and preserve count.
  4. Unsupported adverse effect excluded from a sourced subtotal -> reject lower-bound wording; keep subtotal labelled partial.
  5. Valid foreign study applied to a different treatment -> require transfer review or downgrade to conditional_model (scenario).
  6. Budget transfer counted as output, or duplicated clause benefit -> require reconciliation before publishing affected total.
  7. 0.002 breakeven share -> render `0.2%` and never label as a forecast.
  8. Temporary level gain repeated as permanent growth -> withhold persistent-growth claim pending evidence.
  9. Changed evidence after review -> invalidate impacted critic verdicts and require fresh sign-off.
Plus:
  - Closed 6-string `evidence_class` enum rejects letter codes (A-F) while preserving A-D `evidence_grade`.
  - Unknown upstream IDs and derivation cycles caught cleanly by provenance walker.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _base_claim(**overrides) -> dict:
    claim = {
        "claim_id": "C1",
        "provision": "Part IV s 50",
        "option": "repeal",
        "baseline": "Current enacted law as of 2026-12-25",
        "outcome": "gni_per_capita",
        "units": "AUD_billions_npv_7pct",
        "horizon": "10_years",
        "source_locators": [{"source_id": "abs_count", "locator": "table_1_row_2"}],
        "evidence_class": "measured",
        "result_type": "measured_component",
        "value_status": "quantified",
        "value": 0.25,
        "scope_label": "partial — direct fee component only",
        "upstream_input_ids": ["official_count"],
        "limitations": "Covers direct fee component only; behavioural response excluded.",
        "reversal_test": "Re-evaluate if compliance fee is shifted to another regulator.",
        "reviewer_decision": "accepted",
        "publishable_wording": "Direct measured fee reduction of $0.25B (partial component).",
    }
    claim.update(overrides)
    return claim


def _base_record(claims: list[dict], **overrides) -> dict:
    rec = {
        "schema_version": "1.0",
        "regime": "Synthetic Test Act 2026",
        "assessment_status": "research_only",
        "baseline": {
            "as_of_date": "2026-12-25",
            "description": "Enacted law prior to reform; no uncommenced changes assumed.",
            "enacted_changes": [],
            "booked_measures": [],
        },
        "claims": claims,
    }
    rec.update(overrides)
    return rec


def test_fixture1_no_credible_quantitative_effect_succeeds_as_research_only(tmp_path: Path):
    """Case 1: No credible quantitative effect for any option -> research report succeeds with explicit gaps; no synthetic floor or forced numeric winner."""
    from scripts.research_claims import check_research_assessment, validate_claim_record

    claims = [
        _base_claim(
            claim_id=f"C_{opt}",
            option=opt,
            evidence_class="unsupported",
            result_type="qualitative_or_unresolved",
            value_status="unknown",
            value=None,
            source_locators=[],
            upstream_input_ids=[],
            scope_label=None,
            missing_reason="No causal Australian or transferable evidence identifies the behavioural response.",
            next_test="Obtain linked administrative microdata before and after a comparable threshold change.",
            publishable_wording=f"Net GNI effect of {opt} remains unresolved pending causal data.",
        )
        for opt in ("keep", "narrow", "repeal", "whole_scheme_redesign")
    ]
    rec = _base_record(claims, assessment_status="research_only", preferred_option="unresolved")
    assert validate_claim_record(rec) == []

    rdir = tmp_path / "research" / "unquantified_law"
    rdir.mkdir(parents=True)
    (rdir / "claims.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    assert check_research_assessment(rdir, root=tmp_path) == []

    # Same unresolved record MUST NOT claim verified_package status
    bad_verified = _base_record(claims, assessment_status="verified_package", preferred_option="unresolved")
    errs = validate_claim_record(bad_verified)
    assert any("verified_package" in e for e in errs)


def test_fixture2_verified_zero_fee_vs_unknown_uptake_never_coerced_to_zero():
    """Case 2: Verified zero incremental fee vs unknown uptake -> preserve 0.0 for fee and None for uptake."""
    from scripts.research_claims import summarize_claims_safely, validate_claim_record

    fee_zero = _base_claim(
        claim_id="C_fee",
        outcome="budget",
        evidence_class="measured",
        result_type="measured_component",
        value_status="proven_zero",
        value=0.0,
        scope_label="direct statutory fee schedule",
        publishable_wording="Statutory fee change is verified zero ($0.00B).",
    )
    uptake_unknown = _base_claim(
        claim_id="C_uptake",
        outcome="gni_per_capita",
        evidence_class="unsupported",
        result_type="qualitative_or_unresolved",
        value_status="unknown",
        value=None,
        source_locators=[],
        upstream_input_ids=[],
        scope_label=None,
        missing_reason="No observed uptake elasticity for the new voluntary opt-in tier.",
        next_test="Run a pilot or inspect comparable opt-in administrative take-up.",
        publishable_wording="Uptake response is unknown.",
    )
    rec = _base_record([fee_zero, uptake_unknown])
    assert validate_claim_record(rec) == []

    summary = summarize_claims_safely(rec["claims"])
    assert summary["proven_zero_ids"] == ["C_fee"]
    assert summary["missing_ids"] == ["C_uptake"]
    assert summary["counts_by_status"]["proven_zero"] == 1
    assert summary["counts_by_status"]["unknown"] == 1
    assert summary["has_unresolved_components"] is True

    # Reject unknown claim that smuggles a numeric 0.0 value
    bad_unknown = dict(uptake_unknown, value=0.0)
    errs = validate_claim_record(_base_record([fee_zero, bad_unknown]))
    assert any("must be null" in e.lower() or "forbidden" in e.lower() for e in errs)

    # Reject proven_zero with non-zero value
    bad_zero = dict(fee_zero, value=0.05)
    errs_z = validate_claim_record(_base_record([bad_zero]))
    assert any("proven_zero" in e for e in errs_z)


def test_fixture3_unsupported_response_in_derived_provenance_omitted_from_inputs_used():
    """Case 3: Unsupported response present in derived provenance but omitted from inputs_used -> reject downstream central claim and preserve count."""
    from core.data_entry import assumption, derive, structural
    from scripts.research_claims import check_derived_provenance_lineage

    official_count = structural(
        "official_count",
        value=1.0,
        reason="Synthetic verified unit count representing an official administrative exposure count.",
    )
    unsupported_resp = assumption(
        "unsupported_response_rate",
        low=0.05,
        central=0.20,
        high=0.40,
        unit="share",
        expires="2030-12-31",
        rationale="Judgement band for behavioural response without a local causal study.",
        no_source_reason="No causal study measures the behavioural response to this provision.",
    )
    downstream = derive("multiply", [official_count, unsupported_resp], unit="AUD_billions")

    results_inputs = {
        "sourced": {
            "official_count": official_count.to_dict(),
            "downstream_central_claim": downstream.to_dict(),
        },
        "assumptions": {
            "unsupported_response_rate": unsupported_resp.to_dict(),
        },
        "conventions": {},
        "structural": {},
        "policy": {},
    }
    # Author tries to declare only `downstream_central_claim` in `inputs_used`, omitting `unsupported_response_rate`!
    errs = check_derived_provenance_lineage(
        results_inputs,
        declared_inputs_used=["downstream_central_claim"],
        label="identified_floor",
    )
    assert any("unsupported_response_rate" in e for e in errs)

    # Preserving ONLY the official count passes cleanly
    assert check_derived_provenance_lineage(
        results_inputs,
        declared_inputs_used=["official_count"],
        label="identified_floor",
    ) == []


def test_fixture4_unsupported_adverse_effect_excluded_rejects_lower_bound_wording():
    """Case 4: Unsupported adverse effect excluded from a sourced subtotal -> reject lower-bound wording; keep subtotal labelled partial."""
    from scripts.research_claims import validate_claim_record

    sourced_benefit = _base_claim(
        claim_id="C_benefit",
        option="repeal",
        outcome="gni_per_capita",
        evidence_class="measured",
        result_type="measured_component",
        value_status="quantified",
        value=0.40,
        is_lower_bound=True,
        scope_label="lower bound on net GNI effect",
        publishable_wording="Conservative lower bound of +$0.40B net GNI.",
    )
    excluded_harm = _base_claim(
        claim_id="C_harm",
        option="repeal",
        outcome="gni_per_capita",
        evidence_class="unsupported",
        result_type="qualitative_or_unresolved",
        value_status="unknown",
        value=None,
        is_adverse_channel=True,
        source_locators=[],
        upstream_input_ids=[],
        scope_label=None,
        missing_reason="Magnitude of foregone consumer/market protection harm is not empirically identified.",
        next_test="Measure post-repeal dispute and quality outcomes in comparable deregulated sectors.",
        publishable_wording="Adverse harm channel remains unquantified.",
    )
    errs = validate_claim_record(_base_record([sourced_benefit, excluded_harm]))
    assert any("lower bound" in e.lower() or "lower_bound" in e.lower() for e in errs)

    # Fixing to partial subtotal (is_lower_bound=False, partial wording) passes
    partial_benefit = dict(
        sourced_benefit,
        is_lower_bound=False,
        scope_label="partial — direct compliance saving only; excludes unquantified harm",
        publishable_wording="Partial measured compliance saving of +$0.40B (excludes unquantified adverse harm).",
    )
    assert validate_claim_record(_base_record([partial_benefit, excluded_harm])) == []


def test_fixture5_foreign_study_applied_to_different_treatment_requires_transfer_review_or_scenario():
    """Case 5: Valid foreign study applied to a different treatment -> require transfer review or downgrade to conditional_model."""
    from scripts.research_claims import validate_claim_record

    unreviewed_foreign = _base_claim(
        claim_id="C_foreign",
        evidence_class="transferred_causal",
        result_type="causal_estimate",
        value_status="quantified",
        value=0.35,
        publishable_wording="Repeal raises GNI by $0.35B based on a US state study.",
    )
    errs = validate_claim_record(_base_record([unreviewed_foreign]))
    assert any("transfer" in e.lower() for e in errs)

    # Option A: downgrade to conditional_model (scenario) passes
    as_scenario = dict(
        unreviewed_foreign,
        result_type="conditional_model",
        publishable_wording="Conditional scenario: if the US elasticity transfers unchanged, GNI rises by $0.35B.",
    )
    assert validate_claim_record(_base_record([as_scenario])) == []

    # Option B: complete transfer_review passes
    reviewed = dict(
        unreviewed_foreign,
        transfer_review={
            "reviewed": True,
            "setting_comparison": "US state occupational licensing reform vs Australian federal permit margin; baseline stringency and enforcement comparable.",
            "invariant_mechanism": "Entry barrier wedge on small entrants scales with licence fee and processing delay.",
        },
    )
    assert validate_claim_record(_base_record([reviewed])) == []


def test_fixture6_budget_transfer_as_output_and_duplicated_clause_benefit_require_reconciliation():
    """Case 6: Budget transfer counted as output, or duplicated clause benefit -> require reconciliation before publishing affected total."""
    from scripts.research_claims import validate_claim_record

    transfer_as_gdp = _base_claim(
        claim_id="C_transfer",
        outcome="real_gdp_level",
        evidence_class="measured",
        result_type="measured_component",
        value_status="quantified",
        value=1.20,
        is_budget_transfer_only=True,
        reconciled=False,
    )
    errs_t = validate_claim_record(_base_record([transfer_as_gdp]))
    assert any("transfer" in e.lower() and "reconcil" in e.lower() for e in errs_t)

    dup_a = _base_claim(claim_id="C_dup_a", value=0.50, overlaps_claim_ids=["C_dup_b"], reconciled=False)
    dup_b = _base_claim(claim_id="C_dup_b", value=0.50)
    errs_d = validate_claim_record(_base_record([dup_a, dup_b]))
    assert any("overlap" in e.lower() or "reconcil" in e.lower() for e in errs_d)

    # Reconciled overlap passes
    dup_a_ok = dict(dup_a, reconciled=True, reconciliation_note="Netted $0.50B shared base in combined total.")
    assert validate_claim_record(_base_record([dup_a_ok, dup_b])) == []


def test_fixture7_breakeven_share_renders_0_2_pct_and_never_forecasts():
    """Case 7: 0.002 breakeven share -> render 0.2% and never forecast it."""
    from scripts.render_package_docs import render_template
    from scripts.research_claims import format_breakeven_share_pct, validate_claim_record

    assert format_breakeven_share_pct(0.002) == "0.2%"
    rendered = render_template("Required share: {{r:breakeven_wedge_pct|pct1}}", {"breakeven_wedge_pct": 0.002})
    assert rendered == "Required share: 0.2%"

    # Threshold claim with forecast wording MUST fail
    bad_forecast = _base_claim(
        claim_id="C_be",
        evidence_class="measured",
        result_type="threshold_or_bound",
        value_status="quantified",
        value=0.002,
        breakeven_share=0.002,
        units="share_of_exposed_value_added",
        publishable_wording="We forecast a 0.2% productivity gain from the reform.",
    )
    errs = validate_claim_record(_base_record([bad_forecast]))
    assert any("forecast" in e.lower() for e in errs)

    # Proper threshold wording passes
    ok_be = dict(
        bad_forecast,
        publishable_wording="Threshold: requires an additional 0.2% net benefit of exposed value added to break even.",
    )
    assert validate_claim_record(_base_record([ok_be])) == []


def test_fixture8_temporary_level_gain_repeated_as_permanent_growth_withheld():
    """Case 8: Temporary level gain repeated as permanent growth -> withhold persistent-growth claim pending evidence."""
    from scripts.research_claims import validate_claim_record

    bad_growth = _base_claim(
        claim_id="C_growth",
        outcome="persistent_growth",
        evidence_class="descriptive",
        result_type="causal_estimate",
        value_status="quantified",
        value=0.005,
        units="annual_growth_rate_pp",
        publishable_wording="Raises permanent annual GDP growth by 0.5 percentage points.",
    )
    errs = validate_claim_record(_base_record([bad_growth]))
    assert any("persistent_growth" in e or "persistent" in e.lower() for e in errs)

    # Withholding it as qualitative_or_unresolved passes
    withheld = dict(
        bad_growth,
        evidence_class="unsupported",
        result_type="qualitative_or_unresolved",
        value_status="unknown",
        value=None,
        source_locators=[],
        upstream_input_ids=[],
        scope_label=None,
        missing_reason="Only a one-off level shift is supported; no evidence of permanent growth-rate acceleration.",
        next_test="Test multi-year post-reform TFP growth trajectories against fade-out alternatives.",
        publishable_wording="Persistent growth effect withheld pending duration evidence.",
    )
    assert validate_claim_record(_base_record([withheld])) == []


def test_fixture9_changed_evidence_after_review_invalidates_critic_verdicts(tmp_path: Path):
    """Case 9: Changed evidence after review -> invalidate impacted critic verdicts and require fresh sign-off."""
    from scripts.critic_packet import build_critic_packet
    from scripts.engine_gates import check_critic_log

    pkg = tmp_path / "pkg_ev"
    pkg.mkdir()
    opt_eval = {
        "what_it_costs": "Direct compliance cost of administering the regime.",
        "what_it_protects": "Consumer protection baseline under existing rules.",
        "dynamic_effects": "Entry and innovation effects on small firms.",
        "durability": {"likelihood_to_last": "High — statutory rule", "reversal_cost": "Medium"},
        "identified_floor_npv_7pct_b": 0.1,
        "scenario_or_breakeven": {"breakeven_wedge_pct": 0.002},
        "expected_growth_assessment": "Positive expected growth under modest wedge.",
    }
    options = {
        "package": "pkg_ev",
        "regime_scope": {"law_kind": "regulatory", "primary_base": {"label": "Base", "value_b": 10.0, "source_id": "s1"}, "booked_measures": []},
        "parts": [
            {
                "part_id": "Part IV",
                "title": "Part IV",
                "sections": ["50"],
                "options": {"keep": opt_eval, "narrow": opt_eval, "repeal": opt_eval},
                "selected_option": "narrow",
                "selection_reason": "Narrowing reduces compliance cost while retaining core safeguards.",
            }
        ],
        "whole_scheme_redesign": dict(opt_eval, title="Redesign", selected=False),
        "package_coherence": {"overlaps_checked": True, "conflicts_checked": True, "summary": "No overlaps across provisions."},
    }
    (pkg / "options.json").write_text(json.dumps(options), encoding="utf-8")
    claims_v1 = _base_record([_base_claim(claim_id="C1", value=0.25)])
    (pkg / "claims.json").write_text(json.dumps(claims_v1), encoding="utf-8")

    _, sha_v1 = build_critic_packet(pkg)
    objs = [
        {"id": f"CRIT-{i}", "category": cat, "target": "Part IV", "objection": f"Substantive objection on {cat} for review."}
        for i, cat in enumerate(("leading_option", "status_quo", "source_fit", "missed_bigger_reform"), start=1)
    ]
    resps = [
        {"id": f"CRIT-{i}", "author_action": "rebutted_with_evidence", "author_response": f"Detailed primary evidence response for CRIT-{i}."}
        for i in range(1, 5)
    ]
    verds = [
        {"id": f"CRIT-{i}", "critic_verdict": "resolved", "critic_verdict_reason": f"Primary evidence meets CRIT-{i}."}
        for i in range(1, 5)
    ]
    (pkg / "critic_objections.json").write_text(
        json.dumps(
            {
                "critic_blind_to_author_argument": True,
                "packet_sha256": sha_v1,
                "independent_ranking": {"Part IV": ["narrow", "repeal", "keep"]},
                "objections": objs,
            }
        ),
        encoding="utf-8",
    )
    (pkg / "author_responses.json").write_text(json.dumps({"responses": resps}), encoding="utf-8")
    (pkg / "critic_verdicts.json").write_text(
        json.dumps({"packet_sha256": sha_v1, "published_unresolved_ids": [], "verdicts": verds}),
        encoding="utf-8",
    )

    assert check_critic_log(pkg, require=True) == []

    # Mutate evidence in claims.json after review -> digest changes -> stale critic verdicts MUST fail!
    claims_v2 = _base_record([_base_claim(claim_id="C1", value=0.45, evidence_class="transferred_causal", result_type="conditional_model")])
    (pkg / "claims.json").write_text(json.dumps(claims_v2), encoding="utf-8")
    _, sha_v2 = build_critic_packet(pkg)
    assert sha_v2 != sha_v1

    errs = check_critic_log(pkg, require=True)
    assert any("Stale critic sign-off" in e for e in errs)


def test_closed_evidence_class_enum_rejects_letter_codes_and_lineage_catches_cycles():
    """Closed 6-string evidence_class enum rejects letter codes A-F; provenance walker catches cycles and unknown IDs."""
    from scripts.research_claims import check_derived_provenance_lineage, validate_claim_record

    for letter in ("A", "B", "C", "D", "E", "F"):
        bad = _base_claim(evidence_class=letter)
        errs = validate_claim_record(_base_record([bad]))
        assert any("evidence_class" in e for e in errs), f"Letter code {letter!r} should be rejected"

    # Unknown input ID and cycle detection
    cyclic_inputs = {
        "sourced": {
            "x": {"provenance": {"kind": "derived", "formula": "sum", "input_ids": ["y"]}},
            "y": {"provenance": {"kind": "derived", "formula": "sum", "input_ids": ["x"]}},
        },
        "assumptions": {},
        "conventions": {},
        "structural": {},
        "policy": {},
    }
    errs_cyc = check_derived_provenance_lineage(cyclic_inputs, declared_inputs_used=["x"], label="test")
    assert any("cycle" in e.lower() for e in errs_cyc)

    errs_unk = check_derived_provenance_lineage(cyclic_inputs, declared_inputs_used=["missing_id"], label="test")
    assert any("unknown" in e.lower() for e in errs_unk)


def test_end_to_end_mixed_data_rich_and_evidence_poor_mechanisms(tmp_path: Path):
    """§4: One data-rich measured mechanism and one evidence-poor unresolved mechanism in the same assessment."""
    from scripts.research_claims import check_research_assessment, summarize_claims_safely

    data_rich = _base_claim(
        claim_id="C_rich_fee",
        provision="Schedule 1 s 51AB",
        option="repeal",
        outcome="budget",
        units="AUD_billions_npv_7pct",
        evidence_class="measured",
        evidence_grade="C",
        result_type="measured_component",
        value_status="quantified",
        value=0.085,
        upstream_input_ids=["filing_fee_total_b"],
        calculation={
            "transform": "identity",
            "input_ids": ["filing_fee_total_b"],
            "display_decimals": 3,
        },
        scope_label="partial — verified statutory filing fee receipts only",
        publishable_wording="Measured direct filing fee saving of $0.085B (partial component).",
    )
    evidence_poor = _base_claim(
        claim_id="C_poor_delay",
        provision="Schedule 1 s 51AB",
        option="repeal",
        outcome="gni_per_capita",
        evidence_class="unsupported",
        result_type="qualitative_or_unresolved",
        value_status="unknown",
        value=None,
        is_adverse_channel=False,
        source_locators=[],
        upstream_input_ids=[],
        scope_label=None,
        missing_reason="No Australian causal study identifies the marginal delay cost of mandatory clearance.",
        next_test="Compare deal completion times and abandonment rates before and after threshold changes.",
        publishable_wording="Incremental merger delay GNI effect remains unresolved.",
    )
    rec = _base_record([data_rich, evidence_poor], assessment_status="research_only", preferred_option="unresolved")
    rdir = tmp_path / "research" / "mixed_pkg"
    rdir.mkdir(parents=True)
    (rdir / "results.json").write_text(
        json.dumps(
            {
                "inputs": {
                    "sourced": {
                        "filing_fee_total_b": {
                            "low": 0.085,
                            "central": 0.085,
                            "high": 0.085,
                            "unit": "AUD_billions_npv_7pct",
                            "provenance": {"kind": "sourced", "source_id": "abs_count"},
                        }
                    },
                    "assumptions": {},
                    "conventions": {},
                    "structural": {},
                    "policy": {},
                }
            }
        ),
        encoding="utf-8",
    )
    (rdir / "claims.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    assert check_research_assessment(rdir, root=tmp_path) == []
    s = summarize_claims_safely(rec["claims"])
    assert s["quantified_ids"] == ["C_rich_fee"]
    assert s["missing_ids"] == ["C_poor_delay"]
    assert s["counts_by_status"]["quantified"] == 1
    assert s["counts_by_status"]["unknown"] == 1
    assert s["has_unresolved_components"] is True
