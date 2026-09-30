"""Count prespecified biliary wording in audited intervention predictions."""
import argparse
from collections import Counter
import json
from pathlib import Path

from scripts.evaluation.collect_context_factorial import read, digest, require
from scripts.evaluation.collect_stronger_chole_gate import validate_tasks
from scripts.evaluation.review_early_imaging_predictions import audited_prediction


def collect(plan_path, audited_result, durable_root):
    plan, audited = read(plan_path), read(audited_result)
    validate_tasks(plan['tasks'])
    require(audited['plan_sha256'] == digest(plan_path), 'Result belongs to another plan')
    rows = []
    for task in plan['tasks']:
        root = durable_root / 'evaluations' / task['name']
        reference = next(r for r in audited['conditions'][task['cohort'] + '_' + task['condition']]
                         if r['seed'] == task['seed'])
        require(digest(root / 'audit.json') == reference['audit_sha256'], 'Audit changed')
        require(digest(root / 'archive-index.json') == reference['archive_index_sha256'], 'Archive index changed')
        audit, index = read(root / 'audit.json'), read(root / 'archive-index.json')
        labels, statuses, correct_labels = Counter(), Counter(), Counter()
        for position in range(400):
            result = audited_prediction(root, audit, index, position)
            diagnosis = result['score'].get('diagnosis') or ''
            require(isinstance(diagnosis, str), 'Unexpected diagnosis representation')
            if any(term in diagnosis.lower() for term in ('biliary colic', 'symptomatic cholelithiasis')):
                labels[result['expected_label']] += 1
                statuses[result['status']] += 1
                if result['score']['correct']:
                    correct_labels[result['expected_label']] += 1
        rows.append(dict(cohort=task['cohort'], condition=task['condition'], seed=task['seed'],
                         mentions=sum(labels.values()), true_labels_of_mentions=dict(labels),
                         statuses_of_mentions=dict(statuses), scored_correct_mentions_by_true_label=dict(correct_labels)))
    return dict(scope='Prespecified case-insensitive primary-diagnosis substring counts; not clinical adjudication or an additional accuracy metric.',
                definition=['biliary colic', 'symptomatic cholelithiasis'],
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
