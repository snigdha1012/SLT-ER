"""Collect complete declared stronger-updater trajectory-only checkpoint pairs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.collect_context_factorial import read, digest, read_audited_run, require
from scripts.evaluation.collect_feedback_value import validate_condition, response_outcomes
from scripts.evaluation.verify_stronger_trajectory_training import verify as verify_training


def specifications(plan, section):
    require(section in ('primary', 'supplementary'), 'Unknown evaluation section')
    blocks = ['primary_original', 'primary_separate'] if section == 'primary' else ['supplementary_original']
    result = []
    for repetition in plan['training']['engine_seeds']:
        for block in blocks:
            settings = plan['evaluation'][block]
            for cutoff in settings['checkpoints']:
                for seed in plan['evaluation']['engine_seeds']:
                    separate = block == 'primary_separate'
                    label = '32k_separate400' if separate else '16k_original400'
                    result.append({'name': f'qwen_no_feedback_0{repetition}_after{cutoff:04d}_{label}_seed{seed}',
                        'repetition': repetition, 'cutoff': cutoff, 'seed': seed, 'gpu': len(result) % 3,
                        'cohort': 'separate400' if separate else 'original400',
                        'split': settings['split'], 'config': settings['config']})
    require(len(result) == plan['evaluation'][section + '_runs'], 'Declared evaluation count differs')
    return result


def validate_queue(queue, expected):
    require(len(queue['tasks']) == len(expected), 'Queue has missing or extra tasks')
    require(len({t['name'] for t in queue['tasks']}) == len(expected), 'Duplicate task')
    for task, specification in zip(queue['tasks'], expected):
        require(all(task[k] == specification[k] for k in ['name', 'gpu', 'seed']),
                'Checkpoint, seed or assignment differs from fixed queue')
        require(Path(task['config']).name == Path(specification['config']).name, 'Queue config differs')


def collect(repo, control, durable, section):
    plan_path = repo / 'results/stronger-trajectory-only-plan.json'
    plan = read(plan_path)
    expected = specifications(plan, section)
    queue = read(control / f'{section}-evaluation-queue.json')
    validate_queue(queue, expected)
    trainings, roots = {}, {}
    for repetition in [1, 2]:
        mapping = read(control / 'training' / f'qwen_no_feedback_0{repetition}' / 'mapping.json')
        roots[repetition] = Path(mapping['expanded'])
        trainings[repetition] = verify_training(roots[repetition], Path(mapping['runtime']), repo, repetition)
    groups = {}
    reference = None
    for task, specification in zip(queue['tasks'], expected):
        name = task['name']
        stage = control / 'evaluations' / name
        require((stage / 'completed.json').exists(), f'Incomplete evaluation: {name}')
        mapping = read(stage / 'mapping.json')
        require(mapping['seed'] == task['seed'] and mapping['gpu'] == task['gpu'], 'Actual execution differs from queue')
        repetition, cutoff = specification['repetition'], specification['cutoff']
        point = next(p for p in trainings[repetition]['checkpoints'] if p['training_cases'] == cutoff)
        snapshot = verify_snapshot(roots[repetition] / 'skills' / f"v{point['version']}")
        require(snapshot['tree_sha256'] == task['tree_sha256'], 'Queue selected another checkpoint')
        require(verify_snapshot(Path(task['snapshot'])) == snapshot
                and verify_snapshot(Path(mapping['snapshot'])) == snapshot, 'Runtime snapshot changed')
        config_path, split_path = repo / specification['config'], repo / specification['split']
        require(digest(Path(task['split'])) == digest(split_path), 'Queue cohort changed')
        run = read_audited_run(durable / 'evaluations' / name)
        require(queue['declared_unix'] <= run['timing']['started_at_unix'], 'Queue was declared after predictions')
        stable = validate_condition(run['manifest'], load_config(config_path), digest(config_path), snapshot,
            read(split_path)['holdout'], digest(split_path), task['seed'], task['gpu'])
        require(stable['archive_sha256'] == read(split_path)['archive_sha256'], 'Data changed')
        if reference is None:
            reference = stable
        require(stable == reference, 'Runtime drift across new evaluations')
        commit = run['manifest']['source_commit']
        committed = subprocess.check_output(['git', 'show', f'{commit}:results/stronger-trajectory-only-plan.json'], cwd=repo)
        require(hashlib.sha256(committed).hexdigest() == digest(plan_path), 'Evaluation source has another plan')
        key = f"learning{repetition}_after{cutoff:04d}_{specification['cohort']}"
        group = groups.setdefault(key, {'repetition': repetition, 'cohort': specification['cohort'],
            **point, 'config': specification['config'], 'runs': []})
        group['runs'].append({'seed': task['seed'], 'gpu': task['gpu'], 'run_name': name,
            'summary': run['summary'] | {'response_outcomes': response_outcomes(run['rows'])},
            **{k: run[k] for k in ['timing', 'manifest_sha256', 'audit_sha256', 'archive_index_sha256']}})
    for group in groups.values():
        require([r['seed'] for r in group['runs']] == [0, 1], 'A seed pair is incomplete')
        group['mean_accuracy_percent'] = sum(r['summary']['accuracy_percent'] for r in group['runs']) / 2
    return {'schema_version': 1, 'section': section, 'plan_sha256': digest(plan_path),
        'queue_sha256': digest(control / f'{section}-evaluation-queue.json'),
        'training': trainings, 'checkpoints': groups,
        'notes': ['Original400 uses 16K; separate400 uses 32K. Do not pool their accuracy.',
                  'Both cohorts have previously been evaluated; neither is a never-used test set.',
                  'Each mean uses both inference seeds on the same patients; unfinished cases stay incorrect.',
                  'Method contrasts with audited historical comparators require a separate paired analysis.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control-root', type=Path, required=True)
    parser.add_argument('--durable-root', type=Path, required=True)
    parser.add_argument('--section', choices=['primary', 'supplementary'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = collect(Path(__file__).resolve().parents[2], args.control_root, args.durable_root, args.section)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
