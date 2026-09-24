# Independent repetitions of the feedback comparison

[Back to results](../README.md#feedback-comparison)

## Purpose and status

R01 is complete: two feedback conditions, 250 sequential training cases per
condition, and two-seed evaluations at 50/100/150/250 cases. R02 was launched
on 2026-09-23 from two independent empty libraries. It is a new learning
trajectory per condition, not another evaluation of R01 skills. R02 evaluation
is in progress; the main result tables currently show R01 only.

## R02 progress

Gold-feedback training is complete at 250 cases and passed the learning audit
and durable archive verification (33,969 verified files). It produced 47 skill
updates, 202 validated no-change decisions and one rejected reflection. Recorded
case-processing time totals 7,565.117 seconds, excluding serving startup and audits.
Correctness-only training is also complete at 250 cases and passed learning and
durable archive audits. It produced 91 updates, 148 validated no-change decisions
and 11 rejected reflections, with 7,483.082 seconds of recorded case processing.
The feedback-isolation check covered all 250 initial reflection messages and
all successful case/history tool responses. Eight of the 16 R02 holdout evaluations have passed artifact and durable-copy
audits: the 100- and 250-case libraries from both conditions, each with inference
seeds 0 and 1. The 50- and 150-case evaluations remain pending. Failed or
incomplete sessions count as incorrect in every 400-case denominator.

At 100 cases, GT seed 1 had one transport failure; correctness-only seeds 0/1
had three/six step-budget failures. Both GT 250-case evaluations completed all
400 sessions. Correctness-only at 250 cases had 25 token-limit terminations and
one step-budget failure in seed 0, and 12 token-limit terminations in seed 1.
These were retained, not retried or excluded.

| Feedback | Training cases | Saved library | Seed 0 | Seed 1 | Mean accuracy |
| --- | ---: | --- | ---: | ---: | ---: |
| Gold diagnosis | 50 | v12 | Pending | Pending | Pending |
| Gold diagnosis | 100 | [v21](skills/self-update-gold-r02/v21) | 90.00% | 89.00% | [89.500%](skills/self-update-gold-r02/v21) |
| Gold diagnosis | 150 | v28 | Pending | Pending | Pending |
| Gold diagnosis | 250 | [v47](skills/self-update-gold-r02/v47) | 86.50% | 87.50% | [87.000%](skills/self-update-gold-r02/v47) |
| Correctness-only | 50 | v20 | Pending | Pending | Pending |
| Correctness-only | 100 | [v40](skills/self-update-correctness-only-r02/v40) | 78.75% | 77.25% | [78.000%](skills/self-update-correctness-only-r02/v40) |
| Correctness-only | 150 | v55 | Pending | Pending | Pending |
| Correctness-only | 250 | [v91](skills/self-update-correctness-only-r02/v91) | 82.50% | 85.75% | [84.125%](skills/self-update-correctness-only-r02/v91) |

The completed checkpoints already show variation between learning trajectories:

| Training cases | R01 GT | R02 GT | R01 correctness-only | R02 correctness-only |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 85.875% | 89.500% | 86.375% | 78.000% |
| 250 | 91.625% | 87.000% | 79.125% | 84.125% |

GT exceeds correctness-only at 250 cases in both repetitions, but the gap is
12.500 percentage points in R01 and 2.875 in R02. From 100 to 250 cases, the GT
mean rises in R01 and falls in R02; correctness-only moves in the opposite
direction in each run. Do not infer a stable learning-curve shape from either
trajectory alone. The remaining checkpoints are still pending, and the
evaluation deployment amendment below limits a deployment-identical comparison.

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

The remaining formal evaluations use four workers, `max_num_seqs=4`, and CUDA
graph capture sizes `[1,2,4]`. Model/revision, thinking, 16K diagnosis context,
output/step/time budgets, skills, patients and evaluation seeds are unchanged;
a fresh server starts for each evaluation. Training was already complete and
is unaffected. Batching can change stochastic outputs, so R02 is not identical
to R01 in evaluation deployment. The initial single-worker result is retained,
not rerun or selected by score. Actual settings are recorded per run.

The [original protocol](feedback-repeat-r02-protocol.json) remains unchanged;
the [deployment amendment and pilot audit hashes](feedback-repeat-r02-deployment.json)
record this later throughput-based decision.

## Interpretation

Compare R01 and R02 separately at each checkpoint before summarizing their
variation. Two completed trajectories per condition provide evidence about
learning-run variability; they do not establish broad robustness. Keeping the
training order fixed tests variability in generation and skill updates, not
sensitivity to case order. The two holdout seeds remain stochastic inference
runs on the same 400 patients, not independent learning repetitions or 800
independent patients.
