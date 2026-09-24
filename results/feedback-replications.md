# Independent repetitions of the feedback comparison

[Back to results](../README.md#feedback-comparison)

## Completed experiment

**R01 and R02 are complete.** Each repetition trained two independent,
initially empty skill libraries through the same 250 cases: gold-diagnosis
feedback and correctness-only feedback. Each saved 50/100/150/250-case library
was evaluated on the same 400 holdout patients with inference seeds 0 and 1.
R02 ran on 2026-09-23–24 with training engine seed 2; R01 used seed 1.
These are two learning trajectories per condition, not additional inference
seeds for the same learned library.

All 16 R02 evaluations passed artifact and durable-archive verification.
The [final audit record](feedback-repeat-r02-audit.json) covers both 250-case
training runs, patient separation and order, empty starting libraries,
model/context/budget settings, unchanged evaluated skills, and all 6,400
holdout sessions. The [aggregate data](feedback-replications-data.json) contain
all 32 R01/R02 evaluations, per-class counts, failures, timing and audit hashes.
These repeated sessions do not represent 6,400 or 12,800 independent patients.

## R02 results

Click a mean or library to inspect the exact evaluated skills. Failed or
incomplete sessions remain in every 400-case denominator; no scored run was
retried or selected for its accuracy.

| Feedback | Training cases | Library | Seed 0 | Seed 1 | Mean accuracy |
| --- | ---: | --- | ---: | ---: | ---: |
| Gold diagnosis | 50 | [v12](skills/self-update-gold-r02/v12) | 344/400 (86.00%) | 347/400 (86.75%) | [86.375%](skills/self-update-gold-r02/v12) |
| Gold diagnosis | 100 | [v21](skills/self-update-gold-r02/v21) | 360/400 (90.00%) | 356/400 (89.00%) | [89.500%](skills/self-update-gold-r02/v21) |
| Gold diagnosis | 150 | [v28](skills/self-update-gold-r02/v28) | 359/400 (89.75%) | 358/400 (89.50%) | [89.625%](skills/self-update-gold-r02/v28) |
| Gold diagnosis | 250 | [v47](skills/self-update-gold-r02/v47) | 346/400 (86.50%) | 350/400 (87.50%) | [87.000%](skills/self-update-gold-r02/v47) |
| Correctness-only | 50 | [v20](skills/self-update-correctness-only-r02/v20) | 298/400 (74.50%) | 306/400 (76.50%) | [75.500%](skills/self-update-correctness-only-r02/v20) |
| Correctness-only | 100 | [v40](skills/self-update-correctness-only-r02/v40) | 315/400 (78.75%) | 309/400 (77.25%) | [78.000%](skills/self-update-correctness-only-r02/v40) |
| Correctness-only | 150 | [v55](skills/self-update-correctness-only-r02/v55) | 355/400 (88.75%) | 351/400 (87.75%) | [88.250%](skills/self-update-correctness-only-r02/v55) |
| Correctness-only | 250 | [v91](skills/self-update-correctness-only-r02/v91) | 330/400 (82.50%) | 343/400 (85.75%) | [84.125%](skills/self-update-correctness-only-r02/v91) |

## Comparison across learning trajectories

![Two independent learning trajectories for each feedback condition.](../figures/feedback-repetitions.png)

Points are two-inference-seed means, not confidence intervals. See the
[SVG](../figures/feedback-repetitions.svg), [plot script](../scripts/evaluation/plot_feedback_repetitions.py)
and [checkpoint records](skills/checkpoints.json).

| Training cases | R01 GT | R02 GT | R01 correctness-only | R02 correctness-only |
| ---: | ---: | ---: | ---: | ---: |
| 50 | [83.750%](skills/self-update-gold/v19) | [86.375%](skills/self-update-gold-r02/v12) | [85.625%](skills/self-update-correctness-only/v22) | [75.500%](skills/self-update-correctness-only-r02/v20) |
| 100 | [85.875%](skills/self-update-gold/v35) | [89.500%](skills/self-update-gold-r02/v21) | [86.375%](skills/self-update-correctness-only/v35) | [78.000%](skills/self-update-correctness-only-r02/v40) |
| 150 | [91.500%](skills/self-update-gold/v44) | [89.625%](skills/self-update-gold-r02/v28) | [81.500%](skills/self-update-correctness-only/v48) | [88.250%](skills/self-update-correctness-only-r02/v55) |
| 250 | [91.625%](skills/self-update-gold/v67) | [87.000%](skills/self-update-gold-r02/v47) | [79.125%](skills/self-update-correctness-only/v85) | [84.125%](skills/self-update-correctness-only-r02/v91) |

GT exceeds correctness-only at 150 and 250 cases in both repetitions. The gap
is smaller in R02: at 150 cases it is 1.375 points instead of 10.000, and at
250 it is 2.875 instead of 12.500. At 50 and 100 cases, the ranking reverses
between repetitions: correctness-only is higher in R01, while GT is higher
in R02. Two trajectories therefore support a repeated late-checkpoint
advantage for GT, but not a stable advantage size or universal ranking.

Learning-curve shapes also vary. From 100 to 250 cases, R01 GT rises by 5.750
points and R02 GT falls by 2.500; R01 correctness-only falls by 7.250 and R02
rises by 6.125. Neither R02 condition improves monotonically across all four
checkpoints. The 150-case means exceed the 250-case means in both R02 arms.

## Where the changes occur

The pancreatitis pattern from R01 does not repeat. With GT, R01 correct counts
rise from 57/59 at 100 cases to 85/81 at 250, while R02 falls from 84/83 to
66/68 (95 patients per seed). That is +50 net pancreatitis answers across the
two R01 seeds versus −33 in R02; total correct-answer changes are +46 and −20.
Other diagnoses partly offset these changes. This is descriptive evidence,
not proof that a particular skill caused the difference.

Cells below show **seed 0 / seed 1 correct counts**; class sizes are fixed.

| Repetition / feedback | Training cases | Appendicitis (178) | Cholecystitis (81) | Diverticulitis (46) | Pancreatitis (95) |
| --- | ---: | ---: | ---: | ---: | ---: |
| R01 GT | 100 | 169 / 168 | 77 / 77 | 40 / 40 | 57 / 59 |
| R01 GT | 250 | 167 / 167 | 73 / 75 | 43 / 42 | 85 / 81 |
| R01 correctness-only | 100 | 170 / 167 | 57 / 56 | 33 / 36 | 85 / 87 |
| R01 correctness-only | 250 | 145 / 148 | 62 / 62 | 39 / 36 | 72 / 69 |
| R02 GT | 100 | 173 / 173 | 68 / 64 | 35 / 36 | 84 / 83 |
| R02 GT | 250 | 172 / 173 | 73 / 76 | 35 / 33 | 66 / 68 |
| R02 correctness-only | 100 | 176 / 174 | 77 / 75 | 22 / 21 | 40 / 39 |
| R02 correctness-only | 250 | 153 / 162 | 79 / 77 | 35 / 36 | 63 / 68 |

## Training, failures and audit scope

R02 GT published 47 updates, retained 202 validated no-change decisions and
rejected one reflection. Correctness-only published 91 updates, retained 148
validated no-change decisions and rejected 11 reflections. Recorded sequential
case-processing times were 7,565.117 and 7,483.082 seconds respectively,
excluding server startup and audits. All 140 skill versions, including both
empty v0 libraries, remain in local storage and passed hash/capacity checks.
The eight evaluated libraries are published unchanged.

The correctness-only feedback-isolation check covered 250 initial reflection
messages, 1,339 successful case-read responses and 44 history responses. It
found no explicit gold-label feedback in those agent-visible channels.
Diagnosis observations may naturally name diseases; that is distinct from
exposing the dataset's answer field. Learning audits verified 33,969 GT and
35,606 correctness-only files before durable archive checks.

| R02 feedback | Training cases | Failed/incomplete seed 0 | Failed/incomplete seed 1 |
| --- | ---: | ---: | ---: |
| GT | 50 | 0 | 0 |
| GT | 100 | 0 | 1 |
| GT | 150 | 0 | 0 |
| GT | 250 | 0 | 0 |
| Correctness-only | 50 | 3 | 5 |
| Correctness-only | 100 | 3 | 6 |
| Correctness-only | 150 | 0 | 0 |
| Correctness-only | 250 | 26 | 12 |

The only GT failure was one transport error at 100 cases, seed 1.
Correctness-only had 3/5 step-budget failures at 50 cases, 3/6 at 100 cases,
and no failures at 150. At 250, seed 0 had 25 token-limit terminations and
one step-budget failure; seed 1 had 12 token-limit terminations. All count as
incorrect. Passing an artifact audit does not mean every agent session
succeeded or every generated clinical rule is valid.

## Run naming and provenance

Run directories live under the local `runs/` storage, not in the Git clone.
Keep the original R01 names because its audit records refer to those paths.

| Replicate | Feedback | Training engine seed | Run directory |
| --- | --- | ---: | --- |
| R01 | Gold diagnosis | 1 | `moe-self-64k-seed1` |
| R01 | Correctness-only | 1 | `moe-score-only-seed1` |
| R02 | Gold diagnosis | 2 | `moe-feedback-gold-r02-trainseed2-ctx64k` |
| R02 | Correctness-only | 2 | `moe-feedback-correctness-only-r02-trainseed2-ctx64k` |

For R02, `r02` identifies the independent training repetition, `trainseed2`
identifies its serving-engine seed, and `ctx64k` identifies reflection context.
Within each run, evaluations use `evaluations/after-0050-seed0`,
`after-0050-seed1`, and the analogous `0100`, `0150`, and `0250` directories.
Those suffix seeds are evaluation seeds, not training seeds. Skill version
numbers are local to each run and must never be compared by number alone.

## Fixed protocol

The [recorded protocol](feedback-repeat-r02-protocol.json) was saved before the
new training started. Both conditions use the same original MoE for diagnosis
and reflection, the same ordered first 250 training patients, and the same 400
holdout patients as R01. Diagnosis remains 16K; reflection is 64K from case one.
Output, step, time and skill-capacity limits are unchanged. No R01 skills,
conversations or holdout error analyses are supplied to R02.

Only the training engine seed changes to 2. Each arm starts a fresh seed-2
service before case 1 and again before case 101, preserving R01's restart
boundary. The two conditions run sequentially on one A100 40GB. Training is
completed before evaluating the saved libraries; holdout evaluation never
updates them. Both inference seeds 0 and 1 evaluate each frozen checkpoint.

All four checkpoints are fixed in advance for R02. Evaluation scheduling is
100, 250, 50, 150 for both conditions; it does not depend on observed accuracy.
Runtime artifacts are mirrored from node-local storage to scratch. If the
allocation ends before all evaluations finish, preserve the audited work and
continue the remaining stages without restarting completed training. Do not
reduce context, budgets or the 400-case denominator to fit the allocation.

## Evaluation deployment amendment (2026-09-24)

The first formal evaluation (gold, 100 training cases, seed 0) used one worker
and server `max_num_seqs=1`. At its audited, archived boundary, we tested
throughput on the first 24 **training** cases, using frozen R02 gold v21 and
no reflection. Each configuration started a fresh seed-0 server. Neither
holdout cases nor diagnosis accuracy were used to select the configuration.

| Concurrent cases | CUDA graph capture sizes | 24-case wall time | Speedup vs single |
| ---: | --- | ---: | ---: |
| 1 | 1 | 182.657 s | 1.00× |
| 2 | 1 | 216.989 s | 0.84× |
| 4 | 1 | 153.790 s | 1.19× |
| 2 | 1, 2 | 99.373 s | 1.84× |
| **4** | **1, 2, 4** | **63.601 s** | **2.87×** |

All five pilots completed 24/24 sessions and passed artifact and durable-copy
audits. The selected configuration had no out-of-memory error. Times include
runner startup, data validation and case execution, but exclude model-server
startup and artifact audits. This small throughput test is not a claim that
all 400-case evaluations will achieve the same speedup.

The following 15 formal evaluations used four workers, `max_num_seqs=4`, and CUDA
graph capture sizes `[1,2,4]`. Model/revision, thinking, 16K diagnosis context,
output/step/time budgets, skills, patients and evaluation seeds are unchanged;
a fresh server started for each evaluation. Training was already complete and
is unaffected. Batching can change stochastic outputs, so R02 is not identical
to R01 in evaluation deployment. The initial single-worker result is retained,
not rerun or selected by score. Actual settings are recorded per run.

The [original protocol](feedback-repeat-r02-protocol.json) remains unchanged;
the [deployment amendment and pilot audit hashes](feedback-repeat-r02-deployment.json)
record this later throughput-based decision.

## Interpretation

There are only two learning trajectories per condition, with fixed patient
order. This tests generation and skill-update variability, not sensitivity to
case order. The two inference seeds use the same 400 patients; they are not
independent training replications or 800 independent patients. Repeated use of
these holdouts also limits claims about the best checkpoint.

R02's later evaluations changed batching as documented above, so differences
between repetitions cannot be attributed exclusively to the training seed.
Model weights, prompts and clinical budgets stayed fixed. Holdout errors
were never used to revise the frozen skill libraries. The evidence supports
reporting both trajectories, not replacing R01 with whichever result is better.
