"""Audit explicit cholecystitis-over-pancreatitis priority removal against fresh controls."""
import argparse
import json
from pathlib import Path
import subprocess

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.collect_confirmation import paired_seeds
from scripts.evaluation.collect_context_factorial import read, digest, read_audited_run, require
from scripts.evaluation.collect_feedback_value import validate_condition, response_outcomes

CONDITIONS = ('intact', 'delete-priority', 'delete-document')
SOURCE = 'results/skills/self-update-gold-r02/v47'
VARIANTS = 'results/skills/interventions/gt-priority'
TARGET = 'diagnose-cholecystitis-with-impacted-stone/SKILL.md'
COHORTS = {
    'original400': ('configs/learning.toml', 'splits/train1000-holdout400-seed42.json'),
    'separate400': ('configs/diagnosis-32k-probe.toml', 'splits/confirmation400-matchedmix-seed20260924.json'),
}


def remove_priority(raw):
    """Delete fixed byte spans; preserve every other byte, including imaging criteria."""
    phrases = [
        ' and takes precedence over pancreatitis diagnosis even with elevated transaminases',
        ' This diagnosis takes precedence over pancreatitis, even in the presence of elevated transaminases, because the obstructive mechanism is direct and definitive.',
    ]
    spans = []
    for phrase in phrases:
        encoded = phrase.encode()
        require(raw.count(encoded) == 1, 'Removal phrase absent or ambiguous')
        left = raw.index(encoded)
        right = left + len(encoded)
        require(not spans or left >= spans[-1]['end'], 'Overlapping/reversed spans')
        spans.append(dict(start=left, end=right, removed_text=phrase))
    result = raw
    for span in reversed(spans):
        result = result[:span['start']] + result[span['end']:]
    return result, spans


def validate_variants(repo, record):
    import hashlib
    require(record['source_path'] == SOURCE and record['target'] == TARGET, 'Wrong source or target')
    source = verify_snapshot(repo / SOURCE)
    require(record['source_snapshot'] == source, 'Source changed')
    expected_raw, spans = remove_priority((repo / SOURCE / 'skills' / TARGET).read_bytes())
    require(record['removed_spans'] == spans, 'Recorded deletion differs')
    require(set(record['conditions']) == set(CONDITIONS), 'Condition set changed')
    result = {}
    for condition in CONDITIONS:
        value = verify_snapshot(repo / VARIANTS / condition)
        expected = dict(source['files'])
        if condition == 'delete-document':
            expected = {k: v for k, v in expected.items() if not k.startswith('diagnose-cholecystitis-with-impacted-stone/')}
        elif condition == 'delete-priority':
            expected[TARGET] = hashlib.sha256(expected_raw).hexdigest()
        require(value == record['conditions'][condition] and value['files'] == expected,
                'Variant changes undeclared files or bytes')
        result[condition] = value
    return result


def validate_tasks(tasks):
    expected = [(cohort, condition, seed, (i % 3 + i // 3) % 3)
                for i, (cohort, seed, condition) in enumerate(
                    (cohort, seed, condition) for cohort in COHORTS for seed in (0, 1) for condition in CONDITIONS)]
    require([(t['cohort'], t['condition'], t['seed'], t['gpu']) for t in tasks] == expected,
            'Missing, reordered or extra tasks')
    require(len({t['name'] for t in tasks}) == 12, 'Duplicate run name')
    for task in tasks:
        require(Path(task['name']).name == task['name'] and task['name'] not in ('.', '..'), 'Invalid run path')
        require((task['config'], task['split']) == COHORTS[task['cohort']], 'Cohort or budget changed')


def collect(repo, plan_path, control, durable):
    plan = read(plan_path)
    validate_tasks(plan['tasks'])
    for relative, expected in plan['frozen_files_sha256'].items():
        require(digest(repo / relative) == expected, 'Frozen input changed: ' + relative)
    variants = validate_variants(repo, read(repo / 'results/gt-priority-intervention.json'))
    groups, rows, stable_reference = {}, {}, None
    for task in plan['tasks']:
        stage = control / 'evaluations' / task['name']
        require((stage / 'completed.json').exists(), 'Run not audited and retained')
        mapping = read(stage / 'mapping.json')
        require(mapping['gpu'] == task['gpu'] and mapping['seed'] == task['seed'], 'Deployment changed')
        variant = variants[task['condition']]
        require(verify_snapshot(Path(mapping['snapshot'])) == variant, 'Actual snapshot changed')
        run = read_audited_run(durable / 'evaluations' / task['name'])
        config, split_path = repo / task['config'], repo / task['split']
        split = read(split_path)
        stable = validate_condition(run['manifest'], load_config(config), digest(config), variant,
                                    split['holdout'], digest(split_path), task['seed'], task['gpu'])
        require(stable['archive_sha256'] == split['archive_sha256'], 'Archive changed')
        if stable_reference is None:
            stable_reference = stable
        require(stable == stable_reference, 'Unplanned runtime drift')
        committed = subprocess.check_output(['git', 'show',
            run['manifest']['source_commit'] + ':results/gt-priority-plan.json'], cwd=repo)
        require(committed == plan_path.read_bytes(), 'Execution source lacks frozen plan')
        require(plan['declared_unix'] <= run['timing']['started_at_unix'], 'Plan postdates evaluation')
        key = task['cohort'] + '_' + task['condition']
        rows.setdefault(key, {})[task['seed']] = run['rows']
        groups.setdefault(key, []).append(dict(seed=task['seed'], gpu=task['gpu'], run_name=task['name'],
            summary=run['summary'] | {'response_outcomes': response_outcomes(run['rows'])},
            **{k: run[k] for k in ['timing', 'manifest_sha256', 'audit_sha256', 'archive_index_sha256']}))
    contrasts = {}
    for cohort in COHORTS:
        for reference, candidate in [('intact', 'delete-priority'), ('intact', 'delete-document'),
                                      ('delete-document', 'delete-priority')]:
            contrasts[cohort + '_' + candidate + '_minus_' + reference] = paired_seeds(
                rows[cohort + '_' + reference], rows[cohort + '_' + candidate])
    return dict(schema_version=1, plan_sha256=digest(plan_path), conditions=groups,
        mean_accuracy_percent={k: sum(r['summary']['accuracy_percent'] for r in v) / 2 for k, v in groups.items()},
        contrasts=contrasts,
        notes=['Post-hoc fixed-span deletion; all three conditions receive fresh controls on both previously used cohorts.',
               'Other cholecystitis claims and safeguards remain: this tests two explicit priority passages, not the whole case-211 edit.',
               'All failed attempts remain incorrect; cohorts and diagnosis contexts remain separate.',
               'Paired intervals condition on frozen libraries, not training variability; no multiplicity adjustment.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('plan', 'control-root', 'durable-root', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    result = collect(Path(__file__).resolve().parents[2], args.plan, args.control_root, args.durable_root)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
