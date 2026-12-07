# Self-Improving Clinical Diagnosis Agents

SLT-ER studies how sequential diagnostic evidence can support reusable rule
learning while model weights remain fixed. A speaker follows a case and
establishes evidence checkpoints. Listeners receive 25%, 50%, or 75% prefixes
of that evidence, then continue independently. During training, a teacher
compares each listener's diagnosis and supporting evidence with hidden gold.
Rule management validates and selects updates for the active library.

![Sequential diagnosis and rule management: a speaker path, partial-evidence listeners, teacher review, validated rule updates, and frozen holdout evaluation.](figures/sequential-diagnosis-rule-management.png)

*During training, teacher feedback guides rule review and updates; the active
library carries forward to later training windows. During holdout evaluation,
the library is frozen and gold is used only for scoring. Holdout cases produce
no listener, teacher, or rule updates.*

> **Training loop**
>
> Speaker evidence path → partial-prefix listeners → teacher review →
> validate and select rules → next training window.

**A skill is a reusable package that gives an agent specialized knowledge and
procedures for carrying out a task.** It contains instructions and can include
scripts, reference materials, templates, and other resources the agent accesses
as needed. See the [Agent Skills overview](https://agentskills.io/home) and
[DeepSeek Harness skill support](https://github.com/deepseek-ai/deepseek-harness/tree/master/packages/skill).

The active rule library can change during training while model weights stay
fixed. It is frozen for holdout evaluation.

We compare **different feedback** and **different skill-update models**, alongside
two baselines: diagnosis without learned skills, and retrieval from a knowledge
base of accumulated training cases.

[Model baselines](#model-baselines-without-skill-learning) ·
[Feedback conditions](#feedback-conditions) ·
[Skill-learning results](#feedback-comparison) ·
[Skill mechanisms](results/skill-mechanisms.md) ·
[Fixed wording: trajectory-only](results/trajectory-appraisal.md) ·
[Fixed wording: GT self-update](results/library-appraisal.md) ·
[Case-retrieval baseline](#case-knowledge-base-retrieval-baseline) ·
[Sequential-listener workflow](diagnosis-listeners/README.md) ·
[Full-dataset listener results](diagnosis-listeners/FULL_DATASET_RESULTS.md) ·
[Run experiments](#getting-started)

**Current paper main table:** evaluate frozen libraries learned from 250 training
cases on the **confirmation holdout (400 patients), with a 32K diagnosis context**.
Follow the [main instructions](#run-clinical-experiments). Instructions for the
original holdout and its 16K evaluations are in the
[appendix](#appendix-original-holdout-instructions).

## Colleague run entry points

- **Native DxEvolve (LangChain), including Gemma 4 12B-it:**
  [setup, dependencies, fresh training and confirmation evaluation](baselines/dxevolve/README.md).
  This is distinct from the older Harness experience adapter below. Gemma must learn
  its own two experience stores; do not reuse the Qwen stores.
- **Native reflection skill interface (new runs):** diagnosis and reflection both
  receive the Harness name/description catalog and load bodies with `skill(name)`.
  Reflection reports count/bytes/free slots and checks reads before editing existing
  skills. The 12-skill cap remains; the byte cap is removed and `rationale` is optional.
  See [protocol and migration notes](configs/README.md). Reported historical results
  retain their original bulk-read and 32,000-byte settings; this change does not
  rerun them or modify active deployments.
- **Gemma DxSkill self-reflection with repaired skill tools:**
  [three phase configurations and commands](configs/gemma/README.md).
  Explicit proposal schemas and trajectory pagination are enabled for Gemma;
  historical Qwen prompt/tool defaults are preserved.

## Main findings

- **Learning changes the agent, but more cases do not guarantee improvement.**
  With the same diagnosis model, gold-diagnosis feedback and correctness-only
  feedback produce different trajectories. GT leads at 250 cases in both
  self-update runs on the original patients; neither feedback wins in every
  later comparison. [Learning curves](results/skill-mechanisms.md#learning-curves-across-feedback-and-update-models).
- **Who writes the skills matters.** Without scores or gold diagnoses, self-update
  deteriorates severely in both runs, while Qwen3.8-updated libraries finish near
  or above the empty-skill baseline. Different models also extract different
  lessons from the same training patient; those examples alone do not explain
  the performance gap. [Updater comparison and skill examples](results/skill-mechanisms.md#without-evaluator-feedback-the-update-model-matters).
- **Specific edits test why skills help or hurt.** Restoring discarded appendix
  guidance helps on both patient cohorts, including a replacement that keeps
  the library at 12 skills. In another library, removing selected
  instructions works better than deleting the whole skill on the original cohort;
  transfer of that overall gain remains uncertain. [Restoration](results/skill-mechanisms.md#a-full-library-trades-away-an-appendix-rule)
  · [Selective deletion](results/skill-mechanisms.md#stronger-updater-a-restrictive-document-shifts-the-diagnosis).
- **Execution budgets explain some losses, not all of them.** More diagnosis
  context reduces unfinished answers, but more successful reflection updates
  do not consistently produce better diagnosis. [Budget evidence](results/skill-mechanisms.md#a-stop-rule-and-context-headroom-have-different-effects).

These findings come from two learning runs per feedback/updater condition and
repeatedly evaluated patient cohorts. The mechanism edits test selected libraries,
not a general automatic repair method.

A separate [fixed-appraisal experiment](results/trajectory-appraisal.md) adds one
constant evaluation sentence to trajectory-only reflection by Qwen3.8-27B-FP8.
Across one learning trajectory per sentence, all four 250-case libraries finish
below both historical no-appraisal runs and the matching empty library. Early
gains do not persist; failures and historical-control limitations are reported.

A [GT self-update follow-up](results/library-appraisal.md) tests four fixed
evaluations of the current library with Qwen3-30B-A3B-Instruct-2507-FP8, two
learning runs each and all four checkpoints. Negative wording produces more
published edits in both runs, without a consistent accuracy advantage. At 250 cases,
“slightly above” scores **88.125% / 86.875%**, versus **80.875% / 59.125%** for
“far above”; the historical no-added-sentence references are **91.625% / 87.000%**.
Each number is one learning run's two-inference-seed mean. All 64 evaluations
passed artifact audits; unfinished sessions remain incorrect. The report
separates execution failures from completed wrong diagnoses and links every
checkpoint to its original skills.

## Feedback Conditions

In the learning experiments, the **clinical agent** uses
**Qwen3-30B-A3B** (`Qwen/Qwen3-30B-A3B-Instruct-2507-FP8`) to diagnose patients.
After each training case, it reviews its trajectory and any provided feedback.
We test two ways to update its skills:

| Who updates the skills? | What happens? |
| --- | --- |
| **Self-update** | The clinical agent uses the same Qwen3-30B-A3B model to review its case and revise its skills. |
| **Stronger-model update** | Qwen3.8-27B (`Qwen/Qwen3.8-27B-FP8`) reviews the case and revises skills for the clinical agent. |

### Feedback tested so far

- [x] **Score + gold diagnosis + full trajectory**

  After the answer is submitted, provide its score, the correct diagnosis and
  all actions and observations. Reflection also has access to the current skills.

  - [x] **Self-update:** two independent learning repetitions, each evaluated with both seeds at 50, 100, 150 and 250 training cases.
  - [x] **Stronger-model update:** Learning run 1 has both seeds at 100/250 cases; Learning run 2 has both seeds at 50/100/150/250.

- [x] **Correct/incorrect only**

  Keep the submitted answer and trajectory, but withhold the explicit gold
  diagnosis from reflection and its readable history.

  - [x] **Self-update:** two independent learning repetitions, each evaluated with both seeds at 50, 100, 150 and 250 training cases.
  - [x] **Stronger-model update:** both learning runs have both seeds at 50, 100, 150 and 250 cases. See [results, failures and recovery provenance](results/qwen38-feedback.md).

- [x] **Trajectory-only self-update** — retain the agent's answer and clinical
  trajectory, but provide neither correctness nor GT, including in history.
  A [fixed follow-up protocol](results/feedback-value-protocol.md) specifies two
  250-case runs and uniform 32K evaluation of all final libraries. **Both learning
  runs have completed 250 cases and passed feedback-isolation audits**
  ([training records](results/trajectory-only-training.json)). Both inference
  seeds at 100/250 cases are complete on the original holdouts;
  [results and learned stop rules](results/trajectory-only.md). Supplementary
  50/150 checkpoints and the [uniform 32K comparison](#uniform-32k-follow-up-on-the-same-separate-cohort)
  are also complete.

  The corresponding **stronger-updater trajectory-only** condition has completed
  both empty-start 250-case trajectories and passed artifact and feedback-isolation
  audits. The [fixed protocol and training records](results/stronger-trajectory-only-protocol.md)
  preserve the existing budgets and both runs' reflection failures. Holdout
  evaluation and aggregate verification are complete for all 12 primary runs.
  [Results and the comparison across both updaters](results/stronger-trajectory-only-results.md)
  are available, including all eight [supplementary 50/150 evaluations](results/stronger-trajectory-only-supplementary-results.md)
  and their verified aggregate results. [Primary paired
  comparisons](results/stronger-trajectory-only-paired-results.md) are available.

### Additional feedback to test

- [ ] **Gold diagnosis with explanation** — explain the decisive evidence and
  the error, where a reliable explanation is available.

- [ ] **Solved examples or clinical guidelines** — supply reference material
  during reflection and record its provenance.

- [ ] **Stronger-model critique** — a stronger model supplies a critique;
  the clinical agent writes the skill changes. This differs from direct stronger-model editing.

- [ ] **Process and cost feedback** — assess tool use, unsupported claims,
  redundant actions, tokens or latency separately from diagnosis accuracy.

## Experiment

- **Data:** MIMIC-CDM 1.1 covers appendicitis, cholecystitis, diverticulitis and
  pancreatitis. The [fixed splits](splits/README.md) preserve an ordered pool of
  1,000 training patients. The current paper main table uses the first 250 for
  learning and a **separate confirmation holdout of 400 patients** for evaluation.
  The original 400-patient holdout remains the source of historical comparisons
  and learning curves. Both holdouts exclude training patients; the confirmation
  holdout also excludes the original holdout.

- **Diagnose:** read the history, consult relevant skills, request clinical
  observations through tools, and decide what to do next. DeepSeek Harness runs
  this agent loop until the agent submits a diagnosis and proposed treatment or
  reaches its budget, recording all model messages and tool calls.

- **Learn:** after scoring each training answer, review the full trajectory,
  feedback and current skills; earlier training logs are available for optional
  review. Proposed edits must pass format, capacity and Harness-loading checks,
  with opportunities to repair and resubmit within the budget. These checks do
  not validate medical correctness.

- **Carry forward:** the agent uses the resulting skills on the next patient.
  Training is sequential: each case waits for the previous update decision.
  Changed content creates a new library version; no change retains the old one.

- **Evaluate:** freeze a library and run the diagnosis loop on all 400 patients
  in the selected holdout with inference seeds **0 and 1**. The current main
  table uses the confirmation holdout and a 32K diagnosis context; historical
  original-holdout evaluations use 16K. The agent can use skills and clinical tools,
  but receives no feedback and cannot update skills. Identical libraries can reuse
  matched evaluations; fresh repeats are identified separately. Holdout errors
  never guide updates within a learning trajectory. Separately labeled post-hoc
  mechanism experiments use observed errors to select frozen-library interventions;
  their results are not untouched-test-set validation.

- **Score:** **1 for a correct primary diagnosis, 0 otherwise**, using the
  [fixed scorer](src/clinical_skill_loop/evaluation/diagnosis.py). Failed or
  incomplete sessions count as incorrect. Treatment quality is not scored;
  this is not the full upstream evaluator.

## Results

### Model baselines without skill learning

These baselines run only the diagnosis stage of the agent loop: the model can
request clinical evidence and answer, but it has no learned skills, case-retrieval
tool, or updates between patients. Each model diagnosed the same **400 holdout
cases**. Accuracy is the mean of inference seeds 0 and 1.

| Diagnosis model | Mean accuracy | Thinking |
| --- | ---: | --- |
| [Qwen3.8-27B-FP8](https://huggingface.co/Qwen/Qwen3.8-27B-FP8) | **[84.50%](results/baselines.md)** | On |
| [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) | [76.25%](results/baselines.md) | On |
| [Gemma4-12B-IT](https://huggingface.co/google/gemma-4-12B-it) | [74.50%](results/baselines.md) | On |
| [Qwen3-30B-A3B-Instruct-2507-FP8](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507-FP8) | [80.75%](results/baselines.md) | Off |

### Skill-learning setup

| Setting | Main learning comparisons reported below |
| --- | --- |
| Diagnosis context | 16K tokens |
| Reflection context | 64K tokens from the first case |
| Per-call output limit | 4,096 tokens |
| Per-session limits | 20 steps; 900 seconds |
| Skill-library capacity | 12 skills; 32,000 UTF-8 bytes |
| Thinking | Qwen3-30B-A3B: off; Qwen3.8-27B: recorded `low` reasoning setting |

### Feedback comparison

In both conditions, the clinical agent updates its own skills. It receives its
answer, full trajectory and correctness score; **gold diagnosis feedback (GT)** also
provides the correct diagnosis. Correctness-only still provides supervision: a positive score confirms
the submitted answer. The historical GT payload also includes formatting checks and
runtime metadata, so this compares feedback packages rather than isolating the
GT name alone. The [trajectory-only comparison](results/feedback-value-protocol.md#trajectory-only-self-update)
removes the correctness bit while retaining the same answer/status interface.

**Reading the tables:** training cases count how many cases the agent learned
from before the library was frozen. Each seed evaluates that library on the
same 400 holdout patients. Mean accuracy averages the two seeds; pending seeds
have no reported mean.

**Empty-skill baseline:** [80.750%](results/baselines.md) (seed 0: 82.00%; seed 1: 79.50%).

**Two independent learning repetitions:** Learning run 1 and Learning run 2 start from empty skills
and use training engine seeds 1 and 2 respectively, with the same ordered
patients and clinical budgets. Each table cell is a two-inference-seed mean;
click it for the exact skill library. [Per-seed results and audit records](results/feedback-replications.md).

![Two independent learning trajectories for gold diagnosis and correctness-only feedback.](figures/feedback-repetitions.png)

*Each panel shows one independent learning run: teal is GT and orange is
correctness-only. Both panels use the same axes and empty-skill baseline.
Lines connect measured means, not confidence intervals. All four checkpoints
were fixed before Learning run 2; Learning run 1's 50/150 checkpoints were added retrospectively.
Learning run 2 changed evaluation batching after its first run; see the
[deployment amendment](results/feedback-replications.md#evaluation-deployment-amendment-2026-09-24).
[SVG](figures/feedback-repetitions.svg) · [Plot script](scripts/evaluation/plot_feedback_repetitions.py) ·
[Source data](results/skills/checkpoints.json).*

| Training cases | Learning run 1: GT | Learning run 2: GT | Learning run 1: Correctness-only | Learning run 2: Correctness-only |
| ---: | ---: | ---: | ---: | ---: |
| 50 | [83.750%](results/skills/self-update-gold/v19) | [86.375%](results/skills/self-update-gold-r02/v12) | [85.625%](results/skills/self-update-correctness-only/v22) | [75.500%](results/skills/self-update-correctness-only-r02/v20) |
| 100 | [85.875%](results/skills/self-update-gold/v35) | [89.500%](results/skills/self-update-gold-r02/v21) | [86.375%](results/skills/self-update-correctness-only/v35) | [78.000%](results/skills/self-update-correctness-only-r02/v40) |
| 150 | [91.500%](results/skills/self-update-gold/v44) | [89.625%](results/skills/self-update-gold-r02/v28) | [81.500%](results/skills/self-update-correctness-only/v48) | [88.250%](results/skills/self-update-correctness-only-r02/v55) |
| 250 | [91.625%](results/skills/self-update-gold/v67) | [87.000%](results/skills/self-update-gold-r02/v47) | [79.125%](results/skills/self-update-correctness-only/v85) | [84.125%](results/skills/self-update-correctness-only-r02/v91) |

**Finding: GT is higher at 150 and 250 cases in both repetitions, but the
advantage and learning-curve shape vary.** At 250 cases, the GT advantage is
12.500 points in Learning run 1 and 2.875 in Learning run 2. At 50/100 cases, the ranking reverses
between repetitions. More training does not consistently improve either arm.

The earlier pancreatitis improvement also reverses: from 100 to 250 cases,
GT correct counts rise from **57/59 to 85/81** in Learning run 1, but fall from **84/83
to 66/68** in Learning run 2 (95 patients per seed). These changes explain much of the
overall movement; improvement is not uniform across diagnoses. See the
[class breakdown and failure counts](results/feedback-replications.md#where-the-changes-occur).

All 32 evaluations across both learning runs passed artifact audits. Failed sessions remain
in the 400-case denominator, and audits do not validate learned clinical rules.
The [snapshot index](results/skills/README.md) records creation cases and hashes;
[Learning run 1 details](results/feedback.md) and [Learning run 2 protocol/results](results/feedback-replications.md)
preserve the separate trajectories.

A separate [training-only replay gate](results/replay-gate-results.md) checks proposed
correctness-only updates on earlier training patients before publication. Its first
trajectory scores **83.000% at 100 cases and 81.500% at 250**, with 4,144 extra
diagnosis sessions. This setting did not prevent the later decline; the historical
runs do not establish a causal benefit from the gate.

A matched [publication-policy experiment](results/publication-policy-results.md)
compares unrestricted correctness-only updates with publishing only after a
completed correct diagnosis. At 100 cases the means are **84.250% / 85.625%**;
at 250, **57.750% / 87.625%**, respectively. At 250, unfinished sessions are
**198/800 versus 1/800**: execution failures are central to this difference.
This is one learning trajectory per policy, with two evaluation seeds; the report
links exact skills, costs, paired outcomes and the fixed protocol.

A [four-condition deletion experiment](results/tool-interface-factorial-results.md)
then isolates two misleading tool-use documents in that unrestricted library.
Removing both raises accuracy **57.750%→77.750%** with fresh two-seed controls and
reduces unfinished sessions **172/800→11/800**. Either deletion alone helps much
less; invalid tool calls and poor pancreatitis performance remain. This is a
frozen-library mechanism test, not another learning trajectory.

For the mechanisms behind these curves, see [what the learned skills actually change](results/skill-mechanisms.md): library growth, verified skill calls, concrete diagnostic changes, and execution failures. The report also documents substantial variation in a fresh evaluation of an unchanged library.

[Controlled clinical-rule interventions](results/clinical-rule-interventions.md)
now support part of the mechanism: restoring the discarded appendix document
improves the final correctness-only Learning run 1 library **79.500%→85.500%**
with fresh two-seed controls. Restoring the earlier pancreatitis document and
deleting the associated lab-request document improves
**80.500%→84.125%**, but gains pancreatitis diagnoses at the expense of cholecystitis.
These post-hoc edits remain separate from the learning curves; the appendix
restoration uses 13 frozen skills. A separate [early-imaging deletion](results/early-imaging-intervention.md)
removes a specific wrong diagnosis but has an uncertain overall gain
(**72.250%→74.750%**; paired interval for the change includes zero).
The [appendix transfer follow-up](results/appendix-transfer.md) reproduces the
restoration benefit on the separate 400-patient cohort: **75.500%→80.750%**
(**+5.250 points; paired 95% interval 2.500–8.000**). This cohort was previously
used for whole-library evaluation; it is not a never-used test set.

A [capacity-preserving follow-up](results/appendix-capacity-results.md) restores
the appendix guide while removing the final perforation/abscess guide, keeping
**12 skills**. Fresh controls improve **81.125%→85.625%** on the original patients
and **75.375%→80.375%** on the separate patients; both paired gain intervals exclude
zero. Gains concentrate in appendicitis, with losses elsewhere. All 12 evaluations
passed audits. This tests one replacement, not a general retention policy.

A separate [frozen-library mechanism test](results/context-factorial.md) finds
that 16K→32K diagnosis context improves the final correctness-only Learning run 2
library from **84.917% to 88.083%** over three inference seeds. Removing three
procedural skills helps at 16K but not consistently at 32K. These post-hoc budget
probes are separate from the fixed-16K learning curves above; failure counts and
the exact four-condition comparison are in the linked report.

### Learning without evaluator feedback

An empty library does not test learning without feedback. Here the agent still
reflects and updates skills, but sees neither evaluator correctness nor GT.
The diagnosis and update model, ordered patients and budgets match self-update.

| Training cases | Trajectory-only, Learning run 1 | Trajectory-only, Learning run 2 |
| ---: | ---: | ---: |
| 50 | [10.125%](results/skills/self-update-trajectory-only-learning1/v25) | [68.250%](results/skills/self-update-trajectory-only-learning2/v18) |
| 100 | [10.250%](results/skills/self-update-trajectory-only-learning1/v51) | [79.125%](results/skills/self-update-trajectory-only-learning2/v37) |
| 150 | [2.500%](results/skills/self-update-trajectory-only-learning1/v61) | [79.250%](results/skills/self-update-trajectory-only-learning2/v56) |
| 250 | [14.000%](results/skills/self-update-trajectory-only-learning1/v100) | [35.375%](results/skills/self-update-trajectory-only-learning2/v99) |

*Each mean covers both inference seeds on the original 400 patients, with 16K
diagnosis context. Empty skills score 80.750%. All 16 evaluations passed artifact audits;
all failures remain incorrect. The 50/150 checkpoints are supplementary;
[per-seed results](results/trajectory-only-supplementary-results.md).
The [uniform 32K separate-cohort comparison](#uniform-32k-follow-up-on-the-same-separate-cohort)
is reported separately below.*

**Both runs finish far below baseline, but the timing differs.** The second run
is near baseline at 100 cases before declining. Concrete skills prescribe waiting
for unavailable laboratory tests or stopping after an unknown-tool error. Their
specified responses recur in **360/800 sessions** at Learning run 1's 100-case
checkpoint and **413/800** at Learning run 2's 250-case checkpoint, with verified
skill loads. A subsequent [fresh-control deletion experiment](results/trajectory-stop-rule-results.md)
improves the second run's final library **40.500%→76.000%** by removing just the
tool-stop document (paired gain: **35.500 points**, 95% interval **31.250–39.500**).
The prescribed stop answers fall **378/800→0/800**, while unfinished sessions rise
**6→20**. This supports a harmful document, with other limitations still remaining.
See the [three-feedback comparison, original skills and update reasons](results/trajectory-only.md).

**The stronger updater does not reproduce this severe trajectory-only decline.**
Qwen3.8-27B-FP8 updates skills without correctness or GT; the diagnosis model
remains Qwen3-30B-A3B-Instruct-2507-FP8.

| Training cases | Qwen3.8 trajectory-only, Learning run 1 | Qwen3.8 trajectory-only, Learning run 2 |
| ---: | ---: | ---: |
| 50 | [84.375%](results/skills/qwen38-editor-trajectory-only-learning1/v16) | [83.625%](results/skills/qwen38-editor-trajectory-only-learning2/v15) |
| 100 | [78.500%](results/skills/qwen38-editor-trajectory-only-learning1/v25) | [85.125%](results/skills/qwen38-editor-trajectory-only-learning2/v18) |
| 150 | [77.750%](results/skills/qwen38-editor-trajectory-only-learning1/v35) | [84.250%](results/skills/qwen38-editor-trajectory-only-learning2/v18) |
| 250 | [84.500%](results/skills/qwen38-editor-trajectory-only-learning1/v51) | [85.375%](results/skills/qwen38-editor-trajectory-only-learning2/v19) |

*Original 400 patients, 16K diagnosis, two inference seeds per cell. Learning run 1
has 35 unfinished attempts at 100 cases and five at 250; Learning run 2 has none
at those two checkpoints. At 50/150, the counts are 3/14 for run 1 and 1/2 for
run 2. Run 2 uses the same v18 at 100 and 150; its score difference is a fresh
inference repeat, not changed skills.
All count as incorrect. Training also has substantial reflection failures:
82/250 and 68/250 hit the 4,096-token output cap; run 2 has another 40 step-limit
failures. All 20 evaluations and both aggregate reports passed verification. [Primary paired contrasts](results/stronger-trajectory-only-paired-results.md) are available.
[Full results, four-panel comparison and limitations](results/stronger-trajectory-only-results.md).*

### Stronger model for skill updates

**Every row in this table uses score + gold diagnosis + full trajectory (GT).**
We keep the diagnosis model and feedback fixed, and change who updates the
skills: the clinical agent itself or Qwen3.8-27B. Qwen3-30B-A3B diagnoses the
holdouts in every row. Correctness-only results are reported separately below.

| Skill-update method | Training cases | Seed 0 | Seed 1 | Mean accuracy | Evaluation GPUs per seed |
| --- | ---: | ---: | ---: | ---: | --- |
| Self-update (Learning run 1) | 100 | 85.75% | 86.00% | [85.875%](results/skills/self-update-gold/v35) | 1 A100 |
| Self-update (Learning run 2) | 100 | 90.00% | 89.00% | [89.500%](results/skills/self-update-gold-r02/v21) | 1 A100 |
| Qwen3.8-27B update (Learning run 1) | 100 | 89.25% | 91.25% | **[90.250%](results/skills/qwen38-editor/v23)** | 3 A100s |
| Qwen3.8-27B update (Learning run 2) | 100 | 76.50% | 79.00% | [77.750%](results/skills/qwen38-editor-gold-run2/v29) | 1 A100 |
| Self-update (Learning run 1) | 250 | 92.00% | 91.25% | **[91.625%](results/skills/self-update-gold/v67)** | 1 A100 |
| Self-update (Learning run 2) | 250 | 86.50% | 87.50% | [87.000%](results/skills/self-update-gold-r02/v47) | 1 A100 |
| Qwen3.8-27B update (Learning run 1) | 250 | 88.50% | 85.00% | [86.750%](results/skills/qwen38-editor/v58) | 3 A6000s (seed 0); 1 A100 (seed 1) |
| Qwen3.8-27B update (Learning run 2) | 250 | 87.25% | 88.25% | [87.750%](results/skills/qwen38-editor-gold-run2/v57) | 1 A100 |

*Table note: Learning run 2 at 100 cases includes **109/800 unfinished sessions**
(59 in seed 0; 50 in seed 1): 103 `max-tokens` endings and six step-limit failures.
Among those 103 sessions, no call outputs more than 93 tokens; 93 final calls
output just one token. Thus the low score is not evidence of 103 answers using
up the nominal 4,096-token output allowance. All failures count as incorrect;
[measured usage and budget interpretation](results/qwen38-feedback.md#gt-second-learning-run).
A subsequent [fixed-library context test](results/qwen38-diagnosis-context.md)
scores **75.500% at 16K versus 85.625% at 32K** with fresh controls;
unfinished sessions fall from **119 to 21 of 800**, and `max-tokens` endings
from **114 to zero**, with the same 4,096-token output cap. These follow-up
results do not replace the original table.*

Accuracy links open the exact evaluated skill folders for each update model;
see the [snapshot index](results/skills/README.md) for versions and provenance.

**Finding: the stronger updater's 100-case advantage does not reproduce.**
Its two learning runs score **90.250% and 77.750%** at 100 cases, versus
85.875% and 89.500% for self-update. At 250 cases the stronger-updater results
are closer: **86.750% and 87.750%**.

The second run's 100-case library has **109 unfinished sessions across 800
attempts**: 103 `max-tokens` endings and six step-limit failures, all counted
incorrect. This prevents attributing the entire decline to bad clinical rules.
See [all four checkpoints, failures and audits](results/qwen38-feedback.md#gt-second-learning-run).
The Qwen3.8-27B diagnosis-only baseline above is a different experiment: here it
only updates skills, while the clinical agent answers the holdout cases.

Evaluation uses one complete model per GPU (TP=1); multi-GPU runs distribute cases
across independent replicas. Hardware and request scheduling differ. Training
allocations, timing, and the transfer after case 114 are documented in the
[stronger-editor results](results/stronger-editor.md).

<details>
<summary>Skill isolation and tool-call errors</summary>

Case-250 seed 0 used only its frozen seven-skill library, with no case-search
tool. It had **255 rejected unknown-tool calls across 194 cases**, mostly skill
names called as tools. These are not failed-session counts; the one incomplete
session is included as incorrect. See the [tool-call review](results/stronger-editor.md#case-250-tool-call-review).

</details>

### Stronger updater with correctness-only feedback

Qwen3.8-27B-FP8 updates skills; Qwen3-30B-A3B-Instruct-2507-FP8 still diagnoses.
Both learning runs start empty and keep the same 64K reflection budget.
Each mean covers both inference seeds on the fixed 400 holdouts.

| Training cases | Learning run 1 | Learning run 2 |
| ---: | ---: | ---: |
| 50 | [87.000%](results/skills/qwen38-editor-correctness-only/v18) | [88.250%](results/skills/qwen38-editor-correctness-only-run2/v17) |
| 100 | [87.500%](results/skills/qwen38-editor-correctness-only/v19) | [82.125%](results/skills/qwen38-editor-correctness-only-run2/v31) |
| 150 | [87.750%](results/skills/qwen38-editor-correctness-only/v20) | [87.875%](results/skills/qwen38-editor-correctness-only-run2/v39) |
| 250 | [87.125%](results/skills/qwen38-editor-correctness-only/v26) | [90.500%](results/skills/qwen38-editor-correctness-only-run2/v55) |

*Learning run 2 has 0, 11, 4 and 3 unfinished sessions across the two seeds at
50, 100, 150 and 250 cases respectively; all end with `max-tokens` and count as
incorrect. It resumed across node changes without changing scientific budgets.
[Per-seed results, class counts and provenance](results/qwen38-feedback.md#correctness-only-second-learning-run).*

**The first run's stable curve does not reproduce:** Learning run 2 drops at
100 cases before recovering to 90.500% at 250. Its 50→100 decline is concentrated
in pancreatitis, with 46 fewer correct answers across both seeds against 49
fewer overall; the 11 unfinished sessions alone do not explain that decrease.

A [controlled single-sentence deletion](results/tool-recovery-protocol.md#results-context-and-deletion-together)
restores lab-tool use in the weak 100-case library. At 16K it also increases
unfinished sessions (11→36), leaving little accuracy gain. At 32K, deletion
improves accuracy **82.375%→87.000%** (paired 95% interval for the gain:
**1.875–7.500 points**) with only one unfinished session. Increasing context
without deleting the rule barely changes accuracy. This post-hoc mechanism test
supports a harmful instruction interacting with execution limits; it does not
replace the original learning curve.

At 250 cases, correctness-only exceeds GT by 0.375 points in Learning run 1 and
2.750 in Learning run 2. GT instead leads in both self-update repetitions.
This suggests an updater–feedback interaction worth testing, not an established
advantage from two trajectories per condition. The new-patient comparison below
does not reproduce the stronger updater's correctness-only advantage.

### Confirmation on 400 new patients

All eight **final 250-case libraries** were evaluated on a separately frozen,
patient-disjoint cohort, without selecting the best checkpoints or updating
skills. The diagnosis model and 16K budget stay fixed. Each mean uses both
inference seeds; the **new empty baseline is 76.500%**.

| Skill updater | Learning run | GT | Correctness-only |
| --- | ---: | ---: | ---: |
| Self-update | 1 | [88.375%](results/skills/self-update-gold/v67) | [75.375%](results/skills/self-update-correctness-only/v85) |
| Self-update | 2 | [85.250%](results/skills/self-update-gold-r02/v47) | [83.875%](results/skills/self-update-correctness-only-r02/v91) |
| Qwen3.8-27B update | 1 | [86.750%](results/skills/qwen38-editor/v58) | [84.625%](results/skills/qwen38-editor-correctness-only/v26) |
| Qwen3.8-27B update | 2 | [85.875%](results/skills/qwen38-editor-gold-run2/v57) | [85.625%](results/skills/qwen38-editor-correctness-only-run2/v55) |

*All 18 runs passed artifact audits. Across 7,200 sessions, 57 were unfinished
(43 `max-tokens`, 14 step-budget failures) and counted as incorrect. These are
400 patients evaluated repeatedly, not 7,200 independent patients. The original
holdout results above remain separate.*

Seven of eight libraries beat the new empty baseline. GT leads numerically in
all four comparisons, but only self-update Learning run 1's paired 95% interval
excludes zero. The other three intervals include zero; these two learning
repetitions do not establish a universally better feedback method or updater.
See the [figure, per-seed failures, class counts and all paired intervals](results/new-patient-confirmation.md).

### Uniform 32K follow-up on the same separate cohort

The final GT, correctness-only and trajectory-only libraries from both updaters
were evaluated with **32K diagnosis context** on the **same separate 400 patients**.
No skills were updated. The new empty-skill control is **77.500%**; each cell
again averages inference seeds 0 and 1.

| Skill updater | Learning run | GT | Correctness-only | Trajectory-only |
| --- | ---: | ---: | ---: | ---: |
| Self-update | 1 | [88.875%](results/skills/self-update-gold/v67) | [75.750%](results/skills/self-update-correctness-only/v85) | [15.375%](results/skills/self-update-trajectory-only-learning1/v100) |
| Self-update | 2 | [84.875%](results/skills/self-update-gold-r02/v47) | [87.125%](results/skills/self-update-correctness-only-r02/v91) | [41.000%](results/skills/self-update-trajectory-only-learning2/v99) |
| Qwen3.8-27B update | 1 | [87.750%](results/skills/qwen38-editor/v58) | [85.000%](results/skills/qwen38-editor-correctness-only/v26) | [80.750%](results/skills/qwen38-editor-trajectory-only-learning1/v51) |
| Qwen3.8-27B update | 2 | [87.750%](results/skills/qwen38-editor-gold-run2/v57) | [86.750%](results/skills/qwen38-editor-correctness-only-run2/v55) | [84.250%](results/skills/qwen38-editor-trajectory-only-learning2/v19) |

*The original 22 evaluations plus four stronger-updater trajectory-only evaluations
passed audits. Across these 26 runs, 21/10,400 sessions were unfinished
(19 step-limit failures, two `max-tokens` endings), all in the original 22 runs.
These are repeated evaluations of 400 patients.
[Original per-seed results and paired intervals](results/uniform-32k-results.md) ·
[Added trajectory-only results and paired intervals](results/stronger-trajectory-only-results.md).*

Trajectory-only **self-update** remains far below its matched empty control in both learning runs.
With Qwen3.8 updating skills, both trajectory-only libraries instead score above
that control, although below their GT and correctness-only counterparts numerically.
There is still no uniform winner between GT and correctness-only or between
updaters: self-update Learning run 2 now favors correctness-only by 2.250 points,
but its paired interval includes zero. The stronger updater's correctness-only
advantage over self-update is **9.250 points** in run 1 (95% interval **5.625–12.875**)
and **−0.375** in run 2 (**−3.125–2.375**). These comparisons use matching 32K
settings; changes from the earlier 16K table are not fresh paired context controls.

### Case knowledge base: retrieval baseline

This baseline keeps the diagnosis agent loop but replaces skill updates with
**case accumulation and retrieval**. After each training case, the clinical agent uses its
score, gold diagnosis and trajectory to summarize a clinical pattern,
test-ordering advice and diagnostic advice into a case knowledge base.

For later patients, `search_experience` retrieves up to ten relevant training
summaries. The agent has the same clinical tools and no learned skills. The
knowledge base is frozen for holdouts, which never enter it. This mechanism is
adapted from [DxEvolve](https://github.com/yhao-wang/DxEvolve).

| Training cases accumulated | Seed 0 | Seed 1 | Mean accuracy | Evaluation GPUs per seed |
| ---: | ---: | ---: | ---: | --- |
| 100 | 91.00% | 91.00% | **[91.000%](results/experience-example)** | 1 A6000 |
| 200 | 90.75% | 90.75% | **[90.750%](results/experience-example)** | 1 A6000 |

Click either mean to see an [actual generated case experience](results/experience-example),
including its case pattern, test-ordering advice and diagnostic advice.

At 100 cases, this baseline is 5.125 points above Learning run 1 GT self-updated skills,
1.500 points above Learning run 2 GT, and 0.750 points above Qwen3.8-27B-updated skills
with GT. It is a comparison of complete approaches:
skills are capped at 12 files / 32,000 bytes, while retrieval searches all saved
training summaries. Prompts, update procedures and capacity differ. Increasing
the case collection from 100 to 200 did not improve measured accuracy.

<details>
<summary>Retrieval checks and remaining checkpoints</summary>

All 1,600 holdout sessions retained empty skills and used training-only retrieval.
The inherited `skill` tool received 14 calls, all rejected without returning skill
content. Checks found no cross-use of skills or case collections. Planned
400/800-case checkpoints have not started. See [protocol, timing and checks](results/experience.md).

</details>

### Checkpoint selection

Learning run 1's 50/150-case checkpoints were added after seeing its 100-case results,
using saved libraries without further training. Learning run 2 fixed all four checkpoints
in advance. Both repetitions evaluate all four with both inference seeds:
**32 evaluation runs in total**. This does not independently confirm whichever
checkpoint scores best on the repeatedly used holdouts.
See [Learning run 1 checkpoint provenance](results/feedback.md#additional-checkpoints-at-50-and-150-cases)
and [Learning run 2 protocol and audits](results/feedback-replications.md).

### Learning curves across methods

![Holdout accuracy versus training cases for self-updated skills, stronger-model skill updates, and case retrieval.](figures/method-learning-curves.png)

All curves use the same diagnosis model. **Both supervised self-update feedback
conditions show two independent learning runs**: teal is GT and orange is correctness-only;
solid lines with circles are Learning run 1, dashed lines with squares are Learning run 2.
All markers are two-inference-seed means. Purple shows both stronger-updater GT
runs (solid diamonds: run 1; dashed squares: run 2). Brown shows both stronger-updater
correctness-only runs (solid triangles: run 1; dashed squares: run 2).
Lines connect measured endpoints. Costs, prompts and knowledge capacity differ across methods.
[SVG](figures/method-learning-curves.svg) · [Plot script](scripts/evaluation/plot_methods.py).

This overview covers GT, correctness-only and case retrieval. The
[three-feedback comparison across both updaters](results/stronger-trajectory-only-results.md#what-this-adds)
also includes learning without evaluator feedback; budget and frozen-library
interventions are separate experiments.

### Reflection output-budget follow-up

The [4K-versus-16K reflection-output study](results/reflection-output-budget.md)
has completed both new 100-case learning runs and all 12 primary evaluations.
For Qwen3.8 trajectory-only updates, rejected reflections fall **33→1** and
**44→2** per 100 cases. Accuracy does not consistently improve: on the original
holdouts, run 1 changes **78.500%→79.625%** and run 2 **85.125%→82.375%**.
Fresh separate-cohort comparisons at 32K diagnosis show the same directions
(**78.125%→78.875%** and **83.500%→80.875%**). All four paired 95% intervals
include zero. More successful skill publication alone is not evidence of better
skills. Historical 4K training provides the reference; reflection context stays
64K. All four supplementary 50-case evaluations are also complete: accuracy
changes **84.375%→81.250%** and **83.625%→80.125%**, accompanied by more
unfinished diagnoses. [Per-seed failures and paired intervals](results/reflection-output-budget.md#supplementary-50-training-cases).

### A useful skill can contain a harmful instruction

In a Qwen3.8 trajectory-only library, the [selective-deletion test](results/stronger-chole-gate-results.md)
removes a negative-ultrasound rule while preserving the rest of the document.
On the original holdouts, fresh controls score **78.250% intact, 84.250% after
selective removal, and 80.500% after whole-document removal**. The selective gain
is **+6.000 points (paired 95% interval +3.250 to +8.750)**; cholecystitis improves
without losing pancreatitis answers. The separate-cohort gain is **+2.625 points**,
but its interval crosses zero. All 12 evaluations passed audits. This refines the
[earlier whole-document test](results/stronger-chole-results.md); it is a post-hoc
instruction-bundle intervention, not an automated repair policy or clinical validation.

The [GT priority-rule test](results/gt-priority-results.md) is complete: removing
two explicit priority passages improves the fresh original-cohort control
**88.000%→90.125%**, with a tradeoff between diseases. The separate-cohort gain
remains uncertain; all 12 evaluations completed with no unfinished attempts.

### Interpretation limits

The feedback comparison contains **two learning trajectories per condition**,
with fixed training order. Both stronger-updater feedback conditions also have
two completed trajectories; retrieval currently has one. Two inference seeds use
the same 400 patients,
not 800 independent patients. Learning run 2's evaluation batching changed after its first
run, so differences between repetitions cannot be assigned solely to the
training seed. See [the deployment record](results/feedback-replications.md#evaluation-deployment-amendment-2026-09-24).
More training does not guarantee improvement. Reusing holdouts for multiple
checkpoints limits claims about the best checkpoint. Audits verify recorded
execution and scoring; they do not guarantee clinical validity of learned
rules. See [empty-library model baselines](results/baselines.md) for the separate
model comparison and historical baseline provenance.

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

<details>
<summary>Optional: test the Harness and MCP integration</summary>

The core tests use synthetic data. For tests that exercise the actual Harness
and MCP processes, install the baseline extra in a separate environment:

```bash
python3.12 -m venv .venv-harness
.venv-harness/bin/python -m pip install -e '.[baseline]'
.venv-harness/bin/python -m unittest discover -s tests -v
```

</details>

### Run clinical experiments

For the clinical-guideline feedback rerun with native skill loading, a 12-skill
limit, no byte cap and optional rationale, follow the complete
[rerun instructions](configs/GUIDELINES_RERUN.md).

These instructions target the **current paper main table**. Install the Harness
environment shown above before running experiments.

| Stage | Split and settings |
| --- | --- |
| Learn | `splits/train1000-holdout400-seed42.json`, training partition; first 250 cases in saved order; 16K diagnosis context and 64K reflection context |
| Evaluate | `splits/confirmation400-matchedmix-seed20260924.json`, holdout partition; all 400 patients; `configs/diagnosis-32k-probe.toml` (32,768-token diagnosis context) |
| Repeat | Two independent learning runs per condition; evaluate each frozen final library with inference seeds 0 and 1 |
| Baseline | No skills, evaluated on the same confirmation holdout with the same 32K config and both inference seeds |

The confirmation split changes evaluation patients, **not the training pool**.
Use the library retained after case 250, not a checkpoint selected by holdout
accuracy. The diagnosis model is Qwen3-30B-A3B-Instruct-2507-FP8 for every condition;
the updater and feedback vary. The config pins the diagnosis model revision.

1. Obtain an authorized MIMIC-CDM 1.1 ZIP and validate the inputs:

   ```bash
   export CDM_ARCHIVE=/path/to/mimic-cdm-1.1.zip
   .venv/bin/clinical-loop audit-data "$CDM_ARCHIVE"
   (cd splits && sha256sum -c SHA256SUMS)
   ```

2. Install vLLM in a separate environment using the recorded
   [dependencies](requirements/). Configure the
   [serving script](scripts/serving/launch.sh) for the diagnosis model and revision
   pinned in `configs/diagnosis-32k-probe.toml`, with `MAX_MODEL_LEN=32768`.
   Record the live server with the [serving recorder](scripts/serving/record.py).
   Evaluation seeds belong to the model server: run with `ENGINE_SEED=0` and
   then `ENGINE_SEED=1`, recording each with the matching `--engine-seed`.
   Restart the server for each library/seed evaluation; changing an output
   directory name does not change the inference seed.

3. Evaluate a published frozen library. This example uses the first learning
   run with reference-diagnosis feedback and the Qwen3-30B-A3B updater:

   ```bash
   .venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
     --split splits/confirmation400-matchedmix-seed20260924.json \
     --config configs/diagnosis-32k-probe.toml \
     --partition holdout \
     --skills-snapshot results/skills/self-update-gold/v67 \
     --endpoints http://127.0.0.1:8000/v1 --workers-per-endpoint 4 \
     --serving-manifest /path/to/diagnosis-seed0-serving.json \
     --output runs/confirmation32k-self-gold-learning1-eval0
   ```

   Repeat with the seed-1 server, its manifest and a new output directory.
   Omit `--skills-snapshot` for the no-skill baseline. The
   [feedback evaluation plan](results/feedback-value-plan.json) lists the baseline
   and eight final libraries for reference-diagnosis and correctness feedback.
   For trajectory-only feedback, use the final snapshots:
   [Qwen3 learning run 1](results/skills/self-update-trajectory-only-learning1/v100),
   [Qwen3 learning run 2](results/skills/self-update-trajectory-only-learning2/v99),
   [Qwen3.8 learning run 1](results/skills/qwen38-editor-trajectory-only-learning1/v51),
   and [Qwen3.8 learning run 2](results/skills/qwen38-editor-trajectory-only-learning2/v19).
   Together these cover the three completed feedback conditions and two updaters.
   Average the four evaluations per learned condition (two learning runs × two
   inference seeds); average only the two inference seeds for the baseline.
   The two proposed feedback extensions have no results yet.

4. To regenerate libraries, follow the
   [skill-learning commands](configs/README.md#sequential-skill-learning) and
   [independent updater setup](configs/README.md#independent-skill-update-model),
   using the original training split above and `--stop-after 250`. Start each
   learning run with empty skills; use learning server seeds 1 and 2 with the
   same patient order. Preserve the condition-specific feedback configs and
   16K diagnosis / 64K reflection budgets. The 32K config is for the frozen
   confirmation evaluation, not for retraining.

Start the [timer](scripts/experiments/time_run.py) while a run is live; afterward,
use the [audit script](scripts/evaluation/audit.py) and
[report script](scripts/evaluation/report.py) to verify and summarize it. Compare
with the [uniform 32K results](#uniform-32k-follow-up-on-the-same-separate-cohort).
Historical learning curves use a different holdout and context budget.

Clinical source data, weights, case-level traces and local planning notes are
**not included in this repository**. Published results are in [results/](results/).

## Code Structure

| Inspect or change | Entry point |
| --- | --- |
| Diagnosis prompt and clinical tools | [Prompt](src/clinical_skill_loop/agent/prompts/system.md), [tools](src/clinical_skill_loop/agent/tools.py) |
| Gold / correctness-only reflection | [Gold-feedback prompt](src/clinical_skill_loop/agent/prompts/reflection.md), [correctness-only prompt](src/clinical_skill_loop/agent/prompts/reflection-score-only.md) |
| Model settings, learning, serving and resume | [Configuration guide](configs/README.md), [fixed splits](splits/README.md) |
| Harness integration and skill snapshots | [Harness](src/clinical_skill_loop/agent/harness.py), [skills](src/clinical_skill_loop/agent/skills.py) |
| Experience search | [Configuration and commands](configs/experience/README.md), [implementation](src/clinical_skill_loop/experience) |
| Scoring and audits | [Evaluation code](src/clinical_skill_loop/evaluation), [audit/report scripts](scripts/evaluation) |
| Per-case logs, prompts, manifests and skill diffs | [Artifact guide](results/artifacts.md) |

Use `clinical-loop inspect-config`, `list-runs` and `inspect-run` to inspect
local experiments. See [Contributing](CONTRIBUTING.md) for tests and change rules.
Code and documentation are in English. Patient data, clinical traces, model
weights and local environments stay outside Git. Selected generated skills and
a case-experience example are published under `results/` with provenance;
full case collections and all other generated artifacts remain local.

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

## Appendix: Original holdout instructions

These instructions reproduce historical pilot and original-holdout experiments,
including the original learning curves. They do **not** reproduce the current
paper main table. The original holdout contains 400 patients and uses a 16K
diagnosis context for these comparisons. Both original split files contain the
same holdout; they differ in training-pool size. Keep the original configs and
explicit split arguments when reproducing those results.

Install the Harness environment shown above before running experiments.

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
4. For sequential learning and checkpoint evaluation, follow the
   [skill-learning commands](configs/README.md#sequential-skill-learning),
   [independent update-model configuration](configs/README.md#independent-skill-update-model),
   or [experience-search commands](configs/experience/README.md), depending on the condition.

Clinical source data, weights, case-level traces and local planning notes are
**not included in this repository**. Published results are in [results/](results/).

## Reflection without a step cap

For new unlimited-reflection experiments, use the `*-unlimited.toml` feedback
configs described in [configs/UNLIMITED_REFLECTION.md](configs/UNLIMITED_REFLECTION.md).
Historical configs retain their 20-step limit; diagnosis and evaluation are unchanged.

## Outcome-guided skill learning (no fine-tuning, Qwen3-4B)

An expert agent reads the student's chain of thought and turns the outcome into a reusable instruction.
Model weights are never updated; only a skill document changes.

1. Select one case from the split. The reference diagnosis stays with the evaluator and expert; the student receives
   only the history and the three observation tools.
2. The student attempts the case. `cases/NNNN/attempt.json` records the information received, per-step reasoning,
   every tool call and result, and the final diagnosis.
3. The expert (the same frozen model) receives the attempt plus the hidden reference diagnosis and lists errors,
   omissions and a suggested improvement (`feedback.json`).
4. Its `reusable_instruction` is deduplicated into the `outcome-guided-diagnosis` skill (at most 12 rules,
   `library/after-NNNN/skills/.../SKILL.md`) that is placed in the next student's prompt.

```bash
CUDA_VISIBLE_DEVICES=5 VLLM_USE_FLASHINFER_SAMPLER=0 .venv-vllm/bin/vllm serve /data/lp29938/models/Qwen3-4B \
  --served-model-name Qwen/Qwen3-4B --port 8005 --max-model-len 32768 \
  --enable-auto-tool-choice --tool-call-parser hermes --reasoning-parser qwen3
PYTHONPATH=src .venv-vllm/bin/python -m clinical_skill_loop.outcome_guided.run data/mimic-cdm.zip \
  --cases 10 --output runs/outcome-guided-qwen3-4b           # learn
PYTHONPATH=src .venv-vllm/bin/python -m clinical_skill_loop.outcome_guided.run data/mimic-cdm.zip \
  --partition holdout --cases 50 --no-learning --skills runs/outcome-guided-qwen3-4b/library/final \
  --output runs/outcome-guided-qwen3-4b-eval                  # frozen evaluation
```

Pass `--allow-archive-rehash` for a re-zipped archive whose outer SHA-256 differs from the split; inner member
checksums and every split admission are still verified.
