# Experiment operations

All commands assume an installed editable package and the repository root as the
working directory. The scientific protocols are separate from this command map.

## Data and environments

Set `CDM_ARCHIVE` to an authorized local copy of the MIMIC-CDM 1.1 ZIP:

```bash
export CDM_ARCHIVE=/path/to/mimic-cdm-1.1.zip
mkdir -p artifacts
.venv/bin/clinical-loop audit-data "$CDM_ARCHIVE" --output artifacts/data-audit.json
.venv/bin/clinical-loop split "$CDM_ARCHIVE" \
  --train 100 --holdout 400 --seed 42 --output data/splits/pilot-seed42.json
```

These commands refuse existing output manifests. Existing team runs already have
this split; do not regenerate or replace it merely to run another model.
Split manifests include identifiers and labels and stay outside Git.

Use `.venv` for core analysis, `.venv-harness` for agent execution, and
`.venv-serving` for vLLM. See [contributing](../CONTRIBUTING.md) for CPU setup and
[baseline reproduction](baseline_protocol.md#reproduction) for GPU dependency and
CUDA compiler requirements. The recorded GPU stack was validated on this Linux
A6000 host; installing its package snapshot on another host is not sufficient
proof of equivalent inference behavior.

## Entrypoints

| Entry | Purpose | Requirements |
| --- | --- | --- |
| `clinical-loop audit-data`, `split` | Validate data and save patient-disjoint membership | Core environment, authorized ZIP |
| `clinical-loop smoke-inference` | One synthetic local API request | Core environment, running endpoint |
| `clinical-loop snapshot-skills` | Copy a stopped skill tree and hash its files | Core environment |
| `python -m clinical_skill_loop.baseline` | Training smoke run or all 400 fixed holdouts | Harness environment, split, endpoints; serving manifest for holdout |
| `scripts/serve_vllm.sh` | Launch one explicitly selected TP server | Separate GPU environment; run dry mode first |
| `scripts/check_inference.py` | Concurrent synthetic serving checks | Core environment, running endpoint |
| `scripts/record_serving.py` | Record six live TP=1 replicas on GPUs 0–5 | Serving environment plus `PYTHONPATH=src`, model manifest, validation files |
| `scripts/record_run_timing.py` | Observe a live baseline PID through summary creation | Linux; start once per new run |
| `scripts/audit_baseline.py` | Recompute and verify 400 cases against traces and archive | Core environment, saved split, full Git history and local artifacts |
| `scripts/report_baseline.py` | Render one audited run | Core environment, completed audit and timer |
| `scripts/compare_baselines.py` | Compare first runs on the fixed holdout | Same |
| `scripts/report_seed_repeats.py` | Compare seed 0 and one repeat per model | Same; default repeat seed 1 |
| `scripts/repeat_baselines.py` | Replay recorded deployments with a new engine seed | Prior manifests, local weights, six available GPUs and ports, Harness/serving environments |

Use Python scripts with their environment's Python executable and `--help`.
The default serving launcher is a conservative single-worker eager candidate;
the published six-replica experiments used `EAGER_MODE=0 MAX_NUM_SEQS=4` per GPU.
TP means GPUs used by one model replica, not the total independent replica count.
Model-specific parser, thinking, revision, and precision settings are recorded in
[small-model](small_model_protocol.md) and [MoE](moe_protocol.md) protocols.

The repeat controller requires prior run manifests, but reconstructs executable
and model paths for the current checkout rather than executing saved absolute
paths. Defaults use `.venv-harness`, `.venv-serving`, and `models/` under this
checkout. `CUDA_HOME` comes from the current environment or `--cuda-home`, never
from a previous host's manifest. Override locations explicitly when needed:

```bash
.venv-harness/bin/python scripts/repeat_baselines.py "$CDM_ARCHIVE" \
  --seed 2 --runs runs/baseline-qwen3-30b-a3b-400 \
  --model-root ./models --split ./data/splits/pilot-seed42.json \
  --harness-python ./.venv-harness/bin/python \
  --serving-python ./.venv-serving/bin/python \
  --vllm-bin ./.venv-serving/bin/vllm --dry-run
```

Dry mode prints commands without starting processes or creating run directories.
The real run checks relocated model files against the original recorded hashes
before serving. Each model directory must use the model ID's final component
(e.g. `models/Qwen3-30B-A3B-Instruct-2507-FP8`). It still targets six TP=1 replicas
on GPUs 0–5 and ports 8000–8005; it is not a general multi-host scheduler.
The strict comparison scripts reject changed deployment arguments (including
paths/toolkit location), so a moved deployment needs a reviewed comparison
protocol rather than being silently labeled identical to the original host.

## Audit and report

```bash
.venv/bin/python scripts/audit_baseline.py runs/EXPERIMENT "$CDM_ARCHIVE"
.venv/bin/python scripts/report_baseline.py runs/EXPERIMENT \
  --output docs/EXPERIMENT_results.md
```

Always specify a report output when analyzing another condition, to avoid replacing
the historical default report. The shared artifact reader verifies 400 audited
unique sessions and manifest/summary/timing hashes. Rendering a report does not
substitute for rerunning the full trace audit after any artifact changes.

Capture a live PID with `scripts/record_run_timing.py RUN --pid PID` while a new run
is active. Wall time includes validation, inference/tools, and scoring; it excludes
server loading, compilation, warmup, and subsequent audit. Never sum overlapping
case latencies to estimate elapsed runtime.

## Runtime state

The project's vLLM servers were stopped after the two-seed comparison. Weights and
artifacts remain on disk. Before starting work, check current GPU/process ownership;
only stop processes belonging to this project. Machine availability is operational
state, not a guarantee made by a committed README.
