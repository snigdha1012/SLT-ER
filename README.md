# Clinical Agent Improvement Loop

We study whether a clinical agent improves without changing its model weights:

**Solve a case → receive feedback → reflect and update memory → use that memory
on the next case → repeat.**

Each case starts a fresh session. The persistent memory is either a library of
Markdown skills or, in a separate experiment, searchable summaries of earlier
training cases. Previous conversations are not carried into the next diagnosis
session; skill reflection can separately consult the allowed completed training
logs through its evidence tools.

We compare three questions:

- **Feedback:** does supplying the gold diagnosis help more than correctness alone?
- **Updater:** does a stronger model write better skills for the same diagnosis agent?
- **Memory:** do searchable case summaries help more than reusable skills?

These are separate comparisons; a change in memory format is not a test of
feedback alone. Here, “training” means this memory-update loop, not weight updates.

**Status:** the MoE gold-feedback versus correctness-only comparison is complete
and audited at 100 and 250 training cases. Retrospective evaluations at 50 and
150 cases are underway. The 100-case stronger-editor comparison and the
100/200-case experience-search evaluations are also complete. The stronger-editor
case-250 evaluation has one completed seed; its second seed is pending.

[Feedback comparison](#moe-feedback-comparison) ·
[Skills versus case experience](#update-model-and-memory-comparisons) ·
[Run experiments](#getting-started) · [Inspect logs and prompts](results/artifacts.md)

## Experiment

- **Data:** MIMIC-CDM 1.1, covering appendicitis, cholecystitis, diverticulitis and
  pancreatitis. All current arms use the [saved patient split](splits/README.md)
  and training order, with **400 fixed holdout patients**, one admission per
  patient and no overlap with training. The saved training pool has 1,000 patients.
- **Task:** read history, request examinations, labs and imaging through tools,
  then submit a diagnosis and proposed treatment. Feedback is provided only
  after a training answer; holdout sessions receive no evaluator feedback.
- **Learning:** start each condition with empty memory. Process training cases
  sequentially. Skill edits must pass format, capacity and Harness-loading
  checks before publication; these checks do not validate medical correctness.
  Unchanged content retains its version. Every intermediate library is saved.
- **Evaluation:** freeze the memory at a checkpoint and evaluate all 400 holdouts
  with inference seeds **0 and 1**. No memory updates occur during evaluation.
  Identical libraries reuse evaluations. Holdout errors never guide skill edits.
- **Metric:** primary diagnosis accuracy under the [frozen scorer](src/clinical_skill_loop/evaluation/diagnosis.py).
  Failed or incomplete sessions count as incorrect. Treatment quality is not
  scored, and this is not the full upstream evaluator.

## Results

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

Both arms use MoE for diagnosis and skill updates. They retain the model's own
answer and full clinical trajectory. **MoE + GT** additionally supplies the
correct diagnosis; **correctness-only** supplies the binary correctness result
without that explicit label. The reflection prompt describes the available
feedback. Correctness-only is still supervised: positive feedback confirms the
submitted answer.

**How to read the tables:** “Training cases” is the number of cases processed
before freezing memory, not the evaluation sample size. Each seed evaluates
that same frozen memory on all 400 holdout patients; seeds 0 and 1 are two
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

### Update model and memory comparisons

The diagnosis model is the same MoE in every row. All these conditions receive
score, gold diagnosis and the completed trajectory during training. The updater
writes either reusable skills or searchable case summaries; holdout memory is frozen.

| Memory / updater | Training cases | Seed 0 | Seed 1 | Mean accuracy | Evaluation GPUs per seed |
| --- | ---: | ---: | ---: | ---: | --- |
| Skills / MoE | 100 | 85.75% | 86.00% | 85.875% | 1 A100 |
| Skills / Qwen3.8-27B-FP8 | 100 | 89.25% | 91.25% | **90.250%** | 3 A100s |
| Case experiences / MoE | 100 | 91.00% | 91.00% | **91.000%** | 1 A6000 |
| Case experiences / MoE | 200 | 90.75% | 90.75% | **90.750%** | 1 A6000 |
| Skills / MoE (MoE + GT) | 250 | 92.00% | 91.25% | **91.625%** | 1 A100 |
| Skills / Qwen3.8-27B-FP8 | 250 | 88.50% | Pending | Pending | 3 A6000s (seed 0) |

Evaluation uses one complete model per GPU (TP=1); multi-GPU rows distribute
cases across independent replicas. These are deployment counts, not a claim of
hardware-matched speed. Training allocations and timings are in the detailed reports.

At 100 cases, Qwen3.8 skill editing is **4.375 percentage points** above MoE
skill editing. Experience search is **5.125 points** above MoE skills, but it
changes memory capacity, prompts and retrieval together: skills are capped at
12 files / 32,000 bytes, while retrieval searches all saved training experiences
and returns up to ten per query. Increasing experience
from 100 to 200 cases has not improved accuracy. The stronger-editor case-250
result needs its second seed; it is not a completed comparison with the MoE's
91.625% case-250 mean. The Qwen3.8 diagnosis-only baseline is a separate experiment.

**Log checks found no mixing between these memory conditions.** Across all 2,000
holdout sessions in the four experience evaluations and stronger-editor case-250
seed 0, experience runs retained empty skills and training-only retrieval;
the skills run retained only its seven-skill v58 library, with no search tool.
There were tool-use errors: 14 rejected attempts to load nonexistent skills in
the experience runs, and 255 rejected unknown-tool calls across 194 of the 400
stronger-editor cases. These are **call counts, not failed-session counts**;
a session can recover from a rejected call and still answer correctly. The
rejections did not provide access to another condition's memory.

- [Stronger-editor results and tool-call diagnosis](results/stronger-editor.md#case-250-tool-call-review):
  250 training cases complete; seed 0 is 354/400 with one incomplete session
  counted as incorrect. Seed 1 has not started successfully.
- [Experience results and isolation checks](results/experience.md): 200 training
  cases and four holdout runs complete; 400/800 checkpoints have not started.
  The original eight-hour window on the separate A6000 deployment ended. The
  stronger-editor and experience continuations on that deployment await GPU
  availability and must record new serving instances before resuming. The
  single-A100 MoE feedback backfill below is still running.

### Retrospective checkpoints in progress

Both 250-case arms completed before these evaluations began. Saved libraries
are evaluated directly; no training is repeated. The 50/150 cutoffs were added
after the 100-case results were seen, so they describe learning curves rather
than independently confirming a best checkpoint. Each completed entry below
has passed artifact audit and durable archive verification.

| Feedback | Training cases | Seed 0 | Seed 1 | Mean accuracy |
| --- | ---: | ---: | ---: | ---: |
| Correctness-only | 50 | 86.50% | 84.75% | **85.625%** |
| MoE + GT | 50 | 83.50% | Pending | Pending |
| Correctness-only | 150 | Pending | Pending | Pending |
| MoE + GT | 150 | Pending | Pending | Pending |

See [detailed feedback results](results/feedback.md) for denominators and failed
session counts. No 500/1,000-case extension is part of this work window.

### Interpretation limits

Each condition has **one learning trajectory**. Two inference seeds use the
same 400 patients, not 800 independent patients or two learning replications.
More training does not guarantee improvement. Reusing holdouts for multiple
checkpoints limits claims about the best checkpoint. Audits verify recorded
execution and scoring; they do not guarantee clinical validity of learned
rules. See [empty-library model baselines](results/baselines.md) for the separate
model comparison and historical baseline provenance.

## Other feedback conditions

The checkboxes mark conditions with completed experiments, not just available code.

- [x] **Score + gold diagnosis + full trajectory** — reveal the correct diagnosis
  after the training answer; reflect on the trace and current skills.
- [x] **Correct/incorrect only** — retain the trace and submitted answer, but
  withhold the explicit gold label from reflection and its readable history.
- [ ] **Gold diagnosis with explanation** — add a reliable explanation of the
  decisive evidence and the error.
- [ ] **Solved examples or clinical guidelines** — supply reference material
  during reflection and record its provenance.
- [ ] **Stronger-model critique** — a stronger model critiques the case while
  the MoE edits skills. Direct Qwen3.8 skill editing above is a different condition.
- [ ] **Process and cost feedback** — assess tool use, unsupported claims,
  redundant actions, tokens or latency separately from diagnosis accuracy.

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
