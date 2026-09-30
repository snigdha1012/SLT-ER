"""Audit selective negative-ultrasound wording removal against fresh controls."""
import argparse
import json
from pathlib import Path
import subprocess

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.collect_confirmation import paired_seeds
from scripts.evaluation.collect_context_factorial import read, digest, read_audited_run, require
from scripts.evaluation.collect_feedback_value import validate_condition, response_outcomes

CONDITIONS = ('intact', 'delete-negative-rule', 'delete-document')
SOURCE = 'results/skills/qwen38-editor-trajectory-only-learning1/v35'
VARIANTS = 'results/skills/interventions/stronger-chole-gate'
TARGET = 'acute-cholecystitis-management/SKILL.md'
COHORTS = {
    'original400': ('configs/learning.toml', 'splits/train1000-holdout400-seed42.json'),
    'separate400': ('configs/diagnosis-32k-probe.toml', 'splits/confirmation400-matchedmix-seed20260924.json'),
}


def remove_negative_rule(raw):
    """Delete fixed byte spans; preserve every other byte, including imaging criteria."""
    pairs = [
        ('#### Imaging Decision Rule (Apply BEFORE finalizing diagnosis', '- **US shows at least one inflammatory finding**'),
        ('**Why this matters:**', '#### Diagnostic Criteria'),
        ('Note: Meeting categories A and B without category C', 'Additionally, if the only imaging finding'),
        ('- Do not diagnose acute cholecystitis on pain, risk factors, and labs alone without supporting imaging findings.\n', '- A single US finding'),
    ]
    spans = []
    for start, stop in pairs:
        a, b = start.encode(), stop.encode()
        require(raw.count(a) == raw.count(b) == 1, 'Removal marker absent or ambiguous')
        left, right = raw.index(a), raw.index(b)
        require(left < right and (not spans or left >= spans[-1]['end']), 'Overlapping/reversed spans')
        spans.append(dict(start=left, end=right, removed_text=raw[left:right].decode()))
    result = raw
    for span in reversed(spans):
        result = result[:span['start']] + result[span['end']:]
    return result, spans


def validate_variants(repo, record):
    import hashlib
    require(record['source_path'] == SOURCE and record['target'] == TARGET, 'Wrong source or target')
    source = verify_snapshot(repo / SOURCE)
    require(record['source_snapshot'] == source, 'Source changed')
    expected_raw, spans = remove_negative_rule((repo / SOURCE / 'skills' / TARGET).read_bytes())
    require(record['removed_spans'] == spans, 'Recorded deletion differs')
    require(set(record['conditions']) == set(CONDITIONS), 'Condition set changed')
    result = {}
    for condition in CONDITIONS:
        value = verify_snapshot(repo / VARIANTS / condition)
        expected = dict(source['files'])
        if condition == 'delete-document':
            expected = {k: v for k, v in expected.items() if not k.startswith('acute-cholecystitis-management/')}
        elif condition == 'delete-negative-rule':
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
    variants = validate_variants(repo, read(repo / 'results/stronger-chole-gate-intervention.json'))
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
            run['manifest']['source_commit'] + ':results/stronger-chole-gate-plan.json'], cwd=repo)
        require(committed == plan_path.read_bytes(), 'Execution source lacks frozen plan')
        require(plan['declared_unix'] <= run['timing']['started_at_unix'], 'Plan postdates evaluation')
        key = task['cohort'] + '_' + task['condition']
        rows.setdefault(key, {})[task['seed']] = run['rows']
        groups.setdefault(key, []).append(dict(seed=task['seed'], gpu=task['gpu'], run_name=task['name'],
            summary=run['summary'] | {'response_outcomes': response_outcomes(run['rows'])},
            **{k: run[k] for k in ['timing', 'manifest_sha256', 'audit_sha256', 'archive_index_sha256']}))
    contrasts = {}
    for cohort in COHORTS:
        for reference, candidate in [('intact', 'delete-negative-rule'), ('intact', 'delete-document'),
                                      ('delete-document', 'delete-negative-rule')]:
            contrasts[cohort + '_' + candidate + '_minus_' + reference] = paired_seeds(
                rows[cohort + '_' + reference], rows[cohort + '_' + candidate])
    return dict(schema_version=1, plan_sha256=digest(plan_path), conditions=groups,
        mean_accuracy_percent={k: sum(r['summary']['accuracy_percent'] for r in v) / 2 for k, v in groups.items()},
        contrasts=contrasts,
        notes=['Post-hoc fixed-span deletion; all three conditions receive fresh controls on both previously used cohorts.',
               'Other imaging criteria remain: this tests the selected negative-US-to-biliary-colic wording bundle.',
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
