"""Audit the exact early-imaging deletion and its fresh paired control."""
import argparse
import json
from pathlib import Path
import statistics

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.collect_budget_probe import validate_manifest
from scripts.evaluation.collect_confirmation import paired_seeds
from scripts.evaluation.collect_context_factorial import read, digest, read_audited_run, require
from scripts.evaluation.collect_recovered_learning import validate_plan_timing

CONDITIONS = ['intact', 'delete-imaging']
CONTRASTS = [('intact', 'delete-imaging')]


def validate_variants(repo, record):
    require(record['source_path'] == 'results/skills/self-update-correctness-only-r02/v20',
            'Wrong source library')
    require(record['deleted_skill'] == 'classic-imaging-interpretation', 'Wrong deletion')
    source = verify_snapshot(repo / record['source_path'])
    require(record['source_snapshot'] == source, 'Source changed')
    require(set(record['conditions']) == set(CONDITIONS), 'Condition set changed')
    variants = {}
    for name in CONDITIONS:
        path = repo / 'results/skills/interventions/early-imaging' / name
        variant = verify_snapshot(path)
        expected = {k: v for k, v in source['files'].items()
                    if name == 'intact' or not k.startswith('classic-imaging-interpretation/')}
        require(len(expected) < len(source['files']) if name == 'delete-imaging' else True,
                'Deleted document absent')
        require(variant == record['conditions'][name] and variant['files'] == expected,
                'Variant changes undeclared files or bytes')
        variants[name] = variant
    return variants


def validate_tasks(tasks):
    expected = [(c, seed, i % 3) for i, (seed, c) in enumerate(
        (seed, c) for seed in (0, 1) for c in CONDITIONS)]
    require([(t['condition'], t['seed'], t['gpu']) for t in tasks] == expected,
            'Fixed task order changed')
    require(len({t['name'] for t in tasks}) == 4, 'Duplicate evaluation')
    for t in tasks:
        require(Path(t['name']).name == t['name'] and t['name'] not in {'.', '..'}, 'Invalid path')
        require(t['port'] == 8000 + t['gpu'], 'Port changed')


def collect(plan_path, durable, repo):
    plan = read(plan_path)
    validate_tasks(plan['tasks'])
    require(plan['context_window'] == 16384, 'Agent budget changed')
    record_path = repo / 'results/early-imaging-intervention.json'
    require(digest(record_path) == plan['intervention_sha256'], 'Frozen edits changed')
    variants = validate_variants(repo, read(record_path))
    config_path = repo / 'configs/learning.toml'
    config = load_config(config_path)
    split_path = repo / 'splits/train1000-holdout400-seed42.json'
    split = read(split_path)
    groups = {c: {} for c in CONDITIONS}
    results = {c: [] for c in CONDITIONS}
    reference = None
    for task in plan['tasks']:
        run = read_audited_run(durable / task['name'])
        validate_plan_timing(plan, run['timing'])
        variant = variants[task['condition']]
        require(task['tree_sha256'] == variant['tree_sha256'], 'Planned variant changed')
        require(verify_snapshot(Path(task['snapshot'])) == variant, 'Actual variant changed')
        stable = validate_manifest(run['manifest'], config, digest(config_path), variant,
                                   split['holdout'], digest(split_path), task['seed'], expected_gpu=task['gpu'])
        require(stable['archive_sha256'] == split['archive_sha256'], 'Archive changed')
        if reference is None:
            reference = stable
        require(stable == reference, 'Runtime changed across conditions')
        groups[task['condition']][task['seed']] = run['rows']
        results[task['condition']].append({k: run[k] for k in (
            'summary', 'timing', 'manifest_sha256', 'audit_sha256', 'archive_index_sha256')} |
            {'seed': task['seed'], 'gpu': task['gpu']})
    return dict(schema_version=1, plan_sha256=digest(plan_path),
                protocol_sha256=plan['protocol_sha256'], intervention_sha256=digest(record_path),
                conditions=results,
                mean_accuracy_percent={c: statistics.mean(r['summary']['accuracy_percent'] for r in rows)
                                       for c, rows in results.items()},
                contrasts={after + '_minus_' + before: paired_seeds(groups[before], groups[after])
                           for before, after in CONTRASTS},
                notes=['Post-hoc original-holdout interventions; fresh intact control.',
                       'All unfinished cases count as incorrect; intervals are exploratory and unadjusted.',
                       'Both seeds are kept together in 5,000 stratified patient bootstrap draws.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--durable-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = collect(args.plan, args.durable_root, Path(__file__).resolve().parents[2])
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
