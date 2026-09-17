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
The [scorer](src/clinical_skill_loop/evaluation.py) defines the diagnosis metric;
the [Harness adapter](src/clinical_skill_loop/harness.py) defines prompts and budgets.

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
   [requirements/](requirements/); the [serving script](scripts/serve_vllm.sh)
   accepts model, revision, parser, and device settings through environment variables.
   Preview a command with `GPU_IDS=0 bash scripts/serve_vllm.sh --dry-run`.
3. Use `.venv-harness/bin/python -m clinical_skill_loop.baseline --help` for run
   arguments. Holdout runs require a saved split and a serving manifest from
   [record_serving.py](scripts/record_serving.py). Start the
   [timer](scripts/record_run_timing.py) while the run is live; afterward, use
   [audit_baseline.py](scripts/audit_baseline.py) and
   [report_baseline.py](scripts/report_baseline.py) to verify and summarize it.

Data, weights, case-level traces, planning notes, and detailed experiment reports
are **not included in this repository**.

## Working on the Code

| Task | Start here |
| --- | --- |
| Read data or change patient sampling | [data.py](src/clinical_skill_loop/data.py), [splits.py](src/clinical_skill_loop/splits.py) |
| Work on clinical tools | [clinical.py](src/clinical_skill_loop/clinical.py), [clinical_mcp.py](src/clinical_skill_loop/clinical_mcp.py) |
| Change agent execution | [harness.py](src/clinical_skill_loop/harness.py), [baseline.py](src/clinical_skill_loop/baseline.py) |
| Understand scoring | [evaluation.py](src/clinical_skill_loop/evaluation.py) |
| Build the skill-update loop | [skills.py](src/clinical_skill_loop/skills.py), [harness.py](src/clinical_skill_loop/harness.py) |
| Serve, time, audit, or report a run | [scripts/](scripts/) (each Python script supports `--help`) |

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
