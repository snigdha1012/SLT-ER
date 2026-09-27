# Follow-up: feedback information, editor capability, and execution budget

**Status (2026-09-27): both stronger-updater correctness-only trajectories and their eight checkpoint evaluations per trajectory are complete. Both GT trajectories have their scheduled evaluations, including the original case-250 seed 1. All twelve [context-factorial evaluations](context-factorial.md) and all four [v29 diagnosis-context evaluations](qwen38-diagnosis-context.md) are complete and audited. All 18 [new-patient confirmation evaluations](new-patient-confirmation.md) are complete and audited. All eight [single-sentence deletion and context evaluations](tool-recovery-protocol.md#results-context-and-deletion-together) are complete and audited. [Results and audits](qwen38-feedback.md).**
This plan was fixed before the new outcomes. It follows the
[two learning repetitions](feedback-replications.md) and
[skill-mechanism report](skill-mechanisms.md). The experiments below answer
different questions and must remain separate in reporting.

## 1. Primary priority: stronger editing without gold labels

The planned comparison and current completion status are:

| Skill editor | Score + gold diagnosis + trajectory | Score + trajectory, no explicit gold |
| --- | --- | --- |
| MoE | Two completed learning repetitions | Two completed learning repetitions |
| Qwen3.8 | Two completed trajectories; both seeds complete at 100/250 | Two completed trajectories; both seeds complete at 50/100/150/250 |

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

| Condition | Diagnosis context | Learning run 2 correctness-only v91 library |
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

## Deployment amendment — 2026-09-24

The [recorded validation](three-a100-deployment.json) selects **TP=2 for the
Qwen3.8 editor during learning**, with MoE diagnosis on GPU 0. On three fixed,
training-only generation workloads, aggregate completion throughput was about
34.5 tokens/s with TP=1 and 52.2 tokens/s with TP=2. Output lengths differed;
this is an engineering measurement, not a promised full-training speedup.
Both layouts completed a request with more than 60,000 input tokens. Three
TP=1 learning cases and one TP=2 case completed with validated skill publication
and no explicit gold fields in the checked feedback. The TP=1 pilot also passed
committed-step recovery and restoration from its compressed archives. Pilots
remain separate; formal runs restart from empty skills and declared engine seeds.

Use phases to retain the two-GPU editing advantage: after each completed
trajectory, run separate MoE services on all three GPUs. GPUs 0 and 1 evaluate
seeds 0 and 1, prioritizing checkpoints 100/250 and then using the mechanism
phase for 50/150. GPU 2 first fills the pending stronger-editor GT evaluation,
then runs the four mechanism conditions for seed 0. Mechanism seeds 1 and 2
occupy the evaluation phases after the optional matched learning pair. If the
pair cannot fit the measured time budget, finish the remaining mechanism seeds
without starting that pair. This scheduling decision does not use accuracy.

Evaluation concurrency is fixed at four workers per endpoint, with 32K server
capacity for every condition and the original 16K agent budget for primary
comparisons. Four distinct 28K synthetic inputs completed with queueing and no
OOM; the measured cache fits about 2.16 full-32K sequences, so four workers do
not mean four full-length requests execute simultaneously. Keep this scheduling
limit visible when interpreting latency and seed sensitivity. No scientific
context, output, step, skill-capacity or feedback budget was reduced.

## Collect the completed mechanism grid

The [archive collector](../scripts/evaluation/collect_context_factorial.py) requires
all twelve audited evaluations. It rechecks the compressed bytes and the audited
prediction/event files without expanding case directories, verifies the declared
libraries and budgets, and reports all four cells and within-seed paired changes.
It refuses an incomplete grid or a changed intervention. Its output contains
aggregates and provenance, without patient identifiers or clinical text.

```bash
PYTHONPATH=src .venv-harness/bin/python -m scripts.evaluation.collect_context_factorial \
  --durable-root /path/to/context-procedural-factorial \
  --deployment-amendment results/context-factorial-deployment.json \
  --output /path/to/new-context-factorial-report.json
```

The output file must be new. These results remain separate from the primary
feedback comparison and the later new-patient confirmation test.

## Added execution probe: GT Learning run 2 at 100 cases (2026-09-25)

The frozen [case-100 v29 library](skills/qwen38-editor-gold-run2/v29) produced
103 `max-tokens` endings across the two 400-case evaluations. None of those
sessions generated more than 93 tokens in any call; 93 final calls emitted
only one token. These observations motivate a context-budget test, not simply
a larger nominal per-call output cap. See [usage measurements](qwen38-feedback.md#gt-second-learning-run).

After the main queue and new-patient confirmation, run a fresh **16K versus 32K
diagnosis-context comparison**, inference seeds 0 and 1, on all 400 original
holdouts. Use the exact same v29 library, diagnosis prompt, tools, model revision,
4,096 output cap, 20 steps and 900-second limit. All servers have 32K capacity
and four workers; restart before each evaluation. Changing only agent context
isolates the available conversation/output margin. Preserve the historical
results and report the fresh 16K control alongside the 32K condition.

Fixed task order is seed-0/16K, seed-1/32K, seed-0/32K, seed-1/16K; assign tasks
round-robin to GPUs 0/1/2 using neutral aliases. Require three hours remaining
before starting this four-run extension. Its controller waits for the preceding
queues and never shares their training endpoints. If time is insufficient,
defer it without shortening the experiment. Report official accuracy, completion
counts, finish reasons and patient/seed-paired outcome changes for both contexts.
This is a post-hoc mechanism probe on reused holdouts, not new-patient confirmation.
No skill is revised from these outcomes. The results will determine whether
32K is sufficient for this library; it is not assumed sufficient in advance.

## Replacement-node scheduling amendment (2026-09-25)

The original job ended at 09:23 CDT, before the second correctness-only run
finished. The replacement node provides one A100 40GB through September 27.
First finish the outstanding context-factorial seed 2 and the exact-v29 budget
probe serially on this GPU while restoring the audited 69-case training prefix.
This changes scheduling only: model revisions, condition definitions, libraries,
engine seeds, per-endpoint concurrency and budgets remain fixed. Record the
new node and serving manifests for every evaluation. The v29 probe's original
three-GPU assignment is replaced by its same fixed task order on GPU 0.

Validate single-GPU solve/reflection switching before continuing at case 70.
The continuation uses a new linked directory and retains every committed parent
step and skill version; the interrupted source manifest is not rewritten.
Record any model reloads and inference RNG resets. Complete the remaining
training and original-holdout evaluations before new-patient confirmation.
Re-estimate the confirmation time gate for serial execution (one GPU), rather
than using the old three-GPU throughput projection. Preserve expanded logs on
scratch and retain archive backups; the scheduler failure does not authorize
removing browsable evidence.

The [machine-readable deployment amendment](context-factorial-deployment.json)
records GPU 2 / port 8002 for seeds 0–1 and GPU 0 / port 8000 for seed 2.
The collector validates those assignments explicitly, keeps all scientific
budget checks, and requires identical server arguments within each seed.
Cross-seed variation includes the node change; within-seed contrasts remain
matched on node and deployment.

After all four v29 context-probe evaluations pass their audits, collect them with:

```bash
PYTHONPATH=src .venv-harness/bin/python -m scripts.evaluation.collect_budget_probe \
  --durable-root /path/to/evaluations \
  --output /path/to/new-v29-budget-report.json
```

This collector requires the exact published v29, both fresh 16K controls and
both 32K runs. It rejects changed output/step budgets, feedback, patient order,
model settings or concurrency. It reports paired outcome changes and short
`max-tokens` endings alongside accuracy, including all failures.

## Audit and storage recovery (2026-09-26)

The last mechanism evaluation finished all 400 cases on September 25, but its
post-run audit stopped the dependent queue at 18:54 CDT. Four cases timed out
while initializing Harness, before any patient message or model call. The audit
incorrectly required an input message for these unstarted sessions. The repaired
check accepts only an empty event stream with the specific initialization timeout,
zero steps, calls and tokens, no answer, and an incorrect score. All other patient,
source, scoring and frozen-library checks remain required. No case is replayed
and no failed score is removed. The corrected run audit records the four positions.

Recovery began on September 26; the GPU was idle between the stopped queue and
recovery. A separate later log-copy operation reported `No space left on device`;
current personal quotas do not establish the cause of that transient write error.
Control records and result backups were checksum-migrated to shared scratch,
with symlinks preserving their original paths. Expanded logs remain browsable.
A transient server-command identity mismatch during recovery also prompted a
bounded wait for the exact launched command before handing its PID to observers;
the strict identity check remains in place.

Keep the 250-case continuation target, but reserve the final four allocation hours
for evaluation. If learning stops earlier at a committed boundary, evaluate the
available predefined checkpoints in the original priority order: 100, 250, 50,
150. Do not manufacture a 250-case result or shorten scientific budgets to fit.
The separate new-patient confirmation retains its measured-time gate.


## Single-A100 continuation validation (2026-09-26)

The full 12-run [context × procedural-skill comparison](context-factorial.md)
and four-run [v29 diagnosis-context comparison](qwen38-diagnosis-context.md)
are complete and audited. The correctness-only stronger-updater continuation
started processing case 70 at approximately 21:44 CDT on September 26, from the
69-case parent and its retained v23. The pilot library is not inherited.

The validated deployment keeps Qwen3.8-27B-FP8 resident with a CPU-backed sleep
state and restarts Qwen3-30B-A3B-Instruct-2507-FP8 for each diagnosis phase.
Both use the single A100 40GB. The editor changes from TP=2 on the interrupted
node to TP=1 here; its resumed inference stream starts with seed 2. The solver
also starts with seed 2 on every restart, rather than preserving one continuous
RNG stream across patients. These deployment changes are recorded and mean this
is not a bitwise continuation of uninterrupted three-GPU training. Context,
output, step, timeout, feedback and skill-capacity budgets remain unchanged.

Validation evidence includes:

- A synthetic Qwen3.8 request with **60,066 input and 4,096 output tokens**;
  the 4,096-token completion is deliberately forced for the resource test.
- Successful editor sleep, followed by a solver request with **12,022 input
  and 64 output tokens** on the same GPU while the editor's CPU backup remains.
- An independent empty-library, one-case correctness-only pilot: completed
  diagnosis and reflection, an accepted v0→v1 update, a passing artifact audit,
  and a feedback audit covering one initial message and two case-evidence reads.
- Fresh model restarts after that pilot, then successful continuation from the
  original v23. Model-switch timings remain outside the individual session
  timeout and inside the enclosing training-step duration.

Two launcher errors occurred before any pilot patient execution: a direct-script
import could not find repository helpers, and a retry still pointed at the old
output directory, which the CLI refused to overwrite. Both failed attempts are
retained. The successful launcher uses `python -m scripts.experiments.single_gpu_learning`
from the frozen checkout and checks that new output paths do not exist before
loading models. Previously passed synthetic capacity evidence was reused only
after checking identical serving arguments; the clinical pilot was executed
and audited, not reused. Neither failure replayed a scored training case.

The scientific execution checkout remains at `107eb06`; launcher recovery
records and phase-switch logs retain the actual commands. The repository's
standalone wrapper also now resolves sibling helpers correctly, with a regression
test for invocation outside the repository. Expanded continuation records are
available through the shared-scratch `qwen_correct_only_02` alias and under
`single-a100-20260925-browsable/qwen38-correctness-only-run2-single-a100-continuation`.
Archive copies are additional backups. The 250-case target, final four-hour
evaluation reserve and predefined checkpoint priority above remain unchanged.

### Host-memory recovery after case 75

The continuation committed cases 70–75, retaining v24. Before case 76 began,
restarting the diagnosis server failed while memory-mapping a 10,001,462,368-byte
weight shard. A retry reproduced the failure with about 7–9 GiB of host memory
available while the editor's CPU-backed sleep state was retained. Advising the
kernel to discard clean model-file cache did not resolve it. No case-76
prediction or reflection existed, and the 75 committed cases were preserved.

The recovery uses safetensors' `pread` backend for the diagnosis server, reading
individual tensors instead of mapping a whole shard. All **37,491 tensors**
across its four unchanged weight files were checked for identical dtype, shape
and raw bytes against the original `mmap` reader. This changes weight loading,
not weights, prompts, inference budgets or feedback. The opt-in loader is
restricted to the serving environment. Its source and hash, the full comparison
result and the interruption record are retained in the run's
`deployment-after75-pread.json`; expanded records and backups remain on scratch.

The recovered service successfully entered case 76 at approximately 22:40 CDT
on September 26. Both models restart with seed 2 during this recovery. As with the earlier
node recovery, the editor's random stream is therefore reset, not reproduced
bit for bit. Resume uses the original parent metadata and committed steps,
checks the v24 hash, and passes a no-gold-feedback audit of all 75 initial
reflection messages and 389 case-evidence reads. The final artifact audit and
holdout results remain required after training reaches its stopping boundary.

Case 76's diagnosis subsequently completed, but its transition to reflection
hit a separate shutdown race: the solver's command line disappeared during
normal exit, before its process state became a zombie. The controller's strict
argv recheck treated that transient state as a different process and stopped.
The completed diagnosis is retained and reused; recovery starts its reflection,
not another diagnosis. The shutdown helper now checks identity before signalling
and waits through an open `/proc` directory tied to that original process.
Tests cover normal exit, an argv change during shutdown, and refusing to signal
an initially mismatched command. The local helper source and completed diagnosis
hash are recorded in `deployment-case76-reflection-recovery.json`.

The final four-hour evaluation reserve remains fixed. For original-holdout
runs, the launch cutoff now retains one hour before allocation expiry instead
of two. The four fresh v29 evaluations took 22.1–23.1 minutes each from execution
start through audit; one hour exceeds twice the slowest measured duration plus
ten minutes. Six sequential evaluations with three minutes of startup allowance
each are projected to take about 157 minutes. This scheduling adjustment avoids
rejecting the final secondary seed merely because of the earlier conservative
cutoff. It does not shorten a case budget or guarantee completion; interrupted
results remain incomplete. The independent confirmation time gate is unchanged.
The future evaluation wrappers also use the tested owned-process shutdown fix.

## Collect the recovered learning results

After training's boundary audit and the holdout audits finish, collect the
second correctness-only trajectory with:

```bash
PYTHONPATH=src .venv-harness/bin/python -m scripts.evaluation.collect_recovered_learning \
  --training-run /path/to/expanded-continuation \
  --evaluations-root /path/to/verified-evaluations \
  --evaluation-index /path/to/continuation-evaluations/evaluations.json \
  --output /path/to/new-recovered-learning-report.json
```

The collector rechecks the training artifact hashes and gold-withholding audit,
links each evaluated snapshot to its committed training case, and requires both
inference seeds before reporting a checkpoint mean. It uses the same audited
400-case reader and fixed-setting checks as the completed context probe.
Complete pairs from the beginning of the fixed queue may be reported while
secondary pairs remain pending; unpaired results cannot become a two-seed mean.
A training stop before 250 remains explicit rather than becoming a 250-case row.

## Three-A100 recovery and remaining priorities (2026-09-27)

The single-A100 job was cancelled at 09:35 CDT on September 27. Expanded scratch
copies and archive backups preserve 191 committed cases and v42. The in-flight
case 192 has no recovered durable phase artifacts; access to the old node is
denied after cancellation. Verify the preserved prefix before restarting from
the last committed boundary, and retain the interrupted-run provenance.

The replacement allocation on `c317-012` has three A100 40GB GPUs through
September 29 at 06:23 CDT. The priorities remain:

1. Complete the second Qwen3.8 correctness-only trajectory to 250 cases. Use
   GPU 0 for resident diagnosis and GPUs 1–2 for the TP=2 editor, following the
   earlier layout benchmark. Validate the new node with synthetic long inputs,
   then restart both services with training seed 2 before continuation. Record
   the TP=1→TP=2 transition and random-stream resets; all clinical budgets stay fixed.
2. Evaluate retained checkpoints in priority order 100, 250, 50, 150, with both
   inference seeds. Enumerate each checkpoint's seeds 0 then 1 and distribute
   tasks round-robin over three independent single-GPU diagnosis services.
   Save the assignment before evaluation and restart before every library/seed.
   Each endpoint retains four workers, 32K server capacity and a 16K agent budget.
3. Run the [predeclared new-patient confirmation](confirmation-protocol.md),
   including a fresh empty baseline and every available final 250-case library,
   if its measured three-GPU time gate passes. Do not repeat the completed
   mechanism grids or select new skills using holdout outcomes.

Weights and serving environments are staged on node-local storage; expanded
case logs, skill versions and control records are mirrored to scratch. The new
mirror also copies in-flight phase logs. Archives remain additional backups.
Published results must distinguish the resumed trajectory from an uninterrupted
learning repetition and retain failed sessions in their fixed denominators.

For this three-GPU evaluation queue, pass its saved plan as
`--deployment-plan /path/to/primary-evaluation-plan.json` to the recovered-learning
collector. The historical single-GPU collector mode remains the default.
