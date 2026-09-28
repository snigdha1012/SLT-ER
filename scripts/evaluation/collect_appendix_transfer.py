"""Audit appendix restoration on the separate, previously used 400-patient cohort."""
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

from scripts.evaluation.collect_clinical_rule_interventions import validate_variants
from scripts.evaluation.prepare_confirmation_split import validate_confirmation

CONDITIONS = ['case250-intact', 'case250-restore-appendix']
CONTRASTS = [('case250-intact', 'case250-restore-appendix')]


def validate_tasks(tasks):
    expected = [(condition, seed, 1 + i % 2) for i, (seed, condition) in enumerate(
        (seed, condition) for seed in (0, 1) for condition in CONDITIONS)]
    require([(t['condition'], t['seed'], t['gpu']) for t in tasks] == expected,
            'Fixed condition/seed/GPU assignment changed')
    require(len({t['name'] for t in tasks}) == 4, 'Evaluation reused')
    for task in tasks:
        require(Path(task['name']).name == task['name'] and task['name'] not in {'.', '..'},
                'Invalid run directory')
        require(task['port'] == 8000 + task['gpu'], 'Port changed')


def collect(plan_path, durable, repo):
    plan = read(plan_path)
    validate_tasks(plan['tasks'])
    require(plan['context_window'] == 16384, 'Agent budget changed')
    record_path = repo / 'results/clinical-rule-interventions.json'
    require(digest(record_path) == plan['intervention_sha256'], 'Frozen edits changed')
    variants = validate_variants(repo, read(record_path))
    config_path = repo / 'configs/learning.toml'
    config = load_config(config_path)
    split_path = repo / 'splits/confirmation400-matchedmix-seed20260924.json'
    split = read(split_path)
    validate_confirmation(split, read(repo / 'splits/train1000-holdout400-seed42.json'))
    require(digest(split_path) == '48ad15c9971ef607bd2d80a8716fa280141b3911d11043dc370bf1e05b87a24c',
            'Frozen transfer cohort changed')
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
                notes=['Transfer follow-up selected after original-holdout restoration; fresh intact control.',
                       'All unfinished cases count as incorrect; the separate cohort was previously used for final-library evaluation.',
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
