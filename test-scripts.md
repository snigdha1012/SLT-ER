Commands

Run everything from the repo root. Commands that call a model use .venv-harness; the rest also work with .venv.

Utilities (no GPU)
.venv/bin/clinical-loop audit-data "$CDM_ARCHIVE"             # validate the MIMIC-CDM ZIP
.venv/bin/clinical-loop inspect-config --config configs/learning.toml   # resolved prompt, budgets, tools
.venv/bin/clinical-loop list-runs --root runs                  # saved runs, models, seeds, scores
.venv/bin/clinical-loop inspect-run RUN_DIR --case 0 --phase reflection
.venv/bin/clinical-loop split / extend-split / snapshot-skills / smoke-inference
.venv/bin/python -m unittest discover -s tests -v

Serving (on the GPU node)
GPU_IDS=0 bash scripts/serving/launch.sh --dry-run             # preview the vLLM command
bash /scratch/11018/krishanu21saini/llm/serve_small.sh         # your Qwen3-4B server
.venv-harness/bin/python scripts/serving/check.py --model M --output check.json
PYTHONPATH=src ../../llm/venv-vllm/bin/python scripts/serving/record.py \
  --model M --model-manifest MANIFEST --validation check.json --no-thinking \
  --engine-seed 0 --gpu-ids 0 --output serving.json
Run record.py with the vLLM environment's Python. That's the bug that stopped the sample run.

## Serving Qwen3-8B (dense, genuine Qwen/Qwen3-8B, not Qwen3.8-27B)

Already downloaded to /scratch/11861/lpaladugula/hf_cache, revision
b968826d9c46dd6066d109eabc6255188de91218. launch.sh alone is not enough on
Lonestar6 for this model/environment combo; four env vars fixed real failures
hit on 2026-10-02, in order of what broke:

```bash
MODEL_NAME=Qwen/Qwen3-8B MODEL_REVISION=b968826d9c46dd6066d109eabc6255188de91218 \
GPU_IDS=0 MAX_MODEL_LEN=16384 \
VLLM_BIN=/scratch/11861/lpaladugula/venvs/vllm/bin/vllm \
FLASHINFER_DISABLE_VERSION_CHECK=1 \
HF_HOME=/scratch/11861/lpaladugula/hf_cache HF_HUB_OFFLINE=1 \
CUDA_HOME=/opt/apps/cuda/12.8 PATH=/opt/apps/cuda/12.8/bin:$PATH \
REASONING_PARSER=none TOOL_PARSER=hermes \
CHAT_TEMPLATE_KWARGS='{"enable_thinking": false}' \
bash scripts/serving/launch.sh
```

- `VLLM_BIN`: `vllm` isn't on PATH by default; it lives in the separate serving venv.
- `FLASHINFER_DISABLE_VERSION_CHECK=1`: the installed flashinfer-cubin (0.6.8.post1)
  doesn't match the flashinfer package (0.6.18); vLLM refuses to start without this.
- `HF_HOME=.../hf_cache` + `HF_HUB_OFFLINE=1`: without these, vLLM ignores the
  already-downloaded snapshot and tries to re-download into `~/.cache/huggingface`
  on `/home1`, which has a small per-user quota (10GB, already ~77% full) and dies
  with `OSError: [Errno 122] Disk quota exceeded` partway through.
- `CUDA_HOME`/`PATH`: flashinfer JIT-compiles a kernel on first use and needs a
  real `nvcc`; `/opt/apps/cuda/12.8` matches this venv's torch (built for CUDA 12.9,
  12.8 toolkit works fine for JIT).
- `TOOL_PARSER=hermes`: launch.sh's default `qwen3_xml` tool-call parser does not
  match how plain Qwen3-8B actually emits tool calls
  (`<tool_call>{"name": ..., "arguments": ...}</tool_call>`, the standard Hermes
  style). With `qwen3_xml`, every agent call silently comes back as
  `EMPTY_RESPONSE` (confirmed via raw curl: the model generates real tokens,
  the parser just fails to extract them) even though `check.py`'s synthetic
  math-question check still partially passes either way. Use `hermes`, not
  `qwen3_xml`, for this model.
- `REASONING_PARSER=none` pairs with `reasoning_effort = "none"` in the TOML
  configs below (non-thinking); matches `--no-thinking` in `record.py`.

Configs: `configs/learning-qwen3-8b.toml` (diagnosis) and
`configs/feedback-qwen3-8b.toml` (reflection) pin this model/revision, both
non-thinking, 16384 context. Validate with
`.venv/bin/clinical-loop inspect-config --config configs/learning-qwen3-8b.toml`.

## Evaluating a tiny custom split (holdout < 400 cases)

`baseline.py` hard-requires `--partition holdout` to have exactly 400 saved
cases (`parser.error("The baseline must include all 400 saved holdout cases")`
in `src/clinical_skill_loop/experiments/baseline.py`) — there's no flag to
relax this. For a small custom split like `splits/smoke-seed42.json` (5
train / 5 holdout, made for a single 2-hour single-GPU smoke run), you can't
pass `--partition holdout` at all. Workaround used on 2026-10-02:
`splits/smoke-seed42-eval.json` is a copy of the split with the 5 holdout
cases moved under the `"train"` key and `"holdout": []`, so you can score
them via `--partition train --limit 5` instead (`validate_split` only checks
no patient/admission overlap within and across the two lists, which still
holds). This does not change which cases were actually used for training —
only which key the evaluator reads from.

Experiments
# Baseline: diagnosis only, no skills
.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
  --config CFG --split splits/train1000-holdout400-seed42.json --partition holdout \
  --serving-manifest serving.json --output runs/baseline

# Baseline, smoke scale (5 held-out cases, see workaround above)
.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
  --config configs/learning-qwen3-8b.toml --split splits/smoke-seed42-eval.json \
  --partition train --limit 5 --serving-manifest serving.json \
  --output runs/baseline-qwen3-8b-smoke

# Skill learning
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json --config LEARN.toml \
  --feedback-config FEEDBACK.toml --feedback-mode score-gold-trajectory \
  --endpoint http://127.0.0.1:8000/v1 --serving-manifest serving.json \
  --stop-after 50 --checkpoints 25 50 --output runs/gt

# Skill learning, smoke scale (5 train cases, 1 checkpoint)
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --split splits/smoke-seed42.json \
  --config configs/learning-qwen3-8b.toml --feedback-config configs/feedback-qwen3-8b.toml \
  --feedback-mode score-gold-trajectory --endpoint http://127.0.0.1:8000/v1 \
  --serving-manifest serving.json --stop-after 5 --checkpoints 5 \
  --output runs/gt-qwen3-8b-smoke
- --feedback-mode score-only-trajectory switches to correct/incorrect-only feedback.
- --resume continues an interrupted run with the same arguments.
- --stop-file pauses a run cleanly.
- --continue-from extends a finished run.
- At n=5 training cases on 2026-10-02, reflection never accepted a skill update
  (4/5 explicitly chose "no change", 1/5 failed to submit a validated proposal),
  so the smoke-scale skill-learning checkpoint ended up identical to the empty
  baseline library (version 0 throughout). Treat a 5-case run as a pipeline
  smoke test, not evidence about whether skill learning helps — there's too
  little training signal at that scale for reflection to commit to a change.

Evaluating learned skills
- baseline.py ... --skills-snapshot RUN/skills/vN evaluates one frozen version.
- scripts/experiments/evaluate_checkpoints.py evaluates several versions against the baseline.
- continue_learning.py and evaluate_milestones.py run training in stages with evaluations in between.

Checking and reporting results
- scripts/evaluation/audit.py and audit_learning.py verify a run against its source data and traces.
- report.py, compare.py, compare_seeds.py and compare_skills.py summarize and compare runs.
- The plot_*.py scripts make the figures.

Every run directory gets an index.md linking each case's prompts, trajectory, score, reflection decision and skill diff. configs/README.md has the full command recipes for each experimental condition.