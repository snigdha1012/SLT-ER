# Clinical Agent Improvement Loop

We study how a clinical agent can improve through a repeated **agent loop**:
diagnose a patient, learn from feedback, and apply what it learned to the next
patient. DeepSeek Harness runs the agent; **skills** carry its learning forward
while its model weights stay fixed.

![Clinical Agent Learning Loop: one patient case per cycle, feedback-driven skill revision, and a separate case-retrieval baseline.](figures/clinical-agent-learning-loop.png)

*The diagram shows training: each cycle handles one patient case, carrying skills into a fresh conversation while keeping model weights fixed. Holdout evaluation freezes the skills or retrieval collection, provides no feedback and performs no updates. The separate retrieval baseline accumulates case summaries instead of revising skills. Feedback marked “To explore” is planned, not yet tested.*

> **The agent loop**
>
> Diagnose → receive feedback → reflect → update skills when needed →
> apply those skills to the next patient → repeat.

**A skill is a reusable package that gives an agent specialized knowledge and
procedures for carrying out a task.** It contains instructions and can include
scripts, reference materials, templates, and other resources the agent accesses
as needed. See the [Agent Skills overview](https://agentskills.io/home) and
[DeepSeek Harness skill support](https://github.com/deepseek-ai/deepseek-harness/tree/master/packages/skill).

In this project, the agent starts with an empty skill library and revises it
from completed cases and feedback.

We compare **different feedback** and **different skill-update models**, alongside
two baselines: diagnosis without learned skills, and retrieval from a knowledge
base of accumulated training cases.

[Model baselines](#model-baselines-without-skill-learning) ·
[Feedback conditions](#feedback-conditions) ·
[Skill-learning results](#feedback-comparison) ·
[Skill mechanisms](results/skill-mechanisms.md) ·
[Case-retrieval baseline](#case-knowledge-base-retrieval-baseline) ·
[Sequential diagnosis](#sequential-diagnosis-mai-dxo-and-sdbench) ·
[Run experiments](#getting-started)

## Feedback Conditions

In the learning experiments, the **clinical agent** uses
**Qwen3-30B-A3B** (`Qwen/Qwen3-30B-A3B-Instruct-2507-FP8`) to diagnose patients.
After each training case, it receives feedback. We test two ways to update its skills:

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
  - [x] **Stronger-model update:** the first learning run has both seeds at 50, 100, 150 and 250 cases. See [results and audits](results/qwen38-feedback.md); the second run is training under the [fixed follow-up protocol](results/three-a100-followup-protocol.md).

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
  pancreatitis. The [fixed split](splits/README.md) contains an ordered pool of
  1,000 training patients and **400 holdout patients**, with one admission per
  patient and no patient overlap.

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

- **Evaluate:** freeze a library and run the diagnosis loop on all 400 holdouts
  with inference seeds **0 and 1**. The agent can use skills and clinical tools,
  but receives no feedback and cannot update skills. Identical libraries reuse
  evaluations; holdout errors never guide skill edits.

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

| Setting | Current skill-learning experiments |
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
the submitted answer.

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

For the mechanisms behind these curves, see [what the learned skills actually change](results/skill-mechanisms.md): library growth, verified skill calls, concrete diagnostic changes, and execution failures. The report also documents substantial variation in a fresh evaluation of an unchanged library.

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
[measured usage and budget interpretation](results/qwen38-feedback.md#gt-second-learning-run).*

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
The first learning run starts empty and keeps the same 64K reflection budget.
Each mean covers both inference seeds on the fixed 400 holdouts.

| Training cases | Mean accuracy |
| ---: | ---: |
| 50 | [87.000%](results/skills/qwen38-editor-correctness-only/v18) |
| 100 | [87.500%](results/skills/qwen38-editor-correctness-only/v19) |
| 150 | [87.750%](results/skills/qwen38-editor-correctness-only/v20) |
| 250 | [87.125%](results/skills/qwen38-editor-correctness-only/v26) |

**This trajectory stays near 87% across the four checkpoints.** At 250 cases,
correctness-only scores 87.125% versus 86.750% with GT, a 0.375-point difference.
This first pair does not establish equivalence or a reliable feedback
advantage. The second GT trajectory is complete; correctness-only is still training.
[Per-seed counts, training outcomes and audits](results/qwen38-feedback.md).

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

All curves use the same diagnosis model. **Each self-update feedback condition
now shows both independent learning runs**: teal is GT and orange is correctness-only;
solid lines with circles are Learning run 1, dashed lines with squares are Learning run 2.
All markers are two-inference-seed means. Purple shows both stronger-updater GT
runs (solid diamonds: run 1; dashed squares: run 2). Brown triangles show the
first stronger-updater correctness-only run.
Lines connect measured endpoints. Costs, prompts and knowledge capacity differ across methods.
[SVG](figures/method-learning-curves.svg) · [Plot script](scripts/evaluation/plot_methods.py).

### Interpretation limits

The feedback comparison contains **two learning trajectories per condition**,
with fixed training order. Stronger-updater GT also has two completed trajectories;
stronger-updater correctness-only and retrieval each currently have one. Two inference seeds use the same 400 patients,
not 800 independent patients. Learning run 2's evaluation batching changed after its first
run, so differences between repetitions cannot be assigned solely to the
training seed. See [the deployment record](results/feedback-replications.md#evaluation-deployment-amendment-2026-09-24).
More training does not guarantee improvement. Reusing holdouts for multiple
checkpoints limits claims about the best checkpoint. Audits verify recorded
execution and scoring; they do not guarantee clinical validity of learned
rules. See [empty-library model baselines](results/baselines.md) for the separate
model comparison and historical baseline provenance.

## Sequential Diagnosis: MAI-DxO and SDBench

This part tests whether diagnosing step by step helps, after MAI-DxO and SDBench
([Nori et al., 2025](https://arxiv.org/abs/2506.22405)). These are inference conditions:
skills are empty and nothing is learned between patients.

> **Default change:** every diagnosis session now opens with only the first one or two
> sentences of the history of present illness; the agent asks for the rest with
> `ask_question`. The results above were run with the full history up front.

| Component | What it does | Code |
| --- | --- | --- |
| Hidden history | The first message holds the opening of the history (at least 12 words, at most two sentences). `ask_question` returns up to three sentences copied verbatim from the record, chosen by a Gatekeeper model with a keyword fallback, or "Not documented in the recorded history." | [gatekeeper.py](src/clinical_skill_loop/agent/gatekeeper.py) |
| `list_imaging` | Lists the patient's imaging studies by region and modality, with the number of reports `imaging` would return, so the agent chooses which to read. Always registered. | [imaging_catalog.py](src/clinical_skill_loop/agent/imaging_catalog.py) |
| Orchestrator | Runs a case in rounds inside one Harness session. Each round ends with a `DECISION` line, and a gate decides when a diagnosis is accepted. | [orchestrator/](src/clinical_skill_loop/orchestrator), [versions and settings](configs/orchestrator/README.md) |
| SDBench mode | `--benchmark sdbench`: each case opens with a cached two-to-three-sentence abstract, and the agent has only `ask_question` and `order_test`. Recorded results return verbatim; tests missing from the record get a synthetic result. Each visit costs $300 and each test its CPT price. | [sdbench/](src/clinical_skill_loop/sdbench) |
| Abstention | A final diagnosis that starts with `DIAGNOSIS INCOMPLETE` scores incorrect and is counted separately. | [diagnosis.py](src/clinical_skill_loop/evaluation/diagnosis.py) |
| Paper prompts | The paper's Figure 4 prompt and five MAI-DxO personas, verbatim, with our runnable adaptations. | [prompts/paper](src/clinical_skill_loop/agent/prompts/paper/README.md) |

### Orchestrator versus single-turn on the holdouts

Diagnosis models are Qwen3-4B-Instruct-2507 and Qwen3.5-35B-A3B-FP8, both with thinking off,
not the Qwen3-30B-A3B used above. Every run covers all 400 holdout patients. Accuracy is the
mean over seeds, and failed sessions count as incorrect.

| History | Orchestrator version | Model | Seeds | Single-turn | Orchestrator |
| --- | --- | --- | ---: | ---: | ---: |
| Hidden, with Gatekeeper | v3: one agent | Qwen3.5-35B | 1 | 71.75% | **84.25%** |
| Hidden, with Gatekeeper | v3: one agent | Qwen3-4B | 1 | 70.75% | 73.75% |
| Full, with `list_imaging` | v2: panel with workup gate | Qwen3.5-35B | 5 | 79.65% | 81.10% |
| Full, with `list_imaging` | v2: panel with workup gate | Qwen3-4B | 5 | 71.95% | 68.80% |
| Full | v1: five-persona panel | Qwen3.5-35B | 5 | 81.35% | 81.60% |
| Full | v1: five-persona panel | Qwen3-4B | 10 | 68.77% | 67.58% |

**Finding: the orchestrator helps most when the history is hidden.** With one seed it gains
12.50 points for Qwen3.5-35B and 3.00 for Qwen3-4B. With the full history up front, the gap
ranges from −3.15 to +1.45 points.

*Table notes: v3 Qwen3.5-35B single-turn ran out of its 20-step limit in 38 sessions.
In v2 Qwen3.5-35B seed 0, 64 orchestrator sessions failed at Harness start-up; seeds 1–4 alone
give 83.88% versus 79.88%. Removing the v1 Challenger review scores 67.48% (Qwen3-4B, 10 seeds)
and 79.65% (Qwen3.5-35B, 5 seeds).*

### SDBench-style benchmark: development results

Each condition ran once on 200 training patients. Qwen3.5-35B wrote the abstracts and acted as
Gatekeeper and Judge in every run. **Judge accuracy** is the paper's metric: a five-point score
against the discharge diagnosis, with 4 or more counted correct. **Label accuracy** uses the
[fixed scorer](src/clinical_skill_loop/evaluation/diagnosis.py).

| Condition | Judge accuracy | Label accuracy | Mean cost per case |
| --- | ---: | ---: | ---: |
| Qwen3.5-35B, MAI-DxO | **69.5%** | 76.0% | $1,000 |
| Qwen3.5-35B, Figure 4 baseline | 56.5% | 58.5% | $821 |
| Qwen3.5-35B, instant answer | 40.0% | 46.5% | $0 |
| Qwen3-4B, MAI-DxO | 57.5% | 60.0% | $702 |
| Qwen3-4B, Figure 4 baseline | 43.0% | 46.5% | $403 |
| Qwen3-4B, instant answer | 40.5% | 43.0% | $0 |

**Finding: MAI-DxO beats the Figure 4 baseline by 13.0 Judge points with Qwen3.5-35B and 14.5
with Qwen3-4B, at a higher cost per case.** Synthetic results made up 23–36% of ordered tests.
The 400 hidden test patients (the confirmation split) have not been used.

### Run sequential diagnosis

Every step below reads patient records. Run it on the cluster with locally served models.

```bash
# Orchestrator v3 on the holdouts
.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
  --config configs/orchestrator/solve-v3.toml --orchestrator configs/orchestrator/panel-v3.toml \
  --split splits/train1000-holdout400-seed42.json --partition holdout \
  --serving-manifest serving.json --workers-per-endpoint 16 --output runs/orchestrator-v3-seed0

# SDBench: 1. cache abstracts once per split
.venv-harness/bin/python -m clinical_skill_loop.sdbench.abstracts "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json --partitions train \
  --endpoint http://127.0.0.1:8000/v1 --model "$MODEL" --output abstracts.json
# 2. run a condition (repeat with the MAI-DxO configs, or with --variant instant)
.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
  --config configs/sdbench-baseline.toml --benchmark sdbench --abstracts abstracts.json \
  --split splits/train1000-holdout400-seed42.json --partition train --limit 200 \
  --output runs/sdbench/baseline
#    MAI-DxO: --config configs/orchestrator/solve-mai-dxo.toml --orchestrator configs/orchestrator/panel-mai-dxo.toml
# 3. judge, then 4. report accuracy, mean cost and the Pareto frontier
.venv-harness/bin/python scripts/evaluation/judge_sdbench.py "$CDM_ARCHIVE" runs/sdbench/*/ \
  --endpoint http://127.0.0.1:8000/v1 --model "$MODEL"
.venv-harness/bin/python scripts/evaluation/report_sdbench.py runs/sdbench/*/ \
  --output report.json --plot pareto.png
```

Other SDBench options:

- `--variant question_only | budgeted | instant` selects the paper's variant; `--budget` sets the spending limit in USD.
- `--no-synthetic` answers "Not available." instead of a synthetic result.
- `--gatekeeper-endpoint` and `--gatekeeper-model` use a separate Gatekeeper model.
- [ensemble_sdbench.py](scripts/evaluation/ensemble_sdbench.py) combines several runs.

Single-turn runs spend one step per question or test, so our SDBench baselines used
`max_steps = 40` with a 32K context. Keep `MAX_MODEL_LEN >= 32768` on the server.

Further analysis scripts:

- [report_orchestrator.py](scripts/evaluation/report_orchestrator.py) and
  [analyze_orchestrator_failures.py](scripts/evaluation/analyze_orchestrator_failures.py)
  summarize orchestrator runs.
- [audit_tool_responses.py](scripts/evaluation/audit_tool_responses.py) checks tool answers
  against the record.
- [eval_gatekeeper.py](scripts/evaluation/eval_gatekeeper.py) scores the Gatekeeper on
  training histories.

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
5. For the orchestrator and the SDBench-style benchmark, see
   [Run sequential diagnosis](#run-sequential-diagnosis).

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
| Hidden history, Gatekeeper and `list_imaging` | [Gatekeeper](src/clinical_skill_loop/agent/gatekeeper.py), [imaging catalog](src/clinical_skill_loop/agent/imaging_catalog.py), [MCP server](src/clinical_skill_loop/agent/mcp.py) |
| Orchestrator | [Configurations](configs/orchestrator/README.md), [implementation and prompts](src/clinical_skill_loop/orchestrator) |
| SDBench-style benchmark | [Environment, costs and prompts](src/clinical_skill_loop/sdbench), [paper prompts](src/clinical_skill_loop/agent/prompts/paper/README.md) |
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
- [Sequential Diagnosis with Language Models](https://arxiv.org/abs/2506.22405) (Nori et al., 2025)
  — the MAI-DxO orchestrator and SDBench design, and the prompts quoted in
  [prompts/paper](src/clinical_skill_loop/agent/prompts/paper/README.md).
- [Dx0](https://github.com/adrianwedd/Dx0) — the CPT price table used by the SDBench cost model.
  See the bundled [MIT notice](src/clinical_skill_loop/resources/DX0_LICENSE.txt).
- [vLLM](https://github.com/vllm-project/vllm) — local model inference and serving.
- The **Qwen** and **Google Gemma** teams — model checkpoints linked in the results table.
