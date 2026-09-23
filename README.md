# Clinical Agent Improvement Loop

We study how a clinical agent can improve through a repeated **agent loop**:
diagnose a patient, learn from feedback, and apply what it learned to the next
patient. DeepSeek Harness runs the agent; **skills** carry its learning forward
while its model weights stay fixed.

**Diagnose a case → receive feedback → review the full trajectory → decide whether
to update skills → carry those skills forward to the next patient → repeat.**

**A skill is a reusable package that gives an agent specialized knowledge and
procedures for carrying out a task.** It contains instructions and can include
scripts, reference materials, templates, and other resources the agent accesses
as needed. See the [Agent Skills overview](https://agentskills.io/home) and
[DeepSeek Harness skill support](https://github.com/deepseek-ai/deepseek-harness/tree/master/packages/skill).

**In this project, we study learning through skill updates.** Starting with an
empty library, the agent writes and revises clinical instructions based on
completed cases and feedback. The same clinical agent carries these skills
forward to each new patient, while keeping patient conversations separate.
During reflection, it can also review allowed logs from earlier training cases.
A revision creates a new skill-library version; deciding not to revise keeps
the existing version.

The main experiments ask **which feedback helps the agent learn useful skills**
and **whether a stronger model can write better skills for the same diagnosis
agent**. We also run two baselines: diagnosis without learned skills across
several models, and a separate **case knowledge base** that accumulates training
case summaries and retrieves them through a search tool. The latter does not
create or update skills.

[Model baselines](#model-baselines-without-skill-learning) ·
[Feedback conditions](#feedback-conditions) ·
[Skill-learning results](#moe-feedback-comparison) ·
[Case-retrieval baseline](#case-knowledge-base-retrieval-baseline) ·
[Run experiments](#getting-started)

## Experiment

The agent loop connects two activities: gathering evidence to diagnose the
current patient, then learning from that completed case. Updated skills return
to the diagnosis stage when the agent sees the next patient.

- **Data:** MIMIC-CDM 1.1, covering appendicitis, cholecystitis, diverticulitis and
  pancreatitis. All current arms use the [saved patient split](splits/README.md)
  and training order, with **400 fixed holdout patients**, one admission per
  patient and no overlap with training. The saved training pool has 1,000 patients.
- **Diagnose:** read the history, consult relevant skills, choose a clinical
  tool, and inspect its returned findings. The agent uses those findings to
  decide which skill or tool to use next, repeating until it submits a diagnosis
  and proposed treatment or reaches its budget.
  DeepSeek Harness runs the loop and records the model messages and tool calls.
  Holdout sessions receive no evaluator feedback.
- **Learn and carry forward:** start with an empty skill library. After each training
  diagnosis, score the answer and let the reflection agent review the trajectory
  and decide whether to update skills. Proposed edits must pass format, capacity
  and Harness-loading checks; the agent can repair and resubmit rejected proposals
  within its budget. These checks do not validate medical correctness. Save the
  resulting library so the clinical agent can use what it has learned when
  diagnosing the next patient. Cases are sequential, and unchanged skill content
  retains its existing version.
- **Evaluate what the loop has learned:** freeze the skill library at a checkpoint
  and run the diagnosis stage on all 400 holdouts with inference seeds **0 and 1**.
  The agent still selects skills and calls clinical tools, but the learning stage
  is disabled: no holdout feedback or skill updates are allowed.
  Identical libraries reuse evaluations. Holdout errors never guide skill edits.
- **Metric:** primary diagnosis accuracy under the [frozen scorer](src/clinical_skill_loop/evaluation/diagnosis.py).
  Failed or incomplete sessions count as incorrect. Treatment quality is not
  scored, and this is not the full upstream evaluator.

## Feedback Conditions

We distinguish **what feedback the agent receives** from **which model updates
its skills**. The top-level checklist lists feedback conditions; the sublists
show the skill updater tested under each condition. In both updater settings,
the same MoE clinical agent diagnoses patients and uses the resulting skills.

A checked feedback condition has at least one completed experiment. A checked
updater has a completed two-seed holdout evaluation at the stated checkpoint;
this does not imply that all later checkpoints are complete.

- [x] **Score + gold diagnosis + full trajectory** — reveal the correct diagnosis
  after the training answer; reflect on the trace and current skills.
  - [x] **Self-update:** the MoE clinical agent reviews its own case and updates
    its skills. Two-seed evaluations are complete at 100 and 250 training cases.
  - [x] **Stronger-model update:** Qwen3.8-27B-FP8 reviews the case and directly
    revises skills for the MoE clinical agent. Both seeds are complete at 100
    training cases; the 250-case evaluation still needs seed 1.
- [x] **Correct/incorrect only** — retain the trace and submitted answer, but
  withhold the explicit gold label from reflection and its readable history.
  - [x] **Self-update:** the MoE clinical agent updates its own skills. Two-seed
    evaluations are complete at 100 and 250 training cases.
  - [ ] **Stronger-model update:** Qwen3.8-27B-FP8 updates the skills using only
    this feedback. This combination has not been tested.
- [ ] **Gold diagnosis with explanation** — add a reliable explanation of the
  decisive evidence and the error.
- [ ] **Solved examples or clinical guidelines** — supply reference material
  during reflection and record its provenance.
- [ ] **Stronger-model critique** — a stronger model supplies a critique as
  additional feedback; the MoE still writes the skill changes. This differs
  from the completed experiment where Qwen3.8 directly edits the skills.
- [ ] **Process and cost feedback** — assess tool use, unsupported claims,
  redundant actions, tokens or latency separately from diagnosis accuracy.

The first condition supplies both a binary score and the correct diagnosis.
Reflection can inspect the completed trajectory and current skills, and optionally
review earlier training logs. The score is **1 for a correct primary diagnosis
and 0 otherwise**; treatment quality is not scored.

## Results

### Model baselines without skill learning

These baselines run only the diagnosis stage of the agent loop: the model can
request clinical evidence and answer, but it has no learned skills, case-retrieval
tool, or updates between patients. Each model diagnosed the same **400 holdout
cases**. Accuracy is the mean of inference seeds 0 and 1.

| Diagnosis model | Mean accuracy | Thinking |
| --- | ---: | --- |
| [Qwen3.8-27B-FP8](https://huggingface.co/Qwen/Qwen3.8-27B-FP8) | **84.50%** | On |
| [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) | 76.25% | On |
| [Gemma4-12B-IT](https://huggingface.co/google/gemma-4-12B-it) | 74.50% | On |
| [Qwen3-30B-A3B-Instruct-2507-FP8](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507-FP8) | 80.50% | Off |

The later MoE empty-skill repeat scored **80.750%** (82.00% / 79.50%); it is the
reference in the current skill-learning tables below. The original 80.50% and
this repeat are separate runs, not conflicting scores for the same evaluation.
See [baseline details](results/baselines.md) and
[repeat provenance](results/stronger-editor.md) for the evaluation context.

### Skill-learning setup

In the tables below, **MoE** means `Qwen3-30B-A3B-Instruct-2507-FP8`, which
performs diagnosis in every learning condition. **GT** means the explicit gold
diagnosis name supplied after a training answer. All current skill-learning
arms use **64K reflection context from case one**, 16K diagnosis context,
4,096 output tokens per call, 20 steps and 900 seconds per session, and at most
12 skills / 32,000 UTF-8 bytes. MoE thinking is off; the Qwen3.8 editor uses its
recorded `low` reasoning setting.

**“MoE + GT” below always means the new 64K-from-case-one trajectory.** The older
run that used 16K for its first 100 reflections is retained only in
[historical results](results/historical-moe.md); its scores are not mixed into
these comparisons.

### MoE feedback comparison

This comparison changes the feedback in the learning stage of the loop. Both
arms use MoE for diagnosis and skill updates, retaining the model's own answer
and full clinical trajectory. **MoE + GT** additionally supplies the
correct diagnosis; **correctness-only** supplies the binary correctness result
without that explicit label. The reflection prompt describes the available
feedback. Correctness-only is still supervised: positive feedback confirms the
submitted answer.

**How to read the tables:** “Training cases” is the number of cases processed
before freezing the skill library, not the evaluation sample size. Each seed evaluates
that same frozen library on all 400 holdout patients; seeds 0 and 1 are two
inference runs, not two independently trained libraries. “Mean” is the average
of those two accuracies. For example, 250-case MoE + GT means 368/400 and
365/400, averaging 91.625%. Pending seeds have no reported mean.

| Training cases | Feedback | Seed 0 | Seed 1 | Mean accuracy |
| ---: | --- | ---: | ---: | ---: |
| 0 | Empty skills, local baseline | 82.00% | 79.50% | 80.750% |
| 100 | MoE + GT | 85.75% | 86.00% | **85.875%** |
| 100 | MoE + correctness-only | 86.25% | 86.50% | **86.375%** |
| 250 | MoE + GT | 92.00% | 91.25% | **91.625%** |
| 250 | MoE + correctness-only | 79.50% | 78.75% | **79.125%** |

**The conditions are close at 100 cases, but diverge by 250.** Gold feedback
improves by 5.750 percentage points; correctness-only declines by 7.250 points.
At case 250, GT leads by **12.500 points** (50 more correct answers per seed).
This supports a benefit of explicit gold feedback in these trajectories; it
does not establish a general effect across independent learning runs. A paired
patient bootstrap gives a descriptive 95% interval of **+9.125 to +16.000 points**
for the case-250 gap, conditional on the learned libraries.

Both arms resumed their own case-100 library without replay, restarting a
seed-1 model service. Training, all four case-250 evaluations and durable
archives passed audits. See [feedback results and provenance](results/feedback.md)
for skill versions, failures, token/budget settings, timings and audit scope.

The gold arm's improvement is concentrated in **pancreatitis**: correct answers
rise from 57 / 59 to 85 / 81 across the two seeds, **out of 95 patients per
seed**. This contributes 50 net additional
correct answers, while the overall gain is 46. A review rescored all 1,600 answers
at the 100/250 checkpoints and reproduced the totals. The reported checks found
no explicit gold-answer exposure to the diagnosis sessions. The
[class breakdown and log review](results/feedback.md#matched-feedback-comparison-at-250-cases)
explain the evidence and its limits; they do not establish that the generated
clinical rules are sound or identify a single skill as the cause.

### Stronger model for skill updates

This comparison changes who updates skills in the learning stage of the loop.
The MoE diagnoses cases in both conditions. After each training answer, either
the MoE itself or Qwen3.8-27B-FP8 reviews the score, gold diagnosis, full trajectory
and current skills, then decides whether to revise the skill library. The MoE
uses the resulting skills when it diagnoses the next patient.

| Skill-update model | Training cases | Seed 0 | Seed 1 | Mean accuracy | Evaluation GPUs per seed |
| --- | ---: | ---: | ---: | ---: | --- |
| MoE | 100 | 85.75% | 86.00% | 85.875% | 1 A100 |
| Qwen3.8-27B-FP8 | 100 | 89.25% | 91.25% | **90.250%** | 3 A100s |
| MoE | 250 | 92.00% | 91.25% | **91.625%** | 1 A100 |
| Qwen3.8-27B-FP8 | 250 | 88.50% | Pending | Pending | 3 A6000s (seed 0) |

At 100 cases, the stronger updater leads by **4.375 percentage points**. Its
250-case evaluation still needs seed 1, so the longer-run comparison is incomplete.
The Qwen3.8 diagnosis-only baseline above is a different experiment: here Qwen3.8
only updates skills, and the MoE still answers the holdout cases.

Evaluation uses one complete model per GPU (TP=1); multi-GPU runs distribute cases
across independent replicas. Hardware and request scheduling differ. Training
allocations, timing, and the transfer after case 114 are documented in the
[stronger-editor results](results/stronger-editor.md).

A log review confirmed that all 400 case-250 seed-0 sessions used only the frozen
seven-skill v58 library and had no case-search tool. It also found **255 rejected
unknown-tool calls across 194 cases**, mostly skill names mistakenly called as
tools. These are call counts, not failed-session counts; the final score is
354/400, including one incomplete session counted as incorrect. See the
[tool-call diagnosis](results/stronger-editor.md#case-250-tool-call-review).

### Case knowledge base: retrieval baseline

This baseline keeps the diagnosis agent loop but replaces skill updates with
**case accumulation and retrieval**. The same MoE diagnoses each training case,
receives its score and gold diagnosis,
and summarizes the trajectory into a clinical pattern, test-ordering advice and
diagnostic advice. The summaries are appended to a case knowledge base.

On subsequent cases, a `search_experience` tool retrieves up to ten relevant
training summaries. The agent uses the accumulated case knowledge base for each
new patient, with the same clinical tools and no learned skills. Patient
conversations are separate. The knowledge base is frozen for
holdout evaluation; holdout cases never enter it. The mechanism is adapted from
[DxEvolve](https://github.com/yhao-wang/DxEvolve).

| Training cases accumulated | Seed 0 | Seed 1 | Mean accuracy | Evaluation GPUs per seed |
| ---: | ---: | ---: | ---: | --- |
| 100 | 91.00% | 91.00% | **91.000%** | 1 A6000 |
| 200 | 90.75% | 90.75% | **90.750%** | 1 A6000 |

At 100 cases, this baseline is 5.125 points above MoE-updated skills and 0.750
points above Qwen3.8-updated skills. It is a comparison of complete approaches:
skills are capped at 12 files / 32,000 bytes, while retrieval searches all saved
training summaries. Prompts, update procedures and capacity differ. Increasing
the case collection from 100 to 200 did not improve measured accuracy.

All 1,600 holdout sessions retained empty skills; all retrieved text matched the
corresponding training-only snapshot. The inherited `skill` tool was still visible,
but its 14 attempted calls all failed and returned no skill content. Together with
the stronger-editor review, checks covered 2,000 distinct sessions and found no
cross-use of skills or case collections. See [baseline protocol, timing and checks](results/experience.md).

The 100/200-case evaluations are complete; the planned 400/800-case checkpoints
have not started. See the detailed report for continuation requirements.

### Retrospective checkpoints in progress

Both 250-case arms completed before these evaluations began. Saved libraries
are evaluated directly; no training is repeated. The 50/150 cutoffs were added
after the 100-case results were seen, so they describe learning curves rather
than independently confirming a best checkpoint. Each completed entry below
has passed artifact audit and durable archive verification.

| Feedback | Training cases | Seed 0 | Seed 1 | Mean accuracy |
| --- | ---: | ---: | ---: | ---: |
| Correctness-only | 50 | 86.50% | 84.75% | **85.625%** |
| MoE + GT | 50 | 83.50% | 84.00% | **83.750%** |
| Correctness-only | 150 | Pending | Pending | Pending |
| MoE + GT | 150 | Pending | Pending | Pending |

See [detailed feedback results](results/feedback.md) for denominators and failed
session counts and the evaluation schedule.

### Interpretation limits

Each condition has **one learning trajectory**. Two inference seeds use the
same 400 patients, not 800 independent patients or two learning replications.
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
4. For sequential learning and checkpoint evaluation, follow the
   [skill-learning commands](configs/README.md#sequential-skill-learning),
   [independent update-model configuration](configs/README.md#independent-skill-update-model),
   or [experience-search commands](configs/experience/README.md), depending on the condition.

Clinical source data, weights, case-level traces, planning notes, and detailed experiment reports
are **not included in this repository**.

## Code Structure

| Inspect or change | Entry point |
| --- | --- |
| Diagnosis prompt and clinical tools | [Prompt](src/clinical_skill_loop/agent/prompts/system.md), [tools](src/clinical_skill_loop/agent/tools.py) |
| GT / correctness-only reflection | [GT prompt](src/clinical_skill_loop/agent/prompts/reflection.md), [correctness-only prompt](src/clinical_skill_loop/agent/prompts/reflection-score-only.md) |
| Model settings, learning, serving and resume | [Configuration guide](configs/README.md), [fixed splits](splits/README.md) |
| Harness integration and skill snapshots | [Harness](src/clinical_skill_loop/agent/harness.py), [skills](src/clinical_skill_loop/agent/skills.py) |
| Experience search | [Configuration and commands](configs/experience/README.md), [implementation](src/clinical_skill_loop/experience) |
| Scoring and audits | [Evaluation code](src/clinical_skill_loop/evaluation), [audit/report scripts](scripts/evaluation) |
| Per-case logs, prompts, manifests and skill diffs | [Artifact guide](results/artifacts.md) |

Use `clinical-loop inspect-config`, `list-runs` and `inspect-run` to inspect
local experiments. See [Contributing](CONTRIBUTING.md) for tests and change rules.
Code and documentation are in English. Patient data, clinical traces, generated
skills, weights and local environments stay outside Git; `results/` contains
only shareable aggregate results and documentation.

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
