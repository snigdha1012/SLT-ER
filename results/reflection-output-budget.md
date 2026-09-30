# Reflection output budget: 4K versus 16K

**Learning run 1 has completed all 100 cases and passed its audits.
Learning run 2 has passed its 50-case audit and continues to 100; holdout evaluations remain pending.** The preceding 250-case study's 20 evaluations have completed
individual audits. This follow-up has separate run directories, frozen settings
and a fixed evaluation plan.

The question is whether a larger reflection output allowance helps the updater
publish useful changes, or also permits more harmful changes. Qwen3.8-27B-FP8
updates skills without evaluator correctness or GT; Qwen3-30B-A3B-Instruct-2507-FP8
diagnoses. Two new runs start with empty skills and process the same first
**100 patients**, using training seeds 1 and 2.

[Fixed protocol](reflection-output-budget-protocol.md) ·
[Machine-readable plan](reflection-output-budget-plan.json) ·
[Historical training-reference evidence](reflection-output-budget-reference-training.json).
The protocol records the status at declaration; this page tracks execution.

All three pilot cases completed diagnosis and published validated skill updates;
their records passed artifact and feedback-isolation checks. Their longest
reflection calls generated 2,266, 3,468 and 3,300 tokens respectively, so this
verifies the workflow with the configured 16K allowance, not generation of a
full 16K response. Pilot skills are excluded from both formal learning runs.

## Completed training: 100 cases, learning run 1

| Reflection output cap | Published updates | Validated no-change | Rejected reflections | Cumulative case time |
| --- | ---: | ---: | ---: | ---: |
| Historical 4K | 25 | 42 | 33 | 175.38 min |
| New 16K | 47 | 52 | 1 | 253.75 min |

The new run completes 99 reflections; the remaining one ends with `max-tokens`.
No call reaches the configured 16,384-token cap: 56 calls exceed 4,096 tokens,
and the longest outputs **14,313**. The rejected reflection ends with a one-token
final call. Its termination label does not show that it exhausted the configured
per-call output cap.
Diagnosis completes in 98/100 new training cases versus 97/100 historically;
these are training execution counts, not holdout accuracy.

Feedback-isolation checks cover all 100 reflections, and all **7,582 expanded
files** pass copy verification. The larger allowance permits more published
updates at **44.7% greater cumulative case time** in this repetition. Whether
those updates improve diagnosis remains unanswered until evaluation. The second
empty-start learning run is now active, with the same fixed settings.
[Audited outcomes, usage and artifact hashes](reflection-output-budget-first100-training.json).

## Interim execution check: first 50 cases, learning run 1

| Reflection output cap | Published updates | Validated no-change | Rejected reflections | Cumulative case time |
| --- | ---: | ---: | ---: | ---: |
| Historical 4K | 16 | 24 | 10 | 81.24 min |
| New 16K | 26 | 24 | 0 | 107.12 min |

All ten historical rejections end with `max-tokens`. In the new run, all 50
reflections complete; 24 calls output more than 4,096 tokens, with a maximum
of **10,617**. No call reaches the new 16,384-token cap. All 50 diagnosis
sessions complete in both runs. Feedback isolation passed for the new prefix,
and all 3,471 expanded files passed copy verification.

This shows more completed updates at higher cost in one learning repetition,
**not improved holdout accuracy**. These are cumulative case times, excluding
model startup and audit/copy time. Learning continues without changing budgets.
[Audited usage, outcomes and artifact hashes](reflection-output-budget-first50-training.json).

## Interim execution check: first 50 cases, learning run 2

| Reflection output cap | Published updates | Validated no-change | Rejected reflections | Cumulative case time |
| --- | ---: | ---: | ---: | ---: |
| Historical 4K | 15 | 17 | 18 | 152.82 min |
| New 16K | 23 | 26 | 1 | 104.38 min |

The historical rejections comprise ten `max-tokens` endings, seven step-limit
errors and one completed reflection without an accepted proposal. The new
run's only rejected reflection reaches the step limit. Its 21 calls exceeding
4,096 tokens have a maximum of **9,772**; none reaches 16,384. Diagnosis completes
in 49/50 new training cases versus 50/50 historically.

Feedback isolation passed, including two history-tool results; all **3,330
expanded files** passed copy verification. Training automatically resumed toward
100 cases. At the matched 50-case cutoff, both learning repetitions publish
more updates and reject fewer reflections with 16K output, but their cost
changes have opposite directions: run 1 takes longer, while run 2 takes less
time. These are execution results, not evidence of better holdout accuracy.
[Audited usage, outcomes and hashes](reflection-output-budget-learning2-first50-training.json).

The new first run retains [v26 at 50 cases](skills/qwen38-trajectory-only-output16k-learning1/v26)
and [v47 at 100 cases](skills/qwen38-trajectory-only-output16k-learning1/v47),
created after cases 48 and 95 respectively. Each contains four skills; evaluation
is pending. [Snapshot provenance](skills/reflection-output-budget-provenance.json).

## Historical 4K references at the matching 100-case cutoff

| Learning run | Retained library | Published updates | Validated no-change | Rejected reflections | Original-holdout accuracy |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | [v25](skills/qwen38-editor-trajectory-only-learning1/v25) | 25 | 42 | 33 | 78.500% |
| 2 | [v18](skills/qwen38-editor-trajectory-only-learning2/v18) | 18 | 38 | 44 | 85.125% |

The first run's 33 rejections all end at the 4,096-token output cap. The second
run has 28 such endings, 14 step-limit errors and two completed reflections
without a validated proposal. These counts cover **100 training cases per run**,
not the full 250-case trajectories. Rejected updates are distinct from validated
decisions to leave the library unchanged. Step records and rejection event/result
hashes match the original completed training audits.

Accuracy averages inference seeds 0 and 1 on the original 400 patients at 16K
diagnosis context; unfinished attempts count as incorrect. These are historical
training and evaluation controls, not newly rerun 4K trajectories.

## Fixed comparison

Only reflection `max_tokens` changes, **4,096 → 16,384**. Reflection context stays
64K, with `low` reasoning, 20 steps and 900 seconds. Diagnosis remains 16K
context / 4K output with thinking off; prompts, model revisions, feedback and
skill capacity stay fixed. Actual output can be shorter or context-clamped.

Each new 100-case library receives two-seed evaluation on the original 400
patients. Both old and new 100-case libraries also receive fresh two-seed
evaluations at 32K diagnosis context on the same separate 400-patient cohort:
**12 primary evaluations in total**. The separate cohort has been used before.
Report both learning repetitions, failed updates, unfinished diagnoses, accuracy
and cost; more successful updates alone are not an improvement criterion.

All per-case logs and intermediate libraries remain expanded in scratch.
Incomplete trajectories retain their committed state for continuation; no
partial run or unfinished seed pair will be presented as the completed study.
