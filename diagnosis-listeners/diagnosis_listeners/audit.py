"""Recompute runtime invariants from saved requests, citations, and skill snapshots."""
import argparse
import json
from pathlib import Path

from .core import FRACTIONS, consensus, digest, make_prefix, validate_answer
from .runner import write


def audit(root):
    root = Path(root)
    manifest = json.loads((root / 'manifest.json').read_text())
    records = json.loads((root / 'records.json').read_text())
    errors = []
    if not (root / 'complete.json').exists():
        errors.append('Run has no completion marker')
    if [r['case'] for r in records] != manifest['arguments']['case_id']:
        errors.append('Completed cases do not match requested cases')
    requests = []
    for folder in sorted((root / 'requests').iterdir()):
        timing = json.loads((folder / 'timing.json').read_text())
        requests.append((folder, timing))
        request = json.loads((folder / 'request.json').read_text())
        if request['model'] != manifest['model']:
            errors.append(f'{folder.name}: model mismatch')
        if not (folder / 'response.json').exists() and not (folder / 'interrupted.json').exists():
            errors.append(f'{folder.name}: missing completed response')
    # Interrupted requests have no measured end or HTTP response. Their filesystem
    # mtime is only an estimate of start; do not present it as transport timing.
    completed_requests = [(p, t) for p, t in requests if not (p / 'interrupted.json').exists()]
    for (_, left), (folder, right) in zip(completed_requests, completed_requests[1:]):
        if left['end'] > right['start']:
            errors.append(f'{folder.name}: overlapping requests')
    previous_after = []
    for record in records:
        case_id = record['case']
        case = root / 'cases' / case_id
        trajectory = json.loads((root / 'trajectories' / f'{case_id}.json').read_text())
        if manifest['arguments']['generate_sources'] and len(trajectory['rounds']) < 4:
            errors.append(f'{case_id}: source has fewer than four observation rounds')
        before = json.loads((case / 'skills-before.json').read_text())
        after = json.loads((case / 'skills-after.json').read_text())
        if before != previous_after:
            errors.append(f'{case_id}: skills did not carry forward from previous case')
        previous_after = after
        if manifest['arguments']['generate_sources']:
            leader = json.loads((root / 'sources' / case_id / 'result.json').read_text())
            if leader['skill_hash'] != digest(before):
                errors.append(f'{case_id}: source used different skills from its listeners')
        listeners = []
        for fraction in FRACTIONS:
            folder = case / f'listener-{int(fraction * 100)}'
            prefix = json.loads((folder / 'prefix.json').read_text())
            expected_prefix = make_prefix(trajectory, fraction,
                manifest['arguments']['include_intermediate_reasoning'])
            if prefix != expected_prefix:
                errors.append(f'{case_id}/{fraction}: prefix mismatch')
            listener = json.loads((folder / 'result.json').read_text())
            listeners.append(listener)
            if listener['status'] != 'completed':
                errors.append(f'{case_id}/{fraction}: listener failed')
            else:
                try:
                    validate_answer(listener['answer'], listener['evidence'])
                except (ValueError, TypeError, KeyError) as exc:
                    errors.append(f'{case_id}/{fraction}: {exc}')
            if listener['skill_hash'] != digest(before):
                errors.append(f'{case_id}/{fraction}: skills not frozen')
            if listener['evidence'][:len(prefix['evidence'])] != prefix['evidence']:
                errors.append(f'{case_id}/{fraction}: initial evidence altered')
            messages = json.loads((folder / 'messages.json').read_text())
            if json.loads(messages[1]['content']) != dict(evidence=prefix['evidence'], intermediate=prefix['intermediate']):
                errors.append(f'{case_id}/{fraction}: initial context mismatch')
        for left, right in zip(listeners, listeners[1:]):
            if left['ended_unix'] > right['started_unix']:
                errors.append(f'{case_id}: overlapping listeners')
        expected = record['gold'] if manifest['feedback_mode'] == 'gold-verified' else None
        recomputed = consensus(listeners, expected)
        if recomputed != json.loads((case / 'consensus.json').read_text()):
            errors.append(f'{case_id}: consensus mismatch')
        if record['evaluation']['consensus_correct'] != (recomputed['disease_class'] == record['gold']):
            errors.append(f'{case_id}: evaluation mismatch')
        update = json.loads((case / 'update.json').read_text()) if (case / 'update.json').exists() else {'status': 'disabled'}
        if update['status'] == 'published':
            allowed = set()
            for i, listener in enumerate(listeners):
                if manifest['feedback_mode'] == 'gold-supervised':
                    allowed.update(f'L{i}:{e["id"]}' for e in listener.get('evidence', []))
                elif listener['status'] == 'completed' and listener['answer']['disease_class'] == recomputed['disease_class']:
                    allowed.update(f'L{i}:{e["evidence_id"]}' for e in listener['answer']['supporting_evidence'])
            if manifest['feedback_mode'] == 'gold-supervised':
                feedback = json.loads((case / 'feedback.json').read_text())
                if (feedback.get('gold_label') != record['gold'] or
                        update['rule']['disease_class'] != record['gold'] or
                        update['rule']['supervision'] != 'gold-supervised'):
                    errors.append(f'{case_id}: gold-supervised update label mismatch')
            if not set(update['rule']['evidence_ids']) <= allowed:
                errors.append(f'{case_id}: skill cites nonwinning evidence')
            if after != before + [update['rule']]:
                errors.append(f'{case_id}: skill publication mismatch')
        elif after != before:
            errors.append(f'{case_id}: unpublished skill mutation')
    result = dict(passed=not errors, cases=len(records), listeners=3 * len(records),
                  requests=len(requests),
                  completed_request_intervals_checked=len(completed_requests),
                  interrupted_request_intervals_unverified=len(requests) - len(completed_requests),
                  interrupted_requests=sum((p / 'interrupted.json').exists() for p, _ in requests), errors=errors)
    write(root / 'audit.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    result = audit(parser.parse_args().run)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['passed'] else 1)
