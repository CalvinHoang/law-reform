# Competition and Consumer Act research benchmark

**Historical draft. The reported $3.91 billion is a conditional scenario. The evidence does not establish a lower bound or a forecast.** The original package at [e4a8fc4](https://github.com/CalvinHoang/law-reform/tree/e4a8fc4/packages/competition_cca) predates the current evidence review. This copy preserves its [results](results.json), [draft Bill](bill.md), [memorandum](explanatory_memorandum.md), [ideas](ideas/) and [rendered page](snapshot.html) for comparison. Original assertions about verification and robustness are historical.

From the repository root run `python research/competition_cca/model.py --check`. This recomputes the saved results using the shared source manifest. The command checks reproducibility only. Keep the original values available for comparison. Work on the successor separately.

## Reassessment priorities

| Schedule | What to verify before relying on the estimate |
| --- | --- |
| Merger control | Estimate the incremental delay and compliance burden against voluntary review. Test the assumed $180m annual delay loss against forgone benefits from preventing harmful acquisitions. |
| National Access Regime | Identify actual assets exposed. The assumed 0.70% price effect needs independent support. Include access refusals and downstream costs. |
| Mandatory industry codes | Estimate coverage and lost protections code by code. Test the assumed 0.65% price effect and separate resource savings from transfers. |

Follow the [research guide](../../.agents/skills/legislative-fiscal-reform/references/research/README.md). Rebuild the baseline and options before selecting a policy. Retain unresolved effects and use switching values where the evidence permits. Reconcile all Act volumes, instruments and structured amendments, then run the independent reviews and strict package checks before publishing a successor under `packages/`. Do not transfer this draft's historical badges or treat its selected options as instructions.
