"""Audit the v31 stop-instruction deletion and compare fresh paired evaluations."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import tarfile

from clinical_skill_loop.agent.skills import verify_snapshot
from clinical_skill_loop.experiments.config import load_config
from scripts.evaluation.analyze_tool_recovery import recovery_row, summarize
from scripts.evaluation.collect_budget_probe import validate_manifest
from scripts.evaluation.collect_confirmation import paired_seeds
from scripts.evaluation.collect_context_factorial import read, digest, read_audited_run, require
from scripts.evaluation.collect_recovered_learning import validate_plan_timing


def validate_deletion(intact, deleted, record):
    require(verify_snapshot(intact) == record['intact'], 'Intact library changed')
    require(verify_snapshot(deleted) == record['delete_stop'], 'Deletion library changed')
    before, after = record['intact']['files'], record['delete_stop']['files']
    require(set(before) == set(after), 'Deletion changes library membership')
    target = record['changed_file']
    require(target == 'abdominal-pain-workup/SKILL.md', 'Unexpected edited file')
    sentence = record['deleted_sentence'].encode()
    require(len(sentence) == record['deleted_utf8_bytes'] == 134, 'Unexpected deletion size')
    for relative in before:
        a = (intact / 'skills' / relative).read_bytes()
        b = (deleted / 'skills' / relative).read_bytes()
        if relative == target:
            require(a.count(sentence) == 1 and a.replace(sentence, b'', 1) == b,
                    'Intervention changes more than the declared sentence')
        else:
            require(a == b, 'Another skill changed')


def validate_tasks(tasks):
    expected = [('intact', 0, 0), ('delete-stop', 0, 1), ('intact', 1, 2), ('delete-stop', 1, 0)]
    require([(t['condition'], t['seed'], t['gpu']) for t in tasks] == expected,
            'Fixed condition/seed/GPU order changed')
    require(len({t['name'] for t in tasks}) == 4, 'Evaluation reused')
    for task in tasks:
        require(Path(task['name']).name == task['name'] and task['name'] not in {'.', '..'},
                'Invalid run-directory name')
        require(task['port'] == 8000 + task['gpu'], 'Declared port changed')


def recovery_metrics(root, audit):
    rows = []
    index = read(root / 'archive-index.json')
    for position in range(400):
        relative = f'cases/{position:04d}'
        entry = index[relative]
        path = root / entry['archive']
        require(path.resolve().is_relative_to(root.resolve()), 'Archive leaves run root')
        require(digest(path) == entry['sha256'], 'Recovery archive changed')
        data = {}
        with tarfile.open(path, 'r:gz') as archive:
            for name in ('events.jsonl', 'prediction.json'):
                member = archive.getmember('./' + name)
                require(member.isfile(), 'Expected regular archived case files')
                with archive.extractfile(member) as stream:
                    data[name] = stream.read()
                require(hashlib.sha256(data[name]).hexdigest() == audit['artifact_sha256'][relative + '/' + name],
                        'Recovery evidence differs from audited bytes')
        prediction = json.loads(data['prediction.json'])
        require(prediction['position'] == position, 'Recovery case order changed')
        rows.append(recovery_row((json.loads(line) for line in data['events.jsonl'].splitlines()), prediction))
    return {'all': summarize(rows),
            'pancreatitis': summarize([row for row in rows if row['label'] == 'pancreatitis'])}


def collect(plan_path, intervention_path, durable_root, repo):
    plan, intervention = read(plan_path), read(intervention_path)
    validate_tasks(plan['tasks'])
    require(digest(intervention_path) == plan['intervention_sha256'], 'Frozen intervention record changed')
    published = read(repo / 'results/tool-recovery-intervention.json')
    require(intervention == published, 'Intervention differs from published specification')
    snapshots = {name: Path(next(t['snapshot'] for t in plan['tasks'] if t['condition'] == name))
                 for name in ('intact', 'delete-stop')}
    validate_deletion(snapshots['intact'], snapshots['delete-stop'], intervention)
    config_path = repo / 'configs/learning.toml'
    split_path = repo / 'splits/train1000-holdout400-seed42.json'
    config, split = load_config(config_path), read(split_path)
    groups, results, reference = {'intact': {}, 'delete-stop': {}}, {'intact': [], 'delete-stop': []}, None
    for task in plan['tasks']:
        root = durable_root / task['name']
        run = read_audited_run(root)
        validate_plan_timing(plan, run['timing'])
        snapshot = verify_snapshot(snapshots[task['condition']])
        require(task['tree_sha256'] == snapshot['tree_sha256'], 'Planned library changed')
        require(verify_snapshot(Path(task['snapshot'])) == snapshot, 'Task uses another snapshot')
        stable = validate_manifest(run['manifest'], config, digest(config_path), snapshot,
                                   split['holdout'], digest(split_path), task['seed'], expected_gpu=task['gpu'])
        require(stable['archive_sha256'] == split['archive_sha256'], 'Data archive changed')
        if reference is None:
            reference = stable
        require(stable == reference, 'Runtime changed between conditions')
        groups[task['condition']][task['seed']] = run['rows']
        results[task['condition']].append(dict(
            seed=task['seed'], gpu=task['gpu'], summary=run['summary'], timing=run['timing'],
            tool_recovery=recovery_metrics(root, read(root / 'audit.json')),
            manifest_sha256=run['manifest_sha256'], audit_sha256=run['audit_sha256'],
            archive_index_sha256=run['archive_index_sha256']))
    return dict(
        schema_version=1, scope='Post-hoc single-sentence deletion on the reused original 400 holdouts.',
        plan_sha256=digest(plan_path), intervention_sha256=digest(intervention_path),
        protocol_sha256=plan['protocol_sha256'], intervention=intervention, conditions=results,
        mean_accuracy_percent={name: statistics.mean(r['summary']['accuracy_percent'] for r in rows)
                               for name, rows in results.items()},
        deletion_minus_intact=paired_seeds(groups['intact'], groups['delete-stop'], repetitions=5000),
        notes=['Both conditions have fresh controls; historical 82.125% is not substituted.',
               'Two seeds repeat the same 400 patients; failed sessions count as incorrect.',
               'The edit removes one sentence and shortens the prompt by 134 UTF-8 bytes.',
               'This isolates this deletion under these budgets, not the entire historical regression or new-patient generalization.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--intervention', required=True, type=Path)
    parser.add_argument('--durable-root', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = collect(args.plan, args.intervention, args.durable_root, Path(__file__).resolve().parents[2])
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
