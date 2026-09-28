"""Audit the frozen trajectory-only document deletion and its fresh controls."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.collect_confirmation import paired_seeds
from scripts.evaluation.collect_context_factorial import read, digest, read_audited_run, require
from scripts.evaluation.collect_feedback_value import validate_condition, response_outcomes


def validate_plan(repo, plan):
    require(plan['tasks'] == [dict(condition=c, seed=s, gpu=g)
        for s in [0, 1] for g, c in enumerate(['intact', 'delete_tool_stop'])], 'Task order changed')
    for path, expected in plan['frozen_files_sha256'].items():
        require(digest(repo / path) == expected, f'Frozen input changed: {path}')
    variants = {c: verify_snapshot(repo / entry['snapshot']) for c, entry in plan['conditions'].items()}
    require(set(variants) == {'intact', 'delete_tool_stop'}, 'Unexpected conditions')
    for c, variant in variants.items():
        require(variant['tree_sha256'] == plan['conditions'][c]['tree_sha256'], 'Snapshot changed')
    removed = plan['removed_file']
    require(variants['intact']['files'].get(removed) == plan['removed_file_sha256'], 'Wrong deleted file')
    require(variants['delete_tool_stop']['files'] == {
        k: v for k, v in variants['intact']['files'].items() if k != removed}, 'Additional edits detected')
    require(plan['bootstrap'] == dict(unit='patient_with_both_inference_seeds',
        stratified_by='disease', resamples=5000, seed=20260924), 'Bootstrap changed')
    return variants


def answer_counts(expanded, audit, rows, pattern):
    """Read only final answers; verify each against its audited file digest."""
    counts = Counter(stop_template=0, stop_template_with_unknown_tool=0,
                     stop_template_with_document_load=0)
    clinical = Counter()
    document = 'imaging-confirmation-with-tool-validation'
    for row in rows:
        relative = f"cases/{row['position']:04d}/prediction.json"
        path = expanded / relative
        require(digest(path) == audit['artifact_sha256'][relative], 'Expanded prediction changed')
        prediction = read(path)
        matched = bool(re.search(pattern, prediction['final_response'] or ''))
        counts['stop_template'] += matched
        counts['stop_template_with_unknown_tool'] += matched and bool(row['unknown_tools'])
        counts['stop_template_with_document_load'] += matched and document in row['loaded']
        clinical.update({name: count for name, count in prediction.get('tool_calls', {}).items()
                         if name.startswith('mcp__clinical__')})
    return dict(counts) | {'clinical_tool_calls': dict(clinical)}


def collect(repo, control, durable):
    plan_path = repo / 'results/trajectory-stop-rule-plan.json'
    plan = read(plan_path)
    variants = validate_plan(repo, plan)
    config_path, split_path = repo / plan['config'], repo / plan['split']
    config, split = load_config(config_path), read(split_path)
    groups = {c: {} for c in variants}
    records = {c: [] for c in variants}
    reference = None
    for task in plan['tasks']:
        condition, seed, gpu = (task[k] for k in ['condition', 'seed', 'gpu'])
        name = f'{condition}_seed{seed}'
        stage = control / 'evaluations' / name
        require((stage / 'completed.json').exists(), f'Not complete: {name}')
        mapping = read(stage / 'mapping.json')
        require(mapping['gpu'] == gpu and mapping['seed'] == seed, 'Recorded task mismatch')
        require(verify_snapshot(Path(mapping['snapshot'])) == variants[condition], 'Runtime snapshot mismatch')
        run = read_audited_run(durable / 'evaluations' / name)
        manifest = run['manifest']
        stable = validate_condition(manifest, config, digest(config_path), variants[condition],
            split['holdout'], digest(split_path), seed, gpu)
        require(stable['archive_sha256'] == split['archive_sha256'], 'Data archive changed')
        if reference is None:
            reference = stable
        require(stable == reference, 'Runtime differs across intervention and control')
        frozen = subprocess.check_output(['git', 'show',
            f"{manifest['source_commit']}:results/trajectory-stop-rule-plan.json"], cwd=repo)
        require(hashlib.sha256(frozen).hexdigest() == digest(plan_path), 'Run used another plan')
        commit_time = int(subprocess.check_output(['git', 'show', '-s', '--format=%ct',
            manifest['source_commit']], cwd=repo))
        require(commit_time <= run['timing']['started_at_unix'] + 1, 'Plan postdates predictions')
        expanded = Path(mapping['expanded'])
        audit = read(durable / 'evaluations' / name / 'audit.json')
        mechanisms = answer_counts(expanded, audit, run['rows'], plan['literal_stop_regex'])
        summary = run['summary'] | {'response_outcomes': response_outcomes(run['rows']), **mechanisms}
        records[condition].append({k: run[k] for k in ['timing', 'manifest_sha256',
            'audit_sha256', 'archive_index_sha256']} | {'seed': seed, 'gpu': gpu,
            'summary': summary, 'source_commit': manifest['source_commit'],
            'library_sha256': variants[condition]['tree_sha256']})
        groups[condition][seed] = run['rows']
    return {'schema_version': 1, 'plan_sha256': digest(plan_path), 'conditions': records,
        'mean_accuracy_percent': {c: sum(r['summary']['accuracy_percent'] for r in runs) / 2
                                  for c, runs in records.items()},
        'delete_minus_intact': paired_seeds(groups['intact'], groups['delete_tool_stop'], 5000),
        'notes': ['Fresh paired controls on reused original holdouts; post-hoc intervention.',
                  'Whole-document deletion changes instructions and context, not just one sentence.',
                  'All failures remain incorrect. Both inference seeds stay together per patient.',
                  'No patient identifiers, clinical histories or case-level answers are published.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control-root', type=Path, required=True)
    parser.add_argument('--durable-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = collect(Path(__file__).resolve().parents[2], args.control_root, args.durable_root)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
