# Clinical-guideline feedback: native-interface rerun

This is a **new protocol run**, not a continuation of the archived guideline runs.
The student diagnoses first. Only afterward does the same model receive its full
trajectory, correctness, dataset diagnosis, and the fixed guideline excerpt for
that diagnosis, then revise its skills. There is no stronger teacher in this condition.
Guidelines are not injected into diagnosis or holdout prompts. Learned skills may
contain guideline-derived instructions and are available to later diagnoses.

## Fixed protocol

- Model: official `Qwen/Qwen3-30B-A3B-Instruct-2507-FP8`, revision
  `5a5a776300a41aaa681dd7ff0106608ef2bc90db`, thinking disabled.
- Diagnosis: `configs/learning.toml`, 16,384 context tokens.
- Reflection: `configs/feedback-gold-guideline-64k.toml`, 65,536 context tokens;
  **also pass `--feedback-mode score-gold-guideline-trajectory`**.
- Frozen evaluation: `configs/diagnosis-32k-probe.toml`, 32,768 context tokens.
- All phases: 4,096 output tokens per model response, 20 agent steps, 900 seconds
  per session. Temperature 1.0, top_p 0.95, top_k 20. Do not silently switch to 8K.
- Both diagnosis and reflection use the native Harness skill catalog and selective
  `skill(name)` reads. Reflection additionally reports current count and free slots.
  At most 12 skills; **no total-byte cap**; `rationale` optional. Names, descriptions,
  bodies, evidence coverage, and actual Harness loading still must validate.
- Two learning runs: server seeds 1 and 2, the same saved patient order, 250 cases
  each, empty initial libraries. A single-seed pilot may be reported as such, but
  does not replace the planned second run.
- Every requested frozen checkpoint: inference server seeds 0 and 1, all 400
  confirmation cases, failures retained in the denominator. No selection of the
  best checkpoint or selective retries of failed evaluation cases.

## Inputs and server

Use a **fresh checkout of main containing this guide**, install the README's
Harness environment, and obtain the authorized CDM archive. Run from repository
root. Keep this checkout fixed until its runs and audits finish. Set `PYTHONPATH`
to an absolute path so the feedback subprocess imports the same checkout:

```bash
export PYTHONPATH="$PWD/src:$PWD"
export CDM_ARCHIVE=/absolute/path/to/mimic-cdm-1.1.zip
(cd splits && sha256sum -c SHA256SUMS)
```

Training split is `splits/train1000-holdout400-seed42.json` (SHA256
`6a18c6584d3e9a6eba4e4297507272ea853b874876746e460dbc6eede70501a8`),
using its first 250 training cases. Evaluation split is
`splits/confirmation400-matchedmix-seed20260924.json` (SHA256
`48ad15c9971ef607bd2d80a8716fa280141b3911d11043dc370bf1e05b87a24c`).
Do not regenerate either split, shuffle the training order between learning seeds,
or use the original split's holdout for this report.

Use a GPU assigned to you. Follow `scripts/serving/launch.sh` and
`scripts/serving/record.py` to launch and record the actual server. For learning,
set the model/revision above, `MAX_MODEL_LEN=65536`, `ENGINE_SEED=1` (then 2),
`TOOL_PARSER=hermes`, `REASONING_PARSER=none`,
`CHAT_TEMPLATE_KWARGS='{"enable_thinking":false}'`, and
`GENERATION_OVERRIDES='{"temperature":1.0,"top_p":0.95,"top_k":20}'`.
Record with `--no-thinking --engine-seed 1` (then 2), the actual GPU IDs,
model manifest, and serving validation files. Never edit an old serving manifest
to claim a new seed. The CLI has no learning-seed flag: changing a directory name
alone does not change the model's random seed.

## Preflight before spending 250 cases

With the seed-1 server running and its recorded manifest available:

```bash
export ENDPOINT=http://127.0.0.1:8000/v1
export SERVING_MANIFEST=/absolute/path/to/learning-seed1-serving.json
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json \
  --config configs/learning.toml \
  --feedback-config configs/feedback-gold-guideline-64k.toml \
  --feedback-mode score-gold-guideline-trajectory \
  --endpoint "$ENDPOINT" --serving-manifest "$SERVING_MANIFEST" \
  --stop-after 4 --checkpoints 0 4 \
  --output runs/guideline-native-preflight
```

Inspect `steps.json` and `steps/*/reflection/` before formal training:

- Correct feedback mode and protocol marker
  `native-v1-count12-no-byte-cap-optional-rationale` in `manifest.json`.
- Actual initial reflection message has the count/catalog; no bulk `read_library`
  tool. The guideline corresponds to the **dataset label**, not the predicted label.
- Full current trajectory is read; existing skills targeted for edits are loaded
  by native `skill`. All four solves/reflections complete, and any tool validation
  failure is repaired rather than repeatedly blocking publication. Confirm at least
  one accepted skill change before treating publication as tested; otherwise inspect
  the no-change decisions and run a separate training-only probe.
- Evaluate that published frozen library on a small **training-only** probe
  (`--partition train --limit 4` with the baseline runner). Confirm completion and
  frozen hashes; do not tune prompts against holdout outcomes.

Keep the evidence, but **discard these pilot libraries for formal training**.
If preflight exposes a problem, diagnose it; do not weaken checks just to pass.

## Formal learning and audit

Start a new output directory, no `--continue-from`, no old skills. For seed 1:

```bash
export RUN=runs/gold-guideline-native-seed1-250
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json \
  --config configs/learning.toml \
  --feedback-config configs/feedback-gold-guideline-64k.toml \
  --feedback-mode score-gold-guideline-trajectory \
  --endpoint "$ENDPOINT" --serving-manifest "$SERVING_MANIFEST" \
  --stop-after 250 --checkpoints 0 100 150 250 --output "$RUN"
.venv-harness/bin/python scripts/evaluation/audit_learning.py "$RUN" "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json --partial
```

Repeat from an empty directory `runs/gold-guideline-native-seed2-250` using the
actual seed-2 server and its own manifest. `--resume` is only for the same new
run, same protocol and recorded configuration. Never resume the old guideline runs.
The split has 1,000 planned training cases; `--stop-after 250` deliberately retains
that plan. A `training_complete=false` flag alone is not a failure: require exactly
250 committed steps and a passing partial audit.

## Frozen confirmation evaluation

Resolve the version at each cutoff from `checkpoints.json`; **case 250 is not
necessarily version 250**. The script below selects the final snapshot:

```bash
export SNAPSHOT="$(.venv-harness/bin/python - <<'PY'
import json, os
from pathlib import Path
r = Path(os.environ['RUN'])
rows = json.loads((r/'checkpoints.json').read_text())
x = next(row for row in rows if row['training_cases'] == 250)
print(r/'skills'/('v' + str(x['version'])))
PY
)"
```

Use the seed-0 evaluation server and its recorded manifest; then repeat with a
seed-1 evaluation server and a distinct output directory. Record the actual live
serving configuration for each evaluation. Example for learning seed 1/inference 0:

```bash
export EVAL_SERVING_MANIFEST=/absolute/path/to/eval-seed0-serving.json
export EVAL_RUN=runs/guideline-native-learning1-final250-infer0
.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
  --split splits/confirmation400-matchedmix-seed20260924.json \
  --config configs/diagnosis-32k-probe.toml --partition holdout \
  --skills-snapshot "$SNAPSHOT" --endpoints "$ENDPOINT" --workers-per-endpoint 4 \
  --serving-manifest "$EVAL_SERVING_MANIFEST" --output "$EVAL_RUN"
.venv-harness/bin/python scripts/evaluation/audit.py "$EVAL_RUN" "$CDM_ARCHIVE" \
  --split splits/confirmation400-matchedmix-seed20260924.json
```

Repeat for cutoffs 100 and 150 if reporting learning curves, choosing each recorded
version and changing output names. Two learning seeds × three cutoffs × two
inference seeds = 12 evaluations. Identical frozen hashes may reuse a matching
library/seed evaluation with explicit provenance. Add two no-skill evaluations
(omit `--skills-snapshot`) unless an identical model/budget/split baseline can be
reused with documented hashes. Keep all 400 cases including failures; report
correct count, completed count, invalid-format count, and both inference scores.

The strict control is Qwen self-reflection with correct diagnosis under the same
new interface, training order, model, budgets and seed scheme, with no guidelines.
Keep old-protocol results separately labeled; do not silently replace or pool them.

## Guideline provenance

The four Markdown excerpts under `src/clinical_skill_loop/learning/guidelines/`
were copied byte-for-byte from the collaborator's archived Vista experiment:
`/work/11085/yw28498/vista/skillLearningLoop-runs/gold-guideline-self-update-seed1`,
source commit recorded there as `b112b46464deb4a5648ff32366e87bbfb2e8e305`.
Each excerpt matches that run's `source_sha256`; the regression test pins all four
hashes. The new run manifest hashes them as source assets. This migration preserves
the original experimental guideline content; it is not a new clinical review of
those excerpts. No patient data or old traces are bundled with this code.
