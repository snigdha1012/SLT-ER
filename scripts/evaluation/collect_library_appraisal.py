"""Collect every fixed GT-appraisal cell; incomplete work remains explicitly pending.

Uses the general run audit, intervention audit, and expanded per-case predictions.
Historical references must match the hashes frozen before new holdout evaluation.
No patient-level data is written to the aggregate output.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import statistics

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.compare_audited_pairs import read_reference, validate_reference
from scripts.evaluation.collect_trajectory_appraisal import training_execution
from scripts.evaluation.verify_library_appraisal import verify
from scripts.experiments.run_library_appraisal import training_tasks, evaluation_tasks


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def training_cost(root, steps):
    phases = {}
    for phase in ('solve', 'reflection'):
        total_input = total_output = 0
        seconds = 0.0
        missing_usage = 0
        for step in steps:
            result = read(root / 'steps' / f"{step['position']:04d}" / phase / 'result.json')
            usage = result.get('usage') or {}
            missing_usage += not all(k in usage for k in ('inputTokens', 'outputTokens'))
            total_input += usage.get('inputTokens', 0)
            total_output += usage.get('outputTokens', 0)
            seconds += result['elapsed_seconds']
        phases[phase] = dict(recorded_input_tokens=total_input, recorded_output_tokens=total_output,
                             missing_usage_cases=missing_usage, case_seconds=seconds)
    return phases


def collect(control):
    plan = read(control / 'plan.json')
    require(plan['training'] == training_tasks() and plan['evaluations'] == evaluation_tasks(),
            'Experiment queue differs from the declared eight trajectories and 64 evaluations')
    repo = Path(plan['repo'])
    config = load_config(repo / 'configs/learning.toml')
    split_path = repo / 'splits/train1000-holdout400-seed42.json'
    split = read(split_path)
    scorer_hash = digest(repo / 'src/clinical_skill_loop/evaluation/diagnosis.py')
    for relative, expected in plan['source_hashes'].items():
        require(digest(repo / relative) == expected, f'Frozen source changed: {relative}')

    def evaluation(root, seed, library_hash, expected=None):
        run = read_reference(root)
        record = dict(path=str(root), seed=seed, library_sha256=library_hash,
                      correct=run['summary']['correct'], manifest_sha256=run['manifest_sha256'],
                      audit_sha256=run['audit_sha256'])
        if expected:
            for key in ('manifest_sha256', 'audit_sha256'):
                require(record[key] == expected[key], f'Historical provenance changed: {root}')
        validate_reference(run, record, config, split['holdout'], digest(split_path),
                           split['archive_sha256'], scorer_hash)
        # Older audited evaluations did not retain a separate skill-library directory.
        # Their manifest hash and declared library are checked above; the full
        # historical training snapshot is independently verified below. New runs
        # must retain their copied evaluation snapshot.
        if library_hash is not None and (expected is None or (root / 'skill-library').exists()):
            require(verify_snapshot(root / 'skill-library')['tree_sha256'] == library_hash,
                    'Evaluation library differs from checkpoint')
        return dict(record, summary=run['summary'], timing=run['timing'])

    history = read(control / 'historical-controls.json')
    expected_history = {'empty'} | {f'gt_{r:02d}_after{c:04d}'
                                   for r in (1, 2) for c in (50, 100, 150, 250)}
    require(set(history['groups']) == expected_history, 'Historical comparison cells changed')
    historical = {}
    for name, group in history['groups'].items():
        records = group['runs']
        require(len(records) == 2 and {r['seed'] for r in records} == {0, 1}, 'Historical seed pair missing')
        library_hash = None
        if name != 'empty':
            root = Path(group['training_path'])
            require(digest(root / 'manifest.json') == group['training_manifest_sha256'], 'Historical training changed')
            manifest = read(root / 'manifest.json')
            reflection_config = load_config(repo / 'configs/feedback-64k.toml')
            repetition = int(name.split('_')[1])
            require(manifest['feedback'] == 'score-gold-trajectory', 'Historical feedback differs')
            require(manifest['cases'][:250] == split['train'][:250], 'Historical patient order differs')
            for prefix, settings in (('', config), ('reflection_', reflection_config)):
                require(manifest[prefix + 'settings'] == asdict(settings.agent), 'Historical budget differs')
                require(manifest[prefix + 'model_revision'] == settings.model_revision, 'Historical model differs')
                require(manifest[prefix + 'serving']['engine_seed'] == repetition, 'Historical learning seed differs')
            require((root / 'solve-prompt.md').read_text() == config.prompt_template, 'Historical diagnosis prompt differs')
            require((root / 'reflection-prompt.md').read_text() == reflection_config.prompt_template, 'Historical reflection prompt differs')
            require(read(root / 'steps.json')[0]['version_before'] == 0, 'Historical trajectory did not start empty')
            cutoff = int(name.split('after')[1])
            step = read(root / 'steps.json')[cutoff - 1]
            library_hash = verify_snapshot(root / 'skills' / f"v{step['version_after']}")['tree_sha256']
            require(library_hash == step['tree_sha256'], 'Historical checkpoint changed')
        runs = [evaluation(Path(r['path']), r['seed'], library_hash, r) for r in records]
        historical[name] = dict(runs=runs, mean_accuracy_percent=statistics.mean(
            r['summary']['accuracy_percent'] for r in runs))

    training, cells = {}, {}
    for task in plan['training']:
        receipt = control / 'training' / task['name'] / 'verified.json'
        if not receipt.exists():
            training[task['name']] = {'status': 'pending'}
        else:
            root = Path(read(receipt)['expanded'])
            audit = read(root / 'audit.json')
            require(audit['verified_training_cases'] == 250, 'Incomplete training audit')
            require(audit['manifest_sha256'] == digest(root / 'manifest.json'), 'Training audit manifest mismatch')
            intervention = verify(root, task['condition'], task['seed'], repo)
            require(intervention['committed_cases'] == 250, 'Incomplete trajectory')
            steps = read(root / 'steps.json')
            training[task['name']] = dict(status='complete', path=str(root),
                intervention=intervention, execution=training_execution(root, steps),
                cost=training_cost(root, steps), serving=read(root / 'manifest.json')['serving'],
                elapsed_case_seconds=sum(s['elapsed_seconds'] for s in steps))
        for cutoff in (50, 100, 150, 250):
            key = f"{task['name']}_after{cutoff:04d}"
            runs, pending = [], []
            for seed in (0, 1):
                receipt = control / 'evaluations' / f'{key}_holdout_seed{seed}' / 'verified.json'
                if not receipt.exists():
                    pending.append(seed)
                    continue
                require(training[task['name']]['status'] == 'complete', 'Evaluation without audited parent')
                root = Path(training[task['name']]['path'])
                step = read(root / 'steps.json')[cutoff - 1]
                library_hash = verify_snapshot(root / 'skills' / f"v{step['version_after']}")['tree_sha256']
                require(library_hash == step['tree_sha256'], 'Checkpoint hash changed')
                runs.append(evaluation(Path(read(receipt)['expanded']), seed, library_hash))
            cell = dict(status='pending' if pending else 'complete', condition=task['condition'],
                        training_seed=task['seed'], training_cases=cutoff, runs=runs, pending_seeds=pending)
            if not pending:
                cell.update(version=step['version_after'], library_sha256=library_hash,
                            mean_accuracy_percent=statistics.mean(r['summary']['accuracy_percent'] for r in runs))
            cells[key] = cell
    complete = all(t['status'] == 'complete' for t in training.values()) and all(c['status'] == 'complete' for c in cells.values())
    return dict(schema_version=1, complete=complete, plan_sha256=digest(control / 'plan.json'),
                historical_selection_sha256=digest(control / 'historical-controls.json'),
                training=training, cells=cells, historical=historical,
                completed_evaluations=sum(len(c['runs']) for c in cells.values()),
                notes=['400 shared patients; inference seeds are not independent patient samples.',
                       'Each training repetition is reported separately; historical deployment differences remain.',
                       'Failed or unfinished holdout sessions count as incorrect.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = collect(args.control)
    with args.output.open('x') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    main()
