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

In this project, the agent starts with an empty skill library and revises it
from completed cases and feedback. It carries those skills to each new patient,
while keeping patient conversations separate.

We compare **different feedback** and **different skill-update models**, alongside
two baselines: diagnosis without learned skills, and retrieval from a knowledge
base of accumulated training cases.

[Model baselines](#model-baselines-without-skill-learning) ·
[Feedback conditions](#feedback-conditions) ·
[Skill-learning results](#moe-feedback-comparison) ·
[Case-retrieval baseline](#case-knowledge-base-retrieval-baseline) ·
[Run experiments](#getting-started)

## Feedback Conditions

What feedback helps the agent learn useful skills from a completed case? We test
the options below. The clinical agent can revise its own skills, or a stronger
model, Qwen3.8-27B-FP8, can revise them on its behalf. In either case, the clinical
agent uses the resulting skills to diagnose the next patient. Here the clinical
agent is Qwen3-30B-A3B-Instruct-2507-FP8, abbreviated as **MoE**.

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
| [Qwen3.8-27B-FP8](https://huggingface.co/Qwen/Qwen3.8-27B-FP8) | **84.50%** | On |
| [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) | 76.25% | On |
| [Gemma4-12B-IT](https://huggingface.co/google/gemma-4-12B-it) | 74.50% | On |
| [Qwen3-30B-A3B-Instruct-2507-FP8](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507-FP8) | 80.50% | Off |

The current skill-learning comparisons use a later MoE empty-skill repeat:
**80.750%** (82.00% / 79.50%). This and the original 80.50% are separate runs.
See [baseline details](results/baselines.md) and [repeat provenance](results/stronger-editor.md).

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

Both arms use MoE for diagnosis and skill updates. They receive their own answer,
full trajectory and correctness score; **MoE + GT** also receives the correct
diagnosis. Correctness-only still provides supervision: a positive score confirms
the submitted answer.

**Reading the tables:** training cases count how many cases the agent learned
from before the library was frozen. Each seed evaluates that library on the
same 400 holdout patients. Mean accuracy averages the two seeds; pending seeds
have no reported mean.

| Training cases | Feedback | Seed 0 | Seed 1 | Mean accuracy |
| ---: | --- | ---: | ---: | ---: |
| 0 | Empty skills, local baseline | 82.00% | 79.50% | 80.750% |
| 100 | MoE + GT | 85.75% | 86.00% | **85.875%** |
| 100 | MoE + correctness-only | 86.25% | 86.50% | **86.375%** |
| 250 | MoE + GT | 92.00% | 91.25% | **91.625%** |
| 250 | MoE + correctness-only | 79.50% | 78.75% | **79.125%** |

**The conditions are close at 100 cases but diverge by 250.** Gold feedback rises
5.750 percentage points; correctness-only falls 7.250 points. The case-250 gap is
**12.500 points**, or 50 more correct answers per seed with gold feedback.

Most of the gold arm's improvement comes from pancreatitis: correct answers rise
from 57 / 59 to 85 / 81, out of 95 patients per seed. This contributes 50 net
additional correct answers across both seeds, while the overall gain is 46.
The improvement is therefore not uniform across diagnoses.

Training and evaluations passed artifact audits. A review rescored all 1,600
gold-arm answers at cases 100/250 and found no explicit gold-answer exposure in
diagnosis inputs. These results describe one learning trajectory per condition;
they do not establish general clinical improvement. See [feedback results](results/feedback.md)
for class breakdowns, uncertainty estimates, failures, timing and audit scope.

### Stronger model for skill updates

This changes the skill-update stage of the loop: either the MoE itself or
Qwen3.8-27B-FP8 reviews the same type of feedback and revises skills. The MoE
continues to diagnose patients using the resulting skills in both conditions.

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

Case-250 seed 0 used only its frozen seven-skill library, with no case-search
tool. It had **255 rejected unknown-tool calls across 194 cases**, mostly skill
names called as tools. These are not failed-session counts; the one incomplete
session is included as incorrect. See the [tool-call review](results/stronger-editor.md#case-250-tool-call-review).

### Case knowledge base: retrieval baseline

This baseline keeps the diagnosis agent loop but replaces skill updates with
**case accumulation and retrieval**. After each training case, the MoE uses its
score, gold diagnosis and trajectory to summarize a clinical pattern,
test-ordering advice and diagnostic advice into a case knowledge base.

For later patients, `search_experience` retrieves up to ten relevant training
summaries. The agent has the same clinical tools and no learned skills. The
knowledge base is frozen for holdouts, which never enter it. This mechanism is
adapted from [DxEvolve](https://github.com/yhao-wang/DxEvolve).

| Training cases accumulated | Seed 0 | Seed 1 | Mean accuracy | Evaluation GPUs per seed |
| ---: | ---: | ---: | ---: | --- |
| 100 | 91.00% | 91.00% | **91.000%** | 1 A6000 |
| 200 | 90.75% | 90.75% | **90.750%** | 1 A6000 |

At 100 cases, this baseline is 5.125 points above MoE-updated skills and 0.750
points above Qwen3.8-updated skills. It is a comparison of complete approaches:
skills are capped at 12 files / 32,000 bytes, while retrieval searches all saved
training summaries. Prompts, update procedures and capacity differ. Increasing
the case collection from 100 to 200 did not improve measured accuracy.

All 1,600 holdout sessions retained empty skills and used training-only retrieval.
The inherited `skill` tool received 14 calls, all rejected without returning skill
content. Checks found no cross-use of skills or case collections. Planned
400/800-case checkpoints have not started. See [protocol, timing and checks](results/experience.md).

### Retrospective checkpoints in progress

These evaluations use saved libraries without repeating training. The 50/150
cutoffs were added after the 100-case results were seen; they describe learning
curves, not independent confirmation of a best checkpoint. Completed entries
passed artifact audits and archive verification.

| Feedback | Training cases | Seed 0 | Seed 1 | Mean accuracy |
| --- | ---: | ---: | ---: | ---: |
| Correctness-only | 50 | 86.50% | 84.75% | **85.625%** |
| MoE + GT | 50 | 83.50% | 84.00% | **83.750%** |
| Correctness-only | 150 | Pending | Pending | Pending |
| MoE + GT | 150 | Pending | Pending | Pending |

See [detailed feedback results](results/feedback.md) for failure counts and the schedule.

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
