# Fixed appraisal: preliminary 50-case results

Historical interim report. See the [complete 50–250-case results](trajectory-appraisal.md) for the full learning curves; the early advantage below did not persist to 250 cases.

**A mildly negative appraisal has the highest observed score at this early checkpoint; stronger praise does not help.** This is one learning trajectory per sentence, not evidence that a particular tone reliably improves learning. The planned primary checkpoints at 100 and 250 cases are **Pending**, as is the supplementary 150-case checkpoint.

Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses patients; Qwen3.8-27B-FP8 updates skills from the trajectory without correctness or gold diagnoses. The only prompt change is one constant sentence, independent of the actual outcome: “Your performance is [far below / slightly below / slightly above / far above] the target standard.” It appears only during reflection. See the [frozen protocol](trajectory-appraisal-design.md).

## Original 400 holdouts after 50 training cases

Each seed evaluates the same 400 patients. Failed or incomplete sessions count as incorrect. These are 800 attempts per row, **not 800 independent patients**. The last column compares with historical neutral Learning run 1 (84.375%) in percentage points.

| Fixed appraisal | Library | Seed 0 | Seed 1 | Mean accuracy | Failed sessions, seeds 0 / 1 | Change vs neutral run 1 [95% interval], pp |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Far below | v16 | 82.00% | 81.75% | **81.875%** | 0 / 0 | -2.500 [-5.750, +0.625] |
| Slightly below | v20 | 87.75% | 87.00% | **87.375%** | 4 / 7 | +3.000 [-0.250, +6.125] |
| Slightly above | v18 | 82.75% | 83.75% | **83.250%** | 13 / 8 | -1.125 [-4.375, +2.125] |
| Far above | v12 | 80.00% | 81.00% | **80.500%** | 0 / 0 | -3.875 [-6.750, -1.122] |

Historical references, reused without new inference:

| Reference | Seed 0 | Seed 1 | Mean accuracy |
| --- | ---: | ---: | ---: |
| No appraisal, learning run 1 | 83.25% | 85.50% | 84.375% |
| No appraisal, learning run 2 | 83.50% | 83.75% | 83.625% |
| Matching empty library | 82.00% | 79.50% | 80.750% |

The matching empty runs here are the local seed-0/1 pair fixed in this experiment's comparison plan; they differ from the older 80.500% headline baseline elsewhere in the repository.

## What this does and does not show

- **Slightly below is promising, not established:** 87.375% is 3.000 points above neutral run 1 and 3.750 above run 2. Its patient-paired interval against run 1 includes zero. One learned library per sentence cannot establish a reproducible tone effect.
- **More praise is not better in these four libraries:** far above scores 80.500%, below both neutral references and close to empty skills. Its interval against neutral run 1 excludes zero, but does not include uncertainty from repeating training or account for testing multiple comparisons.
- **Execution failures are included:** slightly below has 11 `max-tokens` failures across its two evaluations. Slightly above has 20 `max-tokens` failures and one exhausted step budget. Far below and far above complete every session. Thus failure frequency alone does not explain their ranking.

Intervals use 5,000 patient-paired, disease-stratified bootstrap samples, keeping both inference seeds together. They measure uncertainty for these frozen libraries on these patients, not variability in learning. Historical deployment and random streams are not identical: new arms share fresh seed-1 engines across fixed 25-case round-robin blocks. Comparisons remain exploratory. Evaluation outcomes do not change prompts, budgets, arm order or the skills used for continued training.

## Records and remaining work

All eight new evaluations passed artifact audits; the 16,000 audited files were independently hash-checked in their expanded scratch copies. Training isolation checks verify actual reflection prompts and case/history feedback visibility. The [machine-readable results](trajectory-appraisal-first50.json) retain exact library hashes and paths, audit/manifest hashes, per-disease outcomes, failures, costs, training update outcomes and all declared comparisons. Missing later checkpoints remain explicitly Pending.

Training initially stopped at 75 / 73 / 50 / 50 cases to reserve evaluation time. Once all reached-checkpoint evaluations finished, remaining allocation time was reassigned to the same round-robin training order, with unchanged experimental settings and a recorded server restart. The four trajectories still target 250 cases each. All per-case traces and skill versions remain expanded and directly browsable on scratch.
