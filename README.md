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

**Status:** The interactive baseline is implemented and evaluated. The feedback
and skill-update loop is planned, not yet implemented.

## Experiment

- **Data:** MIMIC-CDM, 2,400 cases covering appendicitis, cholecystitis,
  diverticulitis, and pancreatitis. The saved split uses **100 training cases and
  400 held-out cases**, with one admission per patient and no patient overlap.
- **Clinical task:** Read the patient history, request examination findings,
  laboratory tests, and imaging through tools, then return a diagnosis and
  proposed treatment. Hidden answers stay with the evaluator.
- **Feedback comparison:** Begin with correct/incorrect feedback; later compare
  solved examples, clinical guidelines, and stronger-model feedback. Each
  condition gets a separate skill library.
- **Evaluation:** Test saved skill versions on the same holdout, without feedback
  or updates. Measure accuracy over training and inspect how the skills change.
  Holdout errors must not guide skill revisions.

The current code supports case execution, scoring, skill snapshots, and artifact
auditing. Reflection and skill revision are the next implementation steps.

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
| Default system prompt | [agent/prompts/system.md](src/clinical_skill_loop/agent/prompts/system.md) |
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
    events.jsonl          Model messages and tool calls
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
the code does not yet produce learned skill versions.

## Code Structure

```text
configs/                      Editable experiment settings
src/clinical_skill_loop/
  agent/                      Prompts, tools, Harness integration, skill snapshots
  data/                       Archive reading, patient splits, split validation
  experiments/                Configuration, batch execution, run inspection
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
