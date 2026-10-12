#!/usr/bin/env bash
set -euo pipefail
cd /work/11873/yimingxiong321/personalized-native-20261011
export PATH=/work/11873/yimingxiong321/vista/miniforge3/envs/skill-loop/bin:$PATH
export PYTHONPATH="$PWD/src:$PWD/tests:$PWD"
python -m unittest discover -s tests -p 'test_personalized*.py' -v
python -m unittest discover -s tests -p 'test_native*.py' -v
git diff --check
