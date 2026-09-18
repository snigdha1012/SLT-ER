# Agent configuration

Edit `baseline.toml` to set the model revision, reasoning mode, and solve budgets.
The `prompt` path is relative to the TOML file, so the checkout can move between
machines. The default prompt lives in
[`agent/prompts/system.md`](../src/clinical_skill_loop/agent/prompts/system.md).
`{{max_steps}}` is replaced with the configured step budget; other text is literal.

Inspect before running:

```bash
.venv/bin/clinical-loop inspect-config --config configs/baseline.toml
```

For a prompt variant, copy the Markdown file and pass `--prompt`:

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
  --config configs/baseline.toml --prompt /path/to/variant.md \
  --partition train --limit 1 --output runs/prompt-variant-smoke
```

This requires a saved split and a running local endpoint. The example uses the
training partition; do not use holdout outcomes to edit prompts. Use a new output
directory for each variant. CLI model/reasoning options override the TOML; a model
change also requires a pinned revision. Sampling parameters and native parsers
belong to the separate model server, configured by `scripts/serving/launch.sh`.

New runs save the effective `prompt.md`, `resolved_config.json`, and their hashes.
The repeat script reconstructs the original prompt and settings from saved
artifacts, rather than taking today's defaults. Baselines use empty, frozen skills
unless a frozen snapshot is explicitly supplied.

## Sequential skill learning

The first condition uses `learning.toml` for diagnosis and `feedback.toml` for
reflection. Both pin the same model. The editable
[reflection prompt](../src/clinical_skill_loop/agent/prompts/reflection.md) defines
what evidence to review, when to keep or revise skills, and the proposal format.
The diagnosis prompt is unchanged from the empty-skill baseline.

```bash
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --endpoint http://127.0.0.1:8000/v1 \
  --serving-manifest /path/to/serving-manifest.json \
  --limit 3 --output runs/feedback-pilot
```

Omit `--limit` for the full saved training partition. Use a new output directory;
partial runs are retained, and automatic resume is deliberately not implemented.
The solver gets only the current patient observations and a frozen skill copy.
After its answer is scored, a fresh reflection session of the same model receives
feedback and can read the full current trajectory, current skills, and any earlier
completed training cases. A session that does not finish or read all current
trajectory pages cannot publish a skill update. The next solve is another fresh
session. Reflection state does not leak into it.

Skills use the official [Harness filesystem format](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md)
and [native skill loader](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/tool-skill/README.md):
`<name>/SKILL.md`, YAML `name` and `description`, then Markdown instructions.
The agent calls `validate_skills` to test a candidate and receives concrete errors
it can repair in the same session. Once validation passes, it calls `submit_skills`
with the returned validation ID. All attempts are saved, and the active library
stays unchanged until reflection completes. Retries share the reflection step
and time budgets. The controller writes frontmatter from the proposal; a deterministic
synthetic server then drives the **installed Harness runtime** to discover and load
each skill before publication. This validates compatibility, not clinical advice.
The 12-skill / 32000-byte library cap and 64-character name limit are experiment
choices, not upstream requirements.

Open `runs/<experiment>/index.md` for links to every case's actual prompts, tool
schemas, trajectory, score, reflection decision, skill version, and diff. Inspect
one phase without displaying patient observations:

```bash
.venv/bin/clinical-loop inspect-run runs/feedback-pilot --case 0 --phase reflection
```

`checkpoints.json` maps training cutoffs to skill versions and content hashes.
Only distinct nonempty libraries need a holdout run. To evaluate a frozen version,
use the baseline runner with `--skills-snapshot runs/<experiment>/skills/vN`.
It copies the library into the evaluation run, preserves the source snapshot,
and copies it again into each independent case session. No feedback or reflection
is available during holdout evaluation.

After completing and auditing 100 training cases, select two or three representative
versions in chronological order. Use `scripts/experiments/evaluate_checkpoints.py`
with `--versions 2 5 8` (replace with actual selected versions), the matching
`--baseline-run`, `--serving-manifest`, and `--endpoints`. Run once for each of engine
seeds 0 and 1. Each seed writes separate evaluation directories and reports; empty
and duplicate libraries reuse results. Record actual GPU counts, TP sizes, replicas,
and workers with the serving manifest. The training cutoff number is not a skill
version number.
