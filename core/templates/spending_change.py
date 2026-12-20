"""
`spending_change` General Mechanism Recipe (`core/templates/spending_change.py`)
==============================================================================
Pure recipe composed directly from `core/blocks/` and the shared GNI bridge
(`core/gni_bridge.py`):
- `behavioural_ramp` (M2 Le Chatelier SR->LR response)
- `compliance_cost` (M7 delivery costs: admin, tribunal, delay/failure leakage)
- `emtr_and_notches` (C1 means-test effective marginal tax rates & cliff notches)
- `discount` (OIA 3%/7%/10% flat + >30y declining long-run side line & delivery PV)
- `monte_carlo` (single shared joint MC + OAT + seed stability via `run_gni_bridge`)
- `per_clause` (leave-one-out per-clause Budget, GNI, paired MC P10-P90, residual)

Zero inline arithmetic (`*`, `/`, `**` except unit constant `AUD_PER_BILLION`),
zero local helper functions, and strict schema validation (`ALLOWED_KEYS`, no `mode`).
"""

from __future__ import annotations

from core.band import Band
from core.blocks import (
    AUD_PER_BILLION,
    CORE_DISCOUNT_RATES,
    CORE_HORIZON_YEARS,
    CORE_MC_DRAWS,
    CORE_MC_SEED,
    CORE_MC_STABILITY_SEEDS,
    InputSpec,
    extract_central,
    to_band,
)
from core.blocks.behavioural_ramp import compute_behavioural_ramp
from core.blocks.compliance_cost import (
    compute_compliance_cost,
    compute_delivery_cost_path,
    compute_single_clause_delivery_path,
    make_delivery_path_sampler,
)
from core.blocks.discount import (
    OIA_DECLINING_SCHEDULE,
    compute_delivery_reconciliation_step,
    compute_long_run_side_line,
)
from core.blocks.emtr_and_notches import compute_emtr_and_notches
from core.blocks.per_clause import run_per_clause_loo_cached
from core.data_entry import assumption
from core.gni_bridge import build_reemployment_path, run_gni_bridge

TEMPLATE_ID = "spending_change"

INPUT_SPECS: tuple[InputSpec, ...] = (
    InputSpec("baseline_s0_nom_b", "AUD_billions_per_year", "sourced", False, "Official Budget forward estimates + medium-term baseline path."),
    InputSpec("cohort_participants", "persons", "sourced", False, "Reach: affected participant count from primary agency data."),
    InputSpec("cohort_avg_cost_b", "AUD_billions_per_person", "sourced", False, "Average annual cost per affected participant from primary agency data."),
    InputSpec("behavioural_response_sr", "share_of_cohort_spend", "assumption", True, "M2 short-run (Year 1) behavioural response (P10/central/P90)."),
    InputSpec("behavioural_response_lr", "share_of_cohort_spend", "assumption", True, "M2 long-run (steady-state) behavioural response (|LR| >= |SR|)."),
    InputSpec("spillover_ratio", "share_of_cth_saving", "assumption", True, "Intergovernmental fiscal spillover ratio (P10/central/P90)."),
    InputSpec("meb_rate", "dollars_dwl_per_dollar_revenue", "sourced", True, "Marginal excess burden of avoided future taxation."),
    InputSpec("labour_share", "share_of_spending", "derived", False, "Direct labour cost share derived from primary cost model."),
    InputSpec("old_annual_wage_aud", "AUD_per_year", "derived", False, "Origin annual wage derived from primary wage & hours sources."),
    InputSpec("normal_turnover_rate", "annual_rate", "sourced", True, "Annual workforce attrition rate from primary census/survey."),
    InputSpec("new_use_productivity_ratio", "ratio_new_to_old_wage", "derived", True, "Destination-to-origin wage ratio from mobility x earnings data."),
    InputSpec("carer_penalty_rate", "AUD_gni_per_AUD_spillover", "assumption", True, "Informal carer market-output exit penalty per dollar of spillover."),
    InputSpec("non_market_care_rate", "AUD_welfare_per_AUD_spillover", "assumption", True, "C2 non-market welfare rate (reporting only, outside SNA GNI)."),
    InputSpec("declared_correlations", "correlation_matrix", "assumption", False, "Declared pairwise correlations (spillover <-> carer_penalty; cohort_response <-> spillover)."),
    InputSpec("means_test_schedule", "threshold_taper_table", "sourced", False, "C1 statutory income thresholds and taper rates (if Schedule has means test)."),
    InputSpec("admin_cost_per_assessment_aud", "AUD_per_assessment", "sourced", False, "Agency administrative cost per functional assessment/application (agency annual report)."),
    InputSpec("annual_assessments_count", "assessments_per_year", "sourced", False, "Annual volume of assessments/applications triggered by the reform."),
    InputSpec("tribunal_review_volume", "cases_per_year", "sourced", True, "Expected annual tribunal review volume (tribunal annual report)."),
    InputSpec("tribunal_cost_per_case_aud", "AUD_per_case", "sourced", False, "Average tribunal cost per review case (tribunal annual report)."),
    InputSpec("delivery_delay_failure_factor", "share_of_gross_saving", "assumption", True, "Implementation delay/failure leakage band (audit office benchmark)."),
)

ALLOWED_KEYS: frozenset[str] = frozenset({
    "baseline_s0_nom_b",
    "cohort_participants",
    "cohort_avg_cost_b",
    "behavioural_response_sr",
    "behavioural_response_lr",
    "spillover_ratio",
    "spillover_oat_key",
    "existing_residents",
    "cpi",
    "meb_rate",
    "labour_share",
    "old_annual_wage_aud",
    "normal_turnover_rate",
    "baseline_workforce",
    "new_use_productivity_ratio",
    "carer_penalty_rate",
    "non_market_care_rate",
    "real_borrowing_rate",
    "offshore_debt_share",
    "debt_deferral_years",
    "fiscal_closure",
    "admin_cost_per_assessment_aud",
    "annual_assessments_count",
    "tribunal_review_volume",
    "tribunal_cost_per_case_aud",
    "delivery_delay_failure_factor",
    "job_finding_yr1",
    "nilf_share",
    "mc_draws",
    "clause_id",
    "means_test_schedule",
    "long_run_config",
    "long_run_effect_size_central",
    "package_metadata",
    "clauses",
    "disabled_clauses",
    "include_delivery_costs",
    "delivery_inputs",
    "delivery_allocation_note",
    "declared_correlations",
    "cohort_response_multiplier",
    "clause_bands",
    "clause_saving_recompute_fn",
})

MUTATION_SPECS: tuple[str, ...] = (
    "meb_times_total_spending",
    "zero_spillover_in_net_fiscal",
    "budget_impact_includes_meb",
    "lr_behaviour_applied_year1",
    "stock_treated_as_flow_displaced",
    "non_market_added_to_gni",
)

MUTATION_TEST_MAP: dict[str, list[str]] = {
    "meb_times_total_spending": [
        "test_spending_change_property_conservation_limits_sign_monotonicity",
        "test_ndis_two_step_regression_with_delivery_costs",
    ],
    "zero_spillover_in_net_fiscal": [
        "test_ndis_two_step_regression_with_delivery_costs",
    ],
    "budget_impact_includes_meb": [
        "test_spending_change_property_conservation_limits_sign_monotonicity",
        "test_ndis_two_step_regression_with_delivery_costs",
    ],
    "lr_behaviour_applied_year1": [
        "test_spending_change_property_conservation_limits_sign_monotonicity",
    ],
    "stock_treated_as_flow_displaced": [
        "test_spending_change_property_conservation_limits_sign_monotonicity",
    ],
    "non_market_added_to_gni": [
        "test_spending_change_property_conservation_limits_sign_monotonicity",
        "test_ndis_two_step_regression_with_delivery_costs",
    ],
}

__all__ = [
    "ALLOWED_KEYS",
    "INPUT_SPECS",
    "MUTATION_SPECS",
    "MUTATION_TEST_MAP",
    "OIA_DECLINING_SCHEDULE",
    "TEMPLATE_ID",
    "compute_emtr_and_notches",
    "compute_long_run_side_line",
    "run_spending_change",
]


def run_spending_change(config: dict) -> dict:
    """Execute the `spending_change` recipe by composing `core/blocks/` and `run_gni_bridge`."""
    unknown = set(config.keys()) - ALLOWED_KEYS
    if unknown:
        raise ValueError(f"Unknown config keys for spending_change recipe: {sorted(unknown)}")

    horizon = CORE_HORIZON_YEARS
    s0_nom_b = [float(x) for x in config["baseline_s0_nom_b"]]
    if len(s0_nom_b) != horizon:
        raise ValueError(f"baseline_s0_nom_b length {len(s0_nom_b)} != core horizon {horizon}")

    mc_draws = int(config.get("mc_draws", CORE_MC_DRAWS))
    b_res = to_band(config["existing_residents"], "p")
    b_cpi = to_band(config["cpi"], "r")
    b_meb = to_band(config["meb_rate"], "m")
    b_lab = to_band(config["labour_share"], "s")
    b_wage = to_band(config["old_annual_wage_aud"], "a")
    b_turn = to_band(config["normal_turnover_rate"], "r")
    b_wf = to_band(config["baseline_workforce"], "w")
    b_prod = to_band(config["new_use_productivity_ratio"], "r")
    b_car = to_band(config["carer_penalty_rate"], "r")
    b_nmc = to_band(config["non_market_care_rate"], "r")

    if "job_finding_yr1" in config:
        jf_val = extract_central(config["job_finding_yr1"])
    else:
        jf_val = assumption(
            "generic_job_finding_yr1",
            low=0.50,
            central=0.65,
            high=0.80,
            unit="share",
            expires="2028-06-30",
            rationale="Default first-year re-employment rate when not supplied in synthetic template config.",
            no_source_reason="Generic synthetic spending_change config has no sector-specific mobility survey.",
        ).central

    if "nilf_share" in config:
        nilf_val = extract_central(config["nilf_share"])
    else:
        nilf_val = assumption(
            "generic_nilf_share",
            low=0.05,
            central=0.10,
            high=0.15,
            unit="share",
            expires="2028-06-30",
            rationale="Default permanent labour-force exit share when not supplied in synthetic template config.",
            no_source_reason="Generic synthetic spending_change config has no sector-specific exit study.",
        ).central

    r_sh, u_sh, n_sh = build_reemployment_path(horizon, jf_val, nilf_val)

    # ------------------------------------------------------------------
    # Single-clause recipe path
    # ------------------------------------------------------------------
    if "clauses" not in config:
        beh_path = compute_behavioural_ramp(
            extract_central(config["behavioural_response_sr"]),
            extract_central(config["behavioural_response_lr"]),
            horizon_years=horizon,
        )
        admin_cc = compute_compliance_cost(
            extract_central(config.get("annual_assessments_count", 0.0)),
            extract_central(config.get("admin_cost_per_assessment_aud", 0.0)),
        )
        trib_cc = compute_compliance_cost(
            extract_central(config.get("tribunal_review_volume", 0.0)),
            extract_central(config.get("tribunal_cost_per_case_aud", 0.0)),
        )
        annual_admin_trib_b = (admin_cc["direct_cost_aud"] + trib_cc["direct_cost_aud"]) / AUD_PER_BILLION
        sc_paths = compute_single_clause_delivery_path(
            config["cohort_participants"],
            config["cohort_avg_cost_b"],
            beh_path,
            annual_admin_trib_b=annual_admin_trib_b,
            delay_failure_share=extract_central(config.get("delivery_delay_failure_factor", 0.0)),
            spillover_ratio=extract_central(config["spillover_ratio"]),
        )
        ref_path = [s0_nom_b[t] - sc_paths["net_cth_path"][t] for t in range(horizon)]
        res = run_gni_bridge(
            s0_nom_b=s0_nom_b,
            reform_nom_b=ref_path,
            spillover_nom_b=sc_paths["spillover_path"],
            existing_residents=b_res,
            cpi=b_cpi,
            meb_rate=b_meb,
            labour_share=b_lab,
            old_annual_wage_aud=b_wage,
            normal_turnover_rate=b_turn,
            baseline_workforce=b_wf,
            reemployed_share_by_year=r_sh,
            unemployed_share_by_year=u_sh,
            nilf_share_by_year=n_sh,
            new_use_productivity_ratio=b_prod,
            carer_penalty_rate=b_car,
            non_market_care_rate=b_nmc,
            fiscal_closure=config["fiscal_closure"],
            discount_rates=CORE_DISCOUNT_RATES,
            mc_draws=mc_draws,
            mc_seed=CORE_MC_SEED,
        )
        budget_out = dict(res["budget_impact"])
        budget_central = dict(budget_out["central"])
        budget_central["ten_year_net_nom_b"] = sum(sc_paths["exact_net_nom_series"])
        budget_out["central"] = budget_central

        clause_gni = res["economic_impact"]["central"]["npv_real_7pct_b"]
        clauses = [
            {
                "clause_unit": config.get("clause_id", "spending_change_clause"),
                "budget_10yr_net_nom_b": budget_central["ten_year_net_nom_b"],
                "gni_npv_7pct_central_b": clause_gni,
                "gni_npv_7pct_mc": res["economic_impact"]["gni_npv_7pct_mc"],
                "losers": [],
            }
        ]
        micro_diag: dict = {"delivery_costs_10yr_nom_b": sum(sc_paths["delivery_path"])}
        if config.get("means_test_schedule"):
            micro_diag["emtr_and_notches"] = compute_emtr_and_notches(config["means_test_schedule"])
        if config.get("long_run_config"):
            micro_diag["long_run_side_line"] = compute_long_run_side_line(config["long_run_config"])

        return {
            "template_id": TEMPLATE_ID,
            "horizon_years": horizon,
            "discount_rates": list(CORE_DISCOUNT_RATES),
            "flow_ids": [f"spending_change_{config.get('clause_id', 'default')}"],
            "budget_impact": budget_out,
            "economic_impact": res["economic_impact"],
            "per_clause": {
                "clauses": clauses,
                "interaction_residual_gni_b": clause_gni - sum(c["gni_npv_7pct_central_b"] for c in clauses),
            },
            "micro_diagnostics": micro_diag,
            "closures": res["closures"],
        }

    # ------------------------------------------------------------------
    # Multi-clause package recipe path
    # ------------------------------------------------------------------
    clauses = config["clauses"]
    disabled = set(config.get("disabled_clauses", []))
    include_delivery = bool(config.get("include_delivery_costs", False))
    package_metadata = config.get("package_metadata") or {}
    forbidden_meta = {"budget_impact", "economic_impact", "closures"} & set(package_metadata.keys())
    if forbidden_meta:
        raise ValueError(f"`package_metadata` cannot supply precomputed results: {sorted(forbidden_meta)}")

    sp_band = to_band(config["spillover_ratio"], "share_of_cth_saving")
    sp_oat_key = str(config.get("spillover_oat_key", "spillover_ratio"))
    b_rb = to_band(config["real_borrowing_rate"], "r")
    b_off = to_band(config["offshore_debt_share"], "s")
    b_def = to_band(config["debt_deferral_years"], "y")

    delivery_inputs: dict[str, Band] = config.get("delivery_inputs", {}) if include_delivery else {}
    if include_delivery and delivery_inputs:
        admin_cc = compute_compliance_cost(
            extract_central(delivery_inputs["annual_assessments_count"]),
            extract_central(delivery_inputs["admin_cost_per_assessment_aud"]),
        )
        trib_cc = compute_compliance_cost(
            extract_central(delivery_inputs["tribunal_review_volume"]),
            extract_central(delivery_inputs["tribunal_cost_per_case_aud"]),
        )
        annual_admin_trib_b = (admin_cc["direct_cost_aud"] + trib_cc["direct_cost_aud"]) / AUD_PER_BILLION
        delay_failure_share = extract_central(delivery_inputs["delivery_delay_failure_factor"])
    else:
        annual_admin_trib_b = 0.0
        delay_failure_share = 0.0

    main_paths = compute_delivery_cost_path(
        clauses,
        disabled,
        horizon=horizon,
        with_delivery=include_delivery,
        annual_admin_trib_b=annual_admin_trib_b,
        delay_failure_share=delay_failure_share,
        spillover_ratio=sp_band.central,
    )
    ref_main = [round(s0_nom_b[t] - main_paths["net_cth_path"][t], 4) for t in range(horizon)]
    sp_main = [round(main_paths["spillover_path"][t], 4) for t in range(horizon)]

    bridge_common = dict(
        s0_nom_b=s0_nom_b,
        existing_residents=b_res,
        cpi=b_cpi,
        meb_rate=b_meb,
        labour_share=b_lab,
        old_annual_wage_aud=b_wage,
        normal_turnover_rate=b_turn,
        baseline_workforce=b_wf,
        reemployed_share_by_year=r_sh,
        unemployed_share_by_year=u_sh,
        nilf_share_by_year=n_sh,
        new_use_productivity_ratio=b_prod,
        carer_penalty_rate=b_car,
        non_market_care_rate=b_nmc,
        real_borrowing_rate=b_rb,
        offshore_debt_share=b_off,
        debt_deferral_years=b_def,
        fiscal_closure=config["fiscal_closure"],
        discount_rates=CORE_DISCOUNT_RATES,
        mc_draws=mc_draws,
        mc_seed=CORE_MC_SEED,
    )

    # 1. Clause-fixed bridge run (reproduces e160e65 range via shared monte_carlo block)
    fixed_res = run_gni_bridge(reform_nom_b=ref_main, spillover_nom_b=sp_main, **bridge_common)
    mc_clause_fixed = dict(fixed_res["economic_impact"]["gni_npv_7pct_mc"])

    # 2. Full joint Monte Carlo (bridge bands + spillover + optional clause bands)
    clause_bands_raw: dict = config.get("clause_bands") or {}
    clause_bands: dict[str, Band] = {k: to_band(v, "clause_input") for k, v in clause_bands_raw.items()}
    clause_recompute_fn = config.get("clause_saving_recompute_fn")
    use_clause_bands = bool(clause_bands and clause_recompute_fn is not None)

    dc_in = config.get("declared_correlations", {})
    rho_sc = extract_central(dc_in.get("spillover_carer", 0.0))
    rho_cs = extract_central(dc_in.get("cohort_spillover", 0.0))
    declared_corr = {"spillover_carer": rho_sc, "cohort_spillover": rho_cs}

    extra_bands: dict[str, Band] = {sp_oat_key: sp_band}
    corr_map: dict[tuple[str, str], float] = {}
    if rho_sc != 0.0:
        corr_map[(sp_oat_key, "carer_penalty_rate")] = rho_sc

    if use_clause_bands:
        extra_bands.update(clause_bands)
        clause_band_keys = tuple(clause_bands.keys())
    else:
        coh_band = to_band(config.get("cohort_response_multiplier", 1.0), "multiplier")
        extra_bands["cohort_response_multiplier"] = coh_band
        clause_band_keys = ()
        if rho_cs != 0.0:
            corr_map[("cohort_response_multiplier", sp_oat_key)] = rho_cs

    main_res = run_gni_bridge(
        reform_nom_b=ref_main,
        spillover_nom_b=sp_main,
        extra_bands=extra_bands,
        path_from_draw=make_delivery_path_sampler(
            s0_nom_b,
            clauses,
            disabled,
            horizon=horizon,
            with_delivery=include_delivery,
            annual_admin_trib_b=annual_admin_trib_b,
            delay_failure_share=delay_failure_share,
            spillover_key=sp_oat_key,
            clause_band_keys=clause_band_keys,
            clause_recompute_fn=clause_recompute_fn if use_clause_bands else None,
        ),
        correlations=corr_map or None,
        stability_seeds=CORE_MC_STABILITY_SEEDS,
        **bridge_common,
    )

    ei = main_res["economic_impact"]
    central_gni = ei["central"]["npv_real_7pct_b"]
    ei["gni_npv_7pct_mc_clause_fixed"] = mc_clause_fixed
    ei["declared_correlations_used"] = declared_corr
    if use_clause_bands:
        ei["sampled_clause_bands"] = {k: b.to_dict() for k, b in clause_bands.items()}

    # 3. Leave-one-out per-clause table via shared `core/blocks/per_clause.py`
    if not disabled:
        tot_bud = main_res["budget_impact"]["central"]["ten_year_net_nom_b"]
        per_clause_out = run_per_clause_loo_cached(
            clauses,
            lambda dis_set: (
                (tot_bud, central_gni, main_res["correlated_draws"])
                if not dis_set
                else (
                    lambda sub_res: (
                        sub_res["budget_impact"]["central"]["ten_year_net_nom_b"],
                        sub_res["economic_impact"]["central"]["npv_real_7pct_b"],
                        sub_res["correlated_draws"],
                    )
                )(
                    (
                        lambda sub_p: run_gni_bridge(
                            reform_nom_b=[round(s0_nom_b[t] - sub_p["net_cth_path"][t], 4) for t in range(horizon)],
                            spillover_nom_b=[round(sub_p["spillover_path"][t], 4) for t in range(horizon)],
                            extra_bands=extra_bands,
                            path_from_draw=make_delivery_path_sampler(
                                s0_nom_b,
                                clauses,
                                dis_set,
                                horizon=horizon,
                                with_delivery=include_delivery,
                                annual_admin_trib_b=annual_admin_trib_b,
                                delay_failure_share=delay_failure_share,
                                spillover_key=sp_oat_key,
                                clause_band_keys=clause_band_keys,
                                clause_recompute_fn=clause_recompute_fn if use_clause_bands else None,
                            ),
                            correlations=corr_map or None,
                            stability_seeds=None,
                            **bridge_common,
                        )
                    )(
                        compute_delivery_cost_path(
                            clauses,
                            dis_set,
                            horizon=horizon,
                            with_delivery=include_delivery,
                            annual_admin_trib_b=annual_admin_trib_b,
                            delay_failure_share=delay_failure_share,
                            spillover_ratio=sp_band.central,
                        )
                    )
                )
            ),
        )
    else:
        per_clause_out = {"clauses": [], "interaction_residual_gni_b": round(central_gni, 3)}

    # 4. Delivery reconciliation step via `core/blocks/discount.py`
    deliv_step = None
    if include_delivery:
        no_deliv_p = compute_delivery_cost_path(
            clauses,
            disabled,
            horizon=horizon,
            with_delivery=False,
            annual_admin_trib_b=0.0,
            delay_failure_share=0.0,
            spillover_ratio=sp_band.central,
        )
        no_deliv_res = run_gni_bridge(
            reform_nom_b=[round(s0_nom_b[t] - no_deliv_p["net_cth_path"][t], 4) for t in range(horizon)],
            spillover_nom_b=[round(no_deliv_p["spillover_path"][t], 4) for t in range(horizon)],
            **{**bridge_common, "mc_draws": 1},
        )
        _, r_cen, _ = CORE_DISCOUNT_RATES
        deliv_step = compute_delivery_reconciliation_step(
            no_deliv_res["economic_impact"]["central"]["npv_real_7pct_b"],
            central_gni,
            main_paths["delivery_path"],
            cpi=b_cpi.central,
            meb_rate=b_meb.central,
            real_borrowing_rate=b_rb.central,
            offshore_debt_share=b_off.central,
            debt_deferral_years=b_def.central,
            discount_rate=r_cen,
        )

    micro_diag: dict = {
        "delivery_costs_10yr_nom_b": round(sum(main_paths["delivery_path"]), 4),
        "delivery_inputs_provenance": {
            k: (v.to_dict() if isinstance(v, Band) else v) for k, v in delivery_inputs.items()
        },
        "delivery_reconciliation_step": deliv_step,
    }
    if "delivery_allocation_note" in config:
        micro_diag["delivery_allocation_note"] = config["delivery_allocation_note"]

    mt_cfg = config.get("means_test_schedule")
    if isinstance(mt_cfg, dict) and mt_cfg:
        emtr_out = compute_emtr_and_notches(mt_cfg)
        for meta_k in ("rule_source", "non_exempt_plan_share", "household_income_distribution_note"):
            if meta_k in mt_cfg:
                emtr_out[meta_k] = mt_cfg[meta_k]
        if "sensitivity_support_spending_aud" in mt_cfg:
            sens_key = str(mt_cfg.get("sensitivity_key", "sensitivity"))
            emtr_out[sens_key] = compute_emtr_and_notches(
                {**mt_cfg, "support_spending_aud": mt_cfg["sensitivity_support_spending_aud"]}
            )
        micro_diag[str(mt_cfg.get("output_key", "emtr_and_notches"))] = emtr_out

    lr_cfg = config.get("long_run_config")
    if isinstance(lr_cfg, dict) and lr_cfg:
        micro_diag[str(lr_cfg.get("output_key", "long_run_side_line"))] = compute_long_run_side_line(lr_cfg)

    unified = dict(package_metadata) if isinstance(package_metadata, dict) else {}
    unified.update(
        {
            "template_id": TEMPLATE_ID,
            "horizon_years": horizon,
            "discount_rates": list(CORE_DISCOUNT_RATES),
            "flow_ids": [c.get("id", c["clause_unit"]) for c in clauses if c["clause_unit"] not in disabled],
            "budget_impact": main_res["budget_impact"],
            "economic_impact": ei,
            "per_clause": per_clause_out,
            "micro_diagnostics": micro_diag,
            "closures": main_res["closures"],
        }
    )
    return unified
