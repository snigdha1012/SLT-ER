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
from 150 through 1,000 cases.

## Feedback Conditions

Each condition starts with an empty skill library and uses a separate training run.
The checkboxes mark completed experiments, not just available code.

- [x] **Score + gold diagnosis + full trajectory** — the first experiment. After
  submitting an answer, the agent reads its score, the correct diagnosis, all
  actions and observations, and its current skills. Earlier training logs are
  available for optional review. It decides whether to revise the library.
- [ ] **Correct/incorrect only** — remove the gold diagnosis to measure how much
  the answer supervision contributes.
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
- **Training:** Process 100 cases in the saved order. Solve → score → reflect →
  test proposed skill changes through agent-callable validation tools, repair
  failures, submit a passing candidate, then start the next case in a fresh session.
  Unchanged libraries retain their version; only actual content changes create
  a new version.
- **Evaluation:** Preserve checkpoints after **10, 25, 50, and 100 training cases**
  and retain every intermediate skill version. After training, select **2–3
  representative versions in chronological order** and evaluate each on the same
  400 holdouts with **two engine seeds**. Identical libraries share an evaluation;
  empty libraries reuse the corresponding existing baseline. Holdout cases can run
  concurrently; training cases cannot. Holdout errors must not guide skill revisions.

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

## First Skill-Learning Results

Using **Qwen3-30B-A3B-Instruct-2507-FP8**, one sequential run over 100 training
cases produced **7 skill-library versions**; the final library contains **5 skills**.
Three versions were selected chronologically and evaluated on the same 400
holdouts with inference seeds 0 and 1. Empty-skill results reuse the existing baseline.

| Library | Created after training case | Seed 0 | Seed 1 | Mean accuracy | Change vs baseline |
| --- | ---: | ---: | ---: | ---: | ---: |
| Empty (v0) | 0 | 79.50% | 81.50% | 80.500% | — |
| v3 | 13 | 77.50% | 77.75% | 77.625% | −2.875 pp |
| v6 | 48 | 82.25% | 83.75% | **83.000%** | **+2.500 pp** |
| v7 | 58 | 82.25% | 82.25% | 82.250% | +1.750 pp |

**Limitation:** 65 of the 100 reflections failed to publish, largely because of
context limits; these were not intentional no-change decisions. The final library
remained v7 after case 58. These results describe one learning trajectory with two
inference seeds, not repeated independent training runs. Later skill versions did
not consistently improve accuracy.

The [comparison script](scripts/evaluation/compare_skills.py) generates a local
report with per-seed scores, timing, actual GPU/replica/concurrency settings, and
paths to audited runs. Clinical traces and generated skills stay local.

The continuation protocol expands to **1,000 training patients**: the first 100
cases and the 400 holdouts stay fixed, learning continues from v7, and reflection
context increases from 16K to 64K at case 101. Diagnosis settings stay unchanged.
See [continuation and recovery commands](configs/README.md#extend-training-without-changing-the-holdout).

Completed continuation checkpoints, evaluated on those same 400 holdouts. The
150, 350, 450, 550, 650, 750, and 850 checkpoints were added after training,
using saved libraries without further skill updates.

| Training cases | Library | Seed 0 | Seed 1 | Mean accuracy | Change vs baseline |
| ---: | --- | ---: | ---: | ---: | ---: |
| 150 | v19 | 89.50% | 89.25% | **89.375%** | **+8.875 pp** |
| 250 | v55 | 86.75% | 87.00% | 86.875% | +6.375 pp |
| 350 | v96 | 83.25% | 84.50% | 83.875% | +3.375 pp |
| 450 | v123 | 85.25% | 85.00% | 85.125% | +4.625 pp |
| 500 | v137 | 84.00% | 87.00% | 85.500% | +5.000 pp |
| 550 | v149 | 80.25% | 78.25% | 79.250% | −1.250 pp |
| 650 | v164 | 85.00% | 86.50% | 85.750% | +5.250 pp |
| 750 | v172 | 85.00% | 82.50% | 83.750% | +3.250 pp |
| 850 | v179 | 87.00% | 85.25% | 86.125% | +5.625 pp |
| 1,000 | v192 | 85.75% | 86.25% | 86.000% | +5.500 pp |

Each row uses the library retained after that training case. Its creation can be
earlier: for example, v179 was created at case 802 and remained in use at case
850. Local reports identify both library versions and their creation cases.

All 20 continuation evaluation runs passed artifact audits. Failed or incomplete
diagnosis sessions remain in the 400-case denominator: their counts range from
0 to 21 per run and are recorded in each run's summary. Both v19 runs completed
all 400 diagnosis sessions. An artifact audit verifies the recorded experiment,
not that every agent session succeeded.

The full run produced **192 nonempty library versions**, with **12 skills** in the
final library. v192 was created after case 999 and remained the final version
after case 1,000. There were 455 validated no-change decisions and 353 rejected
reflections across the full trajectory. Of the 900 continuation reflections,
288 were rejected: 282 exceeded the 64K context window, three exhausted the step
budget, and three did not submit a validated proposal. Increasing context helped
early in the continuation but did not eliminate the later reflection bottleneck.

More training has not produced monotonic improvement. This remains one learning
trajectory, and the increase in reflection context at case 101 means the effects
of additional cases and additional context have not been isolated. v19 has the
highest measured mean, but it was selected among multiple checkpoints using
these same holdouts; its advantage needs confirmation on independent data. Per-run hardware and timing remain in the local
comparison reports.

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

1. Obtain an authorized MIMIC-CDM 1.1 ZIP. Validate it and create the patient split:

   ```bash
   export CDM_ARCHIVE=/path/to/mimic-cdm-1.1.zip
   .venv/bin/clinical-loop audit-data "$CDM_ARCHIVE"
   .venv/bin/clinical-loop split "$CDM_ARCHIVE" \
     --train 100 --holdout 400 --seed 42 --output data/splits/pilot-seed42.json
   ```

2. Install vLLM in a separate environment. The recorded dependencies are in
   [requirements/](requirements/); the [serving script](scripts/serving/launch.sh)
   accepts model, revision, parser, and device settings through environment variables.
   Preview a command with `GPU_IDS=0 bash scripts/serving/launch.sh --dry-run`.
3. Use `.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline --help` for run
   arguments. Holdout runs require a saved split and a serving manifest from
   [serving recorder](scripts/serving/record.py). Start the
   [timer](scripts/experiments/time_run.py) while the run is live; afterward, use
   [audit script](scripts/evaluation/audit.py) and
   [report script](scripts/evaluation/report.py) to verify and summarize it.

Data, weights, case-level traces, planning notes, and detailed experiment reports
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
- [vLLM](https://github.com/vllm-project/vllm) — local model inference and serving.
- The **Qwen** and **Google Gemma** teams — model checkpoints linked in the results table.
