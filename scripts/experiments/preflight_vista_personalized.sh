#!/usr/bin/env bash
set -euo pipefail
cd /work/11873/yimingxiong321/personalized-native-20261011
export PATH=/work/11873/yimingxiong321/vista/miniforge3/envs/skill-loop/bin:$PATH
export PYTHONPATH="$PWD/src:$PWD"
ARTIFACTS=/work/11873/yimingxiong321/personalized-native-20261011-artifacts
VARIANT=${1:-}
test -f "$ARTIFACTS/serving/student-seed1$VARIANT/ready.json"
test -f "$ARTIFACTS/serving/teacher-seed1$VARIANT/ready.json"
test -f "$ARTIFACTS/provenance-seed1/provenance.json"
test -z "$(git status --porcelain)"
python -m clinical_skill_loop.experiments.learning /work/11873/yimingxiong321/mimic-iv.zip \
  --split "$ARTIFACTS/provenance-seed1/confirmation.json" \
  --config configs/learning.toml --feedback-config configs/feedback-64k.toml \
  --endpoint http://127.0.0.1:8031/v1 \
  --serving-manifest "$ARTIFACTS/serving/student-seed1$VARIANT/serving.json" \
  --teacher-config configs/personalized-teacher-native.toml --teacher-endpoint http://127.0.0.1:8032/v1 \
  --teacher-serving-manifest "$ARTIFACTS/serving/teacher-seed1$VARIANT/serving.json" \
  --limit 3 --output "$ARTIFACTS/preflight-seed1$VARIANT"
python scripts/evaluation/audit_learning.py "$ARTIFACTS/preflight-seed1$VARIANT" \
  /work/11873/yimingxiong321/mimic-iv.zip --split "$ARTIFACTS/provenance-seed1/confirmation.json"
