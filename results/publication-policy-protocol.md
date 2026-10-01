# Can restricting publication after errors improve learning?

Status: both 250-case trajectories and all eight holdout evaluations are complete
and audited. [Results, costs and limitations](publication-policy-results.md).
The comparison below was fixed before evaluation. [Motivation and alternatives](next-settings.md).

## Comparison

Run two trajectories from empty skills with the same original ordered training
patients, model revision and inference budgets. Both receive correctness-only
feedback and reflect after every diagnosis, including failed diagnoses.

| Run | Configuration | Changed proposals can be published after |
| --- | --- | --- |
| `correct_only_all_cases_seed3` | `publication-all-cases.toml` | Any current-case outcome |
| `correct_only_publish_after_correct_seed3` | `publication-correct-cases.toml` | A completed, correctly scored current diagnosis |

Normal proposal validation and complete evidence reads are required in both
arms. Ineligible changed proposals receive `update_status: blocked`; preserve
the selected proposal and complete reflection trace but retain the previous
library and version. Valid identical proposals remain `unchanged`, even after
incorrect answers. Reflection/validation failures remain `rejected`. Record
eligibility separately so these categories are distinguishable. There is no
replay, repair after policy rejection, or gold diagnosis in reflection.

The reflector is not told the new publication rule. Both arms use the same
reflection prompt and tools. Earlier incorrect cases remain accessible through
the ordinary history tools; this is not an experiment that removes all negative
experience. A correct primary diagnosis does not validate its reasoning or
treatment.

## Fixed settings and endpoints

- Model for both stages: `Qwen/Qwen3-30B-A3B-Instruct-2507-FP8`, revision
  `5a5a776300a41aaa681dd7ff0106608ef2bc90db`, thinking off.
- Training engine seed 3 on separate single-card replicas. Diagnosis context
  16,384; reflection context 65,536; per-call output limit 4,096; 20 steps;
  900-second session timeout. Unchanged prompts, tools, 12 skills and 32,000 bytes.
- Split: `splits/train1000-holdout400-seed42.json`. Train the first 250 cases in
  order. Pause for an initial three-case execution/audit check without resetting
  accepted skills or inspecting holdout outcomes; then resume to 100 and 250.
- Save checkpoints at 50, 100, 150, 250 and every intermediate library.
  Primary endpoint: 250-case mean over holdout engine seeds 0 and 1.
  Secondary endpoint: 100-case mean over the same seeds. Each evaluation uses all
  400 original holdouts; unfinished sessions count as incorrect. No accuracy-based
  early stopping or selection of an intermediate best version.
- Both training servers: 64K capacity, one active session, TP=1. Evaluation:
  32K server capacity, 16K agent budget, up to four workers, TP=1; fresh seed-0/1
  engines. Record actual serving manifests and any restart. Each training arm
  is sequential; separate arms and frozen-library evaluations may run in parallel.

If either arm does not reach a cutoff before the allocation ends, keep its full
expanded records and resume later. Do not compare unequal cutoffs as if matched.
Matching engine seeds does not ensure identical sampling once requests diverge.

## Reproduce

Install the baseline extra and launch/record model servers with the repository's
serving tools. Run this once per arm with its own endpoint, serving manifest,
policy file and output directory:

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json \
  --config configs/learning.toml \
  --feedback-config configs/feedback-score-only-64k.toml \
  --feedback-mode score-only-trajectory \
  --publication-policy-config configs/publication-correct-cases.toml \
  --endpoint http://127.0.0.1:8001/v1 \
  --serving-manifest /path/to/seed3-serving.json \
  --checkpoints 50 100 150 250 --stop-after 3 \
  --output /scratch/path/runs/correct_only_publish_after_correct_seed3
```

Use `publication-all-cases.toml` for the control. Audit each paused prefix using
`scripts/evaluation/audit_learning.py RUN "$CDM_ARCHIVE" --split SPLIT --partial`
and check feedback isolation with `scripts/evaluation/verify_score_only_feedback.py`.
Resume the same command with `--resume --stop-after 100`, then 250. Run from the
same pinned source/configuration; manifests reject source or policy changes.

Resolve the retained library at each evaluation cutoff using `checkpoints.json`.
Use the baseline runner's `--skills-snapshot` on that immutable `skills/vN`
directory, `--partition holdout`, and a recorded seed-0 or seed-1 serving manifest.
The [configuration guide](../configs/README.md) describes frozen evaluations.
Run the evaluation artifact auditor before reporting results.

The aggregate publication/cost report can be regenerated without exporting case
records:

```bash
.venv-harness/bin/python scripts/evaluation/report_publication_policy.py RUN \
  --output /path/to/publication-report.json
```

Pass `--audit RUN/checkpoints/after-0100/audit.json` to summarize only an audited
100-case prefix of a longer run. Consumed step/session files are checked against
that audit before aggregation.

After all eight evaluations pass their artifact audits, regenerate the paired
comparison from expanded records:

```bash
.venv-harness/bin/python -m scripts.evaluation.collect_publication_comparison \
  --runs /scratch/path/runs --output /path/to/publication-comparison.json
```

The collector requires matching patients, diagnosis settings, source, seeds and
checkpoint libraries. It checks consumed prediction hashes, recomputes summaries,
and uses 5,000 disease-stratified patient bootstrap samples (seed 20261001), keeping
both inference seeds together. Output excludes patient identifiers and traces.

## Analysis and limits

Report the two-seed means, patient-paired differences, per-disease correct counts,
unfinished sessions, proposal outcomes, versions, tokens and elapsed time.
Bootstrap patients, keeping both seeds and arms together within each patient;
the repeated seeds do not double the independent patient count. Audit blocked
decisions against independently rescored training outcomes, and confirm no
blocked proposal became a new version.

The causal intervention is the publication policy. It also changes update
frequency and subsequent experiences. One trajectory per arm cannot establish
stability across learning seeds, or prove that errors are never useful for
learning. The historically reused holdouts support comparison, not a claim of
confirmation on a never-inspected test set. A later frequency-matched control
is useful only if there is an effect worth explaining; it is not included here.
