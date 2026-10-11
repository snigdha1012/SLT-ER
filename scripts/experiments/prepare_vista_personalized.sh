#!/usr/bin/env bash
set -euo pipefail
cd /work/11873/yimingxiong321/personalized-native-20261011
export PATH=/work/11873/yimingxiong321/vista/miniforge3/envs/skill-loop/bin:$PATH
export PYTHONPATH="$PWD/src:$PWD/tests:$PWD"
python scripts/experiments/prepare_personalized.py \
  --historical /work/11873/yimingxiong321/miata-gold-critique-personalized-int1-seed1-250_20261011_2352_complete.tar.gz \
  --confirmation splits/confirmation400-matchedmix-seed20260924.json \
  --archive /work/11873/yimingxiong321/mimic-iv.zip \
  --output /work/11873/yimingxiong321/personalized-native-20261011-artifacts/provenance-seed1
python -m unittest discover -s tests -v
bash -n scripts/serving/launch.sh
git diff --check
