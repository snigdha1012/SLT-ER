"""Retest decode-only CUDA graphs, then start formally gated seed-1 training."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from scripts.experiments.process_stop import stop_owned


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--detach', action='store_true')
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]
    os.chdir(repo)
    root = Path('/work/11873/yimingxiong321/personalized-native-20261011-artifacts')
    audit = json.loads((root / 'preflight-seed1/audit.json').read_text())
    if audit['verified_training_cases'] != 3 or not audit['training_complete']:
        raise ValueError('Baseline native preflight must be fully audited')
    if subprocess.check_output(['git', 'status', '--porcelain'], text=True).strip():
        raise ValueError('Commit execution configuration before starting')
    if args.detach:
        command = [sys.executable, '-u', str(Path(__file__).resolve())]
        with (root / 'accelerated-pipeline.log').open('x') as log:
            process = subprocess.Popen(command, cwd=repo, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        record = {'pid': process.pid, 'argv': command, 'log': str(root / 'accelerated-pipeline.log')}
        (root / 'accelerated-pipeline-process.json').write_text(json.dumps(record, indent=2) + '\n')
        print(json.dumps(record), flush=True)
        return
    originals = [json.loads((root / f'serving/{role}-seed1/serving.json').read_text())
                 for role in ['student', 'teacher']]
    stop_owned([record for original in originals for record in original['servers']])
    runtime = '/work/11873/yimingxiong321/nemotron_llm/envs/nemotron-vllm/bin/python3.12'
    for role, port, original in zip(['student', 'teacher'], [8031, 8032], originals):
        subprocess.run([runtime, 'scripts/serving/start_vista_personalized.py', role,
            '--weights', original['model_manifest']['weights'], '--port', str(port),
            '--output', str(root / f'serving/{role}-seed1-graphs'), '--memory', '0.47',
            '--seed', '1', '--cuda-graphs'], check=True)
        current = json.loads((root / f'serving/{role}-seed1-graphs/serving.json').read_text())
        for key in ['model_manifest', 'engine_seed', 'generation_defaults']:
            if current[key] != original[key]:
                raise ValueError(f'Unexpected scientific setting change: {role} {key}')
    (root / 'acceleration-protocol.json').write_text(json.dumps({
        'change': 'eager decoding to FULL_DECODE_ONLY CUDA graphs, capture batch size 1',
        'reason': 'Improve single-request throughput without changing learning order or token budgets',
        'selection': 'Execution correctness only; no score-based selection',
        'preflight_libraries': 'never reused for formal training'}, indent=2) + '\n')
    subprocess.run(['bash', 'scripts/experiments/preflight_vista_personalized.sh', '-graphs'], check=True)
    subprocess.run([sys.executable, 'scripts/experiments/run_vista_personalized.py', '--variant=-graphs'], check=True)
    subprocess.run([sys.executable, 'scripts/experiments/evaluate_vista_personalized.py'], check=True)


if __name__ == '__main__':
    main()
