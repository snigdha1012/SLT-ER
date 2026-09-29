"""Verify the declared 100-case reflection-output study and complete seed pairs."""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from clinical_skill_loop.learning.state import committed_steps
from scripts.evaluation.collect_context_factorial import read, digest, require, read_audited_run
from scripts.evaluation.collect_feedback_value import validate_condition, response_outcomes
from scripts.evaluation.verify_score_only_feedback import verify as verify_visibility


def specifications(plan, section):
    require(section in ('primary', 'supplementary'), 'Unknown evaluation section')
    tasks = []
    for repetition in plan['training']['engine_seeds']:
        blocks = [(100, False, 'output16k'), (100, True, 'output4k'), (100, True, 'output16k')]
        if section == 'supplementary':
            blocks = [(50, False, 'output16k')]
        for cutoff, separate, budget in blocks:
            for seed in plan['evaluation']['engine_seeds']:
                label = '32k_separate400' if separate else '16k_original400'
                tasks.append(dict(name=f'qwen_no_feedback_{budget}_0{repetition}_after{cutoff:04d}_{label}_seed{seed}',
                    repetition=repetition, cutoff=cutoff, budget=budget, seed=seed, gpu=len(tasks) % 3,
                    cohort='separate400' if separate else 'original400',
                    config='diagnosis-32k-probe.toml' if separate else 'learning.toml',
                    split='splits/confirmation400-matchedmix-seed20260924.json' if separate
                          else plan['training']['ordered_split']))
    expected = plan['evaluation']['primary_runs'] if section == 'primary' else plan['evaluation']['supplementary']['runs']
    require(len(tasks) == expected, 'Declared task count differs')
    return tasks


def verify_training(repo, plan, control, repetition):
    stage = control / 'training' / f'qwen_no_feedback_output16k_0{repetition}'
    require(read(stage / 'learning-completed.json')['cases'] == 100, 'Training not complete')
    mapping = read(stage / 'mapping.json')
    root = Path(mapping['expanded'])
    manifest, audit = read(root / 'manifest.json'), read(root / 'audit.json')
    require(audit['verified_training_cases'] == 100 and audit['manifest_sha256'] == digest(root / 'manifest.json'),
            'Training audit mismatch')
    for relative, expected in audit['artifact_sha256'].items():
        path = root / relative
        require(path.resolve().is_relative_to(root.resolve()), 'Training artifact leaves root')
        require(digest(path) == expected, f'Training artifact changed: {relative}')
    require(manifest['feedback'] == 'trajectory-only', 'Evaluator feedback changed')
    for prefix, key in [('', 'diagnosis_config'), ('reflection_', 'reflection_config')]:
        config_path = repo / plan['training'][key]
        config = load_config(config_path)
        require(manifest[prefix + 'settings'] == asdict(config.agent), 'Agent budget changed')
        require(manifest[prefix + 'model_revision'] == config.model_revision, 'Model revision changed')
        require(manifest[prefix + 'serving']['engine_seed'] == repetition, 'Training engine seed changed')
        config_key = 'feedback_config_sha256' if prefix else 'config_sha256'
        require(manifest[config_key] == digest(config_path), 'Training config hash changed')
        require(manifest[prefix + 'prompt_sha256'] == hashlib.sha256(config.prompt_template.encode()).hexdigest(),
                'Training prompt changed')
    split_path = repo / plan['training']['ordered_split']
    split = read(split_path)
    require(manifest['cases'] == split['train'] and manifest['split_sha256'] == digest(split_path)
            and manifest['archive_sha256'] == split['archive_sha256'], 'Ordered training data changed')
    plan_path = repo / 'results/reflection-output-budget-plan.json'
    committed = subprocess.check_output(['git', 'show',
        f"{manifest['source_commit']}:results/reflection-output-budget-plan.json"], cwd=repo)
    require(hashlib.sha256(committed).hexdigest() == digest(plan_path), 'Source lacks declared plan')
    committed_at = int(subprocess.check_output(['git', 'show', '-s', '--format=%ct', manifest['source_commit']], cwd=repo))
    require(committed_at <= manifest['started_unix'], 'Plan postdates training')
    steps = committed_steps(root)
    require(len(steps) == 100 and read(root / 'steps.json') == steps, 'Training prefix differs')
    require(not verify_snapshot(root / 'skills/v0')['files'], 'Training did not start empty')
    isolation = verify_visibility(root, recorded_root=Path(mapping['runtime']), feedback_mode='trajectory-only')
    require(isolation['training_cases'] == 100, 'Incomplete feedback-isolation check')
    checkpoints = read(root / 'checkpoints.json')
    require([p['training_cases'] for p in checkpoints] == [0, 50, 100], 'Checkpoint schedule differs')
    points = []
    for point in checkpoints[1:]:
        n, version = point['training_cases'], point['version']
        snapshot = verify_snapshot(root / 'skills' / f'v{version}')
        require(snapshot['tree_sha256'] == point['tree_sha256'] == steps[n-1]['tree_sha256']
                and version == steps[n-1]['version_after'], 'Retained checkpoint changed')
        points.append(dict(training_cases=n, version=version, tree_sha256=snapshot['tree_sha256'],
            created_after_case=next((s['training_cases'] for s in steps if s['version_after'] == version), 0)
            if version else 0))
    return dict(repetition=repetition, training_cases=100, source_commit=manifest['source_commit'],
        manifest_sha256=digest(root / 'manifest.json'), audit_sha256=digest(root / 'audit.json'),
        feedback_isolation=isolation, updates=dict(Counter(s['update_status'] for s in steps)),
        checkpoints=points), root


def collect(repo, control, durable, section):
    plan_path = repo / 'results/reflection-output-budget-plan.json'
    plan = read(plan_path)
    for path, expected in plan['frozen_files_sha256'].items():
        require(digest(repo / path) == expected, f'Declared input changed: {path}')
    expected = specifications(plan, section)
    queue = read(control / f'{section}-evaluation-queue.json')
    require(len(queue['tasks']) == len(expected), 'Incomplete or extra evaluation tasks')
    trainings, roots = {}, {}
    for repetition in plan['training']['engine_seeds']:
        trainings[repetition], roots[repetition] = verify_training(repo, plan, control, repetition)
    groups, stable_reference = {}, None
    for task, spec in zip(queue['tasks'], expected):
        require(all(task[k] == spec[k] for k in ['name', 'seed', 'gpu', 'config']), 'Queue differs from plan')
        stage = control / 'evaluations' / spec['name']
        require((stage / 'completed.json').exists(), 'Evaluation not audited and retained')
        mapping = read(stage / 'mapping.json')
        require(mapping['seed'] == spec['seed'] and mapping['gpu'] == spec['gpu'], 'Actual deployment differs')
        rep = spec['repetition']
        if spec['budget'] == 'output4k':
            point = next(p for p in plan['historical_4k_references'] if p['learning_seed'] == rep)
            source = repo / point['snapshot']
        else:
            point = next(p for p in trainings[rep]['checkpoints'] if p['training_cases'] == spec['cutoff'])
            source = roots[rep] / 'skills' / f"v{point['version']}"
        snapshot = verify_snapshot(source)
        require(snapshot['tree_sha256'] == point['tree_sha256'] == task['tree_sha256'], 'Wrong retained library')
        require(verify_snapshot(Path(task['snapshot'])) == snapshot
                and verify_snapshot(Path(mapping['snapshot'])) == snapshot, 'Runtime library changed')
        split_path, config_path = repo / spec['split'], repo / 'configs' / spec['config']
        require(digest(Path(task['split'])) == digest(split_path), 'Queue cohort changed')
        run = read_audited_run(durable / 'evaluations' / spec['name'])
        require(queue['declared_unix'] <= run['timing']['started_at_unix'], 'Queue postdates predictions')
        stable = validate_condition(run['manifest'], load_config(config_path), digest(config_path), snapshot,
            read(split_path)['holdout'], digest(split_path), spec['seed'], spec['gpu'])
        require(stable['archive_sha256'] == read(split_path)['archive_sha256'], 'Data archive changed')
        if stable_reference is None:
            stable_reference = stable
        require(stable == stable_reference, 'Unplanned diagnosis-runtime drift')
        committed = subprocess.check_output(['git', 'show',
            f"{run['manifest']['source_commit']}:results/reflection-output-budget-plan.json"], cwd=repo)
        require(hashlib.sha256(committed).hexdigest() == digest(plan_path), 'Evaluation source has another plan')
        key = f"{spec['budget']}_learning{rep}_after{spec['cutoff']:04d}_{spec['cohort']}"
        group = groups.setdefault(key, dict(repetition=rep, budget=spec['budget'], training_cases=spec['cutoff'],
            cohort=spec['cohort'], version=point['version'], tree_sha256=snapshot['tree_sha256'], runs=[]))
        group['runs'].append(dict(seed=spec['seed'], run_name=spec['name'],
            summary=run['summary'] | {'response_outcomes': response_outcomes(run['rows'])},
            **{k: run[k] for k in ['timing', 'manifest_sha256', 'audit_sha256', 'archive_index_sha256']}))
    for group in groups.values():
        require([r['seed'] for r in group['runs']] == [0, 1], 'Incomplete inference-seed pair')
        group['mean_accuracy_percent'] = sum(r['summary']['accuracy_percent'] for r in group['runs']) / 2
    return dict(schema_version=1, section=section, plan_sha256=digest(plan_path),
        queue_sha256=digest(control / f'{section}-evaluation-queue.json'), training=trainings, conditions=groups,
        notes=['Only reflection output allowance changes; actual output can be clamped by context.',
               '4K training references are historical; their separate-32K evaluations are fresh controls.',
               'Both patient cohorts have been used before; do not pool cohorts or budgets.',
               'All failed sessions remain incorrect; paired method comparisons are a separate analysis.'])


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
