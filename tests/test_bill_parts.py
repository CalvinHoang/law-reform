"""
Required Bill-package parts (Gate 10, `scripts/bill_parts.py`)
===============================================================
A synthetic two-schedule package on a synthetic Act with a consent provision. The complete
fixture passes; each seeded failure removes or fakes one part and must be caught.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from scripts import bill_parts as bp
from scripts.render_package_docs import check_package_docs, render_package_docs

ACT = """\
10  Payments
(1)\tA person is entitled to a payment worked out in accordance with the rules.
20  Rules
(1)\tThe Minister may, by legislative instrument, make rules prescribing matters required by this Act.
(2)\tThe Minister must not make Category A rules unless the Commonwealth and each State have agreed to the making of the rules.
(3)\tThe Minister must not make Category D rules unless each State has been consulted in relation to the making of the rules.
(4)\tThe following table sets out the categories of rules.
Item | Category of rules | Description
1 | Category A rules | Rules made for the purposes of subsection 10(1).
2 | Category D rules | Rules made for the purposes of section 30. All other rules, except Category A rules.
30  Registration
(1)\tThe Registrar may register a person who applies in the approved form.
"""

BILL = """\
# Exposure Draft — Demo Payments Amendment Bill 2099

## Schedule 1 — Payments by formula

- **Item 1 — subsection 10(1) (Payments):** Rules made for the purposes of subsection 10(1) must set each payment by a published formula of assessed need.

## Schedule 2 — Notify, don't register

- **Item 1 — section 30 (Registration):** A person may notify the Registrar instead of applying under section 30, and the Registrar must enter the person on the register.
"""

EM = """\
# Explanatory Memorandum — Demo Payments Amendment Bill 2099

Ten-year Budget effect: {{r:budget_impact.central.ten_year_net_nom_b|sb2}}.

{{part:financial_impact}}

{{part:notes_on_clauses}}

{{part:human_rights}}

{{part:scrutiny}}

{{part:delivery_path}}
"""

PER_CLAUSE = [
    {
        "clause_unit": "Schedule 1 — Payments by formula",
        "budget_10yr_net_nom_b": 3.0,
        "gni_npv_7pct_central_b": 0.4,
        "losers": [{"group": "Recipients with high assessed need", "class": "vulnerable_or_capped", "mechanism": "Lower payment under the formula"}],
        "sections": ["10"],
    },
    {
        "clause_unit": "Schedule 2 — Notify, don't register",
        "budget_10yr_net_nom_b": 1.0,
        "gni_npv_7pct_central_b": 0.2,
        "losers": [{"group": "Registration consultants", "class": "rent", "mechanism": "Fewer applications to prepare"}],
        "sections": ["30"],
    },
]


def complete_parts() -> dict:
    return {
        "notes_on_clauses": {
            "Schedule 1": {
                "items": {
                    "Item 1": {
                        "explanation": "This item requires the rules made under subsection 10(1) to fix each payment by a published formula keyed to assessed need, replacing case-by-case negotiation of the amount with a schedule anyone can check against their own assessment.",
                        "reason": "Negotiated amounts drift upward through repeated discretionary top-ups (D3, M5); a published formula removes that ratchet and makes the entitlement automatic.",
                    }
                }
            },
            "Schedule 2": {
                "items": {
                    "Item 1": {
                        "explanation": "Under section 30 a person must apply and wait for registration before operating. The item lets them notify the Registrar instead, and the Registrar is obliged to list them, so entry no longer waits on an approval decision.",
                        "reason": "Prior approval screens out few bad operators but delays every good one; notify-over-permit lowers the entry barrier without losing the register (M1, D3).",
                    }
                }
            },
        },
        "human_rights": {
            "overview": "The Bill sets payments by a published formula and replaces registration with notification. It engages the right to social security, because some recipients receive less, and the right to privacy, because notifying operators are listed on a public register.",
            "schedules": {
                "Schedule 1": {
                    "engaged": [
                        {
                            "right": "social_security",
                            "effect": "limits",
                            "analysis": "Recipients whose current negotiated amount exceeds the formula amount for their assessed need will receive less. The formula still funds the assessed need, so the payment remains available and adequate, but the reduction is a retrogressive measure that must be justified.",
                            "legitimate_objective": "Keeping the scheme affordable and treating recipients with the same assessed need the same way, which is a legitimate objective for a scheme funded from general revenue.",
                            "rational_connection": "Replacing negotiated amounts with a need-based formula directly removes the upward drift that makes equal needs receive unequal payments, so the measure achieves its aim.",
                            "proportionality": "The reduction only reaches amounts above the formula level for the same need, the formula is published and reviewable, and nobody falls below the amount set for their assessed need.",
                            "less_restrictive_alternatives": "A glide path that phases reductions over several years was considered; it is drafted as an optional severable module so Parliament can choose it at its stated cost.",
                        }
                    ],
                    "not_engaged": [],
                },
                "Schedule 2": {
                    "engaged": [
                        {
                            "right": "privacy",
                            "effect": "limits",
                            "analysis": "Entering notifying operators on the register publishes their name and business details. That is an interference with privacy for sole traders whose business details are also personal details, though the same entry already follows registration today.",
                            "legitimate_objective": "Letting the public and the regulator see who is operating, so complaints and banning orders can reach notified operators just as they reach registered ones.",
                            "rational_connection": "A public listing is the means by which consumers check an operator and by which the regulator targets compliance work, so publication serves the oversight aim.",
                            "proportionality": "Only the details already published for registered operators are listed, nothing new is collected, and an operator who stops trading is removed from the listing.",
                            "less_restrictive_alternatives": "A private list visible only to the regulator was considered but would stop consumers checking an operator before engaging them, which is the main protection notification relies on.",
                        }
                    ],
                    "not_engaged": [],
                },
            },
            "conclusion": "compatible_with_justified_limits",
            "conclusion_reasoning": "Both limitations pursue legitimate aims by the least restrictive means that still achieve them: the payment formula preserves funding for each assessed need, and the register lists only details that registration already publishes.",
        },
        "scrutiny": {
            "issues": {
                "delegated_legislation": [
                    {
                        "units": ["Schedule 1"],
                        "response": "The formula itself is left to rules because it must be recalibrated as cost data change; the Bill fixes the principle in the Act and the rules stay disallowable legislative instruments.",
                    }
                ],
                "automated_decisions": [
                    {
                        "units": ["Schedule 1"],
                        "response": "The payment is computed by formula from the assessment. A person can seek internal and then merits review of whether the assessment was right and whether the formula was applied correctly.",
                    }
                ],
            },
            "review_rights": {
                "Schedule 1": {
                    "decisions": [
                        {
                            "decision": "Amount of a payment worked out by the formula",
                            "review": "internal_review_then_merits_review",
                            "justification": "The existing review pathway for payment decisions continues to apply, so a person can test both the assessment and the arithmetic before an independent tribunal.",
                        }
                    ]
                },
                "Schedule 2": {
                    "decisions": [
                        {
                            "decision": "Entry of a notifying person on the register",
                            "review": "merits_review",
                            "justification": "Entry is mandatory once notice is given, so there is no adverse decision at entry; removal decisions remain reviewable on the merits as they are now.",
                        }
                    ]
                },
            },
        },
        "delivery_path": {
            "dispositions": {},
            "other_intergovernmental_dependencies": [],
            "none_reason": "The scheme is funded and delivered by the Commonwealth alone; no funding agreement or State delivery arrangement depends on either schedule.",
        },
        "intergovernmental_agreement": {
            "parties": "The Commonwealth of Australia and each State, acting through the Ministers responsible for the scheme under the principal Act.",
            "purpose": "To record each State's agreement to Category A rules that set payments by formula, so that Schedule 1 can operate from the date the Bill commences.",
            "cost_sharing": "Savings accrue to the Commonwealth; a State that shows a cost shift to its own services is compensated from the saving, measured by the agreed review.",
            "review_and_disputes": "The parties review the formula's outcomes after the first full year and resolve disagreements through the Ministers' council before any rule is remade.",
            "schedules": {
                "Schedule 1": {
                    "commitments": "Each State agrees to the making of Category A rules that set each payment by the published need-based formula, and to the formula's annual recalibration.",
                    "fallback": "If a State withholds agreement, Schedule 1 does not operate and its saving is removed from the unconditional Budget line until agreement is given.",
                }
            },
        },
    }


@pytest.fixture()
def demo(tmp_path: Path) -> Path:
    root = tmp_path
    ref = root / ".agents" / "skills" / "legislative-fiscal-reform" / "references"
    ref.mkdir(parents=True)
    (ref / "theory_reference.md").write_text("Codes: M1 M5 D3\n", encoding="utf-8")
    (root / "sources" / "extracted").mkdir(parents=True)
    (root / "sources" / "extracted" / "demo_act.txt").write_text(ACT, encoding="utf-8")
    (root / "sources" / "manifest.json").write_text(
        json.dumps({"sources": [{"id": "demo_act", "register_id": "C2099C00001", "extracted_path": "sources/extracted/demo_act.txt"}]}),
        encoding="utf-8",
    )
    pkg = root / "packages" / "demo"
    pkg.mkdir(parents=True)
    (pkg / "bill.template.md").write_text(BILL, encoding="utf-8")
    (pkg / "explanatory_memorandum.template.md").write_text(EM, encoding="utf-8")
    (pkg / "clause_map.json").write_text(
        json.dumps(
            {
                "sources": ["demo_act"],
                "provisions": [
                    {"section": "10", "heading": "Payments", "what_it_does": "Entitles a person to a payment worked out under the rules."},
                    {"section": "30", "heading": "Registration", "what_it_does": "Lets the Registrar register a person who applies."},
                ],
            }
        ),
        encoding="utf-8",
    )
    write_parts(pkg, complete_parts())
    return root


def write_parts(pkg: Path, parts: dict) -> None:
    (pkg / "bill_parts.json").write_text(json.dumps(parts, indent=2), encoding="utf-8")
    results = {
        "budget_impact": {"central": {"net_fiscal_nom_saving_b": [0.2, 0.3, 0.4, 0.4, 0.4, 0.5, 0.5, 0.5, 0.4, 0.4], "ten_year_net_nom_b": 4.0}},
        "per_clause": PER_CLAUSE,
    }
    bp.annotate_results(results, pkg, root=pkg.parents[1])
    (pkg / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


def gate(root: Path) -> list[str]:
    return bp.check_bill_parts("demo", root=root)


def mutate(root: Path, fn) -> list[str]:
    parts = copy.deepcopy(complete_parts())
    fn(parts)
    write_parts(root / "packages" / "demo", parts)
    return gate(root)


# --- mechanical scans ---------------------------------------------------------------
def test_parse_bill_schedules_and_items():
    bill = bp.parse_bill(BILL)
    assert bill["title"] == "Demo Payments Amendment Bill 2099"
    assert [s["key"] for s in bill["schedules"]] == ["Schedule 1", "Schedule 2"]
    assert [i["key"] for i in bill["schedules"][0]["items"]] == ["Item 1"]


def test_extract_refs_lists_and_other_acts():
    refs = bp.extract_refs("subsections 32L(6) and (7A), section 33 and subsection 14(2) of the Legislation Act 2003")
    assert [r["ref"] for r in refs] == ["32L(6)", "32L(7A)", "33"]


def test_consent_scan_maps_table_rows_to_requirements():
    found = bp.scan_consent_provisions(ACT, source_id="demo_act")
    by_kind = {f["kind"]: f for f in found}
    assert [g["ref"] for g in by_kind["unanimous"]["governed"]] == ["10(1)"]
    # The "except Category A rules" mention in the Category D row does not pull 30 into Category A.
    assert [g["ref"] for g in by_kind["consultation"]["governed"]] == ["30"]


def test_direct_consent_hit_makes_schedule_contingent(demo: Path):
    res = json.loads((demo / "packages" / "demo" / "results.json").read_text())
    dp = res["delivery_path"]
    assert dp["contingent_schedules"] == ["Schedule 1"]
    s2 = dp["schedules"][1]
    assert not s2["contingent"] and s2["consultation_required"], "Category D consultation is listed, not contingent"
    fi = res["financial_impact"]
    assert fi["contingent_ten_year_b"] == pytest.approx(3.0)
    assert fi["unconditional_ten_year_b"] == pytest.approx(1.0)
    assert fi["forward_estimates_net_b"] == pytest.approx(1.3)


# --- the complete package passes and renders -----------------------------------------
def test_complete_package_passes_and_renders_every_part(demo: Path):
    assert gate(demo) == []
    docs = render_package_docs("demo", root=demo)
    em = docs["explanatory_memorandum"]
    for heading in ("Financial impact statement", "Notes on clauses", "Statement of Compatibility with Human Rights", "Scrutiny of Bills matters", "Delivery path"):
        assert heading in em
    assert "Contingent on State and Territory agreement:** $3.00B" in em or "+$3.00B" in em
    assert "Draft Intergovernmental Agreement" in docs["intergovernmental_agreement"]


def test_rendered_iga_is_removed_when_no_longer_needed(demo: Path):
    pkg = demo / "packages" / "demo"
    for name, text in render_package_docs("demo", root=demo).items():
        (pkg / f"{name}.md").write_text(text, encoding="utf-8")
    assert check_package_docs("demo", root=demo) == []
    (pkg / "bill.template.md").write_text(BILL.replace("Rules made for the purposes of subsection 10(1) must set", "The Secretary must set"), encoding="utf-8")
    parts = complete_parts()
    parts["delivery_path"]["dispositions"]["Schedule 1|demo_act:20|10(1)"] = {
        "engaged": False,
        "reason": "The item now has the Secretary set the formula directly under the Act, so no rule under subsection 10(1) is made or changed and the s 20 agreement requirement is never reached.",
    }
    write_parts(pkg, parts)
    assert json.loads((pkg / "results.json").read_text())["delivery_path"]["contingent_schedules"] == []
    assert any("intergovernmental_agreement.md exists" in e for e in check_package_docs("demo", root=demo))


# --- seeded failures -----------------------------------------------------------------
def test_missing_em_marker_fails(demo: Path):
    em = demo / "packages" / "demo" / "explanatory_memorandum.template.md"
    em.write_text(EM.replace("{{part:human_rights}}", ""), encoding="utf-8")
    assert any("part:human_rights" in e for e in gate(demo))


def test_missing_parts_file_fails(demo: Path):
    (demo / "packages" / "demo" / "bill_parts.json").unlink()
    assert any("Missing bill_parts.json" in e for e in gate(demo))


def test_missing_clause_note_fails(demo: Path):
    errs = mutate(demo, lambda p: p["notes_on_clauses"]["Schedule 2"]["items"].pop("Item 1"))
    assert any("Schedule 2].items[Item 1].explanation" in e for e in errs)


def test_boilerplate_clause_notes_fail(demo: Path):
    def fake(p):
        same = "This item amends section 10 and section 30 to give effect to the reform described in the general outline and should be read together with the rest of the Schedule."
        p["notes_on_clauses"]["Schedule 1"]["items"]["Item 1"]["explanation"] = same
        p["notes_on_clauses"]["Schedule 2"]["items"]["Item 1"]["explanation"] = same
    assert any("near-duplicates" in e for e in mutate(demo, fake))


def test_note_that_names_no_provision_of_its_item_fails(demo: Path):
    def fake(p):
        p["notes_on_clauses"]["Schedule 2"]["items"]["Item 1"]["explanation"] = (
            "This item modernises the way operators come onto the books so that the arrangements are simpler, faster, cheaper "
            "and more transparent for everyone concerned with the operation of the scheme."
        )
    assert any("names none of the provisions" in e for e in mutate(demo, fake))


def test_note_reason_without_theory_code_fails(demo: Path):
    def fake(p):
        p["notes_on_clauses"]["Schedule 1"]["items"]["Item 1"]["reason"] = "The formula is fairer and simpler for everyone involved, and it saves the Commonwealth money over time."
    assert any("cites no theory code" in e for e in mutate(demo, fake))


def test_triggered_right_not_assessed_fails(demo: Path):
    def fake(p):
        p["human_rights"]["schedules"]["Schedule 2"]["engaged"] = []
        p["human_rights"]["schedules"]["Schedule 2"]["not_engaged"] = []
    assert any("does not assess 'privacy'" in e for e in mutate(demo, fake))


def test_vulnerable_loser_without_limited_right_fails(demo: Path):
    def fake(p):
        e = p["human_rights"]["schedules"]["Schedule 1"]["engaged"][0]
        e["effect"] = "promotes"
    assert any("vulnerable_or_capped" in e for e in mutate(demo, fake))


def test_limitation_without_proportionality_fails(demo: Path):
    errs = mutate(demo, lambda p: p["human_rights"]["schedules"]["Schedule 1"]["engaged"][0].pop("proportionality"))
    assert any("proportionality" in e for e in errs)


def test_conclusion_inconsistent_with_limits_fails(demo: Path):
    errs = mutate(demo, lambda p: p["human_rights"].__setitem__("conclusion", "compatible"))
    assert any("conclusion is 'compatible'" in e for e in errs)


def test_unanswered_scrutiny_matter_fails(demo: Path):
    errs = mutate(demo, lambda p: p["scrutiny"]["issues"].pop("delegated_legislation"))
    assert any("scrutiny.issues[delegated_legislation] does not answer Schedule 1" in e for e in errs)


def test_review_rights_cannot_claim_no_decision_where_text_makes_one(demo: Path):
    def fake(p):
        p["scrutiny"]["review_rights"]["Schedule 1"] = {
            "no_decision_reason": "The schedule only changes how an amount is worked out and does not create any decision for anyone to review."
        }
    assert any("lists no decisions" in e for e in mutate(demo, fake))


def test_direct_consent_hit_cannot_be_dismissed(demo: Path):
    res = json.loads((demo / "packages" / "demo" / "results.json").read_text())
    hid = res["delivery_path"]["schedules"][0]["contingent_on"][0]

    def fake(p):
        p["delivery_path"]["dispositions"][hid] = {
            "engaged": False,
            "reason": "Section 20 does not matter here because the Commonwealth will simply make the rules itself without needing anyone else, and the States have no real interest in payments.",
        }
    assert any("says not engaged, but the Bill itself requires" in e for e in mutate(demo, fake))


def test_indirect_consent_hit_needs_disposition(demo: Path):
    pkg = demo / "packages" / "demo"
    (pkg / "bill.template.md").write_text(
        BILL.replace(
            "Rules made for the purposes of subsection 10(1) must set each payment by a published formula of assessed need.",
            "Despite subsection 10(1), the Secretary must set each payment by a published formula of assessed need.",
        ),
        encoding="utf-8",
    )
    write_parts(pkg, complete_parts())
    assert any("dispositions[Schedule 1|demo_act:20|10(1)] is missing" in e for e in gate(demo))


def test_contingent_schedule_without_iga_fails(demo: Path):
    errs = mutate(demo, lambda p: p.pop("intergovernmental_agreement"))
    assert any("intergovernmental_agreement.schedules[Schedule 1].commitments" in e for e in errs)


def test_state_cost_shift_needs_a_dependency_entry(demo: Path):
    pkg = demo / "packages" / "demo"
    write_parts(pkg, complete_parts())
    res = json.loads((pkg / "results.json").read_text())
    res["budget_impact"]["central"]["state_ten_year_cost_nom_b"] = 0.5
    bp.annotate_results(res, pkg, root=demo)
    (pkg / "results.json").write_text(json.dumps(res), encoding="utf-8")
    assert any("State fiscal effect" in e for e in gate(demo))


def test_typed_figure_in_parts_fails(demo: Path):
    def fake(p):
        p["human_rights"]["overview"] += " It saves 4.2 billion dollars."
    assert any("bare number '4.2'" in e for e in mutate(demo, fake))


def test_stale_delivery_path_in_results_fails(demo: Path):
    pkg = demo / "packages" / "demo"
    res = json.loads((pkg / "results.json").read_text())
    res["delivery_path"]["contingent_schedules"] = []
    (pkg / "results.json").write_text(json.dumps(res), encoding="utf-8")
    assert any("delivery_path differs from a fresh scan" in e for e in gate(demo))


# --- real packages ------------------------------------------------------------------
def test_real_packages_pass_gate_10():
    from scripts.check_package import ROOT, discover_non_legacy_packages

    for pkg in discover_non_legacy_packages(ROOT):
        assert bp.check_bill_parts(pkg, root=ROOT) == [], pkg
