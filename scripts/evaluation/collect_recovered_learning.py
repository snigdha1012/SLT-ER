"""Collect both-seed holdouts for the audited stronger-updater continuation."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import statistics

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from clinical_skill_loop.learning.state import committed_steps
from scripts.evaluation.collect_budget_probe import validate_manifest
from scripts.evaluation.collect_context_factorial import digest, read, read_audited_run, require
from scripts.evaluation.verify_score_only_feedback import verify as verify_feedback

PRIORITY = (100, 250, 50, 150)


def validate_index(index, checkpoints, count):
    """Require complete seed pairs in a prefix of the fixed evaluation order."""
    points = {p['training_cases']: p for p in checkpoints}
    expected = [(n, seed) for n in PRIORITY if n <= count for seed in (0, 1)]
    require(index and len(index) % 2 == 0
            and [(x['cutoff'], x['seed']) for x in index] == expected[:len(index)],
            'Missing, duplicate, reordered or unplanned checkpoint/seed')
    require(len({x['name'] for x in index}) == len(index), 'Evaluation run reused under another cell')
    for row in index:
        require(row['cutoff'] in points, 'Retained checkpoint is missing')
        point = points[row['cutoff']]
        require((row['version'], row['tree_sha256']) == (point['version'], point['tree_sha256']),
                'Evaluation index refers to a different retained library')
        require(Path(row['name']).name == row['name'] and row['name'] not in {'.', '..'},
                'Evaluation name must be a run-directory name')
    return points


def validate_deployment(plan, index):
    """Accept physical GPU changes only from the saved round-robin task plan."""
    require(plan['assignment'] == 'round-robin-3', 'Unknown deployment assignment')
    tasks = plan['tasks']
    require(len(tasks) >= len(index), 'Deployment plan omits an evaluation')
    require(len({t['name'] for t in tasks}) == len(tasks), 'Duplicate deployment task')
    for i, task in enumerate(tasks):
        require(task['gpu'] == i % 3 and task['port'] == 8000 + i % 3,
                'Deployment differs from round-robin plan')
    for task, row in zip(tasks, index):
        require(all(task[k] == row[k] for k in ('name', 'cutoff', 'seed', 'version', 'tree_sha256')),
                'Deployment plan differs from evaluated checkpoint')
    return {task['name']: task['gpu'] for task in tasks}


def validate_plan_timing(plan, timing):
    """Check the timer's recorded process start, not the observer start time."""
    require('started_at_unix' in timing, 'Timing record lacks the process start')
    require(plan['created_unix'] <= timing['started_at_unix'],
            'Deployment plan was not saved before evaluation')


def collect(training, evaluations, index_path, repo, deployment_path=None):
    manifest, summary, audit = (read(training / n) for n in ('manifest.json', 'summary.json', 'audit.json'))
    count = summary['training_cases']
    require(0 < count <= 250, 'Expected the fixed continuation target of at most 250 cases')
    require(audit['verified_training_cases'] == count and audit['manifest_sha256'] == digest(training / 'manifest.json'),
            'Training audit does not cover this completed boundary')
    for relative, expected in audit['artifact_sha256'].items():
        path = training / relative
        require(path.resolve().is_relative_to(training.resolve()), 'Training artifact leaves its run root')
        require(digest(path) == expected, f'Audited training artifact changed: {relative}')
    steps = committed_steps(training)
    require(len(steps) == count and read(training / 'steps.json') == steps, 'Training index differs from committed steps')
    require(manifest['feedback'] == 'score-only-trajectory', 'Wrong feedback condition')
    config_path = repo / 'configs/learning.toml'
    solve = load_config(config_path)
    editor = load_config(repo / 'configs/feedback-qwen38-score-only-64k.toml')
    require(manifest['settings'] == asdict(solve.agent) and manifest['model_revision'] == solve.model_revision,
            'Training diagnosis model or budgets changed')
    require(manifest['reflection_settings'] == asdict(editor.agent)
            and manifest['reflection_model_revision'] == editor.model_revision, 'Updater model or budgets changed')
    require(manifest['serving']['engine_seed'] == manifest['reflection_serving']['engine_seed'] == 2,
            'Expected the second learning trajectory')
    require(not verify_snapshot(training / 'skills/v0')['files'], 'Learning did not start empty')
    split_path = repo / 'splits/train1000-holdout400-seed42.json'
    split = read(split_path)
    require(manifest['split_sha256'] == digest(split_path) and manifest['archive_sha256'] == split['archive_sha256'],
            'Training data or split changed')
    require(manifest['cases'][:count] == split['train'][:count], 'Training order changed')
    no_gold = verify_feedback(training)
    require(no_gold['training_cases'] == count, 'Feedback audit is incomplete')
    index = read(index_path)
    points = validate_index(index, read(training / 'checkpoints.json'), count)
    deployment = read(deployment_path) if deployment_path else None
    assignments = validate_deployment(deployment, index) if deployment else {}
    output = {'schema_version': 1, 'condition': 'Qwen3.8-27B-FP8 updater, correctness-only, learning run 2',
              'training_cases': count, 'training_target': 250, 'target_reached': count == 250,
              'final_version': steps[-1]['version_after'], 'updates': dict(Counter(s['update_status'] for s in steps)),
              'no_gold_audit': no_gold, 'training_manifest_sha256': digest(training / 'manifest.json'),
              'training_audit_sha256': digest(training / 'audit.json'), 'evaluation_index_sha256': digest(index_path),
              'checkpoints': [],
              'pending_checkpoints': [n for n in PRIORITY if n <= count and n not in {x['cutoff'] for x in index}],
              'notes': [
                  'Two inference seeds repeat the same 400 patients, not 800 independent patients.',
                  'Failed and incomplete sessions remain incorrect in every 400-case denominator.',
                  'This is a resumed learning trajectory; node changes and random-stream resets are recorded separately.',
                  'Only complete seed pairs are reported; pending checkpoints and unreached training targets remain explicit.']}
    if deployment:
        output['evaluation_deployment'] = {'plan_sha256': digest(deployment_path),
                                           'assignment': deployment['assignment'], 'tasks': deployment['tasks']}
    stable_reference = None
    for cutoff in sorted({row['cutoff'] for row in index}):
        point = points[cutoff]
        snapshot = verify_snapshot(training / 'skills' / f"v{point['version']}")
        require(snapshot['tree_sha256'] == steps[cutoff - 1]['tree_sha256'] == point['tree_sha256'],
                'Checkpoint snapshot differs from the library actually retained at that case')
        creation = (next(s['training_cases'] for s in steps if s['version_after'] == point['version'])
                    if point['version'] else 0)
        cell = {'training_cases': cutoff, 'version': point['version'], 'created_after_case': creation,
                'tree_sha256': snapshot['tree_sha256'], 'runs': []}
        for row in [r for r in index if r['cutoff'] == cutoff]:
            run = read_audited_run(evaluations / row['name'])
            if deployment:
                validate_plan_timing(deployment, run['timing'])
            stable = validate_manifest(run['manifest'], solve, digest(config_path), snapshot,
                                       split['holdout'], digest(split_path), row['seed'],
                                       expected_gpu=assignments.get(row['name'], 0))
            require(stable['archive_sha256'] == manifest['archive_sha256'], 'Evaluation uses different data')
            if stable_reference is None:
                stable_reference = stable
            require(stable == stable_reference, 'Evaluation deployment or source differs between cells')
            cell['runs'].append({'seed': row['seed'], 'run_name': row['name'], 'summary': run['summary'],
                                'timing': run['timing'], 'manifest_sha256': run['manifest_sha256'],
                                'audit_sha256': run['audit_sha256'], 'archive_index_sha256': run['archive_index_sha256']})
        cell['mean_accuracy_percent'] = statistics.mean(r['summary']['accuracy_percent'] for r in cell['runs'])
        output['checkpoints'].append(cell)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--training-run', required=True, type=Path)
    parser.add_argument('--evaluations-root', required=True, type=Path)
    parser.add_argument('--evaluation-index', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--deployment-plan', type=Path,
                        help='Pre-execution three-GPU task plan; omitted for historical GPU-0 runs')
    args = parser.parse_args()
    result = collect(args.training_run, args.evaluations_root, args.evaluation_index,
                     Path(__file__).resolve().parents[2], args.deployment_plan)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
