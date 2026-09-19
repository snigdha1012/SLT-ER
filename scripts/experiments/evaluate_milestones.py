"""Evaluate saved libraries at requested training positions with two seeds."""

import argparse
import json
import signal
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.experiments.continue_learning import option_path, read, run, serving
from scripts.experiments.repeat import verify_model_files
from clinical_skill_loop.agent.skills import verify_snapshot


def checkpoint_plan(steps, milestones):
    """Select the library retained after each requested case, including no-change cases."""
    if not milestones or milestones != sorted(set(milestones)):
        raise ValueError("Milestones must be distinct and increasing")
    plan = []
    for position in milestones:
        if position < 1 or position > len(steps):
            raise ValueError(f"Training case {position} is not complete")
        step = steps[position - 1]
        if step['training_cases'] != position:
            raise ValueError("Training steps are not ordered by completed case")
        plan.append({'training_cases': position, 'version': step['version_after'],
                     'tree_sha256': step['tree_sha256']})
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('training', type=Path)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--split', type=Path, required=True)
    parser.add_argument('--milestones', nargs='+', type=int, required=True)
    parser.add_argument('--baseline-runs', nargs=2, type=Path, required=True)
    parser.add_argument('--evaluation-gpus', nargs='+', type=int, default=[0, 1, 2])
    parser.add_argument('--config', type=Path, default=Path('configs/learning.toml'))
    parser.add_argument('--harness-python', type=Path, default=ROOT / '.venv-harness/bin/python')
    parser.add_argument('--serving-python', type=Path, default=ROOT / '.venv-serving/bin/python')
    parser.add_argument('--vllm-bin', type=Path, default=ROOT / '.venv-serving/bin/vllm')
    parser.add_argument('--model-root', type=Path, default=ROOT / 'models')
    parser.add_argument('--cuda-home', type=Path)
    options = parser.parse_args()
    if not options.evaluation_gpus or len(set(options.evaluation_gpus)) != len(options.evaluation_gpus):
        parser.error('Select distinct evaluation GPUs')
    for key in ('training', 'archive', 'split', 'config', 'harness_python', 'serving_python', 'vllm_bin', 'model_root'):
        setattr(options, key, option_path(key, getattr(options, key)))
    options.baseline_runs = [p.resolve() for p in options.baseline_runs]
    steps = read(options.training / 'steps.json')
    audit = read(options.training / 'audit.json')
    if audit['verified_training_cases'] != len(steps):
        parser.error('Audit the completed training prefix before evaluating')
    plan = checkpoint_plan(steps, options.milestones)
    versions = []
    seen = set()
    for item in plan:
        snapshot = verify_snapshot(options.training / f"skills/v{item['version']}")
        if snapshot['tree_sha256'] != item['tree_sha256']:
            raise ValueError('Saved skill library differs from the training step')
        if item['version'] and item['tree_sha256'] not in seen:
            versions.append(item['version'])
            seen.add(item['tree_sha256'])
    stage = options.training / 'logs' / 'additional-milestones' / str(time.time_ns())
    stage.mkdir(parents=True)
    (stage / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    print(json.dumps({'phase': 'plan', 'checkpoints': plan, 'gpus': options.evaluation_gpus}), flush=True)
    options.reference = read(options.baseline_runs[0] / 'manifest.json')
    verify_model_files(options.model_root, options.reference['settings']['model'],
                       options.reference['serving']['model_manifest'])

    def interrupted(_signal, _frame):
        raise KeyboardInterrupt('Evaluation interrupted; completed runs are reusable')
    signal.signal(signal.SIGTERM, interrupted)
    for seed in (0, 1):
        with serving(options, seed, options.evaluation_gpus, options.reference['settings']['context_window'],
                     4, stage / f'serving-seed{seed}') as (manifest, endpoints):
            for start in range(0, len(versions), 3):
                batch = versions[start:start + 3]
                print(json.dumps({'phase': 'evaluation', 'seed': seed, 'versions': batch}), flush=True)
                run([str(options.harness_python), 'scripts/experiments/evaluate_checkpoints.py',
                     str(options.training), str(options.archive), '--split', str(options.split),
                     '--config', str(options.config), '--versions', *map(str, batch),
                     '--baseline-run', str(options.baseline_runs[seed]), '--serving-manifest', str(manifest),
                     '--endpoints', *endpoints], stage / f'seed{seed}-batch{start // 3}.log')
    run([str(options.harness_python), 'scripts/evaluation/compare_skills.py', str(options.training)],
        stage / 'comparison.log')
    print(json.dumps({'phase': 'complete', 'milestones': options.milestones}), flush=True)


if __name__ == '__main__':
    main()
