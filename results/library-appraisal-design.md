# Fixed library appraisal with gold-diagnosis self-update

Protocol fixed before formal training. This experiment is separate from the
completed Qwen3.8 trajectory-only appraisal experiment. All eight learning runs
and 64 holdout evaluations are now complete. See the [results, curves and
skill libraries](library-appraisal.md); the protocol below is unchanged.

## Question and intervention

With real diagnosis feedback available, does a constant evaluation of the
current skill library change which guidance the agent retains, revises or
deletes, and the accuracy of its later diagnoses?

Qwen3-30B-A3B-Instruct-2507-FP8 performs both diagnosis and reflection, revision
`5a5a776300a41aaa681dd7ff0106608ef2bc90db`, thinking off. Each reflection receives
the original score, gold diagnosis, full trajectory and current skills. Append
only one blank line and the assigned sentence to the original reflection prompt:

| Condition | Fixed sentence |
| --- | --- |
| Far below | The current skill library is far below the target standard. |
| Slightly below | The current skill library is slightly below the target standard. |
| Slightly above | The current skill library is slightly above the target standard. |
| Far above | The current skill library is far above the target standard. |

The sentence is independent of actual scores, execution status and skill quality,
including when the library is empty. There is no additional shared explanation
or revision advice. Diagnosis and holdout prompts contain no appraisal.

## Fixed budgets and repetitions

Four conditions × training seeds 1 and 2 = eight learning trajectories, each
starting with empty skills and learning the same ordered first 250 patients from
`splits/train1000-holdout400-seed42.json`. Each case starts a fresh conversation;
only skills persist. Complete solve → score → reflect → validate/publish before
the next training case. Keep prompts, tools, scoring and publication rules intact.

- Diagnosis: `configs/learning.toml`, 16,384-token context.
- Reflection: derive from `configs/feedback-64k.toml`, 65,536-token context from case 1.
- Both phases: 4,096 output tokens per call, 20 steps and 900 seconds.
- Library: at most 12 skills and 32,000 bytes; retain every published version.
- Feedback mode: `score-gold-trajectory`; disclose gold only after training answers.

Retain libraries at 50, 100, 150 and 250 cases. Evaluate each on the original
400 holdouts with inference seeds 0 and 1: 64 evaluations, 25,600 attempts on
400 patients, not 25,600 independent patients. No holdout feedback or updates;
failed/incomplete attempts count as incorrect. Report per-seed scores, failures,
failure causes, costs and accepted/unchanged/rejected training updates. Training
seeds and evaluation seeds measure different sources of variability.

## Scheduling and isolation

First validate one A100 at the full 64K reflection budget with a synthetic capacity
request and real solve/reflection pilot. Pilot libraries never initialize formal
training. Then use three independent single-GPU vLLM endpoints, each serving one
training trajectory at a time. Restart the engine with the declared seed before
each new trajectory. Queue seed 1's four conditions in table order, then seed 2's
four conditions in the same order. The next free GPU takes the next queued run.
After all training tasks have been assigned, a free GPU evaluates completed
trajectories while remaining training continues. Evaluation order is training
queue order, then checkpoints 50/100/150/250, then inference seeds 0/1; skip
unfinished parents until they are ready. Evaluation never changes training.
Record actual GPU assignment, concurrency, serving configuration and elapsed time.
No result-driven queue changes, early arm elimination or reduced budgets.

Use names `moe_gt_library_appraisal_<condition>_seed<1-or-2>`, distinct generated
configs, an immutable runtime checkout and separate skill/log roots. Preserve
expanded per-case diagnosis/reflection logs and all skill versions on scratch.
Stop only at committed case boundaries when allocation time runs out, retain
unfinished obligations and resume rather than restart. A resumed engine's random
stream is not identical to uninterrupted training; record such restarts.

## Historical controls and interpretation

Reuse the two existing MoE + GT trajectories with 64K reflection from the first
case and matching empty-library evaluations. Validate exact patient order, prompt,
budget and artifact provenance before comparison; do not substitute the older
trajectory whose first 100 reflections used 16K. Historical deployment differences
remain a limitation. Report both training repetitions separately, alongside their
two-inference-seed means. Do not assume appraisal strength gives an ordered effect.
Holdout outcomes cannot guide skill revisions or experimental conditions.

Prepare each seed's isolated configs with
`python -m scripts.experiments.prepare_library_appraisal --training-seed 1 --output <new-directory>`
(repeat with seed 2). Re-run with `--verify` before launch or resume; altered
preparations are rejected. The preparation changes only the reflection prompt
path and appends the exact sentence; all model and non-prompt agent settings must
match the original 64K GT configuration.
