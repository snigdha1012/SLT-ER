# Confirmation on new patients

**Status: all 18 confirmation runs are complete and audited.**
See the [results, per-seed failures and paired comparisons](new-patient-confirmation.md).
The fixed plan includes a new empty baseline and all eight final 250-case
libraries, each evaluated with seeds 0 and 1. The three-A100 time gate passed
after all eight second-run correctness-only checkpoint evaluations were audited.
This is a follow-up to the [mechanism analysis](skill-mechanisms.md) and the
[three-A100 experiments](three-a100-followup-protocol.md). It does not replace
or resample their original 400-patient holdout.

## Why this test matters

The original holdout has been used repeatedly to compare checkpoints and inspect
errors. A new patient set can test whether the fixed final libraries'
advantages extend beyond those patients. This remains an internal MIMIC-CDM
test, not an external hospital or dataset validation.

The archive contains 2,383 distinct patients. Excluding every patient in the
saved 1,000-case training set and every original holdout patient leaves 983.
The new [frozen split](../splits/confirmation400-matchedmix-seed20260924.json)
selects 400 of those patients with seed `20260924`. It matches the original
holdout's cohort counts: 178 appendicitis, 81 cholecystitis, 46 diverticulitis,
and 95 pancreatitis. This avoids a change in class mixture when comparing
aggregate accuracy across the two test sets.

Selection uses index metadata only. First select one random admission per
eligible patient, including patients with admissions in different cohorts;
then sample within each cohort and shuffle the combined set. All admissions
of parent training and holdout patients are excluded. The training list and
its order are copied unchanged. There are 583 eligible patients left unselected.
The generator and synthetic tests check reproducibility, parent preservation,
repeat admissions, mixed-cohort patients, overlap, and insufficient eligibility.
No prediction or clinical explanation guides this selection.

## Freeze the comparisons before obtaining outcomes

Use the empty library and the library retained after **250 training cases**
for each available learning repetition:

| Editor and feedback | Repetitions |
| --- | --- |
| MoE + GT | Learning runs 1 and 2 |
| MoE + correctness only | Learning runs 1 and 2 |
| Qwen3.8 + GT | Learning runs 1 and 2, both completed |
| Qwen3.8 + correctness only | Learning runs 1 and 2, both completed |

Do not select the best checkpoint or revise a skill for this test. If a scheduled
trajectory does not reach 250 within the allocation, mark its cell unavailable;
do not substitute its best or latest shorter checkpoint. Identical library
hashes share an evaluation. The empty library gets a **new** baseline on these
400 patients; its old-holdout accuracy must not be reused.

Every cell uses the same pinned MoE diagnosing model, original 16K diagnosis
budget, prompts, tools, scoring, and frozen-library behavior. Run inference seeds
0 and 1 on all 400 saved patients. Each seed has the fixed 400-case denominator,
including failed or incomplete sessions. No gold labels enter model messages,
and no confirmation result is fed back into any learning trajectory.

Primary contrasts are GT versus correctness-only within each editor and
learning repetition, and each final library versus the empty baseline. Report
all available cells, both inference seeds, completion/failure counts, per-class
accuracy, and paired patient outcome changes. A patient-level uncertainty
analysis must keep the two inference seeds together when resampling patients;
it does not estimate variability over learning trajectories. Two repetitions
remain a small sample of learning variability. Confirming an advantage on new
patients does not make checkpoint-by-checkpoint improvement monotonic.

## Priority and execution

Run this extension after the currently scheduled original-holdout learning,
evaluations, and mechanism grid, if measured remaining time supports it. It is
not a reason to interrupt the active trajectory or reduce any model budget.
Use separate result directories and separate serving manifests. Deploy one
MoE replica per GPU, with four workers per endpoint, 32K server capacity and
the original 16K agent budget. Restart the server before every library/seed run.
The fixed condition order is empty, MoE GT learning runs 1/2, MoE correctness-only learning runs 1/2,
Qwen3.8 GT learning run 1, Qwen3.8 correctness-only learning run 1, Qwen3.8 GT
learning run 2, and Qwen3.8 correctness-only learning run 2. Skip unavailable or hash-identical cells as specified
above. Enumerate seeds 0 then 1 within each unique library and assign tasks
round-robin to GPUs 0/1/2; retain neutral runtime aliases and all failed runs.

Before execution, save the exact task list and budget decision. Require enough
remaining time for `1.25 × ceil(unique runs / 3) × (p90 + 120 seconds) + 2 hours`,
where `p90` is the 90th-percentile wall time of completed primary evaluations on
the original holdout. The two-hour reserve also respects the controller's
cutoff for beginning another evaluation. This rule uses timing and checkpoint
availability, never accuracy. If the complete available comparison does not
fit, defer the confirmation experiment. Audit each run against this new split, then also verify its
patient disjointness from the parent split. Publish the complete comparison;
label any unrun cells as pending or unavailable.

Recreate the saved selection from an authorized archive:

```bash
PYTHONPATH=src .venv-harness/bin/python scripts/evaluation/prepare_confirmation_split.py \
  "$CDM_ARCHIVE" \
  --parent splits/train1000-holdout400-seed42.json \
  --seed 20260924 \
  --output /tmp/confirmation400-recreated.json
cmp splits/confirmation400-matchedmix-seed20260924.json /tmp/confirmation400-recreated.json
```

The output path must be new. The command verifies the parent and resulting
splits against the archive before writing the manifest. Clinical records and
case-level prediction archives remain outside Git.

## Report paired effects without treating seeds as new patients

The [confirmation collector](../scripts/evaluation/collect_confirmation.py)
requires every available planned cell and both seeds, checks the frozen test
patients and model settings, and reads verified case archives without extraction.
It reports each library against the new empty baseline and GT versus
correctness-only within each editor/repetition. Its 5,000-resample percentile
intervals resample patients within each pathology stratum, keeping both seed
outcomes together and preserving the fixed class mixture. These are conditional
intervals for the evaluated libraries, not intervals over learning trajectories;
they are not adjusted for the multiple reported contrasts.

```bash
PYTHONPATH=src .venv-harness/bin/python -m scripts.evaluation.collect_confirmation \
  --plan /path/to/confirmation-program/plan.json \
  --durable-root /path/to/three-a100-confirmation-results \
  --output /path/to/new-confirmation-report.json
```

## Single-A100 scheduling amendment (2026-09-25)

Following the original node interruption, the replacement allocation has one
A100. Keep the same selected libraries, patient split, condition order, seeds,
32K server capacity, 16K agent context and four workers per endpoint. Run all
tasks serially on GPU 0, restarting the server before each library/seed run.
The task plan records the actual assignment; the collector verifies it.

Wait until continuation and its original-holdout evaluations finish. Use
completed evaluations from this replacement node to calculate p90 and require
`1.25 × unique runs × (p90 + 120 seconds) + 2 hours` of remaining allocation.
This replaces the three-GPU time projection above. If the complete available
comparison cannot fit, defer it rather than shorten cases or drop a seed.
No confirmation outcome guides training or selection of a checkpoint.

## Return to three GPUs (2026-09-27)

The replacement three-A100 allocation restores the original round-robin GPU
assignment and parallel time-gate formula above. First finish and audit the
second correctness-only continuation and its original-holdout evaluations.
Use this node's completed primary evaluation timings for p90. The frozen
patients, final-library selection, condition order and scientific budgets do
not change; no confirmation prediction has been run at this amendment.
