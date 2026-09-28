"""Audit exact frozen clinical-rule interventions and all prespecified contrasts."""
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

CONDITIONS = [
    'case150-intact', 'case150-delete-appendix', 'case250-intact',
    'case250-restore-appendix', 'case150-old-pancreatitis',
    'case150-delete-lab-gate', 'case150-old-pancreatitis-delete-lab-gate',
]
EDITS = [
    ('v48', [], {}),
    ('v48', ['interpret-negative-appendix-ct'], {}),
    ('v85', [], {}),
    ('v85', [], {'interpret-negative-appendix-ct': 'v48'}),
    ('v48', [], {'diagnose-pancreatitis': 'v35'}),
    ('v48', ['request-lab-for-pancreatitis'], {}),
    ('v48', ['request-lab-for-pancreatitis'], {'diagnose-pancreatitis': 'v35'}),
]
CONTRASTS = [(CONDITIONS[0], CONDITIONS[1]), (CONDITIONS[2], CONDITIONS[3])] + [
    (CONDITIONS[0], c) for c in CONDITIONS[4:]] + [
    (c, CONDITIONS[6]) for c in CONDITIONS[4:6]]


def expected_files(sources, base, deleted, copied):
    files = dict(sources[base]['files'])
    for skill in [*deleted, *copied]:
        matching = [key for key in files if key.startswith(skill + '/')]
        if skill in deleted:
            require(matching, 'Deleted skill absent')
        for key in matching:
            del files[key]
    for skill, origin in copied.items():
        replacement = {k: v for k, v in sources[origin]['files'].items() if k.startswith(skill + '/')}
        require(replacement, 'Replacement absent')
        files.update(replacement)
    return files


def validate_variants(repo, record):
    base = repo / 'results/skills/self-update-correctness-only'
    sources = {v: verify_snapshot(base / v) for v in ('v35', 'v48', 'v85')}
    require(record['source_snapshots'] == sources, 'Source snapshot changed')
    require(set(record['conditions']) == set(CONDITIONS), 'Condition set changed')
    variants = {}
    for name, (version, deleted, copied) in zip(CONDITIONS, EDITS):
        item = record['conditions'][name]
        require((item['base_version'], item['deleted_skills'], item['copied_skills']) ==
                (version, deleted, copied), 'Declared intervention changed')
        path = repo / 'results/skills/interventions/clinical-rules' / name
        variant = verify_snapshot(path)
        require(variant == item['snapshot'], 'Variant manifest changed')
        require(variant['files'] == expected_files(sources, version, deleted, copied),
                'Variant changes an undeclared byte or file')
        require(len(list((path / 'skills').glob('*/SKILL.md'))) == item['skill_count'],
                'Skill count mismatch')
        variants[name] = variant
    return variants


def validate_tasks(tasks):
    expected = [(condition, seed, i % 3) for i, (seed, condition) in enumerate(
        (seed, condition) for seed in (0, 1) for condition in CONDITIONS)]
    require([(t['condition'], t['seed'], t['gpu']) for t in tasks] == expected,
            'Fixed task order or shared control changed')
    require(len({t['name'] for t in tasks}) == 14, 'Duplicate evaluation')
    for t in tasks:
        require(Path(t['name']).name == t['name'] and t['name'] not in {'.', '..'}, 'Invalid path')
        require(t['port'] == 8000 + t['gpu'], 'Port changed')


def collect(plan_path, durable, repo):
    plan = read(plan_path)
    validate_tasks(plan['tasks'])
    require(plan['context_window'] == 16384, 'Agent budget changed')
    record_path = repo / 'results/clinical-rule-interventions.json'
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
                notes=['Post-hoc original-holdout interventions; shared fresh case150 control.',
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
