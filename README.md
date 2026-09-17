# Clinical Skill Loop

Study whether a clinical agent improves by revising a file-based skill library
after training feedback, without changing model parameters.

**Current milestone: audited interactive baselines. Skill learning is not yet
implemented.** The project has a working data-to-evaluation pipeline and four
model conditions, each evaluated twice on the same 400 held-out patients.

## Start here

- [Contributing](CONTRIBUTING.md): installation, synthetic tests, review workflow,
  and what can be shared.
- [Architecture](docs/architecture.md): module boundaries and the planned skill
  update transaction.
- [Operations](docs/operations.md): environments, command map, and run artifacts.
- [Two-seed results](docs/seed_comparison.md): accuracy, timing, GPU allocation,
  thinking settings, and limitations.
- [Collaboration review](docs/collaboration_review.md): verified strengths and
  remaining limitations.
- [Next steps](docs/next_steps.md): synthetic skill editing and training-only pilot.

## What works

- Archive integrity checks and deterministic patient-disjoint sampling: 100
  training cases and 400 held-out cases, with one admission per patient.
- Observation-only clinical tools for examination, laboratory tests, and imaging.
  Hidden diagnosis labels remain in the controller.
- Fresh DeepSeek Harness sessions with a restricted tool catalog, local inference,
  fixed budgets, and an empty frozen skill library.
- Four-class primary-diagnosis scoring, per-class metrics, completion failures,
  token counts, elapsed timing, and independent trace/provenance auditing.
- Skill-tree snapshots with checksums, plus sequential replay of existing model
  deployments using another engine seed.

Reflection, skill editing/validation/promotion, persistent learning across cases,
and checkpoint learning curves remain future work. Treatment quality and the
original paper's full evaluator are not implemented.

## Latest results

| Model | Seed 0 | Seed 1 | Mean accuracy | GPUs per run / per replica |
| --- | ---: | ---: | ---: | --- |
| Qwen3.8-27B-FP8 | 84.00% | 85.00% | 84.50% | 6 A6000 / 1 |
| Qwen3.5-9B | 75.50% | 77.00% | 76.25% | 6 A6000 / 1 |
| Gemma 4 12B IT | 74.25% | 74.75% | 74.50% | 6 A6000 / 1 |
| Qwen3-30B-A3B-Instruct-2507-FP8 | 79.50% | 81.50% | 80.50% | 6 A6000 / 1 |

Each run used six independent TP=1 replicas, four workers per replica, and 24
workers total. All eight runs passed their audits; the 3,200 sessions are distinct.
Engine seeds were 0 and 1, while the patient split remained seed 42. Online
scheduling still affects reproducibility. Repeating the same patients does not
create 800 independent test cases. See [full comparison](docs/seed_comparison.md)
for measured wall times and the thinking-mode difference of the MoE model.

Project vLLM servers were stopped after evaluation to release GPU memory.
Weights, results, and traces remain in local ignored directories.

## CPU quickstart

Run from the repository root; Python 3.11+ is required:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/clinical-loop --help
GPU_IDS=0 bash scripts/serve_vllm.sh --dry-run
```

This needs no GPUs or clinical data. The core has no runtime dependencies.
The optional real Harness/MCP integration test is skipped until the baseline
extra is installed; see [contributing](CONTRIBUTING.md). Model serving uses a
separate environment and must be validated before an experiment.

## Repository map

| Location | Responsibility |
| --- | --- |
| `src/clinical_skill_loop/data.py`, `splits.py` | Archive checks and patient-disjoint sampling |
| `clinical.py`, `clinical_mcp.py` | Observation reader and case-specific clinical tools |
| `harness.py`, `baseline.py` | Restricted sessions, concurrent execution, run provenance |
| `evaluation.py` | Frozen primary-diagnosis metric |
| `skills.py` | Skill-state snapshots; no learning loop yet |
| `inference.py`, `cli.py` | Synthetic endpoint check and foundation CLI |
| `run_artifacts.py` | Shared validated artifact reader for reports |
| `scripts/` | Serving, replay, timing, auditing, and reporting commands |
| `tests/` | Synthetic invariant tests and optional Harness integration |
| `requirements/` | Recorded Harness and GPU environment snapshots |
| `docs/` | Protocols, design, research, aggregate results, collaboration review |
| `.plan/` | Original English experiment proposal |

`data/`, `runs/`, `artifacts/`, `models/`, and `.venv*` are local-only and ignored.
A fresh clone contains no clinical data, weights, run traces, or saved split.
See [operations](docs/operations.md) for recreating the split from an authorized ZIP.

## Protocols and evidence

The [original proposal](.plan/clinical_skill_experiment_plan_en.txt) describes the
research objective; [research notes](docs/research.md) record the initial survey.
The current six-GPU budget supersedes the proposal's one-GPU starting assumption.

The experiment contracts are [baseline](docs/baseline_protocol.md),
[small models](docs/small_model_protocol.md), [MoE](docs/moe_protocol.md), and
[seed repeat](docs/seed_repeat_protocol.md). Historical results are preserved in
[first-run comparison](docs/model_comparison.md) and individual reports linked
from [the documentation index](docs/README.md).
