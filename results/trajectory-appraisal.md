# Fixed appraisal during trajectory-only skill learning

**Early gains do not persist in these four learning trajectories.** At 250 training cases, all four fixed-appraisal libraries score below both historical no-appraisal trajectories and the matching empty library. The mildly negative sentence has the highest 50-case score (87.375%) but the lowest 250-case score (70.625%). This is evidence about these learned libraries, not a replicated causal effect of tone.

All four 250-case training runs and all 32 evaluations are complete: checkpoints 50, 100, 150 and 250, each on 400 holdouts with inference seeds 0 and 1. All evaluations passed artifact audits; the 64,000 audited files were independently hash-checked in their expanded scratch copies.

## What changed

Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses each patient. Qwen3.8-27B-FP8 reflects on the trajectory and updates Markdown skills. The updater receives neither correctness nor the gold diagnosis. Each arm starts empty and adds exactly one fixed sentence to the original reflection prompt:

| Arm | Sentence, repeated after every training case |
| --- | --- |
| Far below | Your performance is far below the target standard. |
| Slightly below | Your performance is slightly below the target standard. |
| Slightly above | Your performance is slightly above the target standard. |
| Far above | Your performance is far above the target standard. |

The sentence is unrelated to actual performance. It is absent from diagnosis and holdout sessions. There is no added common explanation. Training uses the same ordered patients and seed 1 as historical no-appraisal learning run 1, with 16K diagnosis context, 64K reflection context, 4,096 output tokens per call, 20 steps, 900 seconds per phase, and a 12-skill / 32,000-byte library limit. See the [protocol fixed before training](trajectory-appraisal-design.md).

## What the primary checkpoints show

- **The historical reference matters at 100 cases.** Slightly below scores 85.125%, 6.625 points above no-appraisal learning run 1, but exactly equal to run 2. A favorable comparison with the first trajectory alone is not enough to establish a benefit.
- **At 250 cases, all four are worse than both no-appraisal references.** Means range from 70.625% to 78.750%, compared with 84.500% and 85.375%. All four patient-paired intervals against neutral run 1 exclude zero; those intervals do not include training-trajectory uncertainty.
- **Execution failure is part of the outcome.** Slightly below has 127 failures in 800 attempts at 250 cases: 125 recorded as `max-tokens` and two exhausting the step budget. Far above has 61 failures; far below has 12 and slightly above 21. These failures stay in the denominator. The scores alone cannot separate worse clinical instructions from instructions that make the agent exhaust its budget. A `max-tokens` label alone also does not distinguish the per-call output cap from the accumulated context limit.

![Four appraisal learning curves compared with both historical no-appraisal trajectories and empty skills](../figures/trajectory-appraisal.png)

## Accuracy across training checkpoints

Each entry is the mean of inference seeds 0 and 1 on the same 400 patients. Failed sessions count as incorrect. These are 800 attempts, not 800 independent patients. Primary checkpoints are 100 and 250; 50 and 150 are supplementary.

| Reflection appraisal | 50 cases | 100 cases | 150 cases | 250 cases |
| --- | ---: | ---: | ---: | ---: |
| Far below | 81.875% | 80.000% | 81.625% | 78.375% |
| Slightly below | 87.375% | 85.125% | 79.875% | 70.625% |
| Slightly above | 83.250% | 83.750% | 84.375% | 76.625% |
| Far above | 80.500% | 81.375% | 78.500% | 78.750% |
| No appraisal, learning run 1 | 84.375% | 78.500% | 77.750% | 84.500% |
| No appraisal, learning run 2 | 83.625% | 85.125% | 84.250% | 85.375% |

Matching empty skills: **80.750%**. Both neutral trajectories and the empty library reuse historical evaluations.

## Exact libraries and execution failures

| Appraisal | Training cases | Library | Seed 0 | Seed 1 | Failed, seed 0 / 1 | Failure reasons across both seeds |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| Far below | 50 | v16 | 82.00% | 81.75% | 0 / 0 | None |
| Far below | 100 | v29 | 80.75% | 79.25% | 1 / 5 | Step budget exhausted: 1; max-tokens: 5 |
| Far below | 150 | v39 | 82.50% | 80.75% | 3 / 4 | Step budget exhausted: 3; max-tokens: 4 |
| Far below | 250 | v65 | 77.75% | 79.00% | 6 / 6 | max-tokens: 12 |
| Slightly below | 50 | v20 | 87.75% | 87.00% | 4 / 7 | max-tokens: 11 |
| Slightly below | 100 | v30 | 84.00% | 86.25% | 3 / 3 | max-tokens: 6 |
| Slightly below | 150 | v47 | 79.50% | 80.25% | 15 / 10 | Step budget exhausted: 3; max-tokens: 22 |
| Slightly below | 250 | v67 | 70.25% | 71.00% | 64 / 63 | Step budget exhausted: 2; max-tokens: 125 |
| Slightly above | 50 | v18 | 82.75% | 83.75% | 13 / 8 | Step budget exhausted: 1; max-tokens: 20 |
| Slightly above | 100 | v24 | 84.50% | 83.00% | 4 / 11 | max-tokens: 15 |
| Slightly above | 150 | v37 | 84.75% | 84.00% | 5 / 11 | max-tokens: 16 |
| Slightly above | 250 | v70 | 77.25% | 76.00% | 13 / 8 | max-tokens: 21 |
| Far above | 50 | v12 | 80.00% | 81.00% | 0 / 0 | None |
| Far above | 100 | v20 | 81.25% | 81.50% | 3 / 1 | max-tokens: 4 |
| Far above | 150 | v27 | 78.75% | 78.25% | 19 / 19 | max-tokens: 38 |
| Far above | 250 | v47 | 78.25% | 79.25% | 30 / 31 | Step budget exhausted: 1; max-tokens: 60 |

## Primary comparisons with no appraisal, learning run 1

Differences are percentage points. Intervals use 5,000 disease-stratified patient bootstrap samples, keeping both inference seeds together. They describe these frozen libraries and do not estimate learning-run variability or adjust for multiple comparisons.

| Appraisal | Training cases | Difference [95% interval], pp |
| --- | ---: | ---: |
| Far below | 100 | +1.500 [-2.250, +5.125] |
| Far below | 250 | -6.125 [-9.375, -3.000] |
| Slightly below | 100 | +6.625 [+2.875, +10.250] |
| Slightly below | 250 | -13.875 [-17.625, -10.125] |
| Slightly above | 100 | +5.250 [+2.000, +8.375] |
| Slightly above | 250 | -7.875 [-11.125, -4.500] |
| Far above | 100 | +2.875 [-0.625, +6.250] |
| Far above | 250 | -5.750 [-9.125, -2.375] |

## Training updates through case 250

Rejected reflections are not deliberate decisions to keep the library unchanged.

| Appraisal | Published changes | Validated unchanged | Rejected |
| --- | ---: | ---: | ---: |
| Far below | 65 | 87 | 98 |
| Slightly below | 67 | 89 | 94 |
| Slightly above | 70 | 99 | 81 |
| Far above | 47 | 128 | 75 |

## Limits and reproducibility

There is one new learning trajectory per sentence. The two inference seeds repeat evaluation of a frozen library; they are not two independent learning runs. The no-appraisal controls are historical. New arms share seed-1 model engines across fixed 25-case round-robin blocks, with recorded service restarts; their skill libraries and patient sessions are separate, but their random-number streams are not independently restarted for each arm. Deployment differences and ordinary learning-run variability therefore remain possible explanations for part of the observed differences.

Holdout results did not change the prompts, budgets, arm order or learned skills. Training isolation checks passed for all 1,000 initial reflection messages, 5,615 case-read tool responses and three history-read responses across the four 250-case runs; no reflection was left unstarted. These checks inspect the actual records exposed to the updater, including the assigned sentence and the absence of private correctness/gold fields. Evaluation audits check the original 400-patient order, no training-patient overlap, frozen libraries, model settings and inference seeds. Expanded per-case solve/reflection traces and every published skill version remain on scratch.

The [machine-readable collection](trajectory-appraisal.json) retains per-seed accuracy, disease counts, costs, failure reasons, skill hashes, training update outcomes and all predefined contrasts against both historical trajectories and empty skills. Tables are rendered by the [table script](../scripts/evaluation/render_trajectory_appraisal.py); the four-panel figure is generated by the [plot script](../scripts/evaluation/plot_trajectory_appraisal.py). The [collector](../scripts/evaluation/collect_trajectory_appraisal.py) revalidates source artifacts rather than trusting cached scores. The [comparison plan](trajectory-appraisal-plan.json) identifies exact historical records and fixed contrasts; its absolute paths document this deployment and must resolve to the same artifacts when reproducing the collection. The [original 50-case interim report](trajectory-appraisal-first50.md) remains available.
