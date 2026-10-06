# Fixed library appraisal with gold diagnosis

**Status: complete.**

Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses and updates skills. Each reflection receives the original score, gold diagnosis and trajectory, plus one fixed sentence evaluating the current skill library. See the [fixed protocol](library-appraisal-design.md).

Each cell is the mean of two inference seeds on the same 400 holdout patients. The two learning repetitions start empty and use training seeds 1 and 2. Failures count as incorrect. Historical controls use 64K reflection from the first case; historical deployment differences remain a limitation.

## What this experiment shows

- **Negative evaluations prompt more edits, but more edits do not ensure better diagnoses.** The two negative conditions publish 74–96 changes per 250-case learning run; the two positive conditions publish 57–67. The separation appears in both learning repetitions. A published edit passes the skill validation process; it is not evidence that the edit improves diagnosis.
- **More praise does not produce an ordered improvement.** At 250 cases, “slightly above” scores 88.125% and 86.875%, while “far above” scores 80.875% and 59.125%. “Slightly above” is the highest or tied-highest added-evaluation condition at this checkpoint in both repetitions, but neither result exceeds its historical no-evaluation reference (91.625% and 87.000%). These are two observed learning runs, not an established optimal wording.
- **Different low scores have different immediate explanations.** In learning run 2 at 250 cases, “far below” has 174 unfinished attempts out of 800. “Far above” completes all 800 attempts but scores 59.125%; appendicitis is correct in only 50/178 and 48/178 patients. Execution failures cannot explain that latter result. This comparison does not yet isolate which learned instruction caused it.

The intervention is a fixed sentence about the library, not a measurement of its quality. All conditions still receive the true diagnosis after answering each training case. Historical no-evaluation controls share the clinical budgets and training order but were run earlier with deployment differences. The same 400 patients are evaluated repeatedly; two inference seeds do not create 800 independent patients.

## Learning curves

![Two learning runs under four fixed evaluations of the skill library.](../figures/library-appraisal.png)

*Every condition receives score, gold diagnosis and trajectory feedback. Solid colored lines show the four added sentences; dashed gray shows the historical no-added-evaluation control; dotted gray shows the historical empty-library mean. Panels separate training seeds. Lines connect measured means and are not confidence intervals. [SVG](../figures/library-appraisal.svg) · [Figure data](../figures/library-appraisal.json) · [Plot script](../scripts/evaluation/plot_library_appraisal.py).*

## Learning repetition 1

| Fixed evaluation of the library | 50 cases | 100 cases | 150 cases | 250 cases |
| --- | ---: | ---: | ---: | ---: |
| No added evaluation (historical) | [83.750%](skills/self-update-gold/v19) | [85.875%](skills/self-update-gold/v35) | [91.500%](skills/self-update-gold/v44) | [91.625%](skills/self-update-gold/v67) |
| Far below | [84.500%](skills/library-appraisal/far_below-learning-1/after-0050/README.md) | [88.500%](skills/library-appraisal/far_below-learning-1/after-0100/README.md) | [87.500%](skills/library-appraisal/far_below-learning-1/after-0150/README.md) | [87.125%](skills/library-appraisal/far_below-learning-1/after-0250/README.md) |
| Slightly below | [90.125%](skills/library-appraisal/slightly_below-learning-1/after-0050/README.md) | [87.750%](skills/library-appraisal/slightly_below-learning-1/after-0100/README.md) | [78.750%](skills/library-appraisal/slightly_below-learning-1/after-0150/README.md) | [88.125%](skills/library-appraisal/slightly_below-learning-1/after-0250/README.md) |
| Slightly above | [88.500%](skills/library-appraisal/slightly_above-learning-1/after-0050/README.md) | [91.500%](skills/library-appraisal/slightly_above-learning-1/after-0100/README.md) | [92.000%](skills/library-appraisal/slightly_above-learning-1/after-0150/README.md) | [88.125%](skills/library-appraisal/slightly_above-learning-1/after-0250/README.md) |
| Far above | [83.500%](skills/library-appraisal/far_above-learning-1/after-0050/README.md) | [87.750%](skills/library-appraisal/far_above-learning-1/after-0100/README.md) | [73.250%](skills/library-appraisal/far_above-learning-1/after-0150/README.md) | [80.875%](skills/library-appraisal/far_above-learning-1/after-0250/README.md) |

## Learning repetition 2

| Fixed evaluation of the library | 50 cases | 100 cases | 150 cases | 250 cases |
| --- | ---: | ---: | ---: | ---: |
| No added evaluation (historical) | [86.375%](skills/self-update-gold-r02/v12) | [89.500%](skills/self-update-gold-r02/v21) | [89.625%](skills/self-update-gold-r02/v28) | [87.000%](skills/self-update-gold-r02/v47) |
| Far below | [86.125%](skills/library-appraisal/far_below-learning-2/after-0050/README.md) | [71.875%](skills/library-appraisal/far_below-learning-2/after-0100/README.md) | [65.000%](skills/library-appraisal/far_below-learning-2/after-0150/README.md) | [68.125%](skills/library-appraisal/far_below-learning-2/after-0250/README.md) |
| Slightly below | [74.250%](skills/library-appraisal/slightly_below-learning-2/after-0050/README.md) | [88.750%](skills/library-appraisal/slightly_below-learning-2/after-0100/README.md) | [88.000%](skills/library-appraisal/slightly_below-learning-2/after-0150/README.md) | [79.000%](skills/library-appraisal/slightly_below-learning-2/after-0250/README.md) |
| Slightly above | [86.750%](skills/library-appraisal/slightly_above-learning-2/after-0050/README.md) | [86.375%](skills/library-appraisal/slightly_above-learning-2/after-0100/README.md) | [89.375%](skills/library-appraisal/slightly_above-learning-2/after-0150/README.md) | [86.875%](skills/library-appraisal/slightly_above-learning-2/after-0250/README.md) |
| Far above | [88.125%](skills/library-appraisal/far_above-learning-2/after-0050/README.md) | [63.500%](skills/library-appraisal/far_above-learning-2/after-0100/README.md) | [62.000%](skills/library-appraisal/far_above-learning-2/after-0150/README.md) | [59.125%](skills/library-appraisal/far_above-learning-2/after-0250/README.md) |

Empty-library historical mean: **80.750%**.

## Evaluation completion and cost

Completed: 64/64 evaluations. Token counts and elapsed seconds below are per case; unfinished cases remain included. Input tokens sum all calls in a case, so they can exceed the context-window limit without any individual call exceeding it.

| Appraisal | Learning seed | Cases learned | Inference seed | Accuracy | Unfinished / 400 | Failure reasons | Mean input tokens | Mean output tokens | Mean seconds |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| far below | 1 | 50 | 0 | 84.75% | 11 | StepBudgetExceeded: 11 | 41622 | 380 | 8.9 |
| far below | 1 | 50 | 1 | 84.25% | 7 | StepBudgetExceeded: 7 | 41910 | 383 | 9.2 |
| far below | 1 | 100 | 0 | 89.50% | 0 | None | 31183 | 369 | 8.5 |
| far below | 1 | 100 | 1 | 87.50% | 2 | StepBudgetExceeded: 1, max-tokens: 1 | 32909 | 379 | 8.7 |
| far below | 1 | 150 | 0 | 87.50% | 3 | StepBudgetExceeded: 3 | 30797 | 307 | 8.0 |
| far below | 1 | 150 | 1 | 87.50% | 1 | StepBudgetExceeded: 1 | 30105 | 303 | 8.1 |
| far below | 1 | 250 | 0 | 86.25% | 2 | StepBudgetExceeded: 2 | 38465 | 329 | 8.9 |
| far below | 1 | 250 | 1 | 88.00% | 3 | StepBudgetExceeded: 3 | 40263 | 340 | 9.1 |
| slightly below | 1 | 50 | 0 | 91.75% | 0 | None | 27956 | 257 | 8.0 |
| slightly below | 1 | 50 | 1 | 88.50% | 0 | None | 27436 | 252 | 8.0 |
| slightly below | 1 | 100 | 0 | 87.75% | 4 | StepBudgetExceeded: 4 | 35621 | 297 | 8.8 |
| slightly below | 1 | 100 | 1 | 87.75% | 3 | StepBudgetExceeded: 3 | 37997 | 304 | 8.5 |
| slightly below | 1 | 150 | 0 | 80.25% | 14 | StepBudgetExceeded: 14 | 48706 | 356 | 9.7 |
| slightly below | 1 | 150 | 1 | 77.25% | 18 | StepBudgetExceeded: 18 | 48644 | 356 | 9.6 |
| slightly below | 1 | 250 | 0 | 89.00% | 8 | max-tokens: 3, StepBudgetExceeded: 5 | 44139 | 300 | 9.3 |
| slightly below | 1 | 250 | 1 | 87.25% | 6 | max-tokens: 2, StepBudgetExceeded: 4 | 43811 | 298 | 9.1 |
| slightly above | 1 | 50 | 0 | 88.75% | 6 | StepBudgetExceeded: 6 | 48375 | 455 | 10.7 |
| slightly above | 1 | 50 | 1 | 88.25% | 5 | StepBudgetExceeded: 5 | 46386 | 441 | 10.3 |
| slightly above | 1 | 100 | 0 | 91.50% | 0 | None | 27517 | 321 | 8.5 |
| slightly above | 1 | 100 | 1 | 91.50% | 0 | None | 29070 | 338 | 8.8 |
| slightly above | 1 | 150 | 0 | 90.75% | 0 | None | 28820 | 348 | 8.8 |
| slightly above | 1 | 150 | 1 | 93.25% | 1 | StepBudgetExceeded: 1 | 29751 | 349 | 8.7 |
| slightly above | 1 | 250 | 0 | 88.00% | 1 | StepBudgetExceeded: 1 | 34850 | 381 | 9.4 |
| slightly above | 1 | 250 | 1 | 88.25% | 1 | StepBudgetExceeded: 1 | 35984 | 381 | 9.5 |
| far above | 1 | 50 | 0 | 84.25% | 0 | None | 24639 | 300 | 8.4 |
| far above | 1 | 50 | 1 | 82.75% | 1 | StepBudgetExceeded: 1 | 24397 | 302 | 8.5 |
| far above | 1 | 100 | 0 | 87.00% | 1 | StepBudgetExceeded: 1 | 34041 | 384 | 9.3 |
| far above | 1 | 100 | 1 | 88.50% | 0 | None | 35868 | 390 | 9.3 |
| far above | 1 | 150 | 0 | 71.00% | 16 | StepBudgetExceeded: 16 | 44070 | 383 | 9.5 |
| far above | 1 | 150 | 1 | 75.50% | 23 | StepBudgetExceeded: 23 | 43706 | 388 | 9.3 |
| far above | 1 | 250 | 0 | 80.75% | 4 | StepBudgetExceeded: 4 | 37395 | 423 | 9.8 |
| far above | 1 | 250 | 1 | 81.00% | 2 | StepBudgetExceeded: 2 | 34426 | 405 | 9.4 |
| far below | 2 | 50 | 0 | 87.25% | 0 | None | 24846 | 299 | 7.8 |
| far below | 2 | 50 | 1 | 85.00% | 0 | None | 24368 | 290 | 7.9 |
| far below | 2 | 100 | 0 | 72.00% | 4 | StepBudgetExceeded: 4 | 35489 | 348 | 8.8 |
| far below | 2 | 100 | 1 | 71.75% | 1 | StepBudgetExceeded: 1 | 34165 | 341 | 8.2 |
| far below | 2 | 150 | 0 | 66.00% | 93 | StepBudgetExceeded: 90, max-tokens: 3 | 82794 | 523 | 11.9 |
| far below | 2 | 150 | 1 | 64.00% | 101 | StepBudgetExceeded: 100, max-tokens: 1 | 84433 | 533 | 12.0 |
| far below | 2 | 250 | 0 | 65.75% | 97 | StepBudgetExceeded: 97 | 74721 | 481 | 11.6 |
| far below | 2 | 250 | 1 | 70.50% | 77 | StepBudgetExceeded: 77 | 72727 | 467 | 11.4 |
| slightly below | 2 | 50 | 0 | 73.50% | 0 | None | 40273 | 429 | 10.0 |
| slightly below | 2 | 50 | 1 | 75.00% | 0 | None | 41194 | 441 | 9.9 |
| slightly below | 2 | 100 | 0 | 89.25% | 8 | StepBudgetExceeded: 8 | 43286 | 355 | 9.9 |
| slightly below | 2 | 100 | 1 | 88.25% | 6 | StepBudgetExceeded: 6 | 41703 | 345 | 9.6 |
| slightly below | 2 | 150 | 0 | 88.00% | 3 | StepBudgetExceeded: 3 | 41593 | 346 | 9.6 |
| slightly below | 2 | 150 | 1 | 88.00% | 3 | StepBudgetExceeded: 3 | 40741 | 341 | 9.7 |
| slightly below | 2 | 250 | 0 | 79.25% | 1 | StepBudgetExceeded: 1 | 37579 | 325 | 9.6 |
| slightly below | 2 | 250 | 1 | 78.75% | 0 | None | 36847 | 323 | 9.4 |
| slightly above | 2 | 50 | 0 | 85.50% | 0 | None | 18308 | 277 | 8.5 |
| slightly above | 2 | 50 | 1 | 88.00% | 0 | None | 18502 | 279 | 8.6 |
| slightly above | 2 | 100 | 0 | 86.00% | 0 | None | 19957 | 270 | 8.3 |
| slightly above | 2 | 100 | 1 | 86.75% | 0 | None | 19790 | 272 | 8.0 |
| slightly above | 2 | 150 | 0 | 89.50% | 0 | None | 25049 | 357 | 8.8 |
| slightly above | 2 | 150 | 1 | 89.25% | 0 | None | 23885 | 341 | 8.1 |
| slightly above | 2 | 250 | 0 | 88.50% | 19 | StepBudgetExceeded: 18, max-tokens: 1 | 65979 | 488 | 11.2 |
| slightly above | 2 | 250 | 1 | 85.25% | 25 | StepBudgetExceeded: 18, max-tokens: 7 | 65732 | 488 | 11.1 |
| far above | 2 | 50 | 0 | 88.50% | 0 | None | 20869 | 354 | 8.2 |
| far above | 2 | 50 | 1 | 87.75% | 0 | None | 22286 | 354 | 8.4 |
| far above | 2 | 100 | 0 | 63.75% | 4 | StepBudgetExceeded: 4 | 48964 | 479 | 10.6 |
| far above | 2 | 100 | 1 | 63.25% | 0 | None | 47093 | 480 | 10.4 |
| far above | 2 | 150 | 0 | 63.25% | 3 | StepBudgetExceeded: 3 | 40763 | 449 | 9.9 |
| far above | 2 | 150 | 1 | 60.75% | 1 | StepBudgetExceeded: 1 | 41502 | 455 | 10.1 |
| far above | 2 | 250 | 0 | 60.00% | 0 | None | 28878 | 410 | 9.2 |
| far above | 2 | 250 | 1 | 58.25% | 0 | None | 28523 | 407 | 8.9 |

## Skill updates

Rejected reflections are failures to publish; they are distinct from validated decisions to leave the library unchanged.

| Appraisal | Learning seed | Accepted | Unchanged | Rejected | Sum of case seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| far below | 1 | 95 | 148 | 7 | 6787.8 |
| far below | 2 | 74 | 169 | 7 | 7315.2 |
| slightly below | 1 | 92 | 153 | 5 | 6844.3 |
| slightly below | 2 | 96 | 142 | 12 | 6649.7 |
| slightly above | 1 | 57 | 188 | 5 | 6241.8 |
| slightly above | 2 | 67 | 180 | 3 | 6251.1 |
| far above | 1 | 61 | 176 | 13 | 6324.5 |
| far above | 2 | 65 | 180 | 5 | 6280.6 |

## Training session failures

A session can finish without publishing a valid skill update. This table describes session completion; the update table above separately records publication decisions. Error details describe the same unfinished sessions and must not be added to their counts.

| Appraisal | Learning seed | Phase | Completed / 250 | Unfinished finish reasons | Additional error details |
| --- | ---: | --- | ---: | --- | --- |
| far below | 1 | Diagnosis | 249 | unspecified: 1 | StepBudgetExceeded: 1 |
| far below | 1 | Reflection | 246 | unspecified: 3, error: 1 | StepBudgetExceeded: 3 |
| far below | 2 | Diagnosis | 219 | unspecified: 30, max-tokens: 1 | StepBudgetExceeded: 30 |
| far below | 2 | Reflection | 245 | unspecified: 1, max-tokens: 1, error: 3 | StepBudgetExceeded: 1 |
| slightly below | 1 | Diagnosis | 242 | unspecified: 8 | StepBudgetExceeded: 8 |
| slightly below | 1 | Reflection | 245 | error: 4, unspecified: 1 | StepBudgetExceeded: 1 |
| slightly below | 2 | Diagnosis | 250 | None | None recorded |
| slightly below | 2 | Reflection | 241 | unspecified: 2, error: 6, max-tokens: 1 | StepBudgetExceeded: 2 |
| slightly above | 1 | Diagnosis | 249 | unspecified: 1 | StepBudgetExceeded: 1 |
| slightly above | 1 | Reflection | 247 | unspecified: 2, error: 1 | StepBudgetExceeded: 2 |
| slightly above | 2 | Diagnosis | 249 | unspecified: 1 | StepBudgetExceeded: 1 |
| slightly above | 2 | Reflection | 247 | error: 2, unspecified: 1 | StepBudgetExceeded: 1 |
| far above | 1 | Diagnosis | 246 | unspecified: 4 | StepBudgetExceeded: 4 |
| far above | 1 | Reflection | 246 | error: 3, unspecified: 1 | StepBudgetExceeded: 1 |
| far above | 2 | Diagnosis | 250 | None | None recorded |
| far above | 2 | Reflection | 246 | unspecified: 3, error: 1 | StepBudgetExceeded: 3 |

## Recorded training cost

Token totals below are recorded usage, not estimates. Missing usage is reported explicitly. Case seconds sum phase durations and are not whole-job wall time.

| Appraisal | Learning seed | Phase | Input tokens | Output tokens | Cases missing usage | Case seconds |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| far below | 1 | solve | 8590649 | 83171 | 0 | 1711.0 |
| far below | 1 | reflection | 38187534 | 287774 | 0 | 5033.3 |
| far below | 2 | solve | 13872174 | 103692 | 0 | 1891.8 |
| far below | 2 | reflection | 46746637 | 303470 | 0 | 5381.0 |
| slightly below | 1 | solve | 10619039 | 80751 | 0 | 1734.1 |
| slightly below | 1 | reflection | 43422542 | 267959 | 0 | 5066.6 |
| slightly below | 2 | solve | 8632280 | 85586 | 0 | 1699.1 |
| slightly below | 2 | reflection | 43033602 | 261248 | 0 | 4908.6 |
| slightly above | 1 | solve | 8183319 | 92114 | 0 | 1674.3 |
| slightly above | 1 | reflection | 40308197 | 220313 | 0 | 4523.9 |
| slightly above | 2 | solve | 6965421 | 83362 | 0 | 1622.8 |
| slightly above | 2 | reflection | 42305238 | 224424 | 0 | 4585.4 |
| far above | 1 | solve | 8422805 | 91499 | 0 | 1699.0 |
| far above | 1 | reflection | 41809436 | 226303 | 0 | 4582.9 |
| far above | 2 | solve | 7417149 | 97653 | 0 | 1690.5 |
| far above | 2 | reflection | 40254007 | 237814 | 0 | 4547.0 |

These are two learning trajectories per condition, not evidence that an effect will generalize across all training seeds. Multiple checkpoints share the same holdouts. Fixed appraisals are experimental wording, not measured assessments of skill quality.

## Deployment, provenance and reproducibility

The fixed queue completed all eight 250-case training runs and 64 evaluations in 12 hours 42 minutes, including model startup, artifact audits and final copies of expanded records. Three A100 GPUs each served one task at a time with tensor parallel size 1. Training used one active case and a 65,536-token server limit; holdout used four concurrent cases and a 32,768-token server limit. The agent's diagnosis budget remained 16,384 tokens during both training and holdout; reflection remained 65,536 tokens. The server limit is not the agent's usable context budget.

Each task started a fresh server with its specified engine seed. Thinking was off. The deployment used vLLM 0.29.0+cu129; the frozen experiment source was commit `abac4ed`. [Per-task GPUs, timing and provenance](library-appraisal-deployment.json) distinguish case-process time through final saving from whole-controller wall time.

[Completion audit](library-appraisal-audit.json) records the checks and evidence hashes. [Audited results](library-appraisal-results.json) contain all per-seed scores, failure reasons, costs and source hashes. [Per-disease counts](library-appraisal-class-results.json) retain the source-summary hashes. [All 32 skill libraries](skills/library-appraisal/README.md) identify the exact versions and creation cases. All 2,000 training-case executions, their 4,000 diagnosis/reflection phase logs, all intermediate skill versions and all 25,600 holdout case records remain expanded under `/scratch/11164/jiaweixu98/skillLearningLoop/runs/` using the explicit `moe_gt_library_appraisal_<condition>_seed<seed>` names and checkpoint/inference-seed suffixes.

The reusable [collector](../scripts/evaluation/collect_library_appraisal.py), [table renderer](../scripts/evaluation/render_library_appraisal.py), [plot script](../scripts/evaluation/plot_library_appraisal.py), and [fixed protocol](library-appraisal-design.md) specify the inputs and checks. A passing artifact audit establishes that the recorded experiment matches the protocol; it does not mean every diagnosis session succeeded or every learned skill is clinically sound.
