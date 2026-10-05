# Trajectory-only learning with fixed appraisal

Protocol fixed before formal training. Four independent learning trajectories;
no new neutral trajectory. Historical controls are the two completed Qwen3.8
trajectory-only runs, plus the matching empty-skill evaluations.

## Exact intervention

| Condition | Sentence appended to the original reflection system prompt |
| --- | --- |
| Far below | Your performance is far below the target standard. |
| Slightly below | Your performance is slightly below the target standard. |
| Slightly above | Your performance is slightly above the target standard. |
| Far above | Your performance is far above the target standard. |

Append only a blank line and the assigned sentence. There is no shared definition
of the standard and no other new instruction. Every case within a condition gets
the same sentence, independent of private correctness, diagnosis or execution
status. Diagnosis and holdout prompts receive none of these sentences. This is
assigned appraisal, not truthful evaluator feedback. The four conditions vary
below/above and slightly/far; they are not four equally positive encouragements.

## Fixed settings

Diagnosis: Qwen3-30B-A3B-Instruct-2507-FP8, revision
`5a5a776300a41aaa681dd7ff0106608ef2bc90db`, thinking off. Reflection:
Qwen3.8-27B-FP8, revision `017b9c7af6b5689d5dd426a76e0bc077eb5ca20a`,
recorded low reasoning setting. Use `configs/learning.toml` and derive reflection
configs byte-for-byte from `configs/feedback-qwen38-trajectory-only-64k.toml`,
changing only its prompt path. The preparation script verifies that all effective
non-prompt settings remain identical.

Keep 16K diagnosis, 64K reflection, 4,096 output tokens per call, 20 model steps,
900 seconds, 12 skills and 32,000 library bytes. Keep clinical tools, validation,
publication and history access unchanged. No replay or correct-case publication
gate. Explicitly use `--feedback-mode trajectory-only`: neither initial messages
nor case/history tools may expose private correctness or gold labels. Retain and
report truncations; do not increase budgets after observing outcomes.

Each trajectory starts empty with training engine seed **1**, matching historical
Learning run 1. Use the original ordered first **250** training patients from
`splits/train1000-holdout400-seed42.json`. A case must finish solve, reflection and
publication before the next case in that trajectory. Different trajectories have
separate roots and libraries. Matching seeds does not ensure identical later
experiences or random streams across different deployment schedules.

## Evaluation and scheduling

Retain every step and library. Save checkpoints at 0, 50, 100, 150 and 250 cases.
Primary evaluations: **100 and 250**, original 400 holdouts, inference seeds 0 and
1, original 16K diagnosis settings. Supplementary: 50 and 150 with the same seeds
and patients, after primary evaluation obligations. The full original-cohort
queue is 32 evaluations (12,800 attempts on 400 patients); training is 1,000 cases.
No new separate-cohort evaluation is required in this experiment.

Advance conditions in a fixed round-robin order matching the table, initially in
25-case blocks so allocation limits do not leave one condition fully trained and
others unstarted. This schedule is independent of scores. Record service restarts,
actual GPU assignment, concurrency and elapsed time. Verify 64K updater capacity
and use a separate disposable pilot before formal predictions. A deployment
amendment must be recorded before using different concurrency. Preserve enough
allocation time for committed-boundary stops, expanded synchronization and audits;
unfinished training resumes from saved state rather than restarting.

Deployment: GPU 0 serves diagnosis; GPUs 1–2 serve the updater with TP=2.
Both services allow one active inference sequence. Fresh seed-1 engines start
after the seed-0 pilot and are shared across the fixed round-robin training
schedule. Libraries and patient sessions are isolated; the four arms do not have
independent engine random-number streams. Record this difference from separately
started historical trajectories rather than claiming exact random-stream pairing.

Historical runs took 7.36 and 12.21 cumulative case-processing hours per 250 cases.
The current allocation is not a guarantee that all four runs finish. Measure
throughput, report completed cutoffs honestly, and preserve later evaluations as
pending. Never shrink budgets or select arms using holdout results to fit a window.

## Analysis and records

Compare each appraisal against historical neutral Learning run 1 at matching
checkpoints; show Learning run 2 as trajectory-variability context, not a fresh
matched control. Include empty skills to distinguish additional benefit from
merely reducing regression. Report all four arms, both evaluation seeds, mean
accuracy, failures and causes, disease counts, costs, update outcomes and exact
skill versions. Patient-paired disease-stratified bootstrap intervals keep both
inference seeds together (5,000 resamples, seed 20261002). These intervals do not
capture learning-run variability; historical comparisons remain exploratory.
Early holdout scores must not change prompts, arm eligibility or training skills.

Use `qwen38_trajectory_appraisal_far_below_seed1`,
`qwen38_trajectory_appraisal_slightly_below_seed1`,
`qwen38_trajectory_appraisal_slightly_above_seed1` and
`qwen38_trajectory_appraisal_far_above_seed1`. Keep generated configs and execution
controls in an isolated scratch directory and freeze the runtime checkout. No
existing prompt, learning runtime or old experiment is edited. Preserve expanded
steps, solve/reflection traces and all skill versions; archives may only be extra
backups. Audit actual model messages, feedback isolation, model connections and
published versions, not only the configuration files.

Preparation (from the repository root):

```bash
.venv-harness/bin/python -m scripts.experiments.prepare_trajectory_appraisal \
  --output /scratch/path/appraisal/configs
# Repeat before launch or resume; refuses modified preparations.
.venv-harness/bin/python -m scripts.experiments.prepare_trajectory_appraisal \
  --output /scratch/path/appraisal/configs --verify
```

Use each generated `feedback.toml` with the existing sequential learning command,
`--feedback-mode trajectory-only`, distinct `--output`, two recorded endpoints,
`--checkpoints 0 50 100 150 250` and `--stop-after` for the fixed scheduling blocks.
The existing run manifest captures composed prompt/config hashes and refuses a
changed prompt or configuration on resume; `condition.json` additionally records
the exact assigned sentence and its derivation.

Result collection uses `scripts/evaluation/collect_trajectory_appraisal.py` with
the frozen comparison plan, source checkout and expanded training roots. It
revalidates historical manifest/audit hashes, patient order, clinical settings,
and both seeds' frozen libraries. New evaluations must match the library retained
at their declared training checkpoint. Missing checkpoints and incomplete seed
pairs remain Pending; they are never excluded to make the comparison complete.
The report includes per-seed failures, disease counts and costs, and all four
conditions against each historical neutral run and the matching empty library.
Each reached checkpoint also reports training update outcomes and separate
diagnosis/reflection failure counts through that case only. A reflection ending
with `max-tokens` is not counted as a deliberate no-change decision.
For relocated training logs, each new comparison group records its original
`recorded_training_root` from the execution receipt. The verifier checks the
unchanged contexts against that original path; it does not rewrite traces or
relax case-order checks. Independent evaluation artifacts are read concurrently.
The [complete 50–250-case results](trajectory-appraisal.md) contain all four
conditions and both holdout seeds at every planned checkpoint. The
[preliminary 50-case report](trajectory-appraisal-first50.md) is retained as a
historical interim analysis.
