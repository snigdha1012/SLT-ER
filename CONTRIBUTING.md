# Contributing

Use English for code, comments, commit messages, and documentation. Run commands
from the repository root. See [README](README.md#getting-started) for setup and
[code entrypoints](README.md#code-structure).

## Tests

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

- Add focused synthetic tests for changed behavior. Run the tests above,
  `bash -n scripts/serving/launch.sh`, and `git diff --check` before review.
- Explain changes to experiment behavior in the commit or pull request. Edit
  prompts and agent settings through `configs/`; use `inspect-config` to review
  the effective setup before running.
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

Commit source, synthetic fixtures, dependency manifests, the root README and
contribution guide, and shareable aggregate result documentation in `results/`.
Keep `.plan/` and `docs/` local; do not force-add them.
Clinical records, run traces, model weights, credentials, and local environments
stay outside Git. The tracked manifests described in [splits/README](splits/README.md)
retain deidentified benchmark keys to reproduce patient-disjoint selection; they
contain no clinical narratives. Other patient-level collections stay local. Selected skill snapshots and generated
case-experience examples may be shared under `results/` after content review,
with their provenance and hashes preserved. Do not publish full case collections
or silently edit an evaluated snapshot.
The ignored `data/`, `runs/`, `models/`, and `artifacts/` directories are not
available to a fresh clone. Collaborators need their own authorized data access.

Preserve the upstream mapping's MIT notice in
`src/clinical_skill_loop/resources/MIMIC_FRAMEWORK_LICENSE.txt`.

Keep shared setup and usage instructions in the README or beside the relevant
code. Keep each instruction in one place and link to it. Put one-off review
findings, cleanup inventories, and test-run summaries in commit/PR descriptions,
not permanent documentation. Preserve experiment results with their provenance.
