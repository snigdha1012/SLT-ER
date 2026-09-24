# Independent repetitions of the feedback comparison

[Back to results](../README.md#feedback-comparison)

## Purpose and status

R01 is complete: two feedback conditions, 250 sequential training cases per
condition, and two-seed evaluations at 50/100/150/250 cases. R02 was launched
on 2026-09-23 from two independent empty libraries. It is a new learning
trajectory per condition, not another evaluation of R01 skills. R02 results
are pending; the main result tables currently show R01 only.

## R02 progress

Gold-feedback training is complete at 250 cases and passed the learning audit
and durable archive verification (33,969 verified files). It produced 47 skill
updates, 202 validated no-change decisions and one rejected reflection. Recorded
case-processing time totals 7,565.117 seconds, excluding serving startup and audits.
Correctness-only training is also complete at 250 cases and passed learning and
durable archive audits. It produced 91 updates, 148 validated no-change decisions
and 11 rejected reflections, with 7,483.082 seconds of recorded case processing.
The feedback-isolation check covered all 250 initial reflection messages and
all successful case/history tool responses. Both arms now enter holdout evaluation;
no R02 holdout evaluation is complete yet.

| Feedback | Training cases | Saved library | Seed 0 | Seed 1 | Mean accuracy |
| --- | ---: | --- | ---: | ---: | ---: |
| Gold diagnosis | 50 | v12 | Pending | Pending | Pending |
| Gold diagnosis | 100 | v21 | Pending | Pending | Pending |
| Gold diagnosis | 150 | v28 | Pending | Pending | Pending |
| Gold diagnosis | 250 | v47 | Pending | Pending | Pending |
| Correctness-only | 50 | v20 | Pending | Pending | Pending |
| Correctness-only | 100 | v40 | Pending | Pending | Pending |
| Correctness-only | 150 | v55 | Pending | Pending | Pending |
| Correctness-only | 250 | v91 | Pending | Pending | Pending |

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

## Interpretation

Compare R01 and R02 separately at each checkpoint before summarizing their
variation. Two completed trajectories per condition provide evidence about
learning-run variability; they do not establish broad robustness. Keeping the
training order fixed tests variability in generation and skill updates, not
sensitivity to case order. The two holdout seeds remain stochastic inference
runs on the same 400 patients, not independent learning repetitions or 800
independent patients.
