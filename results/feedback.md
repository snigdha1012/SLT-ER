# MoE feedback comparison: protocol, audits and detailed results

[Back to the main results](../README.md#results)

### Correctness-only versus gold-diagnosis feedback at 100 cases

This separate run starts with empty skills and uses the original MoE for both
solving and reflection, with thinking off. It uses the same ordered training
prefix and 400 holdouts as the MoE gold-feedback control above. Reflection has
64K context from case one; diagnosis has 16K. Output, step and time budgets
remain 4,096 tokens, 20 steps and 900 seconds, with at most 12 skills and
32,000 UTF-8 bytes. The feedback condition removes the explicit gold diagnosis
from the initial reflection message, case-reading tool and history tool.
Clinical observations, the model's own answer and binary correctness remain.
The score-only reflection prompt describes this reduced feedback.

| Feedback / reference | Seed 0 | Seed 1 | Mean accuracy |
| --- | --- | --- | --- |
| Empty MoE skills | 82.00% (328/400) | 79.50% (318/400) | 80.750% |
| MoE: score + gold diagnosis + trajectory | 85.75% (343/400) | 86.00% (344/400) | 85.875% |
| MoE: correctness + trajectory | 86.25% (345/400) | 86.50% (346/400) | **86.375%** |

**Observed result:** correctness-only feedback is competitive with gold-diagnosis
feedback at this checkpoint: +0.500 percentage points versus the gold condition
and +5.625 points versus empty skills. This does not establish that removing
the gold diagnosis improves learning, or that the two conditions are equivalent.
A descriptive paired patient bootstrap (20,000 resamples, keeping both seeds
of each patient together) gives a 95% interval of [-3.125, +4.125] points for
the difference from gold feedback and [+2.125, +9.125] from empty skills.
These intervals condition on the trained libraries; there is only one learning
trajectory per condition and 400 distinct holdout patients, not 800.

The correctness-only run published 35 updates, retained skills after 61 validated
no-change decisions and rejected four reflections for exhausting the step budget.
The case-100 library is v35 (version numbers are local to each run), with tree
SHA-256 `917aca840d2d051429a41730705c6f5e74b8bb5b78d5c5d5eb4fef97b999f856`.
Cumulative case-processing time was 2,723.316 seconds (45.4 minutes), excluding
startup and audits. Training used one A100 40GB, TP=1, seed 1 and a resident
64K service; each holdout seed used a fresh 16K service. Seed 0 had four error
sessions and one incomplete session; seed 1 had one error and two incomplete
sessions. All remain in the 400-case denominator and count as incorrect.
Training and both evaluations passed artifact audits; durable archives were
verified against their audited hashes.

**Leakage review:** recorded inputs for all 100 reflections were checked,
including 531 case-reading responses and 13 history responses. Initial feedback
and tool predictions matched the correctness-only allowlist; trajectory pages
matched the corresponding recorded training solve. Training and holdout patients
and admissions have no overlap. The 900 diagnosis sessions (100 training plus
800 holdout) had distinct session IDs and restricted clinical/skill tools;
reflection used only the five feedback tools. Both holdout runs retained the
same case-100 skill hash before and after every case, with zero skill updates.
No explicit gold-answer or holdout-feedback leakage was found in these checks.
This does not rule out model pretraining overlap or diagnoses appearing in the
original clinical observations. Correct feedback confirms the submitted answer,
so this condition still provides supervision.

The implementation and frozen experiment source are commit `1099a47`, using
[`configs/feedback-score-only-64k.toml`](../configs/feedback-score-only-64k.toml)
and `--feedback-mode score-only-trajectory`. Private gold labels remain in
scorer artifacts for audit, but are not exposed by the model's feedback tools.
To recheck recorded feedback on an unpacked run (with the package installed):

```bash
python scripts/evaluation/verify_score_only_feedback.py /path/to/run --limit 100
```

Use `--recorded-root /original/run/path` when checking a relocated copy. This
feedback checker complements the full learning/evaluation artifact audits;
it does not itself verify the split or holdout snapshots. Clinical traces and
detailed local reports remain outside Git. The exact evaluated 50/100/250-case
[skill libraries](skills/README.md#self-updated-skills) are published with their
original hashes and checkpoint provenance.

### Matched feedback comparison at 250 cases

The gold-feedback and correctness-only experiments have each completed **250 training cases and two audited holdout
runs**. Each resumed its own saved case-100 trajectory in the same training
order, without replaying cases or sharing skills. Both restarted a seed-1
training service after the case-100 evaluation. Reflection context was 64K
from the first case; diagnosis context, output/step/time budgets, model revision,
thinking mode, clinical tools and skill limits stayed fixed. The gold-feedback experiment used
its original frozen source checkout to preserve its recorded behavior.

| Feedback condition | Training cases | Library | Seed 0 | Seed 1 | Mean accuracy |
| --- | --- | --- | --- | --- | --- |
| Score + gold diagnosis + trajectory | 100 | v35 | 85.75% (343/400) | 86.00% (344/400) | 85.875% |
| Correctness + trajectory | 100 | v35 | 86.25% (345/400) | 86.50% (346/400) | 86.375% |
| Score + gold diagnosis + trajectory | 250 | v67 | 92.00% (368/400) | 91.25% (365/400) | **91.625%** |
| Correctness + trajectory | 250 | v85 | 79.50% (318/400) | 78.75% (315/400) | **79.125%** |

**Observed result:** the conditions are close at case 100 but diverge by case
250. Gold feedback rises 5.750 percentage points; correctness-only falls 7.250
points. Gold diagnosis feedback leads by **12.500 percentage points** at case 250, with
50 more correct diagnoses in each inference seed. This supports a benefit of
explicit gold feedback for these two learning trajectories at this checkpoint;
it does not establish that the effect generalizes across training runs or datasets.
Version numbers are local to each experiment, so their two v35 libraries are different.

A paired patient bootstrap (20,000 resamples, preserving both seeds per patient)
gives a descriptive 95% interval of [+9.125, +16.000] points for gold minus
correctness-only at case 250. The correctness-only change from case 100 has an
interval of [-10.875, -3.625] points; its difference from the local empty-library
mean (80.750%) is -1.625 points, interval [-5.250, +2.000]. These intervals
condition on the learned libraries and do not include training-run variability.
There is one trajectory per condition and 400 distinct holdout patients, not
800 independent patients. Holdout errors did not guide revisions or scheduling.

A post-hoc review of the gold-feedback experiment recomputed all 1,600 recorded answers at cases
100 and 250 with the frozen scorer. Counts matched all four summaries. The
review checked identical holdout cases and source observations, distinct
sessions, expected skill hashes, actual restricted tool catalogs and initial
messages, plus training-only reflection histories for all 250 training cases.
No explicit gold-answer exposure to the diagnosis sessions was found in these
checks. Failed sessions remained incorrect. This review does not rule out
pretraining contamination or diagnoses already stated in clinical observations.

The increase is concentrated in pancreatitis, rather than all four classes:

| Correct diagnoses with gold feedback | Cases per seed | Case 100: seeds 0 / 1 | Case 250: seeds 0 / 1 |
| --- | --- | --- | --- |
| Appendicitis | 178 | 169 / 168 | 167 / 167 |
| Cholecystitis | 81 | 77 / 77 | 73 / 75 |
| Diverticulitis | 46 | 40 / 40 | 43 / 42 |
| Pancreatitis | 95 | 57 / 59 | 85 / 81 |

On paired cases, seed 0 has 40 wrong-to-correct and 15 correct-to-wrong changes;
seed 1 has 35 and 14. Pancreatitis supplies 50 net additional correct answers
across the two seeds, while the total gain is 46. Local skill and call-log
inspection suggests a shift toward pancreatitis recognition and priority,
including broader use of imaging evidence. This is a descriptive mechanism
hypothesis, not a causal attribution to an individual skill. Some generated
rules are broad, forceful heuristics without clinical validation. Higher
cohort-label accuracy therefore does not establish clinically sound rules or
better treatment. This analysis did not revise skills or change the scheduled
retrospective evaluations; clinical logs and generated skill text stay local.

| Training outcome through case 250 | Gold feedback | Correctness-only |
| --- | --- | --- |
| Published updates | 67 | 85 |
| Validated no-change decisions | 181 | 158 |
| Rejected reflections | 2 | 7 |
| Cumulative case-processing time | 7,540.621 s | 7,739.486 s |
| Durable audited files verified | 36,392 | 36,229 |

Times exclude model startup, audits and holdout evaluation. Both training runs
passed artifact audits, and all four case-250 evaluations passed their audits
and durable archive verification. No evaluation changed the skills. Gold seed
0 had 394 completed sessions, five incomplete sessions and one error; gold seed
1 had 392 completed sessions, six incomplete sessions and two errors.
Correctness-only seed 0 had 398 completed sessions and two errors; seed 1 had
397 completed sessions, two errors and one incomplete session. All failures
count as incorrect in the 400-case denominators. Recorded initial feedback for
all 250 correctness-only cases, 1,265 case-reading responses and 30 history
responses passed the gold-isolation feedback check.

The case-250 comparison finished within the planned eight-hour work window.
No 500- or 1,000-case extension is scheduled in this experiment window. Those
remain predefined cutoffs for future continuation. All intermediate libraries
and case-100 evaluations are preserved. The historical gold run whose first
100 reflections used 16K is separate from this matched comparison.

### Additional checkpoints at 50 and 150 cases

**Retrospective backfill is complete:** after the gold-feedback and correctness-only case-250 evaluations passed audit,
the follow-up evaluated saved case-50 and case-150 libraries from each
experiment with seeds 0 and 1, using the same 400 holdouts. No further training was performed. These checkpoints were added
after the 100-case results were seen; they describe learning curves and are
not independent confirmation of a best checkpoint. This is additional work
beyond the initial work window: eight further 400-case evaluations, all completed and audited.

Completed retrospective evaluations:

| Feedback | Training cases | Seed 0 | Seed 1 | Mean accuracy |
| --- | --- | --- | --- | --- |
| Correctness-only | 50 | 86.50% (346/400) | 84.75% (339/400) | **85.625%** |
| Gold diagnosis | 50 | 83.50% (334/400) | 84.00% (336/400) | **83.750%** |
| Correctness-only | 150 | 81.00% (324/400) | 82.00% (328/400) | **81.500%** |
| Gold diagnosis | 150 | 91.00% (364/400) | 92.00% (368/400) | **91.500%** |

The correctness-only case-50 seed-0 run had 395 completed sessions, two errors
and three incomplete sessions; seed 1 had 396 completed sessions, three errors
and one incomplete session. All failures count as incorrect. Both artifact
audits and durable archive verifications passed. Both gold case-50 runs also passed
both checks, with all 400 sessions completed in each seed. At this checkpoint,
correctness-only leads by 1.875 percentage points; the direction differs from
the case-250 comparison. No additional training was performed.

Both correctness-only case-150 evaluations used the saved [v48 library](skills/self-update-correctness-only/v48)
and passed artifact audit and durable archive verification. Seed 0 had 398
completed sessions, one error and one incomplete session; seed 1 had 399 completed
sessions and one incomplete session. All failures count as incorrect. The mean
is 81.500%, down 4.875 percentage points from this arm's case-100 mean. Its decline
is already visible at case 150, before the 79.125% case-250 result. These are
retrospective measurements of one trajectory, not independent learning runs.

Both gold-feedback case-150 evaluations used the saved [v44 library](skills/self-update-gold/v44),
scoring 364/400 and 368/400 (mean 91.500%). Both completed all 400 sessions
and passed artifact audit and durable archive verification. Gold feedback leads
correctness-only by 10.000 percentage points at case 150. Its mean rises only
0.125 points further by case 250, while correctness-only falls another 2.375
points. These observations locate the divergence between the measured 100/150
checkpoints; they do not identify which skill change caused it.
