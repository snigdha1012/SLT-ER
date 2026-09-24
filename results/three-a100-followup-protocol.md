# Follow-up: feedback information, editor capability, and execution budget

**Status: preparation and deployment validation; no new results yet.**
This plan was fixed before the new outcomes. It follows the
[two learning repetitions](feedback-replications.md) and
[skill-mechanism report](skill-mechanisms.md). The experiments below answer
different questions and must remain separate in reporting.

## 1. Primary priority: stronger editing without gold labels

The current comparison is missing one cell:

| Skill editor | Score + gold diagnosis + trajectory | Score + trajectory, no explicit gold |
| --- | --- | --- |
| MoE | Two completed learning repetitions | Two completed learning repetitions |
| Qwen3.8 | One trajectory; case-250 seed 1 pending in the published record | Not yet tested |

The new condition asks whether a stronger editor can extract more useful
instructions from the agent's observations and correctness feedback, without
being told the answer. It keeps the MoE diagnosis model fixed. It does not test
Qwen3.8 as the diagnosing model, and a positive correctness score still confirms
the submitted diagnosis.

Start `qwen38-correctness-only-r01-trainseed1-ctx64k` from an empty library on
the saved first 250 training patients. Use the original case order, clinical
tools, diagnosis prompt, correctness-only reflection prompt, 12-skill / 32,000-byte
capacity, and all original validation and publication rules. Each case completes
solve → score → reflection → publication decision before the next case begins.

Diagnosis remains MoE, thinking off, 16K context. Reflection is the pinned
Qwen3.8 model, recorded `low` reasoning setting, 64K context. Both phases retain
4,096 per-call output, 20 steps and 900 seconds. The new
[editor configuration](../configs/feedback-qwen38-score-only-64k.toml) must be used
with `--feedback-mode score-only-trajectory` and separate recorded endpoints.
Initial feedback, paged case reads and historical reads must all omit evaluator
gold fields. Clinical observations and the agent's own guesses remain visible.

Retain every version and freeze checkpoints at 50, 100, 150 and 250 cases.
The primary endpoint is 250; 100 is the priority intermediate comparison.
Evaluate both with inference seeds 0 and 1 on all 400 holdouts. Preserve 50/150
for secondary evaluation if the allocation allows. Training decisions never use
holdout feedback. Finish the continuous 250-case trajectory before its holdout
evaluations unless an operational stop requires recovery; record every restart.

Before comparing the new condition with the stronger-editor GT result, complete
the still-pending seed-1 holdout evaluation of the already published GT
[case-250 v58 snapshot](skills/qwen38-editor/v58), if it remains pending when
execution begins. This requires no new learning. Preserve the original seed-0
record and identify the new evaluation deployment explicitly; do not relabel
it as another learning repetition. Schedule this missing comparator on the
independent evaluation GPU before the mechanism grid.

After the first trajectory and its priority evaluations, the next learning
priority is a matched seed-2 pair: fresh Qwen3.8 editors with GT and with
correctness-only feedback, each to 250 cases. This would give two trajectories
in the previously missing cell and a second stronger-editor GT trajectory.
Schedule this extension from measured throughput and remaining allocation time,
not from whether the first scores look favorable. Reserve time for both-seed
evaluations and artifact audits; save a safe continuation if the window ends.

Compare against the existing MoE repetitions descriptively, with training seed,
model revision, server layout, interruptions and actual cost visible. An
editor-by-feedback interaction estimate requires the completed cells; do not
infer it from one high checkpoint or treat two inference seeds as independent
learning trajectories. Historical and new deployment differences remain limits.

## 2. Independent mechanism experiment: context × procedural documents

The previous deletion probe removed failures but did not improve accuracy. The
runtime investigation also found a context-dependent output clamp. Test these
factors together while the learned content is frozen:

| Condition | Diagnosis context | R02 correctness-only v91 library |
| --- | ---: | --- |
| A | 16K | Intact, 12 skills |
| B | 32K | Intact, 12 skills |
| C | 16K | Exact published procedural-trio deletion, 9 skills |
| D | 32K | The same 9-skill deletion |

Use the published [intact snapshot](skills/self-update-correctness-only-r02/v91)
and [literal deletion snapshot](skills/mechanism-probes/without-procedural-trio).
Do not repair dangling references or revise clinical rules. The
[32K probe configuration](../configs/diagnosis-32k-probe.toml) changes only the
agent context window. Model revision, thinking, prompt, tools, output/step/time
limits and scoring stay fixed. All four conditions use a 32K-capacity server,
so the recorded server arguments are matched within an inference seed.
The adapter's existing clamp is retained; the larger context changes its
available margin as well as the maximum permitted conversation length.

Run seeds 0, 1 and 2, 400 holdouts per condition and seed: 4,800 sessions on the
same 400 patients. Restart the inference service before each condition. Fix
concurrency from a resource-only smoke test before examining scored outputs and
record it. Use neutral, equal-length output aliases so experiment names do not
advertise the intervention inside skill responses. Rotate condition order by
seed (ABCD, BCDA, CDAB). Engine seeds do not guarantee identical scheduling;
this design estimates sensitivity across seeds, not bitwise replay.

Report all four cells: accuracy with failures in the denominator, completed
wrong answers, failure reasons, class confusion, repeated skill/tool calls,
input/output tokens, elapsed time and patient/seed-paired outcome transitions.
Measure both context contrasts (B−A and D−C) and both deletion contrasts
(C−A and D−B). Conditional-on-completion accuracy is secondary and must not
replace the official denominator. Larger budgets can change completed answers
too; avoid interpreting every improvement as merely rescuing failed sessions.

This is a post-hoc mechanism experiment on reused holdouts. It does not establish
generalization to new patients or justify feeding holdout errors into training.
The deletion includes semantic, description-length and missing-reference effects.

## Deployment, storage and stopping

The allocated node has three A100 40GB GPUs. First validate resident single-GPU
MoE and single-GPU Qwen3.8 with real cases and long-context requests. Compare
Qwen3.8 TP=1 and TP=2 on the same independent pilot reflections before choosing
the formal layout. No context or output budget may be reduced to make a layout
fit. The preferred concurrent layout, if the measured throughput supports it,
is GPU 0 for training diagnosis, GPU 1 for editing, and GPU 2 for the independent
mechanism experiment. Otherwise use GPUs 1–2 for editing and schedule mechanism
evaluations in a separate phase. Do not mix unrelated evaluation requests into
the formal training endpoint's RNG stream.

All pilot cases are training-only and separate from the formal empty-library
run. Restart services with the declared training seed before formal learning.
Validate routing, skill publication, next-case skill loading, no-gold boundaries,
and recovery before starting. Record the chosen layout and measured timings in
a dated amendment before formal runs; hardware feasibility is not assumed.

Use node-local `/tmp` for model weights, environments, caches and expanded runs.
The new node currently lacks the shared scratch mount; stage existing files
through a login node using file-transfer operations only. Keep verified,
compressed per-case/per-step archives on durable `/work` during execution and
copy them to shared scratch through that same transfer route. This avoids
creating large numbers of durable small files. Monitor both bytes and file
counts: the supplied quota report shows `/work` file usage near 86%, despite
ample byte capacity. Do not fill `/home1` with caches or overwrite existing runs.

Stop at committed case boundaries before the allocation deadline, preserving
all rejected reflections and failed evaluations. Audit source/serving manifests,
patient isolation, frozen-library hashes and durable archive contents. Publish
aggregate results and provenance after completion; retain raw clinical runs
locally. Extra available time goes first to the predeclared seed-2 learning pair
and missing secondary checkpoint evaluations, not unplanned holdout-guided edits.
