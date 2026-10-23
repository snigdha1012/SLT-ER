"""Audit complete archive coverage, all fractions, and train/frozen separation."""
import argparse
import json
from pathlib import Path
import sys

from .core import FRACTIONS, consensus, digest, make_prefix, validate_answer
from .reporting import condition_summary, in_group
from .runner import write


def peak_concurrency(intervals):
    events = [(start, 1) for start, end in intervals] + [(end, -1) for start, end in intervals]
    current = peak = 0
    for _, change in sorted(events):
        current += change
        peak = max(peak, current)
    return peak


def audit(output):
    root = Path(output)
    manifest = json.loads((root / 'manifest.json').read_text())
    complete = json.loads((root / 'complete.json').read_text())
    errors = []
    args = manifest['arguments']
    sys.path.insert(0, str(Path(args['clinical_repo']) / 'src'))
    from clinical_skill_loop.data.archive import CDMArchive, sha256_file
    if sha256_file(Path(args['archive'])) != manifest['archive_sha256']:
        errors.append('Dataset archive changed')
    archive_index = CDMArchive(Path(args['archive'])).index()
    labels = {c.admission_id: c.pathology for c in archive_index}
    plan = manifest['plan']
    if manifest['scope'] == 'entire-dataset' and {c['admission_id'] for c in plan} != set(labels):
        errors.append('Plan does not cover the entire dataset')
    if len({c['admission_id'] for c in plan}) != len(plan):
        errors.append('Duplicate admissions')
    split = json.loads(Path(args['split']).read_text())
    train_ids = {str(c['admission_id']) for c in split['train']}
    holdout_ids = {str(c['admission_id']) for c in split['holdout']}
    skills, records, prior_training_end = [], [], 0
    journal = root / 'execution-segments.json'
    segments = json.loads(journal.read_text()) if journal.exists() else [dict(
        id='sequential-original', arguments=manifest['arguments'])]
    limits = {s['id']: s['arguments'].get('max_inflight', 1) for s in segments}
    case_limits = {s['id']: s['arguments'].get('case_workers', 1) for s in segments}
    case_intervals = {s['id']: [] for s in segments}
    source_failures, listener_failures = 0, 0
    frozen = None
    for item in plan:
        case = root / 'cases' / item['case']
        record = json.loads((case / 'record.json').read_text())
        records.append(record)
        if any(record[k] != item[k] for k in item) or labels.get(item['admission_id']) != item['gold']:
            errors.append(f'{item["case"]}: case identity/label mismatch')
        expected_partition = ('train' if item['admission_id'] in train_ids else
                              'holdout' if item['admission_id'] in holdout_ids else 'remaining')
        if record['partition'] != expected_partition:
            errors.append(f'{item["case"]}: partition mismatch')
        before = json.loads((case / 'skills-before.json').read_text())
        after = json.loads((case / 'skills-after.json').read_text())
        if before != skills or record['skill_hash_before'] != digest(before):
            errors.append(f'{item["case"]}: skill lineage mismatch')
        leader = json.loads((case / 'main-agent/result.json').read_text())
        trajectory = json.loads((case / 'trajectory.json').read_text())
        if trajectory['rounds'] != leader['rounds'] or leader['skill_hash'] != digest(before):
            errors.append(f'{item["case"]}: main-agent trajectory or skills mismatch')
        if leader['started_unix'] < prior_training_end:
            errors.append(f'{item["case"]}: case began before the prior training update finished')
        if leader['status'] == 'completed':
            try:
                validate_answer(leader['answer'], leader['evidence'])
            except (ValueError, TypeError, KeyError) as exc:
                errors.append(f'{item["case"]}: main-agent answer invalid: {exc}')
        else:
            source_failures += 1
        listeners = []
        prior_end = leader['ended_unix']
        listener_intervals = []
        for i, fraction in enumerate(FRACTIONS):
            folder = case / f'listener-{int(100 * fraction)}'
            result = json.loads((folder / 'result.json').read_text())
            listeners.append(result)
            if result['skill_hash'] != digest(before):
                errors.append(f'{item["case"]}/{fraction}: listener skills changed')
            if result['status'] == 'source_failed':
                if len(trajectory['rounds']) >= 4:
                    errors.append(f'{item["case"]}/{fraction}: incorrect source-failure marker')
            else:
                prefix = json.loads((folder / 'prefix.json').read_text())
                if prefix != make_prefix(trajectory, fraction):
                    errors.append(f'{item["case"]}/{fraction}: future evidence or wrong prefix')
                messages = json.loads((folder / 'messages.json').read_text())
                if json.loads(messages[1]['content']) != dict(evidence=prefix['evidence'], intermediate=prefix['intermediate']):
                    errors.append(f'{item["case"]}/{fraction}: initial context mismatch')
                if result['evidence'][:len(prefix['evidence'])] != prefix['evidence']:
                    errors.append(f'{item["case"]}/{fraction}: prefix evidence mutated')
                if result['started_unix'] < leader['ended_unix']:
                    errors.append(f'{item["case"]}/{fraction}: listener began before main agent ended')
                listener_intervals.append((result['started_unix'], result['ended_unix']))
                prior_end = result['ended_unix']
                if result['status'] == 'completed':
                    try:
                        validate_answer(result['answer'], result['evidence'])
                    except (ValueError, TypeError, KeyError) as exc:
                        errors.append(f'{item["case"]}/{fraction}: {exc}')
            if result['status'] != 'completed':
                listener_failures += 1  # Model failures count in metrics, not as artifact corruption.
            if record['listeners'][i].get('answer') != result.get('answer') or record['listeners'][i]['status'] != result['status']:
                errors.append(f'{item["case"]}/{fraction}: reported answer differs from saved answer')
        policy = record.get('execution', dict(listener_workers=1, case_workers=1, max_inflight=1))
        if peak_concurrency(listener_intervals) > policy['listener_workers']:
            errors.append(f'{item["case"]}: listener concurrency exceeded recorded limit')
        if record.get('update_started_unix', float('inf')) < max((end for _, end in listener_intervals), default=0):
            errors.append(f'{item["case"]}: update began before listeners finished')
        c = consensus(listeners)
        if c != record['consensus'] or c != json.loads((case / 'consensus.json').read_text()):
            errors.append(f'{item["case"]}: consensus mismatch')
        update = json.loads((case / 'update.json').read_text())
        if record['partition'] == 'train':
            if policy['case_workers'] != 1:
                errors.append(f'{item["case"]}: training case concurrency changed learning order')
            prior_training_end = record['completed_unix']
            if frozen is not None:
                errors.append(f'{item["case"]}: training resumed after freezing')
            if update['status'] == 'published':
                allowed = {f'L{i}:{e["evidence_id"]}' for i, r in enumerate(listeners)
                    if r['status'] == 'completed' and r['answer']['disease_class'] == c['disease_class']
                    for e in r['answer']['supporting_evidence']}
                if not set(update['rule']['evidence_ids']) <= allowed:
                    errors.append(f'{item["case"]}: skill cites nonwinning evidence')
                if after != (before + [update['rule']])[-manifest['max_skills']:]:
                    errors.append(f'{item["case"]}: skill revision mismatch')
            elif after != before:
                errors.append(f'{item["case"]}: unpublished skill change')
        else:
            segment_id = record.get('execution_segment', 'sequential-original')
            if segment_id not in case_intervals:
                errors.append(f'{item["case"]}: unknown execution segment')
            else:
                case_intervals[segment_id].append((leader['started_unix'], record['completed_unix']))
            if frozen is None:
                frozen = before
            if before != frozen or after != frozen or update['status'] != 'disabled':
                errors.append(f'{item["case"]}: frozen evaluation updated skills')
        if record['skill_hash_after'] != digest(after):
            errors.append(f'{item["case"]}: final skill hash mismatch')
        skills = after
    if complete['processed_cases'] != len(plan) or complete['final_skill_hash'] != digest(skills):
        errors.append('Completion marker disagrees with artifacts')
    summary = json.loads((root / 'fraction-summary.json').read_text())
    for i, fraction in enumerate((25, 50, 75)):
        for group in summary['fractions'][str(fraction)]:
            expected = condition_summary([r for r in records if in_group(r, group)], i)
            if summary['fractions'][str(fraction)][group] != expected:
                errors.append(f'{fraction}/{group}: fraction report mismatch')
    request_count, interrupted, transport_errors = 0, 0, 0
    request_intervals = {s['id']: [] for s in segments}
    for folder in sorted((root / 'requests').iterdir()):
        if not folder.is_dir():
            continue
        request_count += 1
        if (folder / 'interrupted.json').exists():
            interrupted += 1
            continue
        timing = json.loads((folder / 'timing.json').read_text())
        execution_path = folder / 'execution.json'
        execution = json.loads(execution_path.read_text()) if execution_path.exists() else dict(
            segment_id='sequential-original', max_inflight=1)
        segment_id = execution['segment_id']
        if segment_id not in limits or execution['max_inflight'] != limits.get(segment_id):
            errors.append(f'{folder.name}: unknown or mismatched request execution policy')
        else:
            request_intervals[segment_id].append((timing['start'], timing['end']))
        request = json.loads((folder / 'request.json').read_text())
        if request['model'] != manifest['model']:
            errors.append(f'{folder.name}: model changed')
        if not (folder / 'response.json').exists():
            if (folder / 'error.json').exists():
                transport_errors += 1
            else:
                errors.append(f'{folder.name}: missing response and error record')
    peaks = {s: peak_concurrency(intervals) for s, intervals in request_intervals.items()}
    case_peaks = {s: peak_concurrency(intervals) for s, intervals in case_intervals.items()}
    for segment_id, peak in peaks.items():
        if peak > limits[segment_id]:
            errors.append(f'{segment_id}: HTTP concurrency exceeded recorded bound')
        if case_peaks[segment_id] > case_limits[segment_id]:
            errors.append(f'{segment_id}: frozen case concurrency exceeded recorded bound')
    result = dict(passed=not errors, scope=manifest['scope'], archive_cases=len(archive_index),
        covered_cases=len(records), scheduled_listeners=3 * len(records), source_failures=source_failures,
        listener_failures=listener_failures, requests=request_count, interrupted_requests=interrupted,
        transport_errors=transport_errors, request_peak_by_segment=peaks,
        frozen_case_peak_by_segment=case_peaks, errors=errors)
    write(root / 'audit.json', result)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('run', type=Path)
    result = audit(p.parse_args().run)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['passed'] else 1)
