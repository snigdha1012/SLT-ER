# Confirmation on new patients

**Status: split and plan frozen; no confirmation predictions have been run.**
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
| MoE + GT | R01 and R02 |
| MoE + correctness only | R01 and R02 |
| Qwen3.8 + GT | Existing R01; scheduled R02 if completed |
| Qwen3.8 + correctness only | Scheduled R01 and R02 if completed |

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
Use separate result directories and separate serving manifests. Fix the
concurrency and engine seeds before scored execution, record all restarts, and
retain failed runs. Audit each run against this new split, then also verify its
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
