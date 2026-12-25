# Law-reform workflow: theory reference

Dec 20, 2026 · @Calvin

## Purpose and how to use this reference

This reference states the economic and legal theory the law-reform workflow relies on, and where each idea is applied. It is the shared definition for the builder, the reviewer and anyone reading a package.

- **Builder:** use the definitions here when implementing templates and tests; do not re-interpret terms per run.
- **Reviewer:** each judgement question on the checklist (comparative institutions, gaming, losers, capture, discretion creep, missing channels) points to a section here.
- **Reader of a package:** use it to see why a number is computed the way it is.

Each section gives the core ideas, what they imply for drafting law, where they are used in the workflow, and the kind of evidence they usually rest on. The map at the end lists every concept against the template, test or checklist item that applies it. The original gate codes (M1–M9, C1–C4, D1–D5) are kept as labels so older documents still line up.

## Objective and accounting foundations

The workflow maximises real gross national income (GNI) per existing resident, measured as a real net present value over 10 years, and reports the Budget impact separately.

**GNI, not GDP.** GNI counts income earned by residents, including net income from abroad. Interest paid to foreign holders of government debt lowers GNI; repaying it raises GNI even when GDP is unchanged.

**Per existing resident.** Gains are divided among people already here, not the future population. This stops reforms that raise total GDP by adding people (migration, for example) from looking better per head than they are for current residents.

**The national accounts (SNA) boundary.** Only market output and government output measured at cost count in GNI. Non-market effects (care quality, wellbeing, environmental amenity) are reported beside the headline, never added into it. Care services count in GDP at cost, so cutting them removes measured output unless the workers move to other work.

**Stocks and flows.** A stock (workers displaced, debt outstanding, licence values) is not a flow (annual output, interest). Flows are summed over years; stocks are never added to them.

**Discounting.** Official Office of Impact Analysis conventions: 7% real central, 3% and 10% sensitivities; for effects beyond 30 years, the declining schedule (7.0% to year 30, then 5.4%, 4.8%, 4.3%, 4.0%, 3.7%). Horizon and discount rates are core conventions; templates cannot change them.

**Two outputs, never combined.**

| Output | Convention | Includes | Excludes |
| --- | --- | --- | --- |
| Budget impact | Charter of Budget Honesty (as used by Treasury, Finance and the Parliamentary Budget Office) | Static and direct behavioural effects over 10 years | Growth, MEB, economy-wide effects |
| Economic impact | GNI per existing resident | Efficiency gains, reallocation, leaks, debt effects | Non-market welfare (reported separately) |

**Uncertainty.** Every input is a range; results are reported as P10, central and P90. Inputs above 10% of the headline’s uncertainty are flagged as material.

## Public finance

Most of a spending cut is a transfer, not a gain; the economic gain is the tax distortion avoided, plus or minus real resource effects.

- **Deadweight loss and the marginal excess burden (Harberger).** Taxes discourage work, saving and investment, so each extra dollar raised costs the economy more than a dollar. The marginal excess burden (MEB) is that extra cost per dollar. For a change in revenue ΔR, the welfare effect is about MEB × ΔR; the ½ applies only to the total deadweight loss of a tax (½ × MEB × R). Never multiply the MEB by total revenue.
- **Which tax.** The MEB depends on the tax actually cut or avoided. Australian estimates for personal income tax range from 16c (Cao et al. 2015, flat baseline) to 48c (Murphy 2025, progressive surcharge); the workflow uses 34c central, where a dynamic model (Tran and Wende 2017) and a recent static model (Murphy 2025) agree.
- **Administration and compliance (Slemrod–Yitzhaki).** The marginal cost of public funds includes the cost of running and complying with a tax or program, not only behavioural distortion. A mechanism that is cheap in distortion but expensive to administer is costed accordingly.
- **Production efficiency (Diamond–Mirrlees).** Taxing intermediate inputs and business-to-business transactions is inefficient; tax final consumption, land or rents instead. Stamp duty on business property, insurance taxes on business inputs and broad tariffs on inputs all breach this.
- **Incidence and pass-through.** Who pays a tax or price change depends on supply and demand responses, not on who writes the cheque. Recent tariff evidence found 80–94% pass-through to importers, confirming that legal and economic incidence differ.
- **Fiscal closure and debt.** Each dollar saved has one use: a tax cut, debt repayment or other spending, with shares summing to one. Valued consistently, debt repayment yields the MEB on the present value of future taxes avoided, plus lower interest paid offshore; it differs from an immediate tax cut mainly in timing. Crediting the same dollar as both is double counting.
- **Additionality.** A subsidy or concession only creates value on activity that would not have happened anyway; payments on the rest are transfers, costed at the excess burden of the revenue that funds them.

**In drafting:** prefer broad bases and low rates; avoid taxes on inputs; design savings so their use is explicit.

**Evidence:** MEB estimates come from structural general-equilibrium models (grade B); pass-through and incidence from quasi-experimental studies (grade A where well identified).

## Price theory

Prices carry information and allocate resources; rules that override them create costs that show up somewhere, even when they don’t appear in the Budget.

- **Short run vs long run (Le Chatelier).** Responses grow as people and firms have time to adjust: elasticities are larger in the long run. Models use separate short-run and long-run values along the time path; a long-run response is never applied from year 1.
- **Pass-through.** Any price, tax, levy or co-payment change is reported at 0%, 50% and 100% pass-through, because who bears it changes the distribution and sometimes the size of the effect.
- **Capitalisation and the transitional gains trap (Tullock).** When a rent can be bought and sold (a taxi licence, a quota, land with a zoning right), its expected future value is built into the price. Removing it gives no gain to the original holders, who already sold; it hurts current holders who paid for it. So the asset-value change and the annual flow are never both counted, and current holders are recorded as losers, with any buyout sized from the capitalised value.
- **Price caps and non-price rationing.** A cap below the market-clearing price does not make the good cheap; it rations it by queues, lower quality, waiting time or side payments. Those rationing costs are part of the deadweight loss, never a pure saving.
- **Per-unit vs proportional charges (Alchian–Allen).** A fixed per-unit fee shifts the mix toward higher-value units, because it is a smaller share of their price. A flat levy per migrant, for example, favours higher-wage migrants. This composition effect is modelled separately from the price effect.
- **Opportunity cost of public assets.** Land, buildings and capital the government holds are valued at market value, not book value or zero. Sunk costs are ignored.
- **Entry barriers.** A licence or quota acts as an implicit tax: a price wedge that cuts output (the deadweight triangle), plus a rent to incumbents (the rectangle), part of which is spent competing for it (see Public choice).

**In drafting:** prefer prices over permits and formulas over caps; when removing a tradeable right, decide explicitly whether to compensate holders.

**Evidence:** elasticities from quasi-experimental or structural studies (A–B); capitalisation from observed asset prices (C); rationing costs are often thin and need ranges.

## Public choice and rents

Regulators, agencies and interest groups respond to incentives too, so a rule’s cost includes what people spend to win, keep or bend it.

- **Rent-seeking and dissipation (Tullock, Posner).** A rule that creates a rent attracts spending to capture it: lobbying, positioning for compliance, duplicated investment. Part or all of the rent is used up in that contest. The social cost of the rule is the deadweight triangle plus the dissipated share; removing the rule recovers both. The undissipated rent is a transfer from customers to holders, not a gain or loss for the economy. The dissipated share is a range (0–100%), never assumed at either end.
- **Implicit taxes (Posner, “taxation by regulation”).** Cross-subsidies, price floors, protected margins and exclusive rights move money between groups without passing through the Budget. They are treated as taxes, with incidence and excess burden assessed like any other tax.
- **Regulatory capture (Stigler; Peltzman).** Concentrated groups gain more from a rule than dispersed groups lose per person, so they organise to shape it. New mechanisms create new constituencies: accredited intermediaries, industry bodies with statutory roles, negotiated prices.
- **Discretion creep.** Undefined powers (“may”, “in the opinion of”, “satisfied that”) and delegations to guidance tend to expand in use over time, and enforcement intensity can shift with leadership. The cost is uncertainty, more interactions with the state and more room for capture. Tax administration is a common setting.
- **New revenue bases.** Giving the state a new, lightly scrutinised source of revenue invites growth beyond its original purpose. The 2025 US tariffs are a recent example: revenue relative to GDP rose above the 1930s level mostly through executive action, and the courts later found much of it unconstitutional.

**In drafting:** formula over discretion; listed criteria for every discretion; no private gatekeepers; publish administrative data; review with removal as the default.

**Evidence:** dissipation shares and capture are hard to measure directly (often C–D); observable signs include lobbying spend, guidance volume without legislative change, and audit or dispute rates by industry.

## Law and economics and regulatory design

Legal rules should be designed for efficiency, with redistribution done through the tax-transfer system, and the lightest instrument that solves the problem preferred.

- **No redistribution through regulation (Kaplow–Shavell).** Using a legal rule to redistribute distorts twice: once through the rule and again through the work disincentive any transfer creates. Redistribution belongs in the tax-transfer system or an optional compensation schedule.
- **Rules vs standards (Kaplow).** Precise rules cost more to write but less to apply; open standards are cheap to write but costly and uncertain to apply. Frequent, similar cases favour rules, which also limit discretion creep.
- **Responsive regulation (Ayres–Braithwaite).** Start with light enforcement and escalate for non-compliance. This supports notify-over-permit designs, with penalties after harm rather than approval before activity.
- **Administrative burden (Herd–Moynihan).** Learning, compliance and psychological costs determine whether people take up entitlements or comply. Automatic, pre-filled, default designs reduce them and improve take-up.
- **The nine design principles** (from the workflow charter):
  1. Fewer interactions with the state: count touchpoints per person or firm per year, before and after.
  2. Broad over targeted instruments.
  3. Notify over permit: activity proceeds by default; enforcement is after the fact.
  4. Automatic over application-based.
  5. Formula over negotiation: prices and thresholds set from published external data.
  6. No private gatekeepers: no discretion moved from an agency to an accredited private body.
  7. No surveillance creep: fewer interactions must not mean more data collection without a stated need.
  8. No redistribution through regulation (Kaplow–Shavell).
  9. Production efficiency in tax provisions (Diamond–Mirrlees).

Principles 2–5 may be departed from only where the comparative-institutions test (next section) shows the market failure outweighs the state failure of the lighter instrument.

**Evidence:** administrative-burden and take-up effects have good experimental evidence on defaults and pre-filling (A); compliance-cost estimates come from regulatory impact statements (C).

## Institutional economics

The right comparison is always imperfect market against imperfect state, and a reform’s value depends on whether people believe it will last.

- **Comparative institutions (Demsetz, the “nirvana fallacy”).** Never compare a real market with an ideal regulator, or the reverse. For each provision:
  - *Market side:* the market failure claimed (externality, information, market power, public good, equity, or none: incumbent protection), its evidence and size, and the private alternatives that would emerge without the rule (contracts, insurance, liability, reputation, private certification, competition).
  - *State side:* the failures of the specific instrument: the administrator lacks the information to do better; capture; discretion creep; rent-seeking; administration and compliance cost, including touchpoints; regulatory lag; reversal risk; crowding out of private solutions.
  - *Decision:* intervene only where the expected market failure exceeds the expected state failure of the chosen instrument; otherwise remove the provision or use a lighter instrument (liability over permits, disclosure over mandates, formula over discretion).
- **Credible commitment (North–Weingast).** Investment responds only to reforms investors expect to last. The investment response is discounted by the expected reversal probability. Design features that make quiet reversal hard earn a lower discount: rules set by formula, rights that vest in individuals or firms, statutory reporting that makes reversal visible, intergovernmental commitments.
- **Durability and decay.** Gains decay as capture and discretion creep set in. The workflow models this with a hazard rate chosen by band (formula-based, moderate discretion, high discretion), with features extracted from the Bill text by code and each band’s rate a stated range.
- **Durability features:** formula pricing from external data; no industry body in a statutory role; separated regulator and provider roles; open entry; narrow delegations; sunset with repeal as the default; published administrative data; simplicity; outcome-linked, continuing payments.
- **Ownership and contracting (Hart–Shleifer–Vishny; Holmström–Milgrom).** When the state contracts out a service, quality that is hard to specify tends to fall when cost incentives are strong; when agents have several tasks, strong incentives on the measurable ones crowd out the rest. Relevant to commissioned services and outcome payments.

**Evidence:** reversal probabilities and decay rates are mostly judgement (C–D), informed by the history of comparable reforms.

## Industrial organisation

Removing a barrier only helps if firms can and will enter; how incumbents respond and how thin the market is decide how much of the modelled gain is real.

- **Entry and contestability.** Gains from deregulation assume new firms enter and push prices down. Where fixed costs, scale or specialisation are high, few will enter.
- **Incumbent responses.** Incumbents can consolidate, form networks, sign exclusive arrangements or lower prices only where entry threatens. A removed legal barrier can be replaced by a private one.
- **Thin markets.** In remote areas or specialised services, there may be one provider or none. A price cut there is more likely to cause exit and service gaps than savings. In the NDIS, low plan utilisation is a standard sign of supply shortfall.
- **Markups and dynamism.** Market power shows up in markups, concentration and slow reallocation between firms. Long-run productivity gains from more competition come through entry, exit and faster convergence to the best firms; the workflow treats these as bounded upside, not a permanent growth increase.

**In the workflow:** in Run 2, these are reviewer checklist questions (concentration, incumbent response, likelihood of entry, thin markets). From Run 4, the entry-barrier template carries a thin-market flag set by rules: provider counts and utilisation by region (NDIA market reports), remoteness (ABS), business counts and concentration by industry (ABS), with thresholds as stated assumptions.

**Evidence:** business counts and concentration are administrative data (C); entry responses to deregulation come from case studies and Productivity Commission work (B–C).

## Labour economics

When a reform moves workers between jobs, the gain is the difference in what they produce, net of time spent between jobs, and normal turnover often absorbs much of the change.

- **Reallocation gain.** In competitive labour markets, a worker’s output is roughly their wage. The gain from moving is about the wage difference between the new and old job, adjusted for hours. It is valued using the occupations workers actually move into, weighted by observed transitions, never economy-wide average productivity.
- **Displacement and turnover.** Only the reduction in jobs not absorbed by normal departures counts as displacement, computed year by year on each year’s new reduction (a flow), not the cumulative cut (a stock). With NDIS workforce turnover of 16–26% a year, a phased cut is mostly absorbed by not replacing leavers.
- **Transition costs.** Displaced workers who are unemployed or leave the labour force lose output until re-employed; the share and duration come from displaced-worker studies.
- **Informal carers.** When paid care falls, family members may cut paid work to provide it. That is lost market output and is counted in GNI. It applies only to the people who actually move to family care, so it is counted per person in that destination (`cohort_exit`), never as a rate on every dollar saved: removing people who no longer need the service, or who have no family carer, costs no carer output.
- **Workers per existing resident.** Labour-force figures are converted to a per-resident basis so that per-worker and per-capita measures are not mixed.

**Sources used:** ABS Employee Earnings and Hours (hourly earnings by occupation), Jobs and Skills Australia occupation mobility data (transitions), NDS Workforce Census and BETA (turnover), JSA displaced-workers analysis.

**Evidence:** wages and transitions are administrative data (C); transition costs from linked-data studies (B–C); carer responses are thin (D).

## Spatial economics

For planning, housing and transport reforms, the main productivity gain is letting more people live near high-productivity jobs, not just building more homes.

- **Agglomeration.** Firms and workers are more productive when they cluster: larger labour pools, shared suppliers and faster spread of ideas. Productivity rises with the density of nearby jobs.
- **Spatial misallocation (Hsieh–Moretti).** When housing supply near productive cities is restricted, workers stay in lower-productivity places. Loosening supply where jobs are raises national output, not just local housing.
- **Housing supply responsiveness.** How much new supply a planning change produces differs by location, and depends on zoning, approval delays and land prices.
- **Land values as evidence.** Prices of land near jobs and transport reveal the value of access; they are taken from observed prices, not assumptions.
- **Capitalisation again.** Higher land values from rezoning are the capitalised value of the access gain; they are never added on top of the annual productivity gain.

**In the workflow:** a spatial template arrives with the state adapter (planning and zoning are mostly state and local law), with its own replication test against a published Australian result. Without it, planning reforms are modelled as housing supply only and miss their main productivity channel.

**Evidence:** agglomeration elasticities from structural and quasi-experimental studies (B, sometimes A); supply responses from local data (C).

## Actuarial and human-capital economics

A 10-year window favours cuts over investment, because spending now is counted while lifetime returns fall outside it; provisions touching early intervention or human capital get a long-run line beside the headline.

- **Insurance logic.** The NDIS was designed as social insurance: spending earlier, especially on early intervention, is meant to lower lifetime support costs and raise participation. Cutting early intervention saves money now and may raise costs later.
- **Human capital.** Spending on children, education, health and migrants’ skills pays off over decades through earnings, employment and lower later support needs. Strong trial evidence exists for some early-childhood programs (Heckman and others); evidence for specific disability early intervention is weaker and mixed, and results from overseas may not transfer.
- **Horizon bias.** Truncating at 10 years treats every effect after year 10 as zero. That is an assumption, not a neutral default.

**In the workflow (from Run 2):** for provisions tagged as early intervention or human capital (NDIS Schedule 1 first), a long-run side line = affected cohort × lifetime cost path (NDIA long-term actuarial projections) × effect size on later support needs and employment (graded, banded), discounted with the official declining schedule beyond 30 years. It is reported beside the 10-year headline, never inside it. With no credible effect-size evidence, the range spans zero and is reported as “sign unknown”.

**Evidence:** lifetime cost paths are actuarial projections (C); effect sizes range from A (some early-childhood trials) to D (advocacy claims).

## Evidence quality

A traceable source is not the same as a credible one; the workflow grades the evidence behind every material input so weak foundations are visible.

| Grade | Evidence type | Example in this workflow |
| --- | --- | --- |
| A | Randomised trial or well-identified natural experiment | Tariff pass-through studies using variation in tariff timing |
| B | Structural or calibrated economic model | MEB from general-equilibrium tax models (Cao, Tran and Wende, Murphy) |
| C | Administrative data, survey or descriptive analysis | NDIA participant and cost data; NDS workforce survey turnover |
| D | Grey literature, consultancy or advocacy | Industry submissions claiming savings or costs |

- **Where grades apply:** every sourced input above 10% of the headline’s uncertainty. Each grade records its basis: the study design, quoted from the source.
- **What grades do:** `evidence_grade` describes input sources. In `core/blocks/discount.py`, grade D forces the sign label to `sign unknown` without changing the numerical estimate. Record [claim evidence](research/evidence.md) separately as `evidence_class`.
- **Several studies:** the range comes from their spread; the central value is justified on method, recency and relevance, not by averaging one paper’s alternative calibrations.
- **Context of a quote:** the quote must be the authors’ own estimate, not a figure they cite from another study. The 24c MEB once used was KPMG’s estimate cited inside a Treasury paper, not the Treasury authors’ own.
- **Transferability:** results from other countries or programs carry a note on why they should, or may not, apply here.
- **Identification:** a correlation is not a causal effect. The key question for any effect size is what explains the variation used to estimate it.

**In the workflow:** grades sit next to variance shares in the uncertainty table; material inputs without a grade and basis are reported in the run report.

## Constitutional and administrative law, federalism and competition policy

These decide whether a gain is legally available and actually delivered; they are in scope because they change the GNI result or how long it lasts. Partisan tactics for passing a Bill are out of scope.

**Constitution (each package states its head of power and risks; a lawyer reviews before publication)**

- *Head of power.* Every Commonwealth Bill needs one. The NDIS Act relies partly on the external affairs power (s 51(xxix), through the disability rights convention) and on s 51(xxiiiA); deep cuts must remain consistent with that basis.
- *Civil conscription (s 51(xxiiiA)).* Laws about medical and dental services cannot compel practitioners; commissioning conditions and price controls on clinical providers need checking.
- *Acquisition on just terms (s 51(xxxi)).* A law that acquires property must pay fair compensation. Cutting statutory rights that were always open to change is usually not an acquisition (*Peverill*, 1994; *Cunningham*, 2016), and nor is a restriction that gives the Commonwealth no benefit (*JT International*, 2012). Property, contracts and rights where someone gains a benefit carry real risk.
- *Tax laws.* A law imposing tax may deal only with taxation (s 55), and Commonwealth taxes cannot discriminate between states (s 51(ii)).
- *Federal limits.* The Commonwealth cannot direct state governments (the *Melbourne Corporation* principle); state reforms go through model state Bills, intergovernmental agreements and tied grants (s 96).

**Administrative law**

- New eligibility rules and discretionary decisions generate reviews in the Administrative Review Tribunal and the courts. Review volume × cost per case is a real cost (from Run 2, part of delivery costs), and vague terms risk being read down, which reduces savings.
- Discretion needs listed criteria, published guidance that changes only prospectively, time-limited review rights and published outcome statistics.

**Federalism**

- *Cost shifting.* Cutting a Commonwealth program can move costs to state hospitals, disability services and justice systems. The shift depends on who is removed and what lower tier already exists: it is modelled per tier as the share of leavers who take up a funded alternative, its cost per person and the Commonwealth share of that cost (`cohort_exit`). A lower tier already funded in the baseline adds only its marginal cost. The legacy NDIS model's single spillover ratio on every dollar saved is a known simplification, not the method.
- *GST redistribution.* The Commonwealth Grants Commission’s equalisation shifts state gains and losses across states through GST shares, with a lag.

**National Competition Policy** (for state-law reforms, Run 7)

- The revitalised policy runs through an intergovernmental agreement (29 November 2024), jurisdiction-specific reform plans, National Competition Council assessment and payments from the National Productivity Fund.
- Outputs for a state reform: a model state Bill, a proposed reform-plan item, the payment it could earn and the criteria it must meet.
- *Payments that last:* size and sequence payments so commitment survives after they end (the lesson of 1995–2005), and check implementation capacity: who administers it and how long transition takes.

## Map: concept to where it is used

Every concept above is applied in exactly one or two places: a template’s calculation (tested), the reviewer checklist (judgement) or a reported side output.

| Concept | Old code | Where it is applied | Type | Run |
| --- | --- | --- | --- | --- |
| MEB on the net saving; fiscal closure; debt valuation | M7 | Shared core (`gni_bridge`) | Calculation | Done |
| Two outputs (Budget vs GNI) | — | `core/gni_bridge.py` + every recipe’s outputs | Calculation | Done |
| Short-run vs long-run responses | M2 | `core/blocks/behavioural_ramp.py` + recipe input contracts | Calculation + test | 2, 3b |
| Pass-through 0/50/100% | M3 | `core/blocks/pass_through.py` (used by `entry_barrier`, `tax_change`) | Calculation + test | 2, 3b |
| Distributions, not averages | M4 | `core/blocks/monte_carlo.py` (joint MC, OAT, material-assumption flag) | Calculation + reporting | 2, 3b |
| Rents, dissipation, implicit taxes | M8 | `core/blocks/harberger_dwl.py` + `core/blocks/rent_split.py` (`entry_barrier`) | Calculation + test | 2, 3b |
| Capitalisation, price caps and rationing | M9 | `core/blocks/rationing_cost.py` (`entry_barrier`) | Calculation + test | 2, 3b |
| Effective marginal tax rates and notches | C1 | `core/blocks/emtr_and_notches.py` (`spending_change`, `transfer_change`) | Calculation + test | 2, 3b |
| Delivery costs (admin, review, delay) | M7 | `core/blocks/compliance_cost.py` (`spending_change`, `compliance_burden`, `tax_change`, `transfer_change`) | Calculation + test | 2, 3b |
| Discounting (flat 3/7/10% & OIA declining >30y) | — | `core/blocks/discount.py` (shared across all recipes; independent check in `policy_validator.py`) | Calculation + test | 3b |
| Evidence grades | — | Uncertainty table (`core/blocks/monte_carlo.py` + `core/templates/base.py`) | Flag | 2 |
| Long-run line (early intervention, human capital) | — | `core/blocks/discount.py` OIA declining schedule (side output beside headline) | Reporting | 2, 3b |
| Comparative institutions | M1 | Reviewer checklist | Judgement | 2 |
| Gaming (cream-skimming, upcoding, hold-up) | M5 | Reviewer checklist | Judgement | 2 |
| Firm responses, thin markets | — | Checklist (Run 2); `entry_barrier` flag (Run 4) | Judgement, then flag | 2, 4 |
| Additionality | M9 | `core/blocks/additionality.py` (`tax_change`) | Calculation + test | 3c |
| Per-unit vs proportional charges | M9 | `population_labour` | Calculation + test | 3 |
| Touchpoints | D3 | `core/blocks/compliance_cost.py` (`compliance_burden`) | Calculation + test | 3b, 3c |
| Losers and compensation modules | M6 | `core/blocks/per_clause.py` (per-clause LOO table) and module ledger | Calculation | 2, 3b, 4 |
| Non-market outcomes | C2 | Reported beside headline | Reporting | Done |
| Supply capacity | C3 | Template input and checklist | Calculation + judgement | 2–3 |
| Capture, discretion creep | D1, D2 | Bill-text extraction plus checklist | Judgement | 5 |
| Decay, credible commitment, durability features | D4, D4a, D5 | Hazard bands in GNI calculation | Calculation | 5 |
| Design principles 1–9 | — | Explorer brief, Run 6 ranking, checklist | Scoring | 6 |
| Spatial economics | C4 | Spatial template with state adapter | Calculation + test | 7 |
| Constitutional basis | — | Section in each package’s EM; lawyer review | Legal review | 4 |
| Competition policy machinery | — | State adapter outputs | Drafting | 7 |
