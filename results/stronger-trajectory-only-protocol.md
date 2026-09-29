# Can a stronger updater learn useful skills without evaluator feedback?

**Both training runs and all 12 primary evaluations complete.**
Primary runs passed individual artifact audits, backup verification and expanded-copy
checks. [The aggregate results](stronger-trajectory-only-results.md) also passed
source verification. [Primary paired comparisons](stronger-trajectory-only-paired-results.md)
are available, with missing historical records explicitly retained as unavailable.
All eight [supplementary 50/150 evaluations](stronger-trajectory-only-supplementary-results.md)
and their aggregate report passed verification and are published.
[All supplementary paired contrasts](stronger-trajectory-only-supplementary-paired-results.md)
are also published, including unavailable historical evaluations.
[Exact skill snapshots and creation cases](skills/README.md#qwen38-trajectory-only-updates).

Learning runs 1
and 2 each completed 250 cases from empty skills with training seeds 1 and 2.
Both passed artifact and feedback-isolation audits. The separate three-case pilot passed capacity,
skill-publication and feedback-isolation checks; its skills are not reused.
The current node passed approximately 14K-token diagnosis and 60K-token reflection
input tests with the declared 16K/64K contexts.

Learning run 1 retained **v51**: 51 published updates, 117 unchanged decisions
and 82 rejected reflections. Of its 250 training diagnoses, 242 completed and
eight were incomplete. Cumulative case processing took 7.36 hours. The artifact
audit verified all 250 cases and 500 unique agent sessions; feedback isolation
covered 250 initial reflection messages and 1,493 case-read responses. All
21,445 retained expanded files passed copy verification. These are training and
retention results, **not holdout accuracy**. The training manifest hash is
`748cf1d9a92245bf6030336c02a443bd7b5020305c10e6bf214bb5c089249062`.

**Reflection output limit:** all **82/250 rejected reflections (32.8%)** ended
with `max-tokens`; their final assistant calls each output exactly **4,096 tokens**.
Those calls had 9,293–30,688 input tokens, below the 64K context window. This
identifies a per-call output bottleneck, not evidence that larger output would
improve holdout accuracy. The current study retains its fixed budget; a budget
comparison must be a separate experiment. [Per-case usage and event hashes](stronger-trajectory-only-reflection-budget.json).

Learning run 2 retained **v19**: 19 published updates, 118 unchanged decisions
and 113 rejected reflections. All 250 training diagnoses completed. Cumulative
case processing took **12.21 hours**. The artifact audit verified 250 cases and
500 unique sessions; feedback isolation covered 250 initial messages, 1,592
case-read responses and one history response. All **11,799 expanded files**
passed copy verification. The training manifest hash is
`940768a69fb90ce106c0553ece77dcd7d6185dcad7eb1f8e32cc2bb78917740b`.

Its rejected reflections comprise **68 output-cap endings (27.2% of training
cases), 40 step-budget failures (16.0%) and five completed sessions without a
validated proposal (2.0%)**. The 4,096-token cap is therefore not the only
bottleneck in this repetition. [Per-case outcomes and usage hashes](stronger-trajectory-only-learning2-reflection-budget.json).
These training outcomes do not measure holdout accuracy or establish whether
the resulting skills are useful. The audit's planned-case field refers to the
1,000-patient training pool; this protocol stops each trajectory at 250.

This protocol was fixed after observing the trajectory-only self-update study,
and before any stronger-updater trajectory-only predictions. It is a follow-up, not an independently proposed replication.
[Machine-readable plan](stronger-trajectory-only-plan.json) ·
[Self-update protocol](feedback-value-protocol.md)

The missing comparison is Qwen3.8-27B-FP8 updating skills without correctness or
gold labels. Existing stronger-updater experiments receive either correctness
or the richer GT package. This follow-up asks whether removing correctness has
different consequences for the two updaters while the diagnosis model stays fixed.

## Training

Run two separate learning trajectories, starting with empty libraries and engine
seeds **1 and 2** for both services. Use the same ordered first **250** patients
from the fixed training split. Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses;
Qwen3.8-27B-FP8 reflects and updates skills. Each patient starts a fresh session;
only published skills carry forward. Finish solve, reflection and publication
before starting the next case within a trajectory.

Use `configs/learning.toml` for diagnosis and
`configs/feedback-qwen38-trajectory-only-64k.toml` for reflection, together with
`--feedback-mode trajectory-only`. Keep 16K diagnosis context, 64K reflection
context, 4,096 output tokens per call, 20 steps, 900 seconds, and the 12-skill /
32,000-byte library limit. Diagnosis thinking stays off; the updater retains
the recorded `low` reasoning setting. Do not increase output or context budgets
in response to this arm's results. Report truncations and rejected reflections.

Reflection sees its submitted answer, execution status and clinical trajectory,
including readable prior training cases. It receives neither evaluator correctness
nor gold diagnosis. Private scoring is retained but excluded from every reflection
message and tool response. Use the same trajectory-only prompt as self-update;
the updater model and its established reasoning setting are the intended changes.
Audit all current-case and history responses, not only prompt text.

Save every committed case and skill version, with checkpoints at **50, 100, 150
and 250**. Complete both trajectories regardless of the first trajectory's score.
An allocation limit may pause at a committed case boundary; resume that trajectory
without selecting a different starting library or patient order.

## Evaluation and comparisons

The primary original-cohort evaluations are **100 and 250 cases**, inference
seeds **0 and 1**, all 400 patients, with the original 16K diagnosis budget.
Compare each trajectory against existing stronger-updater GT and correctness-only
results at the same checkpoint, and against the corresponding trajectory-only
self-update run. The historical comparators are not simultaneous fresh controls.
Report all comparisons, including reversals between learning runs.

Also evaluate both final 250-case libraries at **32K** on the same separate
400-patient cohort used by the uniform-budget study, with seeds 0 and 1. Compare
against its audited empty and final-library controls under matching settings.
This cohort has already been used; call it a separate cohort, not a never-used
test set. The new arm adds **12 primary evaluations**: eight original-cohort and
four separate-cohort runs. No best-checkpoint selection is allowed.

After all primary evaluations, evaluate 50/150 on the original cohort with both
seeds if at least two hours of allocation remain. These eight supplementary runs
are eligible by time and completion, never by measured accuracy. Retain unmeasured
checkpoints for later evaluation. Identical libraries can reuse audited evaluations
only under identical model, patient, prompt, budget and seed settings.

Report both seeds, means, unfinished sessions and causes, disjoint response-outcome
categories, disease counts, tokens, wall time and skill-update outcomes. Use paired
patient bootstrap intervals with both inference seeds kept together, stratified by
disease, 5,000 resamples and bootstrap seed 20260924, matching the preceding study.
Report stronger-minus-self effects within each feedback condition and
correctness-minus-trajectory-only effects within each updater. Two learning
trajectories and reused patients do not establish a general model-by-feedback
interaction. Historical GT also includes evaluator metadata beyond the gold name.

## Deployment and records

Finish the current self-update and uniform-budget primary/supplementary queues
before reallocating GPUs. A separately declared
[tool-stop deletion probe](trajectory-stop-rule-protocol.md) may use GPUs 0/1
after their supplementary queues; wait for that probe to finish or be deferred
before starting these three-GPU services. The candidate deployment is one GPU for diagnosis and
two GPUs for the updater (TP=2, 64K, one reflection at a time), as used on the prior
node. Verify model hashes and current-node capacity, then run a separate clinical
pilot with two endpoints and audit feedback isolation. Restart services at the
recorded training seed after pilot traffic. Prior-node success is not a current-node
capacity test. Record any deployment amendment before formal predictions.

Use separate, descriptive run directories, `qwen_no_feedback_01` and
`qwen_no_feedback_02`. Preserve expanded training steps, evaluations and versioned
skills in scratch, with backups and file hashes. Do not replace browsable logs with
compressed-only records. Preserve the original protocol, source commit, serving
manifests, settings and resume history in every run.
