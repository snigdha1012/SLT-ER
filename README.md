# Clinical Skill Loop

Study whether a clinical agent improves on unseen cases by revising a file-based
skill library after feedback, without changing model parameters.

The repository now includes dataset auditing, patient-disjoint sampling, local
vLLM serving, DeepSeek Harness integration, clinical observation tools, and a
400-case baseline runner. Skill learning remains a subsequent milestone.
See the [frozen baseline protocol](docs/baseline_protocol.md) for setup, exact
tool/metric behavior, validation, and the baseline command.

The completed baseline scored **336/400 (84.0%)** in **29 minutes 34 seconds**
using six GPUs and 24 workers. All 400 independent sessions passed the artifact
audit; one output-token-limit failure remains in the scoring denominator.
See the [baseline results](docs/baseline_results.md) for per-cohort scores,
timing provenance, tool usage, and the limits of the primary-diagnosis metric.

Two smaller-model baselines are also complete: Qwen3.5-9B scored **75.50%** in
**18m 16s**, and Gemma 4 12B IT scored **74.25%** in **29m 23s**. Each run used
**six A6000 GPUs, six independent TP=1 replicas, and 24 workers**. The
[comparison report](docs/small_model_comparison.md) labels hardware per model
and includes accuracy, speed, and completion failures. Individual reports:
[Qwen9B](docs/baseline_qwen35_9b_results.md) and
[Gemma12B](docs/baseline_gemma4_12b_results.md).

The additional **Qwen3-30B-A3B-Instruct-2507-FP8 MoE** run scored **79.50%**
in **2m 05s**, with 400 normal completions. It used the same six-GPU / TP=1 /
24-worker layout. This model is non-thinking only; its speed advantage combines
architecture, quantization, and shorter output. See the
[four-model comparison](docs/model_comparison.md),
[MoE results](docs/baseline_qwen3_moe_results.md), and
[MoE protocol](docs/moe_protocol.md).

All four models have now completed a second 400-case run with engine seed 1
(the original runs used engine seed 0). The same saved patients, prompts,
model versions, scoring, and six-GPU deployment were retained.

| Model | Seed 0 | Seed 1 | Mean accuracy | GPUs per run / per replica |
| --- | ---: | ---: | ---: | --- |
| Qwen3.8-27B-FP8 | 84.00% | 85.00% | 84.50% | 6 A6000 / 1 |
| Qwen3.5-9B | 75.50% | 77.00% | 76.25% | 6 A6000 / 1 |
| Gemma 4 12B IT | 74.25% | 74.75% | 74.50% | 6 A6000 / 1 |
| Qwen3-30B-A3B-Instruct-2507-FP8 | 79.50% | 81.50% | 80.50% | 6 A6000 / 1 |

See the [two-seed comparison](docs/seed_comparison.md) for both runtimes,
completion failures, precision/thinking settings, and limitations. Every run
passed its independent audit, and all 3,200 sessions are distinct. Engine seeds
change server-global random state; online scheduling can also affect results.
Two repetitions on the same patients do not constitute 800 independent cases.
The [repeat protocol](docs/seed_repeat_protocol.md) describes the frozen setup.
Individual seed-1 reports: [27B](docs/baseline_27b_seed1_results.md),
[9B](docs/baseline_qwen35_9b_seed1_results.md),
[Gemma12B](docs/baseline_gemma4_12b_seed1_results.md), and
[MoE](docs/baseline_qwen3_moe_seed1_results.md).

After comparison, the retained local endpoint is the MoE model on GPU 0 / port 8000.
It uses engine seed 1. This single retained server is distinct from the
six-replica benchmark setup.
Check it with
`.venv/bin/clinical-loop smoke-inference --model Qwen/Qwen3-30B-A3B-Instruct-2507-FP8`.

After a full run, independently verify the artifacts and generate its report:

```bash
.venv-harness/bin/python scripts/audit_baseline.py runs/baseline-400 "$CDM_ARCHIVE"
.venv/bin/python scripts/report_baseline.py runs/baseline-400
```

The report includes measured wall-clock duration. While a new baseline process
is still running, record its Linux PID with
`scripts/record_run_timing.py RUN_DIRECTORY --pid BASELINE_PID` using Python.
This observer saves the OS process start time and the final summary write time
without changing the experiment. Start it once per new run; it requires a live
process and an unused timing file.

Start with [research findings](docs/research.md), the
[architecture and experiment contract](docs/architecture.md), and
[next implementation steps](docs/next_steps.md). The original proposal remains in
[.plan/clinical_skill_experiment_plan_en.txt](.plan/clinical_skill_experiment_plan_en.txt).
The current hardware budget is six A6000 GPUs, superseding the proposal's one GPU.

## Setup and checks

The foundation uses Python 3.11+ and the standard library. Install GPU serving
dependencies separately so they cannot disturb the experiment environment.

```bash
uv venv .venv
uv pip install --python .venv/bin/python -e .
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/clinical-loop --help
```

## Inspect the supplied dataset

```bash
export CDM_ARCHIVE=/data/jx4237data/mimic-iv-ext-clinical-decision-making-a-mimic-iv-derived-dataset-for-evaluation-of-large-language-models-on-the-task-of-clinical-decision-making-for-abdominal-pathologies-1.1.zip
.venv/bin/clinical-loop audit-data "$CDM_ARCHIVE"
```

The initial local audit is saved in `artifacts/data-audit.json`. The initial split
is already saved in `data/splits/pilot-seed42.json`. Both directories are ignored
by Git. To reproduce the split into a new file:

```bash
.venv/bin/clinical-loop split "$CDM_ARCHIVE" \
  --train 100 --holdout 400 --seed 42 --output data/splits/reproduced-seed42.json
```

The sampler picks one random admission per patient and samples patients uniformly.
It does not stratify by diagnosis. The manifest records labels, patient IDs,
admission IDs, seed, and archive checksum; it is controller-only input and must
never be exposed to the model. Existing manifests cannot be overwritten.

## Inference preparation

```bash
GPU_IDS=0 bash scripts/serve_vllm.sh --dry-run
```

The script pins the official Qwen checkpoint revision and prints a conservative
candidate command. It does not install vLLM. After preparing and validating a
separate serving environment, set `VLLM_BIN` to its executable and omit
`--dry-run`. Then test the running server:

```bash
.venv/bin/clinical-loop smoke-inference
```

This sends only a fixed synthetic prompt. A text response alone does not verify
tool calling, reasoning replay, or suitability for a clinical experiment.

## Skill snapshots

```bash
mkdir -p runs/example/working-skills
.venv/bin/clinical-loop snapshot-skills \
  runs/example/working-skills runs/example/snapshots/step-000
```

Stop the agent before snapshotting. Snapshots contain copied skill files and a
checksum manifest written last. The helper rejects symlinks and overwrites; it
does not validate Harness frontmatter, sandbox the agent, or make files immutable
at the operating-system level. Keep the snapshot store inaccessible to the agent.

## Repository layout

```text
.plan/                       Original experiment proposal
docs/                        Findings, design decisions, implementation sequence
src/clinical_skill_loop/
  data.py                    ZIP inspection, integrity checks, patient index
  splits.py                  Reproducible patient-disjoint sampling
  inference.py               Synthetic local-server smoke test
  clinical.py                Observation-only case reader and clinical tools
  clinical_mcp.py            Three-tool, case-specific MCP server
  harness.py                 Fresh restricted Harness sessions
  baseline.py                Concurrent baseline execution and provenance
  evaluation.py              Explicit primary-diagnosis scoring
  skills.py                  Independent skill-state snapshots
  cli.py                     Command-line entry points
scripts/serve_vllm.sh         Candidate GPU serving command
tests/                       Small synthetic invariant tests
```

Local-only directories: `.research/` holds inspected upstream checkouts;
`data/`, `artifacts/`, and `runs/` hold manifests, audit output, and experiment
state. Clinical records, learned skills, model weights, and execution traces do
not belong in the source repository.
