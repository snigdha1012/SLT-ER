# Validate proposed skills on earlier training patients

**Status: completed through 250 training cases and four audited holdout runs.**
[Results and costs](replay-gate-results.md). The protocol below was fixed before
the new learning run's holdout evaluation; no acceptance rule was changed.

## Question

Can a small training-only performance check prevent harmful skill updates during
learning, without manually choosing which rule to delete or restore?

The diagnosis and reflection models are both
**Qwen3-30B-A3B-Instruct-2507-FP8**, revision
`5a5a776300a41aaa681dd7ff0106608ef2bc90db`. Reflection receives correctness-only
feedback. Diagnosis uses 16K context, reflection 64K, both with a 4,096-token
per-call output limit, 20 steps and no thinking. Prompts, clinical tools and the
12-skill/32,000-byte capacity remain unchanged.

## Publication rule

1. Solve the next training patient and reflect using the existing process.
2. The agent submits one candidate that passes the existing format and load tests.
3. Select up to eight **strictly earlier training patients**, without replacement.
   Rank their zero-based positions by SHA-256 of
   `selection_seed:current_position:previous_position`, retain the eight lowest
   hashes, then evaluate in chronological order. The selection seed is 20261001.
   Selection never uses diagnosis labels, previous scores or holdout results.
4. Diagnose each selected patient twice with the current library and twice with
   the candidate: at most 32 fresh sessions per changed candidate. Both libraries
   receive the same patients and diagnosis budgets. Score completed diagnoses
   with the existing metric; incomplete/step-budget sessions count as incorrect.
5. Publish if the candidate's total correct count is **at least** the parent's.
   Reject a lower score and retain the parent. Ties pass. This is a heuristic
   safeguard, not a statistical significance test.

The first training patient has no earlier patients, so its valid candidate passes
without replay. Unchanged libraries also skip replay. Rejected/invalid reflection
proposals never reach this gate. The reflector receives no replay scores or
opportunity to revise against this small buffer. Later cases load the library
actually retained. Replay cases are not appended to reflection history.

## Execution and reproducibility

The first run starts empty, uses the saved training order in
[`train1000-holdout400-seed42.json`](../splits/train1000-holdout400-seed42.json),
and targets 250 training patients. The training engine seed is 3. Pause first
at 25 cases to audit isolation, decisions, recovery and cost. If that check
passes and allocation time permits, resume the same trajectory; do not change
the acceptance rule based on results. Preserve checkpoints at 50, 100, 150 and
250; evaluate 100 and 250 first on the original 400 holdouts, using fresh
inference engine seeds 0 and 1. Additional evaluations require separate labels.

Use three single-card replicas: GPU 0 for sequential solve/reflection (64K server
capacity; diagnosis remains 16K), GPUs 1 and 2 for replay (32K server capacity,
16K agent budget), replay engine seeds 101 and 102. Each replay endpoint handles
one session at a time. Tasks are ordered by patient position then sample number
and distributed round-robin to endpoints; parent/candidate order alternates.
The two samples are stochastic calls, **not** matched request seeds. Engine seeds
and request order support reproducibility but do not guarantee bitwise-identical
generation, especially after a server restart.

Each step retains `replay/plan.json`, `replay/decision.json`, and expanded sessions
under `replay/cases/`. Plans record both library hashes, selection, settings and
endpoints. Decisions record scores and token/session-time costs. Standard
`step.json` records whether the gate accepted or rejected publication. The
learning audit recomputes replay scores and checks publication against them.
Completed replay calls are reused after interruption only with an identical plan;
partial or infrastructure-failed calls remain expanded under `interrupted/`.
Infrastructure errors stop the run rather than silently accepting an outage.
Reported decision costs cover its scored sessions; retained failed/retried
sessions must be reported separately in any final cost comparison.

## What this can establish

This adds **training feedback and compute**. It is a distinct setting, not the
original correctness-only condition with identical resources. The extra private
scoring uses training labels; gold labels are never passed to the reflection
model. The gate's benefit must be assessed on holdout, not inferred from passing
its own replay buffer. Small buffers can miss harms, reject useful updates due to
sampling noise, or encourage overfitting to past patients.

Compare the new trajectory with both saved correctness-only trajectories as an
exploratory comparison. A single new trajectory cannot isolate the gate from
training randomness or prove robustness. Report gate rejection/tie rates,
per-sample score disagreement, extra tokens and runtime alongside holdout scores.
Do not present a higher replay score as evidence of better unseen-patient accuracy.

## Run

Install the Harness extra and start/record the three pinned model servers as in
the [configuration guide](../configs/README.md). Then:

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json \
  --config configs/learning.toml \
  --feedback-config configs/feedback-score-only-64k.toml \
  --feedback-mode score-only-trajectory \
  --endpoint http://127.0.0.1:8000/v1 \
  --serving-manifest /path/to/learning-serving.json \
  --update-gate-config configs/update-gate-replay.toml \
  --replay-endpoint http://127.0.0.1:8001/v1 \
  --replay-serving-manifest /path/to/replay-1-serving.json \
  --replay-endpoint http://127.0.0.1:8002/v1 \
  --replay-serving-manifest /path/to/replay-2-serving.json \
  --checkpoints 50 100 150 250 --stop-after 25 \
  --output /scratch/path/to/correct_only_replay_01
```

Use the same command with `--resume --stop-after 250` to continue. Omit all three
replay-related flags to reproduce the original publication behavior. To create
a different gate configuration, copy the TOML into a new named file and start a
new run; do not edit settings for a saved run.

Implementation: [configuration and gate](../src/clinical_skill_loop/learning/replay.py),
[sequential integration](../src/clinical_skill_loop/experiments/learning.py),
[audit](../src/clinical_skill_loop/evaluation/replay.py),
[synthetic tests](../tests/test_replay.py).

After the standard learning audit, summarize gate outcomes, repeated-call
disagreement and added inference cost with:

```bash
.venv-harness/bin/python scripts/evaluation/report_replay_gate.py \
  /scratch/path/to/correct_only_replay_01 --output /scratch/path/to/replay-report.json
```

The [reporter](../scripts/evaluation/report_replay_gate.py) checks the hashes of
the artifacts it reads against the audit. It can summarize a saved checkpoint
audit while training continues, using `--audit PATH`. Replay score improvements
are not holdout results and should not be presented as such.
