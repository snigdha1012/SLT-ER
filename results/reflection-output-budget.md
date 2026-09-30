# Reflection output budget: 4K versus 16K

**Both 100-case learning runs and all 12 primary holdout evaluations are complete
and audited, together with all four supplementary 50-case evaluations. Raising
reflection output from 4K to 16K sharply reduces rejected updates, but does not
consistently improve diagnosis. Both 50-case libraries score lower.**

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

## Completed training: both 100-case runs

| Learning run | Reflection output cap | Published updates | Validated no-change | Rejected reflections | Cumulative case time |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | Historical 4K | 25 | 42 | 33 | 175.38 min |
| 1 | New 16K | 47 | 52 | 1 | 253.75 min |
| 2 | Historical 4K | 18 | 38 | 44 | 313.71 min |
| 2 | New 16K | 49 | 49 | 2 | 247.74 min |

**Both repetitions publish more updates and reject fewer reflections with the
larger allowance. Cost changes in opposite directions:** cumulative case time
increases 44.7% in run 1 and decreases 21.0% in run 2. These times exclude model
startup and audit/copy work; they are not allocated GPU wall time. More published
updates are not evidence of improved holdout accuracy.

Run 1 has 56 reflection calls above 4,096 tokens, with a maximum of 14,313 and
none reaching 16,384. Its one rejected reflection ends with `max-tokens`, but
its final call outputs only one token. Run 2 has 57 calls above 4,096 and one
reaching 16,384; its two rejections are one step-limit error and one
`max-tokens` ending. Completed training diagnoses number 98/100 and 97/100,
versus 97/100 and 100/100 historically. These are training execution counts.

Feedback-isolation checks cover all 200 new reflections, including two
history-tool results in run 2. Expanded-copy verification covers **7,582 files
in run 1 and 8,203 in run 2**. [Audited per-case usage, outcomes and artifact
hashes](reflection-output-budget-training-results.json).

The first run retains [v26 at 50 cases](skills/qwen38-trajectory-only-output16k-learning1/v26)
and [v47 at 100 cases](skills/qwen38-trajectory-only-output16k-learning1/v47),
created after cases 48 and 95. Each contains four skills. The second run retains
[v23 at 50 cases](skills/qwen38-trajectory-only-output16k-learning2/v23) and
[v49 at 100 cases](skills/qwen38-trajectory-only-output16k-learning2/v49),
created after cases 50 and 96, with five and six skills respectively.
All 50- and 100-case evaluations are complete.

Earlier audited execution checks remain available:
[run 1, first 50](reflection-output-budget-first50-training.json),
[run 1, first 100](reflection-output-budget-first100-training.json), and
[run 2, first 50](reflection-output-budget-learning2-first50-training.json).

## Accuracy after 100 training cases

**More successful updates do not produce a consistent accuracy gain.** Run 1
improves slightly on both cohorts; run 2 declines on both. All four paired 95%
intervals include zero. This does not establish equivalence or prove harm.

| Learning run | Evaluation cohort / diagnosis context | 4K reflection output | 16K reflection output | Change (pp) | Paired 95% interval (pp) | Unfinished, 4K → 16K |
| ---: | --- | ---: | ---: | ---: | --- | --- |
| 1 | Original 400 / 16K | [78.500%](skills/qwen38-editor-trajectory-only-learning1/v25) | [79.625%](skills/qwen38-trajectory-only-output16k-learning1/v47) | +1.125 | -2.250 to +4.625 | 35 → 26 |
| 1 | Separate 400 / 32K | [78.125%](skills/qwen38-editor-trajectory-only-learning1/v25) | [78.875%](skills/qwen38-trajectory-only-output16k-learning1/v47) | +0.750 | -2.500 to +3.875 | 5 → 0 |
| 2 | Original 400 / 16K | [85.125%](skills/qwen38-editor-trajectory-only-learning2/v18) | [82.375%](skills/qwen38-trajectory-only-output16k-learning2/v49) | -2.750 | -5.875 to +0.375 | 0 → 4 |
| 2 | Separate 400 / 32K | [83.500%](skills/qwen38-editor-trajectory-only-learning2/v18) | [80.875%](skills/qwen38-trajectory-only-output16k-learning2/v49) | -2.625 | -5.625 to +0.375 | 0 → 3 |

*Each mean uses two inference seeds on the same 400 patients; unfinished counts
are out of 800 attempts per condition. The output cap in the column headers is
for reflection during training, not diagnosis. Original-cohort 4K results are
historical; both conditions receive fresh evaluations on the separate cohort.
Both cohorts have been used before and are reported separately.*

All 12 new evaluations passed artifact audits and aggregate verification.
Their 38 unfinished sessions are 30 `max-tokens` endings at 16K diagnosis
context and eight step-limit failures at 32K; all count as incorrect.
Patient-stratified bootstrap intervals use 5,000 resamples, keeping both
inference seeds together. They describe these frozen libraries, not variation
across new learning trajectories, and are not adjusted for multiple comparisons.

[Per-seed scores, failures, class counts and audit hashes](reflection-output-budget-results.json) ·
[All four paired contrasts and patient-level outcome transitions](reflection-output-budget-paired-results.json).

### Changes differ by disease

Net changes in correct answers with 16K rather than 4K reflection output,
summed across the two inference seeds:

| Learning run | Cohort | Appendicitis | Cholecystitis | Diverticulitis | Pancreatitis | Total |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Original | -4 | -16 | +10 | +19 | +9 |
| 1 | Separate | -8 | -29 | +15 | +28 | +6 |
| 2 | Original | -12 | +20 | -11 | -19 | -22 |
| 2 | Separate | -13 | +12 | -9 | -11 | -21 |

Run 1 gains pancreatitis and diverticulitis answers while losing cholecystitis
answers on both cohorts. Run 2 gains cholecystitis answers while losing answers
in the other three classes. These are outcome patterns; this experiment changes
an entire learning trajectory and does not isolate a particular skill as the cause.

## Supplementary: 50 training cases

Both larger-output libraries score lower at the earlier checkpoint. These
predeclared supplementary evaluations use the original 400 patients at 16K
diagnosis context; they do not replace the primary 100-case comparison.

| Learning run | Historical 4K output | New 16K output | Change (pp) | Paired 95% interval (pp) | Unfinished, 4K → 16K |
| ---: | ---: | ---: | ---: | --- | --- |
| 1 | [84.375%](skills/qwen38-editor-trajectory-only-learning1/v16) | [81.250%](skills/qwen38-trajectory-only-output16k-learning1/v26) | -3.125 | -6.000 to -0.250 | 3 → 28 |
| 2 | [83.625%](skills/qwen38-editor-trajectory-only-learning2/v15) | [80.125%](skills/qwen38-trajectory-only-output16k-learning2/v23) | -3.500 | -6.500 to -0.375 | 1 → 13 |

All four evaluations and both paired comparisons passed verification. The 41
unfinished attempts in the new evaluations all end with `max-tokens`; they
remain incorrect. Increased unfinished diagnoses accompany the accuracy decline,
so it should not be attributed solely to worse clinical instructions. The
intervals are conditional on these libraries and are not multiplicity-adjusted.

Taken together, the 50- and 100-case results provide no consistent evidence that
the larger reflection output allowance improves diagnosis. It greatly improves
update completion, but that is a separate outcome. This study does not determine
whether larger-output trajectories would recover with 250 training cases.

[Per-seed results and audits](reflection-output-budget-supplementary-results.json) ·
[Both paired comparisons](reflection-output-budget-supplementary-paired-results.json).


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
