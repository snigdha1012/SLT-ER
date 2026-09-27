# Qwen3.8-27B-FP8 skill updates: feedback comparison

[Main results](../README.md#stronger-model-for-skill-updates) · [Recorded counts and audit hashes](qwen38-feedback.json)

Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses every patient; Qwen3.8-27B-FP8
updates its skills. The correctness-only trajectory starts empty, uses training
seed 1 and the same ordered first 250 patients. Diagnosis has 16K context;
reflection has 64K from case one, 4,096 output tokens per call, 20 steps and
900 seconds. The library allows 12 skills / 32,000 bytes. These budgets were
kept fixed throughout training.

## Correctness-only: first learning run

| Training cases | Frozen library | Seed 0 | Seed 1 | Mean accuracy |
| ---: | --- | ---: | ---: | ---: |
| 50 | [v18](skills/qwen38-editor-correctness-only/v18) | 350/400 (87.50%) | 346/400 (86.50%) | **87.000%** |
| 100 | [v19](skills/qwen38-editor-correctness-only/v19) | 351/400 (87.75%) | 349/400 (87.25%) | **87.500%** |
| 150 | [v20](skills/qwen38-editor-correctness-only/v20) | 352/400 (88.00%) | 350/400 (87.50%) | **87.750%** |
| 250 | [v26](skills/qwen38-editor-correctness-only/v26) | 347/400 (86.75%) | 350/400 (87.50%) | **87.125%** |

**Accuracy stays between 87.000% and 87.750% across these four checkpoints.**
The 250-case result is 6.375 percentage points above the 80.750% empty-library
reference. This one trajectory does not show the large later regressions seen
in the two correctness-only self-update runs; it does not establish that the
stronger updater is consistently more stable. The second learning run below tests this pattern.

Training produced **26 accepted updates, 153 validated no-change decisions and
71 rejected reflections**. Cumulative case processing took **8.84 hours**,
including diagnosis and reflection but excluding server startup and evaluation.
The four libraries contain only 1, 1, 2 and 2 skills respectively; the model
mostly revises a large abdominal-workup guide, then adds a submission guide.
Skill count alone therefore does not measure how much instruction is retained.

## Correctness-only: second learning run

The second empty-library trajectory uses training seed 2 and the same ordered
250 patients and budgets. It resumed across node interruptions; this is one
continued trajectory, not an additional independent repetition. All eight
checkpoint evaluations are complete and audited. [Counts and provenance](qwen38-correctness-only-run2.json).

| Training cases | Frozen library | Seed 0 | Seed 1 | Mean accuracy | Unfinished sessions, seed 0 / 1 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 50 | [v17](skills/qwen38-editor-correctness-only-run2/v17) | 354/400 (88.50%) | 352/400 (88.00%) | **88.250%** | 0 / 0 |
| 100 | [v31](skills/qwen38-editor-correctness-only-run2/v31) | 330/400 (82.50%) | 327/400 (81.75%) | **82.125%** | 5 / 6 |
| 150 | [v39](skills/qwen38-editor-correctness-only-run2/v39) | 352/400 (88.00%) | 351/400 (87.75%) | **87.875%** | 3 / 1 |
| 250 | [v55](skills/qwen38-editor-correctness-only-run2/v55) | 363/400 (90.75%) | 361/400 (90.25%) | **90.500%** | 1 / 2 |

*All 18 unfinished sessions across the eight evaluations end with `max-tokens`
and count as incorrect. The 50-case evaluations finish all 800 sessions; the
100-case pair has 11 unfinished, the 150-case pair four, and the 250-case pair
three. Two inference seeds repeat the same patients, not 800 independent patients.*

**The first run's nearly flat curve does not reproduce.** Accuracy falls
88.250%→82.125% from 50 to 100 cases, then recovers to 90.500% at 250.
Pancreatitis correct answers fall from 83/84 to 63/58 across the two seeds
(95 patients per seed): 46 fewer correct answers, against 49 fewer overall.
The 11 unfinished sessions alone cannot account for that net decline. This
class breakdown locates the regression; it does not isolate a particular skill
edit or rule out other effects of context limits.

One concrete candidate is a new instruction to abandon a tool after a name error.
Recognized lab-tool results fall from 400/400 sessions per seed at 50 cases to
231/215 at 100, then recover to 397/400 after full tool names are added.
A [controlled sentence-deletion probe](tool-recovery-protocol.md#results-at-16k)
restores recognized lab results from 424 to 793 of 800 sessions. But unfinished
sessions rise from 11 to 36, and accuracy changes only 82.500%→83.375%; the paired
interval includes zero. The [32K follow-up](tool-recovery-protocol.md#results-context-and-deletion-together)
then finds 82.375% intact versus 87.000% after deletion, with unfinished sessions
at 0 and 1. More context alone leaves intact-library accuracy nearly unchanged.

At 250 cases, correctness-only exceeds GT by 0.375 points in Learning run 1
(87.125% versus 86.750%) and 2.750 in Learning run 2 (90.500% versus 87.750%).
In the two self-update repetitions, GT is higher at that checkpoint. This is a
candidate interaction between updater and feedback, based on only two learning
trajectories per condition and repeatedly used holdouts. The
[completed new-patient confirmation](new-patient-confirmation.md) tests the fixed
final libraries without selecting their best checkpoints. Its Qwen3.8 GT means
are 86.750% and 85.875%, versus 84.625% and 85.625% for correctness-only. The
original holdout's correctness-only advantage does not reproduce; both paired
GT-minus-correctness-only intervals include zero.

Training retains 55 accepted updates, 153 validated no-change decisions and
42 rejected reflections: 41 `max-tokens` endings and one initialization error.
Recorded case-processing times sum to 15.18 hours across the changing deployments;
this is not uninterrupted wall time or a single-deployment throughput benchmark.
The final four-skill library was created at case 242. The training audit covers
250 cases and 500 distinct recorded solve/reflection sessions. The gold-withholding
audit checks 249 initial reflection messages, 1,519 case-read results and one
history result; case 111 never initialized its reflection. No explicit gold
diagnosis is exposed by these recorded feedback interfaces.

## GT at 250 cases: second inference seed completed

The unchanged [GT v58 library](skills/qwen38-editor/v58), created at case 243,
now has both evaluations: **354/400 (88.50%)** for seed 0 and **340/400 (85.00%)**
for seed 1, giving **86.750%**. The correctness-only 250-case mean is **87.125%**,
a difference of **0.375 points** in this pair of learning trajectories.
The stronger updater's earlier GT result was 90.250% at 100 cases; more training
did not preserve that measured accuracy.

These are exploratory comparisons. GT training was transferred after case 114;
its seed-0 evaluation used three A6000 replicas. The new seed-1 evaluation used
one A100 replica with four concurrent cases. Correctness-only evaluations also
used one A100 replica per seed with four concurrent cases. The diagnosis agent
still enforced 16K even though evaluation servers were provisioned for 32K.
Hardware, batching and the transferred training RNG stream differ; see
[GT provenance](stronger-editor.md) and the [fixed follow-up protocol](three-a100-followup-protocol.md).

## GT: second learning run

A fresh empty-library trajectory with training seed 2 uses the same ordered
250 cases and budgets. Both inference seeds are complete at every checkpoint.

| Training cases | Frozen library | Seed 0 | Seed 1 | Mean accuracy | Unfinished sessions, seed 0 / 1 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 50 | [v13](skills/qwen38-editor-gold-run2/v13) | 320/400 (80.00%) | 323/400 (80.75%) | **80.375%** | 3 / 2 |
| 100 | [v29](skills/qwen38-editor-gold-run2/v29) | 306/400 (76.50%) | 316/400 (79.00%) | **77.750%** | 59 / 50 |
| 150 | [v35](skills/qwen38-editor-gold-run2/v35) | 327/400 (81.75%) | 330/400 (82.50%) | **82.125%** | 28 / 37 |
| 250 | [v57](skills/qwen38-editor-gold-run2/v57) | 349/400 (87.25%) | 353/400 (88.25%) | **87.750%** | 7 / 7 |

*Table note: “Unfinished” includes all errors and incomplete sessions, which remain
incorrect in the 400-case denominator per seed. At 100 cases, 103 of the 109
unfinished sessions end with `max-tokens`; six exceed the step limit. In those
103 sessions, every call outputs at most 93 tokens, and 93 final calls output
only one token. `max-tokens` therefore does not mean these answers generated
4,096 tokens.*

**The first run's 100-case advantage does not reproduce:** GT scores 90.250%
in Learning run 1 but 77.750% in Learning run 2. At 250 cases their means are
closer, 86.750% and 87.750%. A stronger updater can still create an unreliable
intermediate library.

At 100 cases, 109 of 800 sessions fail to finish: **103 end with `max-tokens`
and six exceed the step limit**. All remain incorrect in the reported accuracy.
The observed short endings are consistent with the adapter's context-dependent
output clamp: `min(configured_max_tokens, max(1, context_window - estimated_context_tokens - 4096))`.
The final calls have 11,218–14,418 input tokens (median 12,348); the nominal
agent context is 16,384. HTTP request-level effective output limits were not
retained, so their exact values cannot be recovered from these logs. Simply
raising the configured 4,096 output cap would not remove a small remaining
context allowance.
It also does not establish that all remaining clinical instructions are useful.
The predeclared context × procedural-skill experiment probes execution budget
on a different frozen library; it cannot by itself explain this new GT library.
The completed [fresh 16K/32K comparison of this exact v29 library](qwen38-diagnosis-context.md)
raises mean accuracy **75.500%→85.625%**, with unfinished sessions **119→21 of 800**
and `max-tokens` endings **114→0**. The output cap remains 4,096; no skills
change. This supports an execution-budget contribution to the low score.
The follow-up has its own fresh 16K controls and does not replace the original
77.750% result above.

Training produces 57 accepted updates, 158 validated no-change decisions and
35 rejected reflections in 7.24 hours of cumulative case processing. All eight
400-case evaluations passed the same isolation and artifact checks; all 16,000
audited case-file hashes were rechecked against expanded logs. Restoring the
training archive reproduced 21,968 audited artifact hashes. Counts, failure
categories and provenance are in the [aggregate record](qwen38-feedback.json).

## Verification and continuation

All eight correctness-only evaluations and the added GT seed passed artifact
audits: 400 unique sessions per run, zero train/holdout patient overlap,
unchanged frozen skills and no unexpected exposed tool catalogs. This update
also rechecked all **18,000 audited case-file hashes** against the expanded logs.
Failed or incomplete sessions remain in each 400-case denominator; the
[aggregate record](qwen38-feedback.json) includes class counts and statuses.

The 250-case correctness-only training audit covers 500 distinct solve/reflection
sessions. A full archive restoration matched 11,581 audited artifact hashes.
The gold-withholding audit checked 250 initial reflection messages, 1,588
`read_case` results and one history result. Correctness-only still reveals whether
the submitted diagnosis is correct; it withholds the explicit gold label, not
all diagnostic supervision. These checks verify the recorded information boundary,
not the medical validity of the learned rules.

After this trajectory and its evaluations finished, the time gate estimated
28.1 hours for a second GT/correctness-only pair and its evaluations, with
35.0 hours remaining at that decision. The gate uses elapsed time, not holdout
scores. **Both second learning runs and all their scheduled original-holdout evaluations
are complete at 250 cases.** Each started empty with training seed 2 and used
the same ordered patients. Recovery details below preserve the interrupted
correctness-only trajectory's provenance.

## Node interruption and recovery (2026-09-25)

The three-A100 job ended at 09:23 CDT with scheduler status `FAILED`, signal 15.
Its local temporary storage is unavailable from the replacement node. The
correctness-only second trajectory retains **69 committed cases and v23** in
93 verified archives. Restoring that prefix passed the full partial-run audit
and the gold-withholding audit: 69 initial feedback messages, 349 case reads
and one history result. A summary was reconstructed from the original scored
predictions and committed step records; no case was replayed or relabeled.

The replacement allocation has one A100 40GB. Outstanding frozen-library
evaluations can run serially while the training continuation is prepared. The
remaining training must preserve case order, original skills and budgets; its
changed deployment and restarted random-number stream are recorded separately.
The restored prefix is not a new learning repetition. New-patient confirmation
remains pending. Expanded logs are retained and are being copied with checksum verification to
scratch; archives serve as additional backups.

## Three-A100 continuation (2026-09-27)

The single-A100 allocation was cancelled at 09:35 CDT. Its continuation retains
**191 committed cases and v42**; the restored prefix passed the training-artifact
and gold-withholding audits. The unfinished case 192 had no recoverable phase
artifacts, so execution resumes from the last committed boundary. This remains
the same learning trajectory, not a new repetition.

Training completed at 250 cases on the replacement node: one A100 served diagnosis
at 16K, and two A100s served the updater at 64K with tensor parallelism. Both services
passed resource checks before restarting with training seed 2. Model revisions,
feedback, case order and agent budgets are unchanged; the deployment change and
random-stream restart are recorded. All eight fixed-checkpoint evaluations
subsequently passed their audits, using three independent diagnosis replicas. The time gate passed and the
[new-patient confirmation](new-patient-confirmation.md) is complete: all 18 runs
passed audits and their expanded records are retained on scratch.

Expanded steps and skill versions remain browsable on scratch, alongside backup
archives. See the [recovery protocol](three-a100-followup-protocol.md#three-a100-recovery-and-remaining-priorities-2026-09-27).
