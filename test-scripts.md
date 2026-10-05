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
bash /scratch/11861/lpaladugula/llm/serve_qwen3_8b.sh          # your Qwen3-8B server
.venv-harness/bin/python scripts/serving/check.py --model Qwen/Qwen3-8B --output check.json
echo '{"model": "Qwen/Qwen3-8B", "revision": "b968826d9c46dd6066d109eabc6255188de91218"}' > model-manifest.json
PYTHONPATH=src ../../llm/venv-vllm/bin/python scripts/serving/record.py \
  --model Qwen/Qwen3-8B --model-manifest model-manifest.json --validation check.json --no-thinking \
  --engine-seed 0 --gpu-ids 0 --output serving.json
Run record.py with the vLLM environment's Python. That's the bug that stopped the sample run.

Experiments
# Baseline: diagnosis only, no skills
.venv-harness/bin/python -m clinical_skill_loop.experiments.baseline "$CDM_ARCHIVE" \
  --config configs/learning-qwen3-8b.toml --split splits/train1000-holdout400-seed42.json --partition holdout \
  --serving-manifest serving.json --output runs/baseline

# Skill learning
.venv-harness/bin/python -m clinical_skill_loop.experiments.learning "$CDM_ARCHIVE" \
  --split splits/train1000-holdout400-seed42.json --config configs/learning-qwen3-8b.toml \
  --feedback-config configs/feedback-qwen3-8b.toml --feedback-mode score-gold-trajectory \
  --endpoint http://127.0.0.1:8000/v1 --serving-manifest serving.json \
  --stop-after 50 --checkpoints 25 50 --output runs/gt
- --feedback-mode score-only-trajectory switches to correct/incorrect-only feedback.
- --resume continues an interrupted run with the same arguments.
- --stop-file pauses a run cleanly.
- --continue-from extends a finished run.

Evaluating learned skills
- baseline.py ... --skills-snapshot RUN/skills/vN evaluates one frozen version.
- scripts/experiments/evaluate_checkpoints.py evaluates several versions against the baseline.
- continue_learning.py and evaluate_milestones.py run training in stages with evaluations in between.

Checking and reporting results
- scripts/evaluation/audit.py and audit_learning.py verify a run against its source data and traces.
- report.py, compare.py, compare_seeds.py and compare_skills.py summarize and compare runs.
- The plot_*.py scripts make the figures.

Every run directory gets an index.md linking each case's prompts, trajectory, score, reflection decision and skill diff. configs/README.md has the full command recipes for each experimental condition.