# Gemma 4 12B-it: repaired DxSkill self-reflection

For **DxEvolve + Gemma**, use [the native baseline guide](../../baselines/dxevolve/README.md).
This directory is the separate **DxSkill skill-library learning** experiment.

Official BF16 `google/gemma-4-12B-it`, revision
`707f0a3b8a3c7ad586ed01e27eafbad8a27dd0f7`, thinking disabled:

| Phase | Config | Context | Maximum output |
|---|---|---:|---:|
| Training diagnosis | `learning.toml` | 16,384 | 8,192 |
| Skill reflection | `feedback.toml` | 65,536 | 8,192 |
| Frozen confirmation evaluation | `evaluation.toml` | 32,768 | 8,192 |

All phases retain 20 steps and 900 seconds. A shared server must support 65,536
context, with official Gemma 4 tool/reasoning parsers and `enable_thinking=false`.
Use a Gemma-capable serving environment; the older default Qwen environment/launcher
is not a Gemma installer. Record its model hashes, command, GPU and engine seed in
an ordinary DxSkill serving manifest, as described in the main README.

## Repairs transferred from Vista

Vista snapshot: `d3fbb87beb19ef76be3116cf0315e5c7a97180d5`.

- `reflection-gemma.md` explicitly describes required changes and optional rationale, forbids extra
  `title`, shows trajectory pagination, and reserves steps for validation/submission.
- Gemma reflection selects `--explicit-interface`: `read_case.offset` is required,
  with a concrete `next_offset` example; `validate_skills.proposal` exposes its schema.
- Invalid proposal/description errors name the offending fields and length.
- Actual Harness discovery/loading, full-trajectory and targeted-skill-read checks,
  and the feedback visibility boundary remain unchanged.

New runs now use the native catalog/`skill` reflection interface documented in
[the shared protocol](../README.md). The 12-skill cap remains, the byte cap is
removed, and `rationale` is optional. Existing remote experiment checkouts are not
changed by this code release. Start a new empty-library run; do not resume historical
bulk-read runs with this implementation.
These fixes concern DxSkill's tools; native DxEvolve does not use `validate_skills`.

## Run entry points

Install the repo's `baseline` extra and Harness runtime following the main README.
From the repo root, with an existing recorded Gemma server:

```bash
python -m clinical_skill_loop.experiments.learning /path/to/authorized-cdm.zip \
  --split splits/train1000-holdout400-seed42.json \
  --config configs/gemma/learning.toml \
  --feedback-config configs/gemma/feedback.toml \
  --feedback-mode score-only-trajectory \
  --endpoint http://127.0.0.1:8027/v1 \
  --serving-manifest /path/to/gemma-serving-seed1.json \
  --stop-after 250 --checkpoints 0 250 \
  --output /path/to/new-gemma-correctness-seed1
```

`--stop-after 250` deliberately pauses at the paper cutoff within the fixed 1000-case
training order. The saved steps/checkpoint at 250 are the evaluated prefix.
Use separate output directories for `trajectory-only`, `score-only-trajectory`,
and `score-gold-trajectory`, and for two independently seeded learning servers.
The seed in a directory name does not set the engine seed: verify the recorded
server. Run a separate four-training-case pilot using `--limit 4 --checkpoints 0 4`
and discard its library before formal runs.

After exactly 250 completed learning steps, resolve `version_after` from the last
entry in `steps.json` and use `skills/vN` (the frozen directory containing
`manifest.json` and `skills/`) as `--skills-snapshot`:

```bash
python -m clinical_skill_loop.experiments.baseline /path/to/authorized-cdm.zip \
  --split splits/confirmation400-matchedmix-seed20260924.json --partition holdout \
  --config configs/gemma/evaluation.toml \
  --skills-snapshot /path/to/new-gemma-correctness-seed1/skills/vN \
  --endpoints http://127.0.0.1:8027/v1 --workers-per-endpoint 4 \
  --serving-manifest /path/to/gemma-serving-infer0.json \
  --output /path/to/new-frozen-eval-infer0
```

Repeat with inference engine seed 1 and a new result directory. For the no-skill
baseline omit `--skills-snapshot`. Three feedback modes × two learning seeds gives
six final libraries, 12 frozen evaluations plus two no-skill evaluations, each 400
confirmation patients. Do not mix up historical/original holdout with confirmation.
