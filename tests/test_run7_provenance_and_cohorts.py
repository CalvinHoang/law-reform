"""
Run 7 Workstream A Tests — R01–R07 (Provenance, Source Extraction, Period/Cohort & Causal Admissibility)
========================================================================================================
Covers:
  - R01: Universal numerical provenance across research scripts (rejects bare empirical literals
         in research analysis scripts while allowing controlled constants & unit conversions).
  - R02: Structured source extraction metadata (`observations.json`) distinguishing automated
         hashed sources, manual unverified extractions, and restricted unavailable data.
  - R03: Period, population, and cohort consistency (rejects naive annualisation of partial-year
         data, duplicate/overlapping transitional+mandatory cohorts, stock+flow mixing, and
         incompatible denominators such as persons vs dwellings or grants vs NOM arrivals).
  - R05/R06: Material assumption metadata and causal-claim admissibility (prevents descriptive
         statistics from being promoted to causal_estimate without identification design).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def test_r01_research_script_rejects_bare_empirical_literals_and_validates_input_roles(tmp_path: Path):
    from scripts.research_claims import check_research_script_literals, validate_observations_registry

    bad_script = tmp_path / "bad_analysis.py"
    bad_script.write_text(
        "def run():\n    obs_waivers = 286\n    treasury_rbe_m = 10.8\n    return obs_waivers * treasury_rbe_m\n",
        encoding="utf-8",
    )
    errs = check_research_script_literals(bad_script)
    assert any("286" in e for e in errs)
    assert any("10.8" in e for e in errs)

    # Clean script loading observations from JSON and using only controlled scaling constants (1e6, 1e9, 100.0, 0, 1) passes
    good_script = tmp_path / "good_analysis.py"
    good_script.write_text(
        "import json\nfrom pathlib import Path\n"
        "def run(p: Path):\n"
        "    obs = json.loads(p.read_text())\n"
        "    return round(obs['x'] * 1_000_000_000.0 / 1e6, 2)\n",
        encoding="utf-8",
    )
    assert check_research_script_literals(good_script) == []

    # R01 role check: empirical observation relabelled as reporting_convention without source MUST fail
    bad_obs = {
        "schema_version": "1.0",
        "observations": [
            {
                "id": "obs_waivers",
                "value": 286,
                "unit": "applications",
                "input_role": "empirical_observation",
                "source_id": "",
                "publisher": "ACCC",
                "document_version": "FY 2025-26",
                "locator": "Operational update",
                "observation_window": "2026-01-01 to 2026-06-30",
                "population": "mandatory_merger_filings",
                "extraction_method": "manual_unverified",
                "verification_status": "independently_verified",
            }
        ],
    }
    obs_errs = validate_observations_registry(bad_obs)
    assert any("source_id" in e for e in obs_errs)
    assert any("independently_verified" in e for e in obs_errs)


def test_r03_period_population_and_cohort_consistency_rejects_defects():
    from scripts.research_claims import check_period_cohort_compatibility

    # 1. Partial-year unsupported annualisation rejected
    partial_claim = {
        "claim_id": "C_part",
        "period_cohort": {
            "period_kind": "partial_year",
            "start_date": "2026-01-01",
            "end_date": "2026-06-30",
            "is_partial_year": True,
            "annualised": True,
            "annualisation_justification": "",
            "cohort_type": "mandatory_window",
            "stock_or_flow": "flow",
            "denominator_unit": "applications",
            "geographic_scope": "Australia",
        },
    }
    errs_ann = check_period_cohort_compatibility([partial_claim])
    assert any("annualis" in e.lower() for e in errs_ann)

    # 2. Duplicate/overlapping cohorts (voluntary 2025 + mandatory 2026 mixed into one cohort sum)
    c1 = {
        "claim_id": "C_vol",
        "period_cohort": {
            "period_kind": "transition_window",
            "start_date": "2025-07-01",
            "end_date": "2025-12-31",
            "is_partial_year": True,
            "cohort_type": "voluntary_transitional",
            "stock_or_flow": "flow",
            "denominator_unit": "notifications",
            "geographic_scope": "Australia",
            "overlaps_cohort_ids": ["C_mand"],
            "cohort_reconciled": False,
        },
    }
    c2 = {
        "claim_id": "C_mand",
        "period_cohort": {
            "period_kind": "partial_year",
            "start_date": "2026-01-01",
            "end_date": "2026-06-30",
            "is_partial_year": True,
            "cohort_type": "mandatory_window",
            "stock_or_flow": "flow",
            "denominator_unit": "notifications",
            "geographic_scope": "Australia",
        },
    }
    errs_dup = check_period_cohort_compatibility([c1, c2])
    assert any("cohort" in e.lower() and "reconcil" in e.lower() for e in errs_dup)

    # 3. Stock vs flow and persons vs dwellings / grants vs NOM mismatch when combined
    c_stock = {
        "claim_id": "C_dwell",
        "additive_group": "g1",
        "period_cohort": {
            "period_kind": "financial_year",
            "start_date": "2025-07-01",
            "end_date": "2026-06-30",
            "is_partial_year": False,
            "cohort_type": "housing_stock",
            "stock_or_flow": "stock",
            "denominator_unit": "dwellings",
            "geographic_scope": "Australia",
        },
    }
    c_flow = {
        "claim_id": "C_nom",
        "additive_group": "g1",
        "period_cohort": {
            "period_kind": "financial_year",
            "start_date": "2025-07-01",
            "end_date": "2026-06-30",
            "is_partial_year": False,
            "cohort_type": "nom_arrivals",
            "stock_or_flow": "flow",
            "denominator_unit": "persons",
            "geographic_scope": "Australia",
        },
    }
    errs_mix = check_period_cohort_compatibility([c_stock, c_flow], require_same_group_compatibility=True)
    assert any("stock_or_flow" in e for e in errs_mix)
    assert any("denominator_unit" in e for e in errs_mix)


def test_r06_descriptive_evidence_cannot_claim_causal_estimate_without_design():
    from scripts.research_claims import validate_claim_record

    bad_causal = {
        "claim_id": "C_desc_causal",
        "provision": "Part IVA s 51ABE",
        "option": "keep",
        "baseline": "Pre-2026 voluntary clearance",
        "outcome": "real_gdp_level",
        "units": "AUD_billions_per_year",
        "horizon": "annual",
        "source_locators": [{"source_id": "accc_2026", "locator": "median 17 days"}],
        "evidence_class": "descriptive",
        "result_type": "causal_estimate",
        "value_status": "quantified",
        "value": 0.05,
        "limitations": "Elapsed review days only.",
        "reversal_test": "Compare against matched completion times.",
        "reviewer_decision": "pending",
        "publishable_wording": "Shorter review period proves causal gain of $0.05B.",
    }
    rec = {
        "schema_version": "1.0",
        "regime": "Test",
        "assessment_status": "research_only",
        "baseline": {"as_of_date": "2026-12-25", "description": "Baseline description for test."},
        "claims": [bad_causal],
    }
    errs = validate_claim_record(rec)
    assert any("causal_estimate" in e for e in errs)
