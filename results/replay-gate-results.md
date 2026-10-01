# Does checking updates on earlier patients prevent regression?

**Not in this first trajectory.** A training-only replay gate rejects 47 proposed
updates, but holdout accuracy still falls from **83.000% at 100 training cases to
81.500% at 250**. The gate adds 4,144 diagnosis sessions. This establishes a
working, audited setting—not evidence that the extra check improves learning.

## Setting and results

Both diagnosis and reflection use **Qwen3-30B-A3B-Instruct-2507-FP8**. Reflection
receives correctness-only feedback. Before publishing a changed library, the gate
tests it and its parent twice each on up to eight strictly earlier training
patients. Ties pass; a lower correct count rejects the update. The reflector does
not receive replay scores or gold labels. Holdouts never select updates.
See the fixed [protocol and commands](replay-gate-protocol.md).

| Training cases | Retained library | Seed 0 | Seed 1 | Mean accuracy | Unfinished, seeds 0 / 1 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 100 | [v33, created after case 93](skills/self-update-correctness-only-replay/v33) | 83.250% | 82.750% | **83.000%** | 12 / 9 |
| 250 | [v84, created after case 250](skills/self-update-correctness-only-replay/v84) | 82.000% | 81.000% | **81.500%** | 2 / 1 |

Each evaluation uses the same 400 held-out patients. Unfinished sessions count
as incorrect: 23 exhaust the step budget and one ends with `max-tokens` (250,
seed 1). Two inference seeds are repeated measurements on the same patients,
not 800 independent patients. No 50- or 150-case evaluation was run.

The decline is not explained by more unfinished sessions: those fall from 21 to
3 across the two seeds. The disease-level changes go in opposite directions:

| True diagnosis | Patients per seed | Correct at 100, seeds 0 / 1 | Correct at 250, seeds 0 / 1 | Change in correct answers across both seeds |
| --- | ---: | ---: | ---: | ---: |
| Appendicitis | 178 | 162 / 162 | 176 / 172 | +24 |
| Cholecystitis | 81 | 64 / 64 | 65 / 65 | +2 |
| Diverticulitis | 46 | 43 / 44 | 35 / 34 | −18 |
| Pancreatitis | 95 | 64 / 61 | 52 / 53 | −20 |
| **All diagnoses** | **400** | **333 / 331** | **328 / 324** | **−12** |

These are outcome changes between whole libraries; no individual skill has been
isolated as their cause in this experiment.

## What the gate accepted, and what it cost

Of 250 reflections, 108 submit unchanged libraries and skip replay; 11 fail
before replay. The remaining **131 changed candidates** receive replay tests:
40 improve the buffer score, 44 tie and pass, and 47 score lower and are rejected.
The run publishes 84 nonempty versions. Passing this small adaptive buffer does
not demonstrate improvement on unseen patients.

The repeated calls expose sampling variability: the parent's two answers disagree
on correctness for **123/1,036** replayed patient-pairs, and the candidate's for
**125/1,036**. For **51/131 candidates**, using only the first sample versus only
the second would produce different accept/reject decisions. The actual gate uses
both; this diagnostic is not a count of proven incorrect decisions.

| Recorded resource | Solve + reflection | Additional replay |
| --- | ---: | ---: |
| Sessions | 500 | 4,144 |
| Input + output tokens | 46,113,132 | 191,612,069 |
| Sum of session durations | 7,482.720 seconds | 30,014.036 seconds |

Replay adds **4.16 times** the solve/reflection token volume, making the combined
volume **5.16 times** that subtotal. These are recorded tokens, not uncached
tokens or measured GPU cost. Session durations sum concurrent work and are not
elapsed wall time. No interrupted replay sessions with saved results were found.

## Historical comparison and limits

| Training cases | Original correctness-only learning run 1 | Original learning run 2 | This replay-gated run |
| ---: | ---: | ---: | ---: |
| 100 | 86.375% | 78.000% | 83.000% |
| 250 | 79.125% | 84.125% | 81.500% |

The new results fall between the two existing trajectories at both checkpoints.
This run starts empty with training engine seed 3; the historical runs use seeds
1 and 2. There is no matched ungated seed-3 trajectory, and replay adds training
label checks and compute. Thus this comparison cannot isolate a gate effect.
The recorded empty-library mean is 80.750%; the differences of +2.250 and +0.750
percentage points are descriptive, not evidence of a reliable improvement.
See the [original comparison](feedback-replications.md).

**Practical conclusion:** this small replay buffer with ties accepted is expensive
and does not by itself solve the regression problem. The results do not establish
that all training replay is ineffective, nor justify treating buffer acceptance
as a guarantee that a skill is useful.

## Reproduction and artifact checks

- Runtime source: `df872c84b9efc0e515a760afa7b27082841ab90b`; exact model revision,
  settings, split, GPU allocation and resume commands are in the
  [protocol](replay-gate-protocol.md). The gate is optional and configured by
  [its own TOML file](../configs/update-gate-replay.toml).
- [Machine-readable results](replay-gate-results.json) preserve aggregate scores,
  costs, failure statuses and SHA-256 provenance for the training and evaluation
  manifests/audits. The training cost/decision report is reproducible with
  [`report_replay_gate.py`](../scripts/evaluation/report_replay_gate.py).
- The training audit verifies all 250 steps and replay decisions. A supplementary
  uniqueness check verifies 4,644 distinct solve/reflection/replay session IDs.
  Each of the four evaluation audits verifies 400 cases, 400 unique sessions,
  zero training–holdout patient overlap, no skill changes and no unexpected tool
  catalogs. Rejected calls to nonexistent tools remain recorded as failures;
  they do not extend the allowed tool catalog.
- Expanded records remain under
  `/scratch/11164/jiaweixu98/skillLearningLoop/runs/correct_only_replay_01/`,
  including `steps/0000` through `steps/0249`, replay sessions and all skill
  versions. Evaluations are siblings named
  `correct_only_replay_01_after{100,250}_seed{0,1}`. The workspace's `runs/`
  entry provides access to these durable records. Selected published snapshots
  preserve exact generated bytes; they are experimental outputs, not validated
  clinical guidance.
