# Does more reflection output improve learning, or merely permit more updates?

**Preparation only: no predictions under the new budget have started.** Finish
the preceding stronger-updater trajectory-only evaluation queue before taking
its GPUs. Validate the higher-output setting in a separate pilot, then start
only with sufficient allocation and storage headroom. Incomplete training must
resume from its committed boundary; do not report it as a completed comparison.

[Machine-readable plan](reflection-output-budget-plan.json).

## Question and reason for this follow-up

Under the existing 4,096-token output cap, Qwen3.8-27B-FP8's trajectory-only
learning runs reject 82/250 and 68/250 reflections with exactly 4,096 tokens in
their final calls. The second run also has 40 step-limit failures. Its better
final-library results than self-update therefore coexist with substantially
fewer published changes. Raising output may permit useful corrections or more
harmful updates; neither direction is assumed.

This follow-up was chosen after observing those failures and the primary
holdout results. It is not an independently proposed replication. It tests the
effect of a larger output allowance within the existing learning system, not
model weights, unrestricted reasoning time, or the medical validity of skills.

## Training comparison

Run two new, empty-start trajectory-only runs over the same ordered first
**100 training patients**, with engine seeds **1 and 2** for both services.
Qwen3-30B-A3B-Instruct-2507-FP8 diagnoses; Qwen3.8-27B-FP8 updates skills.
Each case completes solve, score, reflection and publication before the next.
Private scores remain inaccessible to reflection and readable history.

The intended scientific change is reflection `max_tokens`: **4,096 → 16,384**.
Use [the separate configuration](../configs/feedback-qwen38-trajectory-only-output16k.toml).
Keep reflection context 65,536, `low` reasoning, 20 steps and 900 seconds;
diagnosis stays 16,384 context / 4,096 output with thinking off. Keep the same
model revisions, prompts, tools, validators, 12-skill / 32,000-byte capacity,
patient order and feedback visibility. Actual output may be shorter or clamped
by remaining context. Record actual usage and every termination reason.

The 4K references are the already completed trajectory-only runs, at their
saved 100-case checkpoints: Learning run 1 **v25**, Learning run 2 **v18**.
Do not resume those trajectories with new settings, replace their skills or
relabel their historical scores. These are historical training controls;
deployment, scheduling and agent-visible paths can differ. Even matched engine
seeds do not make two agent trajectories identical or remove training variance.

Save checkpoints after 50 and 100 cases and every intermediate version. Use
`qwen_no_feedback_output16k_01` and `qwen_no_feedback_output16k_02` for the new
runs. Both repetitions are required regardless of the first run's results.

## Evaluation fixed before the new predictions

Freeze each new 100-case library. Run inference seeds **0 and 1**, retaining
every patient and counting unfinished attempts as incorrect:

1. **Original 400 patients, 16K diagnosis:** four new evaluations. Compare with
   the corresponding published 4K-update checkpoints (78.500% and 85.125%).
2. **The same separate 400 patients, 32K diagnosis:** evaluate both new libraries
   and both saved 4K-update 100-case libraries with fresh controls: eight runs.
   This avoids letting an unnecessarily tight diagnosis context be the only
   test of the learned libraries. It does not change training diagnosis context.

These are **12 primary evaluations**. The separate cohort is already used;
do not call it an untouched test set. Never pool cohorts or compare 16K versus
32K scores as a controlled context effect across different patients.

After primary evaluations, new 50-case libraries may receive two-seed original
400 evaluations if at least two hours of allocation remain. Report all eligible
checkpoints, not whichever has the highest score. Identical libraries can reuse
matched evaluations; any fresh repeats must be labeled.

For each learning seed, report 16K-output minus 4K-output accuracy, disease
counts, unfinished sessions and costs. Use the existing disease-stratified
patient bootstrap: 5,000 resamples, seed 20260924, keeping both inference seeds
together per patient. Intervals condition on the learned libraries and do not
estimate uncertainty across training trajectories. Report training acceptance,
validated no-change and rejection counts separately, including output, step,
timeout, validation and missing-proposal failures. Do not treat more published
updates as better learning without evaluation evidence.

## Execution and retention

Use one diagnosis GPU and two updater GPUs only after the preceding controller
has released all three. Run a separate pilot with the actual 16K output setting;
verify both model calls, skill validation/publication, feedback isolation and
memory usage. Restart formal services at the recorded seed after pilot traffic.
Commit scientific inputs before formal inference and retain serving manifests.

Preserve expanded steps, solve/reflection traces, every skill version and
evaluation cases in scratch, with checksummed backups. Do not remove expanded
records or overwrite previous attempts. Reserve six hours before allocation end
for evaluation and durable verification; pause training at a committed case
boundary if that reserve or storage headroom is reached. Preserve unfinished
work for the next allocation without silently changing budgets or targets.
