# Repository hygiene and sharing

Inventory reviewed on September 17, 2026. Sizes below are approximate local disk
usage, not proposed Git contents. The MIMIC-CDM archive itself lives outside this
checkout and should stay outside Git.

## 1. Unnecessary generated files: delete

- Python `__pycache__` and `.pyc` files under source, tests, and scripts: generated
  by execution and safe to recreate. Cleared during this review.
- Partial two-seed preview Markdown files in `artifacts/`: superseded by the
  complete committed `docs/seed_comparison.md`; removed during this review.
- Future build, test, and editor caches (`build/`, `dist/`, `.pytest_cache/`,
  `.ruff_cache/`, coverage output, `.DS_Store`) can be removed after use and are
  ignored. No experiment evidence depends on them.

No core source module was found to be wholly unnecessary. Historical aggregate
reports describe different runs and are retained as evidence, not deleted as
apparent duplicates. The original proposal records intent and remains useful.

## 2. Necessary or useful locally: retain, do not push

| Location | Approximate size | Why retain locally |
| --- | ---: | --- |
| `models/` | 99 GB | Downloaded checkpoint weights; expensive to reacquire, not source |
| `runs/` | 35 GB | Eight scored runs, case traces, predictions, audit/timing records, training smoke evidence; may contain clinical text and identifiers |
| `.venv-serving/` | 11 GB | GPU runtime and compiled dependencies; recreate from dependency snapshot |
| `.venv-harness/`, `.venv/` | 308 MB combined | Local Python environments; executable paths are machine-specific |
| `artifacts/` | 28 MB | Dataset/model/serving manifests, validation evidence, logs, exploratory probes; some files contain clinical data or local paths |
| `data/` | 72 KB | Saved patient split and hidden labels; needed to reproduce membership |
| `.research/` | 206 MB | Upstream checkouts and initial investigation material; disposable if needed, but retained for convenient provenance review |
| `.env*` | If present | Local configuration or credentials; only a sanitized `.env.example` would be shareable |

The prototype probes under `artifacts/` are historical diagnostics, not supported
entrypoints. Removing them offers little benefit and may discard investigation
evidence. The supported commands are listed in [operations](operations.md).
All these directories are ignored. Share authorized experiment artifacts through
an appropriate separate channel, not by force-adding them to a source repository.

## 3. Important and suitable for the shared source repository

- `src/clinical_skill_loop/`: small modular implementation and packaged static
  mappings with the upstream license notice.
- `scripts/`: maintained serving, replay, timer, audit, and aggregate-report tools.
- `tests/`: synthetic fixtures and regression/integration checks; no real records.
- `pyproject.toml`, `requirements/`: package metadata and recorded dependencies.
- `README.md`, `CONTRIBUTING.md`, `docs/`: English setup, architecture, protocols,
  limitations, and aggregate-only findings.
- `.plan/clinical_skill_experiment_plan_en.txt`: original English proposal.
- `.github/workflows/tests.yml`, `.gitignore`: collaboration checks and boundaries.

A source clone must work for CPU development without the local-only directories.
GPU runs require explicit local provisioning. Historical machine paths in local
run manifests remain evidence; the replay tool replaces them with current paths
and checks weights rather than altering those historical files.

No remote push was performed. There is currently no configured remote or
project-wide license; hosting/access and distribution terms remain owner choices.
