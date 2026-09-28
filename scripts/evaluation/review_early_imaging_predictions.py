"""Describe audited primary-diagnosis wording and the prespecified patient position.

This is supporting evidence, not a new accuracy metric or selected-subgroup test.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import tarfile

from scripts.evaluation.collect_context_factorial import read, digest, require
from scripts.evaluation.collect_early_imaging_intervention import validate_tasks


def audited_prediction(root, audit, index, position):
    relative = f'cases/{position:04d}'
    entry = index[relative]
    path = root / entry['archive']
    require(path.resolve().is_relative_to(root.resolve()), 'Archive leaves run root')
    require(digest(path) == entry['sha256'], 'Archive bytes changed')
    with tarfile.open(path, 'r:gz') as archive:
        member = archive.getmember('./prediction.json')
        require(member.isfile(), 'Prediction must be a regular file')
        with archive.extractfile(member) as stream:
            raw = stream.read()
    require(hashlib.sha256(raw).hexdigest() == audit['artifact_sha256'][relative + '/prediction.json'],
            'Prediction differs from its audited bytes')
    result = json.loads(raw)
    require(result['position'] == position, 'Case order changed')
    return result


def collect(plan_path, audited_result, durable_root):
    plan, audited = read(plan_path), read(audited_result)
    validate_tasks(plan['tasks'])
    require(audited['plan_sha256'] == digest(plan_path), 'Result belongs to a different plan')
    rows = []
    for task in plan['tasks']:
        root = durable_root / task['name']
        reference = next(r for r in audited['conditions'][task['condition']] if r['seed'] == task['seed'])
        require(digest(root / 'audit.json') == reference['audit_sha256'], 'Audit changed after aggregation')
        require(digest(root / 'archive-index.json') == reference['archive_index_sha256'], 'Archive index changed')
        audit, index = read(root / 'audit.json'), read(root / 'archive-index.json')
        mentions, labels = Counter(), Counter()
        selected = None
        for position in range(400):
            result = audited_prediction(root, audit, index, position)
            diagnosis = result['score'].get('diagnosis') or ''
            require(isinstance(diagnosis, str), 'Unexpected diagnosis representation')
            if 'epiploic' in diagnosis.lower():
                mentions[diagnosis] += 1
                labels[result['expected_label']] += 1
            if position == 16:
                selected = {key: result[key] for key in ('position', 'expected_label', 'status', 'score')}
        rows.append(dict(condition=task['condition'], seed=task['seed'], epiploic_mentions=sum(mentions.values()),
                         diagnosis_wordings=dict(mentions), true_labels_of_mentions=dict(labels),
                         preselected_position16=selected))
    return dict(scope='Post-hoc descriptive wording review; position 16 was selected before these evaluations. Not a new metric or subgroup accuracy.',
                audited_result_sha256=digest(audited_result), plan_sha256=digest(plan_path), runs=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('plan', 'audited-result', 'durable-root', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    result = collect(args.plan, args.audited_result, args.durable_root)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
