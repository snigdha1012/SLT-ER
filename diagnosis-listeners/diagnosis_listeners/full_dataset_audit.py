"""Audit complete archive coverage, all fractions, and train/frozen separation."""
import argparse
import json
from pathlib import Path
import sys

from .core import FRACTIONS, consensus, digest, make_prefix, validate_answer
from .reporting import condition_summary, in_group, main_agent_summary
from .runner import write
from .skill_snapshots import load_snapshot


def peak_concurrency(intervals):
    events = [(start, 1) for start, end in intervals] + [(end, -1) for start, end in intervals]
    current = peak = 0
    for _, change in sorted(events):
        current += change
        peak = max(peak, current)
    return peak


def check_context_budget(folder, request):
    budget = json.loads((folder / 'context-budget.json').read_text())
    if (budget['output_tokens'] != request['max_tokens'] or
            budget['output_tokens'] > budget['requested_output_tokens'] or
            budget['safety_margin'] < 64 or
            budget['input_tokens'] + budget['output_tokens'] + budget['safety_margin'] > budget['context_limit']):
        raise ValueError('Request exceeds recorded token budget')


def audit(output):
    root = Path(output)
    manifest = json.loads((root / 'manifest.json').read_text())
    complete = json.loads((root / 'complete.json').read_text())
    errors = []
    args = manifest['arguments']
    teacher_updates = manifest.get('protocol') in {'windowed-teacher-update-v2', 'windowed-teacher-rule-store-v3'}
    if teacher_updates and set(manifest.get('roles', {})) != {'speaker', 'listener', 'teacher'}:
        errors.append('Teacher-update protocol requires exactly speaker, listener, and teacher roles')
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
    if args.get('case_scope') == 'split' or manifest['scope'] == 'saved-split':
        membership = split['train'] if args.get('training_only') else split['holdout'] if args.get('frozen_from') else split['train'] + split['holdout']
        expected_order = [str(c['admission_id']) for c in membership]
        if args.get('limit') is not None:
            expected_order = expected_order[:args['limit']]
        if [c['admission_id'] for c in plan] != expected_order:
            errors.append('Plan differs from the saved train/holdout membership or order')
    train_ids = {str(c['admission_id']) for c in split['train']}
    holdout_ids = {str(c['admission_id']) for c in split['holdout']}
    skills, records, prior_training_end = [], [], 0
    if args.get('frozen_from'):
        from .frozen_checkpoint import load_frozen_checkpoint
        skills, provenance = load_frozen_checkpoint(args['frozen_from'],
            manifest['split_sha256'], manifest['archive_sha256'], args)
        if provenance != manifest.get('frozen_source'):
            errors.append('Frozen training-source provenance changed')
    journal = root / 'execution-segments.json'
    segments = json.loads(journal.read_text()) if journal.exists() else [dict(
        id='sequential-original', arguments=manifest['arguments'])]
    limits = {s['id']: s['arguments'].get('max_inflight', 1) for s in segments}
    case_limits = {s['id']: s['arguments'].get('case_workers', 1) for s in segments}
    case_intervals = {s['id']: [] for s in segments}
    source_failures, listener_failures, scheduled_listeners = 0, 0, 0
    window_size = manifest.get('window_size', 0)
    training = [c for c in plan if c['partition'] == 'train']
    boundaries = {items[-1]['case']: (i // window_size, items) for i in range(0, len(training), window_size)
                  if (items := training[i:i + window_size])} if window_size else {}
    training_intervals = {s['id']: [] for s in segments}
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
        snapshot_files = args.get('skill_snapshots', True)
        before = load_snapshot(case, 'before', root, record['skill_hash_before'], snapshot_files)
        after = load_snapshot(case, 'after', root, record['skill_hash_after'], snapshot_files)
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
        for i, slot in enumerate((25, 50, 75)):
            fraction = manifest.get('fractions', [25, 50, 75])[i] / 100
            folder = case / f'listener-{slot}'
            result = json.loads((folder / 'result.json').read_text())
            listeners.append(result)
            if result.get('requested_fraction') != fraction:
                errors.append(f'{item["case"]}/listener-{i+1}: wrong requested prefix')
            if 'seed' in args and result.get('seed') != args['seed'] + int(item['case']) * 1000 + i * 100:
                errors.append(f'{item["case"]}/listener-{i+1}: wrong independent seed')
            should_run = item['partition'] == 'train' or manifest.get('evaluation_listeners', 'all') == 'all'
            scheduled_listeners += int(should_run)
            if result['skill_hash'] != digest(before):
                errors.append(f'{item["case"]}/{fraction}: listener skills changed')
            if result['status'] == 'not_run':
                if should_run or not result.get('reason'):
                    errors.append(f'{item["case"]}/{fraction}: incorrectly unscheduled listener')
                if (any(k in result for k in ('answer', 'evidence', 'rounds')) or
                        {p.name for p in folder.iterdir()} != {'result.json'}):
                    errors.append(f'{item["case"]}/{fraction}: unscheduled listener contains inference artifacts')
            elif result['status'] == 'source_failed':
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
            if not should_run and result['status'] != 'not_run':
                errors.append(f'{item["case"]}/{fraction}: listener ran during main-agent-only evaluation')
            if result['status'] not in {'completed', 'not_run'}:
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
            if not window_size and policy['case_workers'] != 1:
                errors.append(f'{item["case"]}: training case concurrency changed learning order')
            if not window_size or item['case'] in boundaries:
                prior_training_end = record['completed_unix']
            if frozen is not None:
                errors.append(f'{item["case"]}: training resumed after freezing')
            if window_size:
                segment_id = record.get('execution_segment', 'sequential-original')
                training_intervals[segment_id].append((leader['started_unix'], record['completed_unix']))
                if item['case'] in boundaries:
                    from .windows import audit_window
                    number, items = boundaries[item['case']]
                    try:
                        if teacher_updates:
                            saved = json.loads((root / 'windows' / f'{number:05d}' / 'result.json').read_text())
                            if manifest.get('protocol') == 'windowed-teacher-rule-store-v3' and saved.get('rule_store_policy') != manifest.get('rule_store_policy', 'balanced-evidence-mmr-v1'):
                                raise ValueError('Rule-store selection policy differs from manifest')
                            if saved.get('updater') != 'teacher' or 'student_proposal' in saved:
                                raise ValueError('Only the teacher may update skills in this protocol')
                        audit_window(root / 'windows' / f'{number:05d}', items, root, before,
                                     after, update, manifest['max_skills'], snapshot_files=snapshot_files)
                    except (ValueError, KeyError, TypeError, OSError) as exc:
                        errors.append(f'{item["case"]}: invalid training window: {exc}')
                elif update['status'] != 'deferred' or after != before:
                    errors.append(f'{item["case"]}: skills changed inside training window')
            elif update['status'] == 'published':
                if manifest.get('feedback') == 'gold-supervised':
                    allowed = {f'L{i}:{e["id"]}' for i, r in enumerate(listeners)
                               for e in r.get('evidence', [])}
                    feedback = json.loads((case / 'feedback.json').read_text())
                    if (feedback.get('gold_label') != item['gold'] or
                            update['rule']['disease_class'] != item['gold'] or
                            update['rule']['supervision'] != 'gold-supervised'):
                        errors.append(f'{item["case"]}: gold-supervised update label mismatch')
                else:
                    allowed = {f'L{i}:{e["evidence_id"]}' for i, r in enumerate(listeners)
                        if r['status'] == 'completed' and r['answer']['disease_class'] == c['disease_class']
                        for e in r['answer']['supporting_evidence']}
                if not set(update['rule']['evidence_ids']) <= allowed:
                    errors.append(f'{item["case"]}: skill cites unavailable or disallowed evidence')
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
    if manifest.get('protocol') == 'windowed-teacher-rule-store-v3' and training:
        last_window = (len(training) - 1) // window_size
        last_store = json.loads((root / 'windows' / f'{last_window:05d}' / 'result.json').read_text())['rule_store_after']
        store_path = root / 'final-rule-store.json'
        if not store_path.exists() or json.loads(store_path.read_text()) != last_store:
            errors.append('Final rule-store snapshot differs from the last training window')
    summary = json.loads((root / 'fraction-summary.json').read_text())
    for i, fraction in enumerate((25, 50, 75)):
        for group in summary['fractions'][str(fraction)]:
            expected = condition_summary([r for r in records if in_group(r, group)], i)
            if summary['fractions'][str(fraction)][group] != expected:
                errors.append(f'{fraction}/{group}: fraction report mismatch')
    for group, reported in summary.get('main_agent', {}).items():
        if reported != main_agent_summary([r for r in records if in_group(r, group)]):
            errors.append(f'{group}: main-agent report mismatch')
    streams = manifest.get('request_streams') or dict(speaker=dict(
        directory='.', model=manifest['model'], endpoint=manifest.get('endpoint')))
    if window_size and 'teacher' not in streams:
        streams['teacher'] = dict(directory='teacher', **manifest['roles']['teacher'], max_inflight=1)
    request_intervals = {s['id']: [] for s in segments}
    endpoint_intervals = {}
    request_counts, model_counts = {}, {}
    interrupted = transport_errors = teacher_successes = 0
    teacher_intervals = []
    for role, spec in streams.items():
        request_counts[role] = 0
        for folder in sorted((root / spec['directory'] / 'requests').glob('*')):
            if not folder.is_dir():
                continue
            request_counts[role] += 1
            request = json.loads((folder / 'request.json').read_text())
            if 'thinking' in args and request.get('chat_template_kwargs', {}).get('enable_thinking') != args['thinking']:
                errors.append(f'{role}/{folder.name}: thinking setting differs from the run manifest')
            model_counts[request['model']] = model_counts.get(request['model'], 0) + 1
            if request['model'] != spec['model']:
                errors.append(f'{role}/{folder.name}: role model changed')
            if manifest.get('request_streams'):
                system = request['messages'][0]['content']
                actual_role = ('teacher' if system.startswith('You are the diagnostic teacher') else
                               'student_reflection' if system.startswith('You are the student reflecting') else
                               'speaker' if 'MAIN diagnostic agent' in system else 'listener')
                if actual_role != role:
                    errors.append(f'{role}/{folder.name}: request conversation belongs to {actual_role}')
            if role in {'teacher', 'student_reflection'} and request.get('tools'):
                errors.append(f'{role}/{folder.name}: unexpected role tools')
            if (folder / 'interrupted.json').exists():
                interrupted += 1
                continue
            timing = json.loads((folder / 'timing.json').read_text())
            execution_path = folder / 'execution.json'
            execution = json.loads(execution_path.read_text()) if execution_path.exists() else dict(
                segment_id='sequential-original', max_inflight=1)
            segment_id = execution['segment_id']
            expected_limit = spec.get('max_inflight', limits.get(segment_id))
            if segment_id not in limits or execution['max_inflight'] != expected_limit:
                errors.append(f'{role}/{folder.name}: mismatched request execution policy')
                continue
            if manifest.get('request_streams') and execution.get('endpoint') != spec['endpoint']:
                errors.append(f'{role}/{folder.name}: role endpoint changed')
            interval = (timing['start'], timing['end'])
            endpoint = spec.get('endpoint') or 'legacy'
            endpoint_intervals.setdefault((segment_id, endpoint), []).append(interval)
            if role == 'teacher':
                teacher_intervals.append(interval)
            else:
                request_intervals[segment_id].append(interval)
            if (folder / 'response.json').exists():
                if role == 'teacher':
                    teacher_successes += 1
                if role in {'teacher', 'student_reflection'} or (window_size and
                        request['messages'][0]['content'].startswith('You are the student reflecting')):
                    try:
                        check_context_budget(folder, request)
                    except (OSError, KeyError, ValueError) as exc:
                        errors.append(f'{role}/{folder.name}: invalid context budget: {exc}')
            elif (folder / 'error.json').exists():
                transport_errors += 1
            else:
                errors.append(f'{role}/{folder.name}: missing response and error record')
    peaks = {s: peak_concurrency(intervals) for s, intervals in request_intervals.items()}
    case_peaks = {s: peak_concurrency(intervals) for s, intervals in case_intervals.items()}
    training_peaks = {s: peak_concurrency(intervals) for s, intervals in training_intervals.items()}
    endpoint_peaks = {}
    for (segment_id, endpoint), intervals in endpoint_intervals.items():
        endpoint_peaks.setdefault(segment_id, {})[endpoint] = peak_concurrency(intervals)
        if manifest.get('request_streams') and peak_concurrency(intervals) > limits[segment_id]:
            errors.append(f'{segment_id}/{endpoint}: shared endpoint concurrency exceeded recorded bound')
    for segment_id, peak in peaks.items():
        if not manifest.get('request_streams') and peak > limits[segment_id]:
            errors.append(f'{segment_id}: HTTP concurrency exceeded recorded bound')
        if case_peaks[segment_id] > case_limits[segment_id]:
            errors.append(f'{segment_id}: frozen case concurrency exceeded recorded bound')
        if training_peaks[segment_id] > case_limits[segment_id]:
            errors.append(f'{segment_id}: window training concurrency exceeded recorded bound')
    teacher_requests = request_counts.get('teacher', 0)
    if window_size:
        if teacher_successes < len(boundaries) * (2 if teacher_updates else 1):
            errors.append('Missing teacher requests for training windows')
        if peak_concurrency(teacher_intervals) > 1:
            errors.append('Teacher sessions overlapped')
    result = dict(passed=not errors, scope=manifest['scope'], archive_cases=len(archive_index),
        covered_cases=len(records), scheduled_listeners=scheduled_listeners, source_failures=source_failures,
        listener_failures=listener_failures, requests=sum(v for k,v in request_counts.items() if k!='teacher'),
        interrupted_requests=interrupted, transport_errors=transport_errors, request_peak_by_segment=peaks,
        frozen_case_peak_by_segment=case_peaks, requests_by_role=request_counts,
        requests_by_model=model_counts, endpoint_peak_by_segment=endpoint_peaks, errors=errors)
    if window_size:
        result.update(training_windows=len(boundaries), teacher_requests=teacher_requests,
                      training_case_peak_by_segment=training_peaks)
    write(root / 'audit.json', result)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('run', type=Path)
    result = audit(p.parse_args().run)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['passed'] else 1)
