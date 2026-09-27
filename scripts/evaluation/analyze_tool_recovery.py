"""Describe tool-name recovery in four audited checkpoint pairs."""
import argparse
import hashlib
import json
from pathlib import Path

CLINICAL_OPERATIONS = {'physical_examination', 'laboratory_tests', 'imaging'}
PREFIX = 'mcp__clinical__'


def recovery_row(events, prediction):
    """Count corrected-name attempts after a recorded unknown-tool result."""
    calls, unknown, corrected, recognized, loaded = {}, set(), set(), set(), []
    for event in events:
        data = event.get('data', {})
        if event['type'] == 'tool/call':
            calls[data['callId']] = data
            name = data['name']
            if name.startswith(PREFIX) and name.removeprefix(PREFIX) in unknown:
                corrected.add(name.removeprefix(PREFIX))
        elif event['type'] == 'tool/result':
            message = data.get('message', {})
            call = calls.get(message.get('source', {}).get('callId'), {})
            name = call.get('name', '')
            if data.get('error', {}).get('code') == 'UNKNOWN_TOOL' and name in CLINICAL_OPERATIONS:
                unknown.add(name)
            if name.startswith(PREFIX) and not data.get('error'):
                recognized.add(name.removeprefix(PREFIX))
            if name == 'skill' and '<skill_content ' in json.dumps(message.get('content', [])):
                arguments = call.get('arguments', {})
                if isinstance(arguments, str):
                    arguments = json.loads(arguments)
                loaded.append(arguments.get('name'))
    return dict(position=prediction['position'], label=prediction['expected_label'],
                correct=prediction['score']['correct'], prediction=prediction['score']['predicted_label'],
                status=prediction['status'], unknown=sorted(unknown), corrected=sorted(corrected),
                recognized=sorted(recognized), loaded=loaded)


def summarize(rows):
    return dict(
        cases=len(rows), correct=sum(row['correct'] for row in rows),
        unknown_clinical_name=sum(bool(row['unknown']) for row in rows),
        unknown_lab_name=sum('laboratory_tests' in row['unknown'] for row in rows),
        lab_corrected_after_unknown=sum('laboratory_tests' in row['corrected'] for row in rows),
        unknown_lab_without_corrected_name=sum(
            'laboratory_tests' in row['unknown'] and 'laboratory_tests' not in row['corrected']
            for row in rows),
        recognized_lab_result=sum('laboratory_tests' in row['recognized'] for row in rows),
    )


def collect(runs_root, plan):
    expected = {(cutoff, seed) for cutoff in (50, 100, 150, 250) for seed in (0, 1)}
    assert len(plan['tasks']) == 8 and {(t['cutoff'], t['seed']) for t in plan['tasks']} == expected
    output = {'scope': 'Post-hoc descriptive tool-name recovery analysis; not a causal intervention.',
              'runs': [], 'paired_pancreatitis_candidates': []}
    all_rows = {}
    for task in sorted(plan['tasks'], key=lambda t: (t['cutoff'], t['seed'])):
        root = runs_root / task['alias']
        audit = json.loads((root / 'audit.json').read_text())
        manifest_bytes = (root / 'manifest.json').read_bytes()
        manifest = json.loads(manifest_bytes)
        assert hashlib.sha256(manifest_bytes).hexdigest() == audit['manifest_sha256']
        assert manifest['skill_manifest']['tree_sha256'] == task['tree_sha256']
        assert manifest['serving']['engine_seed'] == task['seed']
        assert audit['verified_cases'] == 400
        rows = []
        for position in range(400):
            data = {}
            for name in ('events.jsonl', 'prediction.json'):
                relative = f'cases/{position:04d}/{name}'
                data[name] = (root / relative).read_bytes()
                assert hashlib.sha256(data[name]).hexdigest() == audit['artifact_sha256'][relative]
            prediction = json.loads(data['prediction.json'])
            assert prediction['position'] == position
            events = (json.loads(line) for line in data['events.jsonl'].splitlines())
            rows.append(recovery_row(events, prediction))
        output['runs'].append(dict(cutoff=task['cutoff'], seed=task['seed'], all=summarize(rows),
                                   pancreatitis=summarize([r for r in rows if r['label'] == 'pancreatitis'])))
        all_rows[task['cutoff'], task['seed']] = rows
    for seed in (0, 1):
        for before, after in zip(all_rows[50, seed], all_rows[100, seed]):
            assert (before['position'], before['label']) == (after['position'], after['label'])
            if (before['label'] == 'pancreatitis' and before['correct'] and not after['correct']
                    and 'laboratory_tests' in after['unknown'] and 'laboratory_tests' not in after['corrected']):
                output['paired_pancreatitis_candidates'].append(
                    dict(seed=seed, position=after['position'], before=before, after=after))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs-root', required=True, type=Path)
    parser.add_argument('--evaluation-plan', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = collect(args.runs_root, json.loads(args.evaluation_plan.read_text()))
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    for row in result['runs']:
        print(json.dumps(row))
    print('paired_candidates', len(result['paired_pancreatitis_candidates']))


if __name__ == '__main__':
    main()
