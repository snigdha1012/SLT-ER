# Contributing

Read [README](README.md), [architecture](docs/architecture.md), and the
[collaboration review](docs/collaboration_review.md) before changing experiment behavior.
Run all commands from the repository root. Code, comments, commit messages,
and project documentation are written in English.

## Local development

The core package uses Python 3.11+ and has no runtime dependencies. Linux and
Python 3.12 are the validated environment for the Harness integration.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/clinical-loop --help
```

Core tests use synthetic data and require neither GPUs nor clinical data.
The Harness integration test is explicitly skipped without the baseline extra.
To run that test as well:

```bash
python3.12 -m venv .venv-harness
.venv-harness/bin/python -m pip install -e '.[baseline]'
.venv-harness/bin/python -m unittest discover -s tests -v
```

For the original Linux experiment dependency snapshot, install
`requirements/harness.lock.txt` instead. Lock files record the tested environment;
they are not cross-platform locks. Keep GPU packages in `.venv-serving`.
The GitHub Actions workflow checks the core on Python 3.11 and the Harness extra
on Linux/Python 3.12; it does not launch a model or access clinical records.

## Changes and review

- Use one branch per coherent change. Keep data reading, tool behavior, runtime
  integration, scoring, and reporting in their existing modules.
- Add focused synthetic tests for changed behavior. Run the tests above,
  `bash -n scripts/serve_vllm.sh`, and `git diff --check` before review.
- State the problem, behavior change, validation, and any experiment comparability
  impact in the pull request. Include protocol changes with runner changes.
- Commit the code before a real experiment. The run manifest records Git history
  and source hashes; dirty source cannot pass the historical-source audit.
- Preserve scored runs and their manifests. A new condition gets a new directory.
  Inspect partial runs before recovery; do not remove failed cases from metrics.
- Do not change the frozen metric, prompts, or tools in response to holdout errors.
  A new metric needs a new version and separate results. Preserve the historical
  code needed to audit old runs; the audit checks its source against Git history.
- Run validation scripts without `-O` or `PYTHONOPTIMIZE`. Assertion-based audit
  scripts now refuse optimized execution rather than silently skipping checks.

## Sharing boundaries

Commit source, synthetic fixtures, dependency manifests, protocols, and aggregate
reports. Keep clinical records, patient identifiers, run traces, learned clinical
skills, model weights, credentials, and local environment files outside Git.
The ignored `data/`, `runs/`, `models/`, and `artifacts/` directories are not
available to a fresh clone. Collaborators need their own authorized data access.

There is currently no configured Git remote or project-wide license. Coordinate
the shared repository and intended distribution terms with the project owner
before external distribution. The bundled upstream mapping has its own MIT
notice in `src/clinical_skill_loop/resources/`; preserve that attribution.
