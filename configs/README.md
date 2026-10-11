# Agent configuration

For the **current paper main table**, use the
[main run instructions](../README.md#run-clinical-experiments): original training
pool, frozen libraries after 250 cases, confirmation holdout, and 32K evaluation.
The examples below include historical pilot and original-holdout runs; their
split arguments and 16K evaluation settings are not the current main-table recipe.
Training still uses 16K diagnosis and 64K reflection contexts.

Edit `baseline.toml` to set the model revision, reasoning mode, and solve budgets.
The `prompt` path is relative to the TOML file, so the checkout can move between
machines. The default prompt lives in
[`agent/prompts/system.md`](../src/clinical_skill_loop/agent/prompts/system.md).
`{{max_steps}}` is replaced with the configured step budget; other text is literal.

Inspect before running:

```bash
.venv/bin/clinical-loop inspect-config --config configs/baseline.toml
```

For a prompt variant, copy the Markdown file and pass `--prompt`:

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
  --split splits/pilot-seed42.json \
  --config configs/baseline.toml --prompt /path/to/variant.md \
  --partition train --limit 1 --output runs/prompt-variant-smoke
```

This requires a saved split and a running local endpoint. The example uses the
training partition; do not use holdout outcomes to edit prompts. Use a new output
directory for each variant. CLI model/reasoning options override the TOML; a model
change also requires a pinned revision. Sampling parameters and native parsers
belong to the separate model server, configured by `scripts/serving/launch.sh`.

New runs save the effective `prompt.md`, `resolved_config.json`, and their hashes.
The repeat script reconstructs the original prompt and settings from saved
artifacts, rather than taking today's defaults. Baselines use empty, frozen skills
unless a frozen snapshot is explicitly supplied.

## Sequential skill learning

The default publishes any submitted candidate that passes format and load
validation. The optional [past-training replay setting](../results/replay-gate-protocol.md)
also compares the candidate and current library on earlier training patients
before publication. It has a separate [TOML configuration](update-gate-replay.toml),
dedicated inference endpoints, expanded per-case records, and audited decisions.
It adds feedback and compute; results must be labeled separately from the default.

The separate [publication-policy experiment](../results/publication-policy-protocol.md)
uses `--publication-policy-config` with either
[`publication-all-cases.toml`](publication-all-cases.toml) or
[`publication-correct-cases.toml`](publication-correct-cases.toml). Both reflect
after every case. The second prevents changed proposals from being published
after an incorrect or unfinished diagnosis. Blocked proposals remain expanded
and are counted separately from validation failures and no-change decisions.
This policy is enforced by the controller, saved in the manifest, and checked on
resume and audit. It cannot currently be combined with replay or `--continue-from`;
start empty and use `--resume` for the same trajectory. Omitting it preserves
the existing learning behavior.

The first condition uses `learning.toml` for diagnosis and `feedback.toml` for
reflection. Both pin the same model. The editable
[reflection prompt](../src/clinical_skill_loop/agent/prompts/reflection.md) defines
what evidence to review, when to keep or revise skills, and the proposal format.
The diagnosis prompt is unchanged from the empty-skill baseline.

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --split splits/pilot-seed42.json \
  --endpoint http://127.0.0.1:8000/v1 \
  --serving-manifest /path/to/serving-manifest.json \
  --limit 3 --output runs/feedback-pilot
```

Omit `--limit` for the full saved training partition. Use a new output directory;
partial phases are retained. Use `--resume` with the same run arguments to recover
committed progress; completed answers are reused, and interrupted phases are
archived before retrying them in fresh sessions.
The solver gets only the current patient observations and a frozen skill copy.
After its answer is scored, a fresh reflection session of the same model receives
feedback and can read the full current trajectory, current skills, and any earlier
completed training cases. A session that does not finish or read all current
trajectory pages cannot publish a skill update. The next solve is another fresh
session. Reflection state does not leak into it.

Skills use the official [Harness filesystem format](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md)
and [native skill loader](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/tool-skill/README.md):
`<name>/SKILL.md`, YAML `name` and `description`, then Markdown instructions.
The agent calls `validate_skills` to test a candidate and receives concrete errors
it can repair in the same session. Once validation passes, it calls `submit_skills`
with the returned validation ID. All attempts are saved, and the active library
stays unchanged until reflection completes. Retries share the reflection step
and time budgets. The controller writes frontmatter from the proposal; a deterministic
synthetic server then drives the **installed Harness runtime** to discover and load
each skill before publication. This validates compatibility, not clinical advice.
New runs use the native skill catalog and `skill(name)` in reflection, just as in
diagnosis. Initial metadata reports skill count, bytes and remaining slots. Only
relevant bodies are loaded; an existing skill must be successfully loaded before
it can be edited or deleted. There is no exposed bulk `read_library` tool in new
reflection sessions. The 12-skill cap and 64-character name limit remain; the
32,000-byte cap is removed. Context/output/time budgets still apply. `changes`
is required; `rationale` is optional. Technical validation does not assess medical
correctness. These are experiment choices, not upstream requirements.

The learning manifest records `skill_update_protocol`; old runs cannot silently
resume under the new protocol. Use a new run directory and start from empty skills
for comparisons. Archived results retain their original settings.

Open `runs/<experiment>/index.md` for links to every case's actual prompts, tool
schemas, trajectory, score, reflection decision, skill version, and diff. Inspect
one phase without displaying patient observations:

```bash
.venv/bin/clinical-loop inspect-run runs/feedback-pilot --case 0 --phase reflection
```

`checkpoints.json` maps training cutoffs to skill versions and content hashes.
Only distinct nonempty libraries need a holdout run. To evaluate a frozen version,
use the baseline runner with `--skills-snapshot runs/<experiment>/skills/vN`.
It copies the library into the evaluation run, preserves the source snapshot,
and copies it again into each independent case session. No feedback or reflection
is available during holdout evaluation.

After completing and auditing 100 training cases, select two or three representative
versions in chronological order. Use `scripts/experiments/evaluate_checkpoints.py`
with `--versions 2 5 8` (replace with actual selected versions), the matching
`--baseline-run`, `--serving-manifest`, and `--endpoints`. Run once for each of engine
seeds 0 and 1. Each seed writes separate evaluation directories and reports; empty
and duplicate libraries reuse results. Record actual GPU counts, TP sizes, replicas,
and workers with the serving manifest. The training cutoff number is not a skill
version number.

## Extend training without changing the holdout

The continuation keeps the original training prefix, final library, and all prior
training evidence. Additional patients follow the original seeded unused-patient
order; none come from the frozen holdout. The exact extended split is already
tracked in [splits/](../splits/README.md); reuse it without regenerating it.

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json \
  --continue-from runs/feedback-gold-100-seed1 \
  --feedback-config configs/feedback-64k.toml \
  --serving-manifest /path/to/serving-manifest.json \
  --output runs/feedback-gold-1000-seed1
```

The model server must support at least 65536 tokens (`MAX_MODEL_LEN=65536`).
Diagnosis still uses the original 16384-token agent context; only reflection gets
65536 tokens. Use a single worker for sequential training. The run manifest records
the parent and the exact reflection-setting transition at case 101. Old logs and
versions are copied without internal runtime environments; the original run is
never edited. Versions continue from the parent's final version.

For an interrupted continuation, repeat the same command with `--resume`. Source,
prompts, data, model, seed, and serving settings must match. A restarted server may
have new process IDs; its environment is recorded under `restarts/`. The committed
case prefix is recovered from `step.json` records, not inferred from directory names.

Use `--stop-after 250` to pause a planned 1000-case run at a committed checkpoint.
Audit it with `scripts/evaluation/audit_learning.py RUN ARCHIVE --split SPLIT --partial`.
Evaluate its current frozen version with both inference seeds; the holdout runner
accepts an audited paused prefix and reuses exact matching libraries from earlier
checkpoints or the parent run. Then resume with `--resume --stop-after 500`, and
finally `--resume --stop-after 1000`. Pause training during evaluation so the same
six-replica serving setup can be used. Holdout scores never enter training feedback.

The orchestration script runs those stages, records model-server settings, stops
its own servers between phases, and releases GPUs after completion:

```bash
.venv-harness/bin/python scripts/experiments/continue_learning.py "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json \
  --parent runs/feedback-gold-100-seed1 --output runs/feedback-gold-1000-seed1 \
  --baseline-runs runs/baseline-qwen3-30b-a3b-400 runs/baseline-qwen3-30b-a3b-400-seed1
```

It defaults to milestones 250/500/1000, one training GPU, and six independent
holdout replicas. It waits for the requested devices to be free and never stops
unrelated GPU processes. If interrupted, rerun the same command: training resumes
from committed cases, completed evaluations are reused, and a partial holdout run
is archived before restarting its full 400 cases with a fresh serving instance.

To evaluate additional saved training positions, use the milestone runner. It
selects the library retained after each requested case, records that mapping in
the run's logs, and evaluates distinct snapshots with seeds 0 and 1. Completed
matching evaluations are reused. Set GPU IDs explicitly for the desired allocation:

```bash
.venv-harness/bin/python scripts/experiments/evaluate_milestones.py \
  runs/feedback-gold-1000-seed1 "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json \
  --milestones 150 350 450 550 650 750 850 \
  --baseline-runs runs/baseline-qwen3-30b-a3b-400 runs/baseline-qwen3-30b-a3b-400-seed1 \
  --evaluation-gpus 0 1 2
```

The training prefix must already be audited. This runner only evaluates frozen
libraries; it does not resume training or update skills. Evaluation directories
use the case that created the library, which may precede the requested milestone
when intervening cases left the library unchanged.

## Reflection without evaluator feedback

Pass **both** `--feedback-mode trajectory-only` and the appropriate
`--feedback-config` to the sequential learning command:

| Skill updater | Feedback configuration |
| --- | --- |
| Qwen3-30B-A3B-Instruct-2507-FP8 | `configs/feedback-trajectory-only-64k.toml` |
| Qwen3.8-27B-FP8 | `configs/feedback-qwen38-trajectory-only-64k.toml` |

The mode hides correctness and gold labels in the current case and readable
training history; the configuration supplies a prompt that does not assume
those signals are available. Changing only the prompt does **not** hide feedback.
Private scoring is retained for analysis. The stronger updater still needs its
own endpoint and serving manifest, as described below.

Both configurations retain 64K reflection context, 4,096 output tokens, 20 steps
and 900 seconds. The stronger model retains its recorded `low` reasoning setting.
Configuration availability is not an experiment result: the current
[feedback-value protocol](../results/feedback-value-protocol.md) runs
trajectory-only **self-update**. The
[stronger-updater follow-up](../results/stronger-trajectory-only-protocol.md)
is planned separately and requires deployment validation before launch.

## Independent skill-update model

Keep `learning.toml` for diagnosis and use `feedback-qwen38-64k.toml` for the
Qwen3.8 editor, with low reasoning effort and 64K context from case one. Both
models retain 4096 output tokens per call, 20 steps per session, and 900 seconds.
The prompts, clinical tools, feedback, and skill limits are unchanged.

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json \
  --config configs/learning.toml --feedback-config configs/feedback-qwen38-64k.toml \
  --endpoint http://127.0.0.1:8000/v1 --serving-manifest /path/to/solve-serving.json \
  --reflection-endpoint http://127.0.0.1:8001/v1 \
  --reflection-serving-manifest /path/to/reflection-serving.json \
  --checkpoints 100 250 500 1000 --stop-after 100 --output runs/stronger-editor-seed1
```

Use a separate `--limit 3` output for the pilot. Omit `--continue-from` to start
with empty skills. Resume formal training with the same arguments plus `--resume`
and a larger `--stop-after`. Both servers use engine seed 1 for training. Keep
sampling at temperature 1.0, top-p 0.95, top-k 20. Record each service separately
with `scripts/serving/record.py`; use `--no-thinking` for the solver only.
`scripts/serving/start_local.py` starts one pinned service in `.venv-serving`,
records its PID/command, and accepts explicit physical GPU IDs, port, model cache,
and a fresh log directory. Its candidate memory settings require validation.

The new manifest schema records both model revisions and services. Resume permits
PID changes, but rejects changes to either service's model files, inference flags,
seed, software, or GPU allocation. Runs from older source commits should resume
with their original code. The audit remains compatible with historical manifests.

Evaluate the largest reached predefined checkpoint with the original MoE and
engine seeds 0 and 1, all 400 holdouts, and a frozen skill snapshot. Historical
80.5% is a reported reference until its baseline artifacts are available locally;
it is not a newly audited measurement. Do not select the checkpoint using holdout
scores. Save all intermediate libraries for subsequent evaluations.

For a time-bounded three-GPU window, `scripts/experiments/stronger_editor_window.py`
uses a verified pilot artifact, restarts both training services at seed 1, and
trains toward 100/250/500/1000 in order. Its explicit `--train-until` Unix deadline
requests a stop between cases. Before advancing to another checkpoint it records
an elapsed-time estimate with a 20% allowance. It then evaluates the largest
reached predefined checkpoint with three single-GPU MoE replicas, one case per
replica, for each of seeds 0 and 1. It saves the selection before any holdout
results and retains the explicit training resume command. Original baseline
artifacts are optional for this runner: without them, the historical 80.5% figure
is labeled as a reported reference rather than an audited local baseline.

The exported `resume-command.json` omits the completed window's `--stop-file`,
so its retained pause marker cannot immediately stop the next session. Start
matching training services and record their fresh serving manifests before
resuming; update the two serving-manifest paths in the command accordingly.
For a new time limit, pass a fresh stop-file path and manage its deadline.

Keep model caches, large environments, `runs`, and `artifacts` on scratch on
quota-limited clusters. The latter directories may be symlinks and remain ignored
by Git. A scratch filesystem may have a retention policy; copy completed artifacts
to authorized durable storage before their retention period expires.

If both holdout evaluations and their audits completed but final server cleanup
interrupted report creation, recover the report without rerunning inference:

```bash
.venv-harness/bin/python - <<'PY'
from pathlib import Path
from scripts.experiments.stronger_editor_window import read, write_evaluation_report
control = Path('artifacts/stronger-editor/formal-window')
write_evaluation_report(control, read(control/'selected-checkpoint.json'),
                        read(control/'evaluation-results.json'))
PY
```

This requires both seeds, 400 audited cases each, and summaries matching the
saved evaluation results. Retain the original controller error log. The report
also counts failed or incomplete sessions; they remain in the denominator.

### Single-GPU sequential serving

A separate two-case pilot on one A100 40GB verified the pinned MoE solver at
16K and Qwen3.8 editor at 64K, both TP=1. The editor retains a CPU weight backup
with vLLM sleep level 1; the ordinary-allocator solver is stopped after diagnosis
and restarted before the next case. The editor also passed a synthetic request
with 60,060 prompt tokens. Solver sleep mode failed during FP8 Marlin weight
repacking on this machine, so the verified path uses ordinary solver restarts.

The pilot published a validated library after case one. Case two loaded that
same library and submitted a validated no-change decision. A completed-run resume
made no model calls and preserved every step; all 92 audited case files matched
the durable archives. The second complete case took 437 seconds, including a
309-second solver restart, using the serving environment on shared storage.
These are feasibility measurements from two training cases, not accuracy results
or a guarantee of steady-state throughput.

The wrapper calls the unchanged diagnosis and reflection implementations. Model
activation happens before each session's existing 900-second timer and remains
included in the enclosing case time. Per-call output remains 4,096 tokens and
both sessions retain 20 steps. Each solver restart resets its seed-1 random-number
stream; record this deployment transition when comparing with continuously
running servers. Start the formal editor with a fresh seed after the pilot.

From the repository root, use a recorded solver template containing `argv`,
`environment`, `endpoint`, `model`, `revision`, and `gpu_ids`. Its command must use
the ordinary allocator. Initially start and record both endpoints while the
editor sleeps; then invoke:

```bash
.venv-harness/bin/python -m scripts.experiments.single_gpu_learning \
  --switch-log /path/to/control/switches.jsonl \
  --lock-file /path/to/control/gpu.lock \
  --solver-restart-template /path/to/control/solver-template.json \
  -- "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json \
  --config configs/learning.toml \
  --feedback-config configs/feedback-qwen38-64k.toml \
  --endpoint http://127.0.0.1:8000/v1 \
  --serving-manifest /path/to/control/solve-serving.json \
  --reflection-endpoint http://127.0.0.1:8001/v1 \
  --reflection-serving-manifest /path/to/control/reflection-serving.json \
  --output /node-local/path/to/run \
  --checkpoints 100 250 500 1000
```

Use the existing continuation protocol for an audited completed prefix; do not
bypass hardware resume checks to overwrite an earlier run's manifest. Keep the
original prefix, export metadata, and audit hashes. For a relocated unchanged
copy, `audit_learning.py --recorded-root ORIGINAL_ABSOLUTE_ROOT` checks the
recorded path references against that original root while verifying artifact
bytes at the new location. It does not repair or rewrite traces.

`scripts.experiments.mirror_learning` archives committed steps and referenced
skill versions from local disk to durable storage, verifying each archive copy
before publishing its index. It omits uncommitted steps until they finish. Pass
`--source`, `--destination`, and optionally `--process-record` to mirror while a
recorded process runs. Restore indexed archives into their `relative_directory`
under the restored run root, retain the root metadata, and run the normal audit
with the recorded runtime root. Keep clinical artifacts outside Git.

Both archive helpers use GNU tar and gzip with numeric owners, avoiding repeated
user/group database lookups on cluster hosts. For completed holdout cases, use
`python -m scripts.experiments.mirror_cases --source RUN --destination DURABLE`;
add `--process-record RECORD` to mirror while a recorded process runs. After the
standard experiment audit finishes, repeat the command with `--verify` to check
every archived audited file, the complete case count, and the manifest binding.
Do not request archive verification before the standard audit exists. Storage
metadata from a restored runtime does not overwrite the new archive index.

## Correct/incorrect feedback without a gold diagnosis

Use a new empty-library run for this condition; do not inherit skills or history
learned with gold feedback. Keep the same MoE, ordered split, diagnosis budgets,
64K reflection window and scalar correctness scorer:

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning \
 "$CDM_ARCHIVE" --split splits/train1000-holdout400-seed42.json \
 --config configs/learning.toml --feedback-config configs/feedback-score-only-64k.toml \
 --feedback-mode score-only-trajectory \
 --endpoint http://127.0.0.1:8000/v1 --serving-manifest "$SERVING_MANIFEST" \
 --stop-after 100 --checkpoints 100 250 500 1000 --output "$NEW_RUN"
```

The feedback mode is recorded in the run manifest and protected on resume.
Private scored predictions retain the gold diagnosis for auditing. The model's
initial reflection message, `read_case`, and `list_history` expose correctness
without explicit gold labels or additional evaluator fields. Full clinical
trajectories, the model's own submitted answers, and its new library remain
available. The reflection prompt and `read_case` description state this evidence
boundary. Correct feedback still confirms the model's submitted diagnosis;
this is weaker supervision, not an unsupervised condition. Scalar scoring stays
1/0; this experiment changes the information supplied during reflection.

## Clinical-guideline feedback

Use `feedback-gold-guideline-64k.toml` together with
`--feedback-mode score-gold-guideline-trajectory`. This attaches the fixed guideline
for the completed training case's gold diagnosis only during reflection. New runs
use native skill discovery/loading, a 12-skill cap, no byte cap and optional
`rationale`. See the [complete rerun recipe](GUIDELINES_RERUN.md)
for preflight, seeds, frozen confirmation evaluation and provenance.
