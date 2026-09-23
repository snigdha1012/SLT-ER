# Clinical Agent Improvement Loop

We study whether a clinical agent improves by repeating this loop, without
changing its model weights:

**Solve a case → receive feedback → reflect and update skills → use the updated
skills on the next case → repeat.**

Skills are Markdown files the agent can load for guidance—for example, how to
choose laboratory tests or interpret imaging findings. Each case starts a fresh
session; only the updated skills carry over, not previous conversations.

We compare different kinds of feedback to see which help this loop produce
useful skills and better diagnoses on unseen cases.

**Status:** Model baselines and the sequential run over 1,000 training cases are
complete, including two-seed holdout evaluations at ten continuation checkpoints
from 150 through 1,000 cases. The 100-case comparison of MoE self-reflection
and Qwen3.8 skill updates at the same 64K reflection budget is also complete,
with two-seed holdout evaluations for each arm. The matched MoE feedback
comparison is complete through 250 cases: gold-diagnosis feedback scores
91.625% and correctness-only feedback 79.125%, with both seeds audited.
Retrospective evaluations of both arms at 50 and 150 cases are in progress.

## Feedback Conditions

Each condition starts with an empty skill library and uses a separate training run.
The checkboxes mark completed experiments, not just available code.

- [x] **Score + gold diagnosis + full trajectory** — the first experiment. After
  submitting an answer, the agent reads its score, the correct diagnosis, all
  actions and observations, and its current skills. Earlier training logs are
  available for optional review. It decides whether to revise the library.
- [x] **Correct/incorrect only** — remove the explicit gold diagnosis while
  retaining the trajectory and the model's own answer. The first 100-case run
  and both holdout seeds are complete; see the comparison below.
- [ ] **Gold diagnosis with explanation** — add an explanation of the decisive
  evidence and the error, where a reliable explanation is available.
- [ ] **Solved examples or clinical guidelines** — provide reference material
  during reflection, with its provenance recorded.
- [ ] **Stronger-model critique** — use a separate, stronger model to identify
  specific reasoning or tool-use errors.
- [ ] **Process and cost feedback** — additionally assess tool selection,
  unsupported claims, redundant actions, tokens, or latency. Report these
  separately from diagnosis accuracy before combining rewards.

The first condition is supervised feedback, not just a scalar reward. Its scalar
score remains **1 for a correct primary diagnosis and 0 otherwise**; treatment
quality is not scored.

## Experiment

- **Data:** MIMIC-CDM, 2,400 cases covering appendicitis, cholecystitis,
  diverticulitis, and pancreatitis. The initial split uses **100 training cases and
  400 held-out cases**, with one admission per patient and no patient overlap.
  The continuation expands training to 1,000 patients while preserving the original
  training prefix and all 400 holdouts.
- **Clinical task:** Read the patient history, request examination findings,
  laboratory tests, and imaging through tools, then return a diagnosis and
  proposed treatment. Gold diagnoses are revealed only after training answers
  are submitted; holdout sessions never receive them.
- **Training:** Process cases sequentially in the saved order, initially 100
  and then extended to 1,000. Solve → score → reflect →
  test proposed skill changes through agent-callable validation tools, repair
  failures, submit a passing candidate, then start the next case in a fresh session.
  Unchanged libraries retain their version; only actual content changes create
  a new version.
- **Evaluation:** Evaluate frozen skill libraries on the same **400 holdouts**
  with **two engine seeds (0 and 1)**. The completed checkpoints are listed below.
  Identical libraries share an evaluation; empty libraries reuse the corresponding
  existing baseline. Holdout cases can run concurrently; training cases cannot.
  Holdout errors must not guide skill revisions.

## Baseline Results

Empty skill libraries, no learning. Each model ran twice on the **same 400 cases**
with engine seeds 0 and 1. Values below are the means of those two runs.

| Model | Diagnosis accuracy | Thinking |
| --- | ---: | --- |
| [Qwen3.8-27B-FP8](https://huggingface.co/Qwen/Qwen3.8-27B-FP8) | 84.50% | On |
| [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) | 76.25% | On |
| [Gemma4-12B-IT](https://huggingface.co/google/gemma-4-12B-it) | 74.50% | On |
| [Qwen3-30B-A3B-Instruct-2507-FP8](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507-FP8) | 80.50% | Off |

The score measures primary diagnosis only; treatment quality is not scored.
Failed or incomplete cases count as incorrect. This is not the full upstream evaluator.

These are two stochastic runs on the same patients, not 800 independent cases.
The [scorer](src/clinical_skill_loop/evaluation/diagnosis.py) defines the diagnosis metric;
the [Harness adapter](src/clinical_skill_loop/agent/harness.py) defines prompts and budgets.

## Skill-Learning Results

**One learning trajectory, 1,000 training cases, 192 nonempty library versions.**
Qwen3-30B-A3B-Instruct-2507-FP8 handled both diagnosis and skill updates using
score + gold diagnosis + full trajectory feedback. The first 100 cases produced
v1–v7; training then continued from v7 through case 1,000, ending with v192 and
12 active skills. These are two stages of the same trajectory, not independent
training runs.

Reflection context was **16K for cases 1–100 and 64K for cases 101–1,000**.
Diagnosis settings, the first 100 training cases, and all 400 holdouts stayed
unchanged. See [continuation commands](configs/README.md#extend-training-without-changing-the-holdout).

The table combines every evaluated library from both stages. "Created at" is
when the library content last changed; "Checkpoint" is the training position
represented by that snapshot. v7 was already created at case 58 and remained
unchanged through case 100. All scores use the same 400 holdouts per seed.

| Checkpoint | Library | Created at | Seed 0 | Seed 1 | Mean accuracy | Change vs empty |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 0 | Empty (v0) | 0 | 79.50% | 81.50% | 80.500% | — |
| 13 | v3 | 13 | 77.50% | 77.75% | 77.625% | −2.875 pp |
| 48 | v6 | 48 | 82.25% | 83.75% | 83.000% | +2.500 pp |
| 100 | v7 | 58 | 82.25% | 82.25% | 82.250% | +1.750 pp |
| 150 | v19 | 149 | 89.50% | 89.25% | **89.375%** | **+8.875 pp** |
| 250 | v55 | 250 | 86.75% | 87.00% | 86.875% | +6.375 pp |
| 350 | v96 | 347 | 83.25% | 84.50% | 83.875% | +3.375 pp |
| 450 | v123 | 450 | 85.25% | 85.00% | 85.125% | +4.625 pp |
| 500 | v137 | 500 | 84.00% | 87.00% | 85.500% | +5.000 pp |
| 550 | v149 | 546 | 80.25% | 78.25% | 79.250% | −1.250 pp |
| 650 | v164 | 648 | 85.00% | 86.50% | 85.750% | +5.250 pp |
| 750 | v172 | 737 | 85.00% | 82.50% | 83.750% | +3.250 pp |
| 850 | v179 | 802 | 87.00% | 85.25% | 86.125% | +5.625 pp |
| 1,000 | v192 | 999 | 85.75% | 86.25% | 86.000% | +5.500 pp |

The 150, 350, 450, 550, 650, 750, and 850 checkpoints were added after training,
using saved libraries without further skill updates. All 26 learned-library
holdout runs passed artifact audits; the two empty-library runs were reused.
Failed or incomplete diagnosis sessions count as incorrect. Passing an artifact
audit does not mean every agent session succeeded.

**What the results show:** the final library improves on the empty baseline by
5.5 percentage points, but improvement is not monotonic. v19 has the highest
measured mean; it was selected among multiple checkpoints on these same holdouts,
so its advantage needs confirmation on independent data. Two inference seeds
measure neither independent patients nor independent learning trajectories.
The context change at case 101 also prevents isolating the effect of more
training cases from the effect of more reflection context.

**Reflection failures remain a bottleneck:** 192 updates, 455 validated no-change
decisions, and 353 rejected reflections across 1,000 cases. The first 100 cases
had 65 rejections. Of the 288 rejections in the next 900 cases, 282 exceeded the
64K context window, three exhausted the step budget, and three did not submit a
validated proposal. Rejections are not intentional decisions to retain skills.

The [comparison script](scripts/evaluation/compare_skills.py) generates local
reports with per-seed scores, timing, GPU counts, replicas, tensor parallelism,
concurrency, and paths to audited runs. Clinical traces and generated skills
stay local.

## Stronger Skill-Update Model

**The fixed 100-case comparison is complete; the 1,000-case comparison remains
unfinished.** Does using Qwen3.8 instead of the MoE to update skills help the
same MoE diagnosis agent? This tests direct skill editing by the update model,
rather than the separate critique-only feedback condition above. Both new arms
start with empty libraries and use 64K reflection context from case one.

The first fixed checkpoint, v23 (created after case 98 and retained at case 100),
was evaluated on all 400 holdouts with both engine seeds:

| Training cases | Library | Seed 0 | Seed 1 | Mean | Change vs reported empty baseline |
| --- | --- | --- | --- | --- | --- |
| 100 | v23 | 89.25% (357/400) | 91.25% (365/400) | 90.25% | +9.75 pp |

Both evaluations passed artifact audits. Each had one failed or incomplete
session, counted as incorrect in the full 400-case denominator. Training produced
23 published updates, 68 validated no-change decisions, and 9 rejected reflections;
all nine stopped at the per-call 4,096-token output limit. Cumulative training-case
processing time was 10,189.619 seconds. Each holdout evaluation took approximately
21 minutes using three independent single-GPU MoE replicas, one case per replica.
These timings exclude model startup and artifact audits.

A subsequent local empty-library baseline used the same MoE revision, prompts,
case order, sampling settings, and solve budgets on those 400 holdouts:

| Library | Seed 0 | Seed 1 | Mean |
| --- | --- | --- | --- |
| Empty, local repeat | 82.00% (328/400) | 79.50% (318/400) | 80.75% |
| Fixed case-100 v23 | 89.25% (357/400) | 91.25% (365/400) | 90.25% |

The local difference is +9.50 percentage points. Both empty-library runs completed
all 400 sessions and passed artifact audits; compressed durable copies were also
checked against the audited case-file hashes. The repeat used one A100 replica,
whereas v23 used three, so request scheduling and random-number consumption were
not matched. It supplements the historical reference, not a matched editor-model
control. An earlier attempt failed during Harness initialization before model
requests; that attempt is retained separately. The complete repeat used node-local
runtime storage with completed cases archived to scratch.

The checkpoint was chosen from elapsed-time projections before evaluating it.
This is one learning trajectory, with two inference seeds on the same patients.
The 80.5% reference is the previously reported historical baseline; its original
artifacts were unavailable on this machine. The old self-editor run also used
16K reflection context for its first 100 cases, whereas this run used 64K from
case one. These results do not establish a controlled editor-model effect.
The 1,000-case comparison remains unfinished. The stronger-editor trajectory
was transferred after case 114 (v30) and has completed and audited 250 training
cases: 58 updates, 154 validated no-change decisions and 38 rejected reflections.
The retained library is v58, created at case 243, with seven skills. Seed 0
completed all 400 holdouts and passed audit (354/400, 88.50%; one incomplete
session counted as incorrect). Seed 1 remains pending, so there is no two-seed
case-250 result yet. The verified first 114 cases are retained without replay. Continuation uses three
A6000 GPUs: one TP=1 MoE solver and a TP=2 Qwen3.8 editor. The hardware change
and restarted inference RNG stream at case 115 distinguish this continuation
from an uninterrupted run. The 100-case comparison below is unchanged. Clinical traces, generated skills,
serving manifests, and detailed reports remain local.

### MoE self-reflection versus Qwen3.8 skill updates at 100 cases

The MoE control learned the same first 100 training cases in the saved order,
starting from empty skills. Diagnosis remained on the original MoE in both
arms. Reflection context was 64K from the first case, with identical prompts,
feedback, tools, history access, and skill limits. Both arms used 4,096 output
tokens per call, 20 steps and 900 seconds per session; diagnosis context stayed
at 16K. MoE thinking was off; Qwen3.8 used its recorded `low` reasoning setting.
The case-100 cutoff was fixed before this control was evaluated.

| Skill-update condition | Library at case 100 | Seed 0 | Seed 1 | Mean accuracy | Change vs local empty baseline |
| --- | --- | --- | --- | --- | --- |
| Empty skills, no learning | v0 | 82.00% (328/400) | 79.50% (318/400) | 80.750% | — |
| MoE self-reflection, 64K | v35 | 85.75% (343/400) | 86.00% (344/400) | 85.875% | +5.125 pp |
| Qwen3.8 skill updates, 64K | v23 | 89.25% (357/400) | 91.25% (365/400) | 90.250% | +9.500 pp |

**Observed result:** both learned libraries outperform the local empty-library
reference. Qwen3.8 skill updates score higher than MoE self-reflection in both
inference seeds, by 3.50 and 5.25 percentage points; the mean advantage is
**4.375 percentage points**. This supports an advantage for the stronger update
model in this 100-case comparison. It does not establish that the advantage
persists with more training or on other datasets.

| Training outcome, first 100 cases | MoE self-reflection | Qwen3.8 skill updates |
| --- | --- | --- |
| Published updates | 35 | 23 |
| Validated no-change decisions | 63 | 68 |
| Rejected reflections | 2 | 9 |
| Rejection cause | 20-step budget exhausted | Per-call 4,096-token output limit |
| Final skill count | 12 | 7 |
| Final library created after case | 97 | 98 |
| Cumulative case-processing time | 2,889.582 s (48.2 min) | 10,189.619 s (169.8 min) |
| Reflection input tokens, summed across calls | 11,684,778 | 11,910,726 |
| Reflection output tokens, summed across calls | 95,566 | 356,589 |

The MoE completed more reflections and published more versions, but its final
library scored lower. Successful publication and update count are therefore not
substitutes for held-out diagnosis accuracy. Token totals include repeated input
and are not a cache-adjusted compute or monetary cost measure.

The MoE control used one A100 40GB with a resident TP=1 service, a 64K server
limit and 92% GPU memory budget; the diagnosis agent still enforced 16K. A
capacity test processed 60,028 input plus 4,096 output tokens before an
independent two-case clinical pilot. The service was restarted with seed 1
before formal training. The Qwen3.8 arm used three A100s: one for MoE diagnosis
and two for the TP=2 editor. Case timings include solving, reflection and skill
validation, but exclude model startup and post-run audits. They describe these
deployments, not hardware-normalized model speed. All control holdouts used a
fresh single-GPU MoE service at seed 0 or 1 and a 16K server limit.

Both control holdout runs completed all 400 sessions and passed artifact audits.
Their durable archives were verified against audited file hashes. The 100-case
training prefix also passed its audit, and every audited training artifact was
verified in durable storage. The control source was commit `09029da`, using
`configs/learning.toml` and `configs/feedback-64k.toml`; pinned model revisions
are unchanged. Local evidence is retained under `runs/moe-self-64k-seed1/` and
`artifacts/moe-self-64k/`, including manifests, per-case records, audit results,
token totals and the comparison report.

These are one learning trajectory per condition and two inference seeds on the
same 400 patients, not 800 independent patients. The models retain their own
thinking settings; deployment and shared-versus-separate inference RNG streams
also differ. The earlier 16K MoE result (82.25% at case 100) is historical context,
not the main comparator here. The frozen metric scores primary diagnosis only;
treatment quality is not evaluated. Holdout errors were not used to revise skills.

A separate two-case pilot has verified single-GPU model switching, validated skill
publication, loading the resulting library in the next case, and recovery without
replaying completed cases. See [single-GPU serving](configs/README.md#single-gpu-sequential-serving)
for timings and the recorded deployment differences. This pilot does not add cases
to the formal learning trajectory.

| Setting | Matched control | Stronger-editor experiment |
| --- | --- | --- |
| Diagnosis model | Qwen3-30B-A3B-Instruct-2507-FP8 | Same MoE |
| Skill-update model | Same MoE | Qwen3.8-27B-FP8 |
| Initial skills | Empty | Empty |
| Training data | Existing ordered 1,000-case split | Identical split and order |
| Feedback | Score + gold diagnosis + full trajectory | Identical feedback |
| Reflection context | 64K from case 1 | 64K from case 1 |
| Evaluation checkpoints | 100, 250, 500, 1,000 | Same checkpoints |

Keep diagnosis settings, both prompt templates, tools, history access, skill
limits, and validation rules aligned across arms. Match reflection output-token
and step budgets; pin and record each model's revision and thinking settings.
Retain the current limits of 12 skills and 32,000 UTF-8 bytes. Any prerequisite
fixes must apply to both arms and be frozen before the formal runs.

Process training cases sequentially: solve, score, update or retain skills, then
start a fresh diagnosis session for the next case. Evaluate each distinct saved
library on the existing 400 holdouts with seeds 0 and 1, without holdout feedback
or skill updates. Reuse the MoE empty-skill baseline for accuracy comparisons;
Qwen3.8's 84.5% diagnosis baseline is not the baseline for this experiment because
Qwen3.8 does not diagnose the holdout cases.

**Longer-run protocol (not yet completed):** two-seed mean diagnosis accuracy
after 1,000 training cases. Earlier checkpoints show the learning trajectory, not a reason to select
a different endpoint after seeing scores. Also report reflection failures,
validated no-change decisions, skill counts, tokens, and wall time with actual
hardware and concurrency. Do not interpret hardware differences as model speed
improvements.

**Cost-conscious execution:** first verify a few cases in a separate disposable
run, including restart and skill submission. Prioritize the stronger-editor arm
if resources cannot support both arms immediately; its comparison with the old
trajectory is exploratory because the first 100 reflection budgets differ.
The completed 100-case control above matches reflection budgets; larger
checkpoints remain future work.
Use the existing 1,000-case split to align with prior work; do not expand training
or add other feedback conditions in this experiment.

**Implementation and handoff:** the learning runner supports independent reflection
configuration, endpoint, and serving provenance. Resume checks protect both model
servers; the learning audit checks each phase's endpoint, model, context, and
thinking mode. See the [dual-model command](configs/README.md#independent-skill-update-model).
Use the exact committed split and separately authorized MIMIC-CDM archive. Start
from empty skills; existing learned libraries are not needed. Historical baseline
artifacts are required to reuse audited baseline results. Validate memory and
model compatibility on the target hardware before fixing the serving setup.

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
[`configs/feedback-score-only-64k.toml`](configs/feedback-score-only-64k.toml)
and `--feedback-mode score-only-trajectory`. Private gold labels remain in
scorer artifacts for audit, but are not exposed by the model's feedback tools.
To recheck recorded feedback on an unpacked run (with the package installed):

```bash
python scripts/evaluation/verify_score_only_feedback.py /path/to/run --limit 100
```

Use `--recorded-root /original/run/path` when checking a relocated copy. This
feedback checker complements the full learning/evaluation artifact audits;
it does not itself verify the split or holdout snapshots. Clinical traces,
generated skills and detailed reports remain local.

### Matched feedback comparison at 250 cases

Both MoE arms have completed **250 training cases and two audited holdout
runs**. Each resumed its own saved case-100 trajectory in the same training
order, without replaying cases or sharing skills. Both restarted a seed-1
training service after the case-100 evaluation. Reflection context was 64K
from the first case; diagnosis context, output/step/time budgets, model revision,
thinking mode, clinical tools and skill limits stayed fixed. The gold arm used
its original frozen source checkout to preserve its recorded behavior.

| Feedback condition | Training cases | Library | Seed 0 | Seed 1 | Mean accuracy |
| --- | --- | --- | --- | --- | --- |
| Score + gold diagnosis + trajectory | 100 | v35 | 85.75% (343/400) | 86.00% (344/400) | 85.875% |
| Correctness + trajectory | 100 | v35 | 86.25% (345/400) | 86.50% (346/400) | 86.375% |
| Score + gold diagnosis + trajectory | 250 | v67 | 92.00% (368/400) | 91.25% (365/400) | **91.625%** |
| Correctness + trajectory | 250 | v85 | 79.50% (318/400) | 78.75% (315/400) | **79.125%** |

**Observed result:** the conditions are close at case 100 but diverge by case
250. Gold feedback rises 5.750 percentage points; correctness-only falls 7.250
points. The gold arm leads by **12.500 percentage points** at case 250, with
50 more correct diagnoses in each inference seed. This supports a benefit of
explicit gold feedback for these two learning trajectories at this checkpoint;
it does not establish that the effect generalizes across training runs or datasets.
Version numbers are local to each arm, so their two v35 libraries are different.

A paired patient bootstrap (20,000 resamples, preserving both seeds per patient)
gives a descriptive 95% interval of [+9.125, +16.000] points for gold minus
correctness-only at case 250. The correctness-only change from case 100 has an
interval of [-10.875, -3.625] points; its difference from the local empty-library
mean (80.750%) is -1.625 points, interval [-5.250, +2.000]. These intervals
condition on the learned libraries and do not include training-run variability.
There is one trajectory per condition and 400 distinct holdout patients, not
800 independent patients. Holdout errors did not guide revisions or scheduling.

A post-hoc review of the gold arm recomputed all 1,600 recorded answers at cases
100 and 250 with the frozen scorer. Counts matched all four summaries. The
review checked identical holdout cases and source observations, distinct
sessions, expected skill hashes, actual restricted tool catalogs and initial
messages, plus training-only reflection histories for all 250 training cases.
No explicit gold-answer exposure to the diagnosis sessions was found in these
checks. Failed sessions remained incorrect. This review does not rule out
pretraining contamination or diagnoses already stated in clinical observations.

The increase is concentrated in pancreatitis, rather than all four classes:

| Gold-arm correct diagnoses | Cases per seed | Case 100: seeds 0 / 1 | Case 250: seeds 0 / 1 |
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

**Retrospective backfill is now running:** after both case-250 arms passed audit,
the follow-up began evaluating saved case-50 and case-150 libraries from each
arm with seeds 0 and 1, using the same 400 holdouts. It requires no further
training and reuses identical-library evaluations. These checkpoints were added
after the 100-case results were seen; they describe learning curves and are
not independent confirmation of a best checkpoint. This is additional work
beyond the initial work window: eight further 400-case evaluations before reuse.

Audited retrospective evaluations so far (pending entries are not results):

| Feedback | Training cases | Seed 0 | Seed 1 | Mean accuracy |
| --- | --- | --- | --- | --- |
| Correctness-only | 50 | 86.50% (346/400) | 84.75% (339/400) | **85.625%** |
| Gold diagnosis | 50 | 83.50% (334/400) | Pending | Pending |
| Correctness-only | 150 | Pending | Pending | Pending |
| Gold diagnosis | 150 | Pending | Pending | Pending |

The correctness-only case-50 seed-0 run had 395 completed sessions, two errors
and three incomplete sessions; seed 1 had 396 completed sessions, three errors
and one incomplete session. All failures count as incorrect. Both artifact
audits and durable archive verifications passed. Gold case-50 seed 0 also passed
both checks, with all 400 sessions completed. Gold seed 1 is running; no
additional training is performed.

## Learning from Searchable Case Experience

This separate experiment asks whether the same MoE benefits from searching
past training cases instead of loading learned skills. It still uses DeepSeek
Harness and the same clinical observation tools and diagnosis scorer.

**Solve a case → receive score and gold diagnosis → summarize the full trace →
append an experience → search earlier experiences in the next fresh session.**

- **Model:** Qwen3-30B-A3B-Instruct-2507-FP8 handles both diagnosis and summaries,
  with thinking off. Diagnosis context is 16K; summary context is 64K.
- **Memory:** Each experience contains a clinical pattern, test-ordering advice,
  and diagnostic-decision advice. The new `search_experience` tool embeds a query
  with BGE-large-en-v1.5 and returns up to ten earlier training experiences.
  The diagnosis prompt asks the agent to search before answering; no learned
  skills are loaded in this condition.
- **Data:** Start empty and process at most the first 800 training patients in
  the saved order. Freeze libraries at **100, 200, 400, and 800 cases**; evaluate
  each completed checkpoint on the same **400 holdouts with seeds 0 and 1**.
  Holdouts cannot add experiences or update the frozen library.
- **Scheduling:** Within the current eight-hour window, prioritize complete
  100- and 200-case evaluations. Attempt 400 and 800 only when projected time
  permits, reserving at least two hours for evaluation. Scheduling uses elapsed
  time, not accuracy.

The experience mechanism is adapted from [DxEvolve](https://github.com/yhao-wang/DxEvolve),
not its complete system. This condition changes the memory, update procedure,
and search instructions together; it does not isolate retrieval alone.
**The first 100-case checkpoint is complete and audited.** All conditions below
use the same MoE diagnosis model, ordered training prefix, and 400 holdout patients.
The skill-learning rows are the previously reported 64K-from-case-one experiments.

| Memory learned after 100 cases | Seed 0 | Seed 1 | Mean accuracy |
| --- | ---: | ---: | ---: |
| MoE updates skills | 85.75% | 86.00% | 85.875% |
| Qwen3.8 updates skills | 89.25% | 91.25% | 90.250% |
| MoE writes searchable case experiences | 91.00% (364/400) | 91.00% (364/400) | **91.000%** |

Searchable experience is **5.125 percentage points above MoE self-updated skills**
at this checkpoint and 0.750 points above Qwen3.8-updated skills. These are observed
differences from one learning trajectory per condition, not evidence that one
method will consistently win. Memory capacity and update procedures differ;
the skill libraries have a 12-skill/32,000-byte cap, while retrieval searches all
100 experiences and returns up to ten. Hardware and request scheduling also
differ. Two inference seeds on the same patients are not independent replications
of learning.

The run published 100 experiences with no rejected summaries. All 400 diagnosis
sessions completed in each holdout seed; seed 1 included one invalid-format
answer, counted as incorrect. Search was actually called in 398 and 395 cases,
respectively, despite the prompt asking for it before every final answer. Training
and both holdout runs passed artifact audits, including training-only memory,
chronology, frozen retrieval contents, scoring, and recorded source/configuration.

| Experience-search stage | Hardware used | Model parallelism and concurrency | Time |
| --- | --- | --- | ---: |
| First 100 training cases | 1 A6000 48GB | TP=1; sequential solve then summary | 20.8 min |
| Holdout seed 0 | 1 A6000 48GB | TP=1; one case at a time | 41.3 min |
| Holdout seed 1 | 1 A6000 48GB | TP=1; one case at a time | 41.2 min |

The two holdout seeds ran concurrently on separate GPUs. The training service
remained resident on a third GPU and received no training requests during
evaluation. Embeddings ran on CPU. Times exclude model startup and audits;
training time sums case processing. Earlier skill-learning deployments are
specified above, so these timings are not hardware-normalized speed comparisons.
The 200-case checkpoint is also complete: 200 published experiences, no rejected
summaries, and 42.1 minutes of cumulative training-case processing. Training and
both evaluations passed artifact audits. Each seed completed all 400 sessions
and took 43.5 minutes using one A6000, TP=1 and one case at a time; the two seeds
ran concurrently as at case 100.

| Training cases | Experiences | Seed 0 | Seed 1 | Mean accuracy |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 100 | 91.00% (364/400) | 91.00% (364/400) | 91.000% |
| 200 | 200 | 90.75% (363/400) | 90.75% (363/400) | 90.750% |

Doubling the experience library did not improve mean accuracy at this checkpoint:
the difference is -0.250 percentage points, or one fewer correct answer per seed.
The next planned checkpoints remain 400 and 800, subject to the recorded time
window. Further work is currently waiting for GPU availability. After the
case-200 evaluation and the stronger-editor seed-0 evaluation, model-service
handoff encountered another user's GPU allocations. The attempted stronger-editor
seed-1 servers failed during initialization before any cases ran. The experience
training service was also stopped during recovery cleanup. All completed runs
remain intact; continuation must record a new serving instance and inference-RNG
restart at case 201. The priority on recovery is the stronger-editor seed 1,
followed by the remaining time-feasible experience checkpoints.

| Inspect or run | Entry point |
| --- | --- |
| Diagnosis and summary prompts | [Diagnosis](src/clinical_skill_loop/experience/prompts/diagnosis.md), [summary](src/clinical_skill_loop/experience/prompts/summarize.md) |
| Settings and protocol | [Experience configuration](configs/experience/README.md) |
| Search tool and saved libraries | [MCP tool](src/clinical_skill_loop/experience/mcp.py), [experience store](src/clinical_skill_loop/experience/store.py) |
| Sequential training and frozen evaluation | [Runner](src/clinical_skill_loop/experience/runner.py) |
| Verify and report complete checkpoints | [Audit](src/clinical_skill_loop/experience/audit.py), [aggregate report](scripts/evaluation/report_experience.py) |

## Getting Started

### Develop and test without a GPU

Python 3.11+ is required. Run from the repository root:

```bash
git clone https://github.com/jiaweixu98/skillLearningLoop.git
cd skillLearningLoop
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/clinical-loop --help
```

The core tests use synthetic data. For tests that exercise the actual Harness
and MCP processes, install the baseline extra in a separate environment:

```bash
python3.12 -m venv .venv-harness
.venv-harness/bin/python -m pip install -e '.[baseline]'
.venv-harness/bin/python -m unittest discover -s tests -v
```

### Run clinical experiments

1. Obtain an authorized MIMIC-CDM 1.1 ZIP. Validate it and use the
   [fixed experiment splits](splits/README.md) included in this repository:

   ```bash
   export CDM_ARCHIVE=/path/to/mimic-cdm-1.1.zip
   .venv/bin/clinical-loop audit-data "$CDM_ARCHIVE"
   (cd splits && sha256sum -c SHA256SUMS)
   ```

2. Install vLLM in a separate environment. The recorded dependencies are in
   [requirements/](requirements/); the [serving script](scripts/serving/launch.sh)
   accepts model, revision, parser, and device settings through environment variables.
   Preview a command with `GPU_IDS=0 bash scripts/serving/launch.sh --dry-run`.
3. Use `.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline --help` for run
   arguments. Pass `--split splits/pilot-seed42.json` for the original pilot or
   `--split splits/train1000-holdout400-seed42.json` for the 1,000-case experiment.
   Holdout runs also require a serving manifest from
   [serving recorder](scripts/serving/record.py). Start the
   [timer](scripts/experiments/time_run.py) while the run is live; afterward, use
   [audit script](scripts/evaluation/audit.py) and
   [report script](scripts/evaluation/report.py) to verify and summarize it.

Clinical source data, weights, case-level traces, planning notes, and detailed experiment reports
are **not included in this repository**.

## Prompts, Tools, Skills, and Logs

| What you want to inspect or change | Where |
| --- | --- |
| Diagnosis system prompt | [agent/prompts/system.md](src/clinical_skill_loop/agent/prompts/system.md) |
| Skill-update system prompt | [agent/prompts/reflection.md](src/clinical_skill_loop/agent/prompts/reflection.md) |
| Learning and reflection settings | [configs/learning.toml](configs/learning.toml), [configs/feedback.toml](configs/feedback.toml) |
| Model, revision, reasoning mode, solve budgets | [configs/baseline.toml](configs/baseline.toml); [configuration usage](configs/README.md) |
| Clinical tool behavior and descriptions | [agent/tools.py](src/clinical_skill_loop/agent/tools.py), [agent/mcp.py](src/clinical_skill_loop/agent/mcp.py) |
| Tool allowlist and Harness plugins | [agent/patch.py](src/clinical_skill_loop/agent/patch.py) |
| Case execution through DeepSeek Harness | [agent/harness.py](src/clinical_skill_loop/agent/harness.py) |
| Skill snapshots | [agent/skills.py](src/clinical_skill_loop/agent/skills.py); saved per case |

```bash
# See the current prompt, tool names, model, and budgets.
.venv/bin/clinical-loop inspect-config

# Find runs by model, seed, score, and skill mode.
.venv/bin/clinical-loop list-runs

# See what a particular case actually used, including its skill hashes and log paths.
.venv/bin/clinical-loop inspect-run runs/baseline-400 --case 0
```

Every experiment has its own directory under `runs/`. New runs save:

```text
runs/<experiment>/
  manifest.json           Model/source versions and artifact hashes
  config.toml             Original configuration
  resolved_config.json    Effective agent settings
  prompt.md               Effective system prompt
  progress.jsonl          Case progress
  summary.json            Scores and aggregate metrics
  cases/0000/
    patch.yml             Actual Harness configuration
    trace.md              Readable complete model messages and tool interactions
    events.jsonl          Original event stream
    tools.json            Actual tool schemas exposed to the model
    .runtime/             Internal Harness home and workspace
    result.json           Raw outcome, usage, and session ID
    prediction.json       Scored outcome
    working-skills/       Skills visible to this case
    skills-before/        Snapshot before the case
    skills-after/         Snapshot after the case
```

The earlier baselines retain their original layout: use `inspect-run` to read the
prompt from `patch.yml`. Their server/console logs remain under `artifacts/`;
seed-1 logs are in `artifacts/repeats/<experiment>/`. New repeat runs keep those
logs inside `runs/<experiment>/logs/`. Current baseline skill snapshots are empty;
sequential learning saves versioned libraries in its own experiment directory.

Learning runs additionally provide a linked **`index.md`** for browsing:

```text
runs/<learning-experiment>/
  index.md                 Links to every case, prompt, tool catalog, and skill diff
  training.md              Version chronology and incorrect-case learning decisions
  solve-prompt.md           Fixed diagnosis prompt for this run
  reflection-prompt.md      Fixed skill-update prompt for this run
  steps.json               Case order and skill version before/after each reflection
  checkpoints.json         Cutoffs, library hashes, and evaluation reuse
  skills/vN/               Version manifest and complete skill files
  steps/0000/
    solve/                 Prompt, tools.json, events, trajectory, score, skill copies
    reflection/            Prompt, tools.json, events, evidence reads, final proposal
    proposal.json          The validated proposal selected for publication
    reflection/attempts/   Every candidate, validation error, and Harness load test
    reflection/selected.json  The exact passing candidate submitted by the agent
    step.json              Accepted, unchanged, or rejected update and reason
    skills.diff            Exact difference between active versions
```

See [learning configuration and commands](configs/README.md#sequential-skill-learning).

## Code Structure

```text
configs/                      Editable experiment settings
src/clinical_skill_loop/
  agent/                      Prompts, tools, Harness integration, skill snapshots
  data/                       Archive reading, patient splits, split validation
  learning/                   Reflection evidence and skill version publication
  experience/                 Case summaries, retrieval, frozen evaluation, and audits
  experiments/                Configuration, sequential learning, batch execution, run inspection
  evaluation/                 Diagnosis scoring and artifact/source verification
  resources/                  Upstream tool mappings and attribution
  cli.py                      Inspect configuration/runs and prepare data
scripts/
  serving/                    Launch, check, and record model servers
  experiments/                Repeat runs and record elapsed time
  evaluation/                 Audit runs and generate comparisons/reports
```

See [Contributing](CONTRIBUTING.md) for tests and experiment-change rules.
Keep code and documentation in English; keep clinical records and local artifacts
outside Git.

## Acknowledgments

This project builds on work from:

- [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) — agent runtime,
  Python SDK, tool integration, and file-based skill support.
- [MIMIC-CDM Dataset](https://github.com/paulhager/MIMIC-Clinical-Decision-Making-Dataset)
  — the clinical decision-making dataset.
- [MIMIC-CDM Framework](https://github.com/paulhager/MIMIC-Clinical-Decision-Making-Framework)
  — reference clinical-tool behavior and the laboratory/imaging mappings reused
  here. See [mapping provenance](src/clinical_skill_loop/resources/README.md) and
  the bundled [MIT notice](src/clinical_skill_loop/resources/MIMIC_FRAMEWORK_LICENSE.txt).
- [DxEvolve](https://github.com/yhao-wang/DxEvolve) — the case-experience
  summarization and retrieval mechanism adapted for the independent search condition.
  See the bundled [MIT notice](src/clinical_skill_loop/experience/DXEVOLVE_LICENSE.txt).
- [vLLM](https://github.com/vllm-project/vllm) — local model inference and serving.
- The **Qwen** and **Google Gemma** teams — model checkpoints linked in the results table.
