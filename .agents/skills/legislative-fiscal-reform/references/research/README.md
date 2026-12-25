# Economic research for legislative reform

**Start here after open exploration.** Investigate the nominated Australian regime as of the run date. Identify the binding constraint, preserve ambitious alternatives and determine what the evidence supports. A claim is material if changing it could reverse a decision, alter a headline or expose substantial harm to a group. Include claims about keeping the law.

| When | Agent task | Handoff |
|---|---|---|
| After Stage 1 | Start [the research record](record.md) in `research/<x>/research.md`. Carry it into a viable package at Stage 1.5. Fix the question and search plan before selecting estimates. | Dated plan and amendments |
| Stage 2 | Apply [the evidence rules](evidence.md) to every material link. Use [the methods guide](methods.md) to choose a method. | Study register, rejected evidence, claim decisions and option comparison |
| Before drafting | Use the existing [blind critic](../blind_critic.md) and generated packet. Keep this record and author judgments outside the blind review. | Existing critic files and author responses |
| Stages 3–6.5 | Reconcile the final legal text and model. In Pass A, run [the replication review](review.md) alongside the five structural checks. | Findings and corrections in the record |
| Stage 7 | Hand over the record, decision, uncertainties, reversal conditions and outstanding research. | Explicit status for each result |

For a worked case see [the migration audit](example.md). For the next stage use [claim integrity and CI](claim_integrity.md) for engineering and [the Part IVA study](merger_study.md) for empirical research. The [original brief](implementation.md) records the existing requirements. Keep these out of isolated exploration.

## When the evidence runs out

The Markdown record is a manual companion to `claims.json`. The current claim validator checks selected fields and dependencies. Verify units, transformations, aggregation and source fit independently. Keep generated figures in the existing model and reference their paths in the record. Retain the skill's ranking objective. Show where GDP, productivity, incumbent income or distribution imply different rankings. Do not invent weights or probabilities to settle disagreements.

Some gates require numeric option results. Use a genuine measured component only with its scope explicit. When no admissible component exists, return a **research-only assessment**. Keep standalone work under `research/<x>/` outside package discovery until viable. Identify missing data and checks that cannot pass. Complete independent legal, qualitative and research work. Never insert placeholders, alter exemptions or describe this as a verified package.

## Methods library

- [Australian Office of Impact Analysis](https://oia.pmc.gov.au/resources/cost-benefit-analysis) for baseline, costs and sensitivity.
- [ABS productivity statistics](https://www.abs.gov.au/statistics/detailed-methodology-information/information-papers/understanding-abs-productivity-statistics) for denominators.
- [Productivity Commission competition reform study](https://www.pc.gov.au/inquiries-and-research/competition-analysis/report/) for conditional economy-wide modelling.
- [World Bank impact evaluation handbook](https://documents1.worldbank.org/curated/en/823791468325239704/pdf/Impact-evaluation-in-practice.pdf) for causal designs.
- [AEA replication guidance](https://www.aeaweb.org/journals/data/faq) for data and code handoff.

These are methodological references. Every parameter still needs its own evidence.
