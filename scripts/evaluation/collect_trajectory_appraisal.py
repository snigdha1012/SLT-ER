"""Collect all declared appraisal comparisons, retaining incomplete cells as pending.

The plan fixes historical hashes and the four conditions before new holdout scores.
Original case artifacts are revalidated; cached historical scores are not trusted.
Output contains aggregate results and provenance, not patient-level records.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import statistics

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.compare_audited_pairs import read_reference, validate_reference
from scripts.evaluation.collect_confirmation import paired_seeds
from scripts.evaluation.collect_context_factorial import digest, read, require
from scripts.evaluation.verify_trajectory_appraisal import verify
from scripts.experiments.prepare_trajectory_appraisal import APPRAISALS


def validate_plan(plan):
    require(plan['schema_version'] == 1, 'Unsupported plan')
    require(plan['bootstrap'] == {'resamples': 5000, 'seed': 20261002}, 'Bootstrap changed')
    expected = {'empty'} | {f'neutral_learning{r}_after{n:04d}'
                           for r in (1, 2) for n in (50, 100, 150, 250)}
    expected |= {f'{c}_after{n:04d}' for c in APPRAISALS for n in (50, 100, 150, 250)}
    require(set(plan['groups']) == expected, 'Missing or extra comparison group')
    expected_contrasts = set()
    recorded_roots = {}
    for name, group in plan['groups'].items():
        require(len(group['runs']) == 2 and {r['seed'] for r in group['runs']} == {0, 1},
                'Each cell requires two distinct inference seeds')
        if name.startswith(('neutral_', 'empty')):
            require(group['kind'] == 'historical', 'Historical control must be reused')
            require(len({r['library_sha256'] for r in group['runs']}) == 1,
                    'Historical pair has different libraries')
            continue
        condition, cutoff = group['condition'], group['training_cases']
        require(group['kind'] == 'new' and name == f'{condition}_after{cutoff:04d}',
                'Condition or checkpoint assignment changed')
        require(group['training_name'] == f'qwen38_trajectory_appraisal_{condition}_seed1',
                'Training root assignment changed')
        recorded = group.get('recorded_training_root')
        require(recorded is None or Path(recorded).is_absolute(), 'Original training path must be absolute')
        require(recorded_roots.setdefault(condition, recorded) == recorded,
                'Original training path differs across checkpoints')
        for reference in ('empty', f'neutral_learning1_after{cutoff:04d}',
                          f'neutral_learning2_after{cutoff:04d}'):
            expected_contrasts.add((name, reference))
    if any(path is not None for path in recorded_roots.values()):
        require(all(path is not None for path in recorded_roots.values())
                and len(set(recorded_roots.values())) == 4,
                'Relocated conditions require four distinct original training paths')
    contrasts = plan['contrasts']
    require(len(contrasts) == len(expected_contrasts)
            and {(c['candidate'], c['reference']) for c in contrasts} == expected_contrasts,
            'Missing, duplicate or extra contrast')
    require(len({c['name'] for c in contrasts}) == len(contrasts), 'Duplicate contrast name')


def training_execution(root, steps):
    """Describe committed cases; rejected updates are not deliberate no-change."""
    phases = {}
    for phase in ('solve', 'reflection'):
        statuses, failures, error_types = Counter(), Counter(), Counter()
        for step in steps:
            result = read(root / 'steps' / f"{step['position']:04d}" / phase / 'result.json')
            require(result['status'] == step[f'{phase}_status'],
                    f'{phase} result disagrees with committed step')
            statuses[result['status']] += 1
            if result['status'] != 'completed':
                failures[result.get('finish_reason') or 'unspecified'] += 1
                if result.get('error_type'):
                    error_types[result['error_type']] += 1
        phases[phase] = {'statuses': dict(statuses), 'incomplete_finish_reasons': dict(failures),
                         'error_types': dict(error_types)}
    return {'training_cases': len(steps),
            'update_outcomes': dict(Counter(s['update_status'] for s in steps)),
            'phases': phases}


def collect(plan, repo, training_root):
    validate_plan(plan)
    split_path = repo / 'splits/train1000-holdout400-seed42.json'
    config_path = repo / 'configs/learning.toml'
    require(digest(split_path) == plan['split_sha256'], 'Split changed')
    require(digest(config_path) == plan['config_sha256'], 'Diagnosis config changed')
    split, config = read(split_path), load_config(config_path)
    scorer_hash = digest(repo / 'src/clinical_skill_loop/evaluation/diagnosis.py')
    # Historical records are mandatory. New cells without an audit at collection
    # start remain pending, even if an evaluation finishes while this read runs.
    # A corrupt or incomplete audited record raises; it is never silently omitted.
    roots = list(dict.fromkeys(
        Path(record['path'])
        for group in plan['groups'].values() for record in group['runs']
        if group['kind'] == 'historical' or (Path(record['path']) / 'audit.json').exists()))
    with ThreadPoolExecutor(max_workers=4) as pool:
        audited = dict(zip(roots, pool.map(read_reference, roots)))
    cells, rows, training = {}, {}, {}
    for name, group in plan['groups'].items():
        metadata, paired_rows, pending = [], {}, []
        library_hash = None
        if group['kind'] == 'new':
            root = training_root / group['training_name']
            if not (root / 'steps.json').exists() or len(read(root / 'steps.json')) < group['training_cases']:
                require(not any((Path(r['path']) / 'audit.json').exists() for r in group['runs']),
                        'Evaluation exists without its training checkpoint')
                cells[name] = {'status': 'pending', 'reason': 'Training checkpoint not reached'}
                continue
            if group['condition'] not in training:
                audit = verify(root, group['condition'], repo,
                               recorded_root=group.get('recorded_training_root'))
                steps = read(root / 'steps.json')
                training[group['condition']] = {**audit, 'path': str(root),
                    'recorded_training_root': group.get('recorded_training_root', str(root)),
                    'update_outcomes': dict(Counter(s['update_status'] for s in steps))}
            step = read(root / 'steps.json')[group['training_cases'] - 1]
            library = root / 'skills' / f"v{step['version_after']}"
            library_hash = verify_snapshot(library)['tree_sha256']
            require(library_hash == step['tree_sha256'], 'Checkpoint skill hash changed')
        for declared in group['runs']:
            root = Path(declared['path'])
            if group['kind'] == 'new' and root not in audited:
                pending.append(declared['seed'])
                continue
            run = audited[root]
            record = declared if group['kind'] == 'historical' else {
                **declared, 'manifest_sha256': run['manifest_sha256'],
                'audit_sha256': run['audit_sha256'], 'library_sha256': library_hash,
                'correct': run['summary']['correct']}
            validate_reference(run, record, config, split['holdout'], plan['split_sha256'],
                               split['archive_sha256'], scorer_hash)
            if record['library_sha256'] is not None:
                require(verify_snapshot(root / 'skill-library')['tree_sha256'] == record['library_sha256'],
                        'Evaluation skill files changed')
            paired_rows[record['seed']] = run['rows']
            metadata.append({**record, 'summary': run['summary'], 'timing': run['timing']})
        cells[name] = {'status': 'pending' if pending else 'complete', 'runs': metadata,
                       'pending_seeds': pending}
        if group['kind'] == 'new':
            cells[name].update(version=step['version_after'], library_path=str(library),
                               library_sha256=library_hash,
                               training_execution=training_execution(
                                   training_root / group['training_name'],
                                   read(training_root / group['training_name'] / 'steps.json')
                                   [:group['training_cases']]))
        if not pending:
            require(set(paired_rows) == {0, 1}, 'Incomplete seed pair')
            rows[name] = paired_rows
            cells[name]['mean_accuracy_percent'] = statistics.mean(
                r['summary']['accuracy_percent'] for r in metadata)
    contrasts = {}
    for contrast in plan['contrasts']:
        candidate, reference = contrast['candidate'], contrast['reference']
        missing = [name for name in (candidate, reference) if name not in rows]
        result = {'status': 'pending', 'pending_groups': missing} if missing else {
            'status': 'complete', **paired_seeds(rows[reference], rows[candidate],
                                               repetitions=5000, bootstrap_seed=20261002)}
        contrasts[contrast['name']] = {**contrast, **result}
    return {'schema_version': 1, 'complete': all(c['status'] == 'complete' for c in cells.values()),
            'split_sha256': plan['split_sha256'], 'cells': cells, 'training': training,
            'contrasts': contrasts, 'notes': plan['notes']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--repo', required=True, type=Path, help='Frozen experimental source checkout')
    parser.add_argument('--training-root', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = collect(read(args.plan), args.repo, args.training_root)
    result['plan_sha256'] = digest(args.plan)
    with args.output.open('x') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    main()
