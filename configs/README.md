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
artifacts, rather than taking today's defaults. Skills remain empty and frozen;
loading a learned library and revising it are future work.
