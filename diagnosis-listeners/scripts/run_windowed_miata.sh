#!/usr/bin/env bash
# Reuse the 4B service on GPU 7 and the skill-updating 8B service on GPU 6.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
clinical_repo=/data/lp29938/skillLearningLoop
diag_py="$clinical_repo/.venv-harness/bin/python"
run_tag=${RUN_TAG:-$(TZ=America/Chicago date +%Y%m%d-%H%M%S)-windowed}
window_size=${WINDOW_SIZE:-2}
case_workers=${CASE_WORKERS:-2}
student_port=${STUDENT_PORT:-20977}
student_endpoint="http://127.0.0.1:$student_port/v1"
run_dir="$PWD/runs/full-$run_tag"
job_dir="$PWD/runs/job-$run_tag"
server_dir="$PWD/runs/server-$run_tag"
teacher_record="$PWD/runs/teacher-$run_tag/process.json"
for path in "$run_dir" "$job_dir" "$server_dir" "$(dirname -- "$teacher_record")"; do
  if [[ -e "$path" ]]; then
    echo "Output already exists: $path. Choose a fresh RUN_TAG." >&2
    exit 1
  fi
done

# This verifies the existing endpoint, served model, process, and GPU assignment.
# If either service is unavailable, do not start the experiment.
"$diag_py" scripts/record_existing_service.py \
  --endpoint http://127.0.0.1:8108/v1 \
  --model Qwen/Qwen3-8B \
  --gpu 6 \
  --output "$teacher_record"

if [[ "${START_STUDENT_SERVER:-0}" == 1 ]]; then
  "$diag_py" scripts/serve_miata.py \
  --python "$clinical_repo/.venv-serving/bin/python" \
  --weights /data/lp29938/models/Qwen3-4B \
  --gpu 7 \
  --port "$student_port" \
  --cuda-graphs \
  --max-num-seqs 8 \
  --max-num-batched-tokens 8192 \
  --output "$server_dir"

  curl --noproxy '*' -fsS \
    --retry 60 --retry-connrefused --retry-delay 5 --retry-max-time 300 --max-time 10 \
    "$student_endpoint/models" >/dev/null
else
  "$diag_py" scripts/record_existing_service.py \
    --endpoint "$student_endpoint" \
    --model Qwen/Qwen3-4B \
    --gpu 7 \
    --output "$server_dir/process.json"
fi

extra_args=()
case "${SKILL_SNAPSHOTS:-on}" in
  on) extra_args+=(--skill-snapshots) ;;
  off) extra_args+=(--no-skill-snapshots) ;;
  *) echo 'SKILL_SNAPSHOTS must be on or off' >&2; exit 1 ;;
esac
case "${THINKING:-on}" in
  on) extra_args+=(--thinking) ;;
  off) extra_args+=(--no-thinking) ;;
  *) echo 'THINKING must be on or off' >&2; exit 1 ;;
esac
# Optional preflight. Omit LIMIT for exactly 100 training + 400 holdout admissions.
if [[ -n "${LIMIT:-}" ]]; then
  extra_args+=(--limit "$LIMIT")
fi

"$diag_py" scripts/run_detached.py "$job_dir" \
  "$diag_py" -m diagnosis_listeners.full_dataset \
  --clinical-repo "$clinical_repo" \
  --archive "$clinical_repo/data/mimic-cdm.zip" \
  --split "$clinical_repo/splits/pilot-seed42.json" \
  --case-scope split \
  --evaluation-listeners none \
  --serving-record "$server_dir/process.json" \
  --endpoint "$student_endpoint" \
  --model Qwen/Qwen3-4B \
  --teacher-serving-record "$teacher_record" \
  --teacher-endpoint http://127.0.0.1:8108/v1 \
  --teacher-model Qwen/Qwen3-8B \
  --window-size "$window_size" \
  --max-tokens 2048 \
  --teacher-max-tokens 2048 \
  --feedback-mode gold-supervised \
  --listener-workers 3 \
  --case-workers "$case_workers" \
  --max-inflight 8 \
  --output "$run_dir" \
  "${extra_args[@]}"

echo "Run: $run_tag"
echo "watch -n 5 cat $run_dir/progress.json"
echo "tail -f $job_dir/runner.log"
