"""Separate, denominator-preserving reports for each trajectory fraction."""
import csv
from collections import Counter
import json
from pathlib import Path
from .core import LABELS
from .runner import write

GROUPS = ('all', 'train', 'frozen_evaluation', 'holdout', 'remaining')


def in_group(record, group):
    return (group == 'all' or record['partition'] == group or
            group == 'frozen_evaluation' and record['partition'] != 'train')


def condition_summary(records, index):
    not_run = sum(r['listeners'][index]['status'] == 'not_run' for r in records)
    records = [r for r in records if r['listeners'][index]['status'] != 'not_run']
    rows = [r['listeners'][index] for r in records]
    n = len(records)
    valid = sum(r['status'] == 'completed' for r in rows)
    correct = sum(row['status'] == 'completed' and row.get('answer', {}).get('disease_class') == record['gold']
                  for row, record in zip(rows, records))
    source_pairs = [(row, r) for row, r in zip(rows, records)
                    if row['status'] == 'completed' and r['source_label'] in LABELS]
    matches = sum(row['answer']['disease_class'] == r['source_label'] for row, r in source_pairs)
    confusion = {label: {prediction: 0 for prediction in (*LABELS, 'invalid')} for label in LABELS}
    for row, record in zip(rows, records):
        prediction = row.get('answer', {}).get('disease_class') if row['status'] == 'completed' else None
        confusion[record['gold']][prediction if prediction in LABELS else 'invalid'] += 1
    by_class = {}
    for label in LABELS:
        total = sum(confusion[label].values())
        hits = confusion[label][label]
        by_class[label] = dict(cases=total, correct=hits, accuracy=hits / total if total else None)
    result = dict(cases=n, valid=valid, failures=n - valid, correct=correct,
        accuracy=correct / n if n else None,
        source_agreement_pairs=len(source_pairs), source_agreement_count=matches,
        source_agreement=matches / len(source_pairs) if source_pairs else None,
        by_class=by_class, confusion_matrix=confusion)
    if not_run:
        result['not_run'] = not_run
    return result


def main_agent_summary(records):
    adapted = [{**r, 'listeners': [dict(status=r['source_status'], answer=dict(disease_class=r['source_label']))]}
               for r in records]
    result = condition_summary(adapted, 0)
    for key in ('source_agreement_pairs', 'source_agreement_count', 'source_agreement'):
        result.pop(key)
    return result


def fraction_report(records, output, expected_cases=None, complete=False):
    output = Path(output)
    expected_cases = len(records) if expected_cases is None else expected_cases
    grouped = {group: [r for r in records if in_group(r, group)] for group in GROUPS}
    results = {str(fraction): {group: condition_summary(rows, i) for group, rows in grouped.items()}
               for i, fraction in enumerate((25, 50, 75))}
    prefixes = [round(records[0]['listeners'][i].get('requested_fraction', f / 100) * 100)
                for i, f in enumerate((25, 50, 75))] if records else [25, 50, 75]
    summary = dict(listener_prefix_percentages=prefixes, listener_slots=[25, 50, 75], status='complete' if complete else 'running', expected_cases=expected_cases,
        processed_cases=len(records), fractions=results,
        main_agent={group: main_agent_summary(rows) for group, rows in grouped.items()},
        execution_segments=dict(Counter(r.get('execution_segment', 'sequential-original') for r in records)),
        source_correct=sum(r['source_label'] == r['gold'] for r in records),
        source_failures=sum(r['source_status'] != 'completed' for r in records),
        consensus_correct=sum(r['consensus']['disease_class'] == r['gold'] for r in records),
        consensus_cases=sum(r['consensus'].get('status') != 'not_run' for r in records),
        consensus_abstentions=sum(r['consensus'].get('status') != 'not_run' and
            r['consensus']['disease_class'] is None for r in records),
        published_updates=sum(r['skill_update']['status'] == 'published' for r in records),
        skipped_window_updates=sum(r['skill_update']['status'] == 'skipped' and
            'window' in r['skill_update'] for r in records),
        gold_supervised_updates=sum(r['skill_update']['status'] == 'published' and
            all(rule.get('supervision') == 'gold-supervised' for rule in
                r['skill_update'].get('rules', [r['skill_update'].get('rule', {})])) for r in records),
        published_skill_rules=sum(len(r['skill_update'].get('rules', [r['skill_update'].get('rule')]))
            for r in records if r['skill_update']['status'] == 'published'),
        incorrect_consensus_updates=sum(r['skill_update']['status'] == 'published' and
            'window' not in r['skill_update'] and
            r['consensus']['disease_class'] != r['gold'] for r in records))
    write(output / 'fraction-summary.json', summary)
    table = ['| Split | Prefix | Cases | Valid answers | Correct | Accuracy | Agreement with main agent |',
             '|---|---|---:|---:|---:|---:|---:|']
    def percent(value):
        return f'{value:.2%}' if value is not None else 'N/A'
    for group in GROUPS:
        for i, fraction in enumerate((25, 50, 75)):
            s = results[str(fraction)][group]
            label = f'Listener {i+1} ({prefixes[i]}%)'
            table.append(f"| {group} | {label} | {s['cases']} | {s['valid']} | {s['correct']} | "
                         f"{percent(s['accuracy'])} | {percent(s['source_agreement'])} |")
    (output / 'fraction-results.md').write_text(
        f"Status: {summary['status']}; processed {len(records)}/{expected_cases} cases.\n\n" +
        '\n'.join(table) + '\n\nFailures count as incorrect. Agreement uses pairs with valid listener '
        'and main-agent classes. Unscheduled listeners are excluded from denominators and shown as N/A. '
        'Frozen evaluation uses skills learned from the training split only. '
        'Legacy fraction-25/50/75 paths and summary keys identify listener slots 1/2/3; '
        'listener_prefix_percentages records the actual evidence prefix for each slot.\n\n' +
        '| Split | Main-agent cases | Correct | Accuracy |\n|---|---:|---:|---:|\n' +
        '\n'.join(f"| {group} | {s['cases']} | {s['correct']} | {percent(s['accuracy'])} |"
                  for group, s in summary['main_agent'].items()) + '\n')
    for i, fraction in enumerate((25, 50, 75)):
        folder = output / f'fraction-{fraction}'
        write(folder / 'summary.json', results[str(fraction)])
        with (folder / 'predictions.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=['case', 'partition', 'gold', 'main_agent', 'status',
                'predicted', 'correct', 'source_rounds', 'prefix_rounds', 'actual_fraction', 'artifact', 'execution_segment'])
            writer.writeheader()
            for r in records:
                listener = r['listeners'][i]
                predicted = listener.get('answer', {}).get('disease_class')
                writer.writerow(dict(case=r['case'], partition=r['partition'], gold=r['gold'], main_agent=r['source_label'],
                    status=listener['status'], predicted=predicted,
                    correct='' if listener['status'] == 'not_run' else listener['status'] == 'completed' and predicted == r['gold'],
                    source_rounds=listener.get('source_rounds'), prefix_rounds=listener.get('prefix_rounds'),
                    actual_fraction=listener.get('actual_fraction'), artifact=listener['artifact'],
                    execution_segment=r.get('execution_segment', 'sequential-original')))
        with (folder / 'evidence.jsonl').open('w') as stream, (folder / 'correct-evidence.jsonl').open('w') as correct_stream:
            for r in records:
                listener = r['listeners'][i]
                if listener['status'] != 'completed':
                    continue
                item = dict(case=r['case'], partition=r['partition'], gold=r['gold'],
                    answer=listener['answer'], artifact=listener['artifact'])
                line = json.dumps(item, ensure_ascii=False) + '\n'
                stream.write(line)
                if item['answer']['disease_class'] == r['gold']:
                    correct_stream.write(line)
    return summary
