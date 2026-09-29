"""Summarize an audited training prefix without reading holdout outcomes."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def summarize(root, cases):
    root = Path(root)
    audit_bytes = (root / 'audit.json').read_bytes()
    audit = json.loads(audit_bytes)
    if cases <= 0 or audit['verified_training_cases'] < cases:
        raise ValueError('Requested prefix is not fully audited')
    hashes = {'manifest.json': audit['manifest_sha256'], **audit['artifact_sha256']}
    used = {}

    def checked(relative):
        path = root / relative
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError('Artifact leaves run directory')
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if hashes.get(relative) != digest:
            raise ValueError(f'Artifact absent from audit or changed: {relative}')
        used[relative] = digest
        return data

    manifest = json.loads(checked('manifest.json'))
    rows = []
    for position in range(cases):
        prefix = f'steps/{position:04d}'
        step = json.loads(checked(f'{prefix}/step.json'))
        if step['position'] != position or step['training_cases'] != position + 1:
            raise ValueError('Training order differs')
        row = dict(position=position, update_status=step['update_status'],
                   elapsed_seconds=step['elapsed_seconds'])
        for phase in ('solve', 'reflection'):
            result = json.loads(checked(f'{prefix}/{phase}/result.json'))
            events = [json.loads(line) for line in checked(f'{prefix}/{phase}/events.jsonl').splitlines()]
            calls = [e['data']['usage'] for e in events if e['type'] == 'assistant/message']
            # Missing usage must not silently become zero cost.
            if any(not {'inputTokens', 'outputTokens'} <= u.keys() for u in calls):
                raise ValueError('Incomplete call usage')
            outputs = [u['outputTokens'] for u in calls]
            cap = manifest['reflection_settings' if phase == 'reflection' else 'settings']['max_tokens']
            row[phase] = dict(status=result['status'], finish_reason=result.get('finish_reason'),
                error_type=result.get('error_type'),
                elapsed_seconds=result['elapsed_seconds'], calls=len(calls),
                input_tokens=sum(u['inputTokens'] for u in calls), output_tokens=sum(outputs),
                max_call_output=max(outputs, default=0), calls_above_4096=sum(v > 4096 for v in outputs),
                calls_at_configured_cap=sum(v == cap for v in outputs),
                last_call_output=outputs[-1] if outputs else None)
        rows.append(row)
    phases = {}
    for phase in ('solve', 'reflection'):
        phases[phase] = {key: sum(r[phase][key] for r in rows) for key in
                        ('elapsed_seconds', 'calls', 'input_tokens', 'output_tokens',
                         'calls_above_4096', 'calls_at_configured_cap')}
        phases[phase]['max_call_output'] = max(r[phase]['max_call_output'] for r in rows)
        phases[phase]['statuses'] = dict(Counter(r[phase]['status'] for r in rows))
        phases[phase]['finish_reasons'] = dict(Counter(str(r[phase]['finish_reason']) for r in rows))
        phases[phase]['error_types'] = dict(Counter(r[phase]['error_type'] for r in rows
                                                    if r[phase]['error_type']))
    return dict(training_cases=cases, feedback=manifest['feedback'],
        reflection_settings=manifest['reflection_settings'], updates=dict(Counter(r['update_status'] for r in rows)),
        cumulative_case_seconds=sum(r['elapsed_seconds'] for r in rows), phases=phases, cases=rows,
        audit_sha256=hashlib.sha256(audit_bytes).hexdigest(), verified_artifact_sha256=used,
        notes=['Prefix of an audited run; rejected and unchanged updates remain distinct.',
               'Cumulative case and agent times are not GPU allocation wall time.',
               'A call reaching its configured cap is a usage observation, not by itself a failure classification.',
               'Input tokens include repeated context; output includes recorded reasoning tokens.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--cases', type=int, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.run, args.cases)
    with args.output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
