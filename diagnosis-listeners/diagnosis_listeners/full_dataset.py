"""All archive cases: train skills, freeze them, and report each listener fraction."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import fcntl
import hashlib
import json
from pathlib import Path
import random
import shutil
import socket
import subprocess
import sys
import time

from .client import Client
from .core import FRACTIONS, LABELS, consensus, digest, make_prefix
from .reporting import fraction_report
from .runner import run_listener, update_skills, write


def build_plan(index, split, seed):
    labels = {c.admission_id: c.pathology for c in index}
    train = [str(c['admission_id']) for c in split['train']]
    train_set = set(train)
    holdout = {str(c['admission_id']) for c in split['holdout']}
    if len(set(train)) != len(train) or set(train) & holdout:
        raise ValueError('Split contains duplicate training cases or train/holdout overlap')
    for row in split['train'] + split['holdout']:
        if labels.get(str(row['admission_id'])) != row['pathology']:
            raise ValueError('Split label or admission differs from archive')
    remaining = sorted(set(labels) - train_set)
    random.Random(seed).shuffle(remaining)
    return [dict(case=f'{i:05d}', admission_id=admission, gold=labels[admission],
                 partition='train' if admission in train_set else 'holdout' if admission in holdout else 'remaining')
            for i, admission in enumerate(train + remaining)]


def infrastructure_failure(result):
    kind = result.get('error_type')
    if kind == 'HTTPError':
        return result.get('http_status', 500) >= 500 or result.get('http_status') in {401, 403, 429}
    return kind in {'URLError', 'TimeoutError', 'ConnectionError', 'ConnectionResetError', 'BrokenPipeError'}


def role(folder, skills, seed, action):
    path = Path(folder) / 'result.json'
    if path.exists():
        result = json.loads(path.read_text())
        if result['seed'] != seed or result['skill_hash'] != digest(skills):
            raise ValueError(f'Cannot reuse changed role context: {folder}')
        if not infrastructure_failure(result):
            return result
    if Path(folder).exists():
        archived = Path(folder).parent / 'interrupted' / f'{Path(folder).name}-{time.time_ns()}'
        archived.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(folder), str(archived))
    result = action()
    if infrastructure_failure(result):
        raise RuntimeError(f'Inference service failure; resume after checking service: {result.get("error")}')
    return result


def compact_listener(result, folder):
    keys = ('status', 'answer', 'error', 'error_type', 'seed', 'skill_hash', 'requested_fraction',
            'source_rounds', 'prefix_rounds', 'actual_fraction', 'continuation_rounds', 'format_repairs',
            'started_unix', 'ended_unix')
    return {**{k: result[k] for k in keys if k in result}, 'artifact': str(Path(folder) / 'result.json')}


def one_case(item, client, observations, schemas, tools_class, skills, args):
    case = args.output / 'cases' / item['case']
    case.mkdir(parents=True, exist_ok=True)
    before = case / 'skills-before.json'
    if before.exists() and json.loads(before.read_text()) != skills:
        raise ValueError('Partial case skills differ from checkpoint')
    write(before, skills)
    factory = lambda: tools_class(observations)
    initial = dict(requested_fraction=0, source_rounds=0, prefix_rounds=0, actual_fraction=0,
        evidence=[dict(id='E0000', kind='history', observation='Patient history:\n' + observations.history)],
        replay_calls=[], intermediate=[])
    seed = args.seed + int(item['case']) * 1000
    leader_folder = case / 'main-agent'
    leader = role(leader_folder, skills, seed, lambda: run_listener(client, initial, factory, schemas, skills,
        leader_folder, seed, args.max_steps, leader_min_rounds=4, compact=True, exact_source_rounds=True))
    listeners = []
    trajectory = dict(history=initial['evidence'][0]['observation'], rounds=leader['rounds'])
    write(case / 'trajectory.json', trajectory)
    if len(leader['rounds']) >= 4:
        def listener_work(pair):
            i, fraction = pair
            folder = case / f'listener-{int(fraction * 100)}'
            prefix = make_prefix(trajectory, fraction)
            return role(folder, skills, seed + i * 100,
                lambda: run_listener(client, prefix, factory, schemas,
                    skills, folder, seed + i * 100, args.max_steps, compact=True))
        workers = getattr(args, 'listener_workers', 1)
        if workers > 1:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                listeners = list(pool.map(listener_work, enumerate(FRACTIONS)))
        else:
            listeners = [listener_work(pair) for pair in enumerate(FRACTIONS)]
    else:
        for i, fraction in enumerate(FRACTIONS):
            folder = case / f'listener-{int(fraction * 100)}'
            result = dict(status='source_failed', error='Main agent did not collect four clinical rounds',
                requested_fraction=fraction, seed=seed + i * 100, skill_hash=digest(skills),
                source_rounds=len(leader['rounds']), prefix_rounds=None, actual_fraction=None)
            write(folder / 'result.json', result)
            listeners.append(result)
    aggregation = consensus(listeners)  # Gold labels are never passed to reflection.
    write(case / 'consensus.json', aggregation)
    update_started = time.time()
    if item['partition'] == 'train':
        update_path = case / 'update.json'
        if update_path.exists() and (case / 'skills-after.json').exists():
            update = json.loads(update_path.read_text())
            updated = json.loads((case / 'skills-after.json').read_text())
        else:
            updated, update = update_skills(client, listeners, aggregation, skills, case,
                                            max_skills=args.max_skills, compact=True)
    else:
        updated, update = skills, dict(status='disabled', reason='Frozen evaluation')
        write(case / 'update.json', update)
    write(case / 'skills-after.json', updated)
    record = {**item, 'source_status': leader['status'],
        'source_label': leader.get('answer', {}).get('disease_class'), 'consensus': aggregation,
        'listeners': [compact_listener(r, case / f'listener-{f}') for r, f in zip(listeners, (25, 50, 75))],
        'skill_update': update, 'skill_hash_before': digest(skills), 'skill_hash_after': digest(updated),
        'execution_segment': getattr(args, 'execution_segment', 'sequential-original'),
        'execution': dict(listener_workers=getattr(args, 'listener_workers', 1),
            case_workers=getattr(args, 'case_workers', 1) if item['partition'] != 'train' else 1,
            max_inflight=getattr(args, 'max_inflight', 1)),
        'update_started_unix': update_started,
        'completed_unix': time.time()}
    write(case / 'record.json', record)
    return record, updated


def resolve_case(item, client, repository, schemas, tools_class, skills, args):
    path = args.output / 'cases' / item['case'] / 'record.json'
    if path.exists():
        record = json.loads(path.read_text())
        if any(record[k] != item[k] for k in item) or record['skill_hash_before'] != digest(skills):
            raise ValueError('Completed checkpoint differs from case plan or skill lineage')
        after = json.loads(path.with_name('skills-after.json').read_text())
        if digest(after) != record['skill_hash_after']:
            raise ValueError('Completed skill snapshot changed')
        return record, after, False
    record, after = one_case(item, client, repository.get(item['admission_id']), schemas, tools_class, skills, args)
    return record, after, True


def configure_execution(manifest, args):
    """Keep original provenance immutable; explicitly journal scheduling-only upgrades."""
    journal = args.output / 'execution-segments.json'
    if not args.resume:
        segment = dict(id='initial', processed_before=0, arguments=manifest['arguments'],
            code_sha256=manifest['code_sha256'], serving_record=manifest['serving_record'],
            started_unix=time.time())
        write(args.output / 'manifest.json', manifest)
        write(journal, [segment])
        return segment['id']
    saved = json.loads((args.output / 'manifest.json').read_text())
    for key in ('archive_sha256', 'split_sha256', 'plan'):
        if manifest[key] != saved[key]:
            raise ValueError(f'Resume would change {key}')
    segments = json.loads(journal.read_text()) if journal.exists() else [dict(
        id='sequential-original', processed_before=0, arguments=saved['arguments'],
        code_sha256=saved['code_sha256'], serving_record=saved['serving_record'], started_unix=saved['started_unix'])]
    last = segments[-1]
    if args.migrate_execution:
        scheduling = {'listener_workers', 'case_workers', 'max_inflight', 'serving_record', 'report_every'}
        old = {k: v for k, v in last['arguments'].items() if k not in scheduling}
        new = {k: v for k, v in manifest['arguments'].items() if k not in scheduling}
        if old != new:
            raise ValueError('Execution migration would change diagnostic or dataset parameters')
        for name in ('core.py', 'runner.py'):
            if manifest['code_sha256'][name] != last['code_sha256'][name]:
                raise ValueError(f'Execution migration would change {name}')
        for flag in ('--model', '--served-model-name', '--dtype', '--seed', '--tensor-parallel-size',
                     '--max-model-len', '--tool-call-parser', '--default-chat-template-kwargs'):
            a, b = last['serving_record']['argv'], manifest['serving_record']['argv']
            if a[a.index(flag) + 1] != b[b.index(flag) + 1]:
                raise ValueError(f'Execution migration would change serving {flag}')
        done = 0
        for item in manifest['plan']:
            if not (args.output / 'cases' / item['case'] / 'record.json').exists():
                break
            done += 1
        segment = dict(id=f'batch-{time.time_ns()}', processed_before=done,
            arguments=manifest['arguments'], code_sha256=manifest['code_sha256'],
            serving_record=manifest['serving_record'], started_unix=time.time(),
            reason='User requested concurrent batching; completed cases retained')
        segments.append(segment)
        write(journal, segments)
    else:
        for key in ('arguments', 'code_sha256'):
            if manifest[key] != last[key]:
                raise ValueError(f'Resume would change {key}; scheduling upgrades require --migrate-execution')
    write(args.output / f'resume-{time.time_ns()}.json', dict(observed_unix=time.time(),
        arguments=manifest['arguments'], execution_segment=segments[-1]['id']))
    return segments[-1]['id']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--clinical-repo', type=Path, required=True)
    p.add_argument('--archive', type=Path, required=True)
    p.add_argument('--split', type=Path, required=True)
    p.add_argument('--serving-record', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--endpoint', default='http://127.0.0.1:20977/v1')
    p.add_argument('--model', default='Qwen/Qwen3-4B')
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--max-steps', type=int, default=8)
    p.add_argument('--max-tokens', type=int, default=1024)
    p.add_argument('--max-skills', type=int, default=12)
    p.add_argument('--report-every', type=int, default=25)
    p.add_argument('--limit', type=int, help='Preflight only; omit to process the entire archive')
    p.add_argument('--resume', action='store_true')
    p.add_argument('--listener-workers', type=int, default=3)
    p.add_argument('--case-workers', type=int, default=4, help='Concurrent frozen-evaluation cases; training remains ordered')
    p.add_argument('--max-inflight', type=int, default=8)
    p.add_argument('--migrate-execution', action='store_true', help='Journal an explicitly authorized batching upgrade')
    args = p.parse_args()
    if args.max_steps < 4 or args.max_skills < 1 or args.report_every < 1 or args.max_tokens < 256:
        p.error('Invalid generation or checkpoint budget')
    if args.limit is not None and args.limit < 1:
        p.error('Preflight limit must be positive')
    if not 1 <= args.listener_workers <= 3 or args.case_workers < 1 or args.max_inflight < 1:
        p.error('Invalid concurrency limits')
    if args.migrate_execution and not args.resume:
        p.error('Execution migration requires --resume')
    args.output = args.output.resolve()
    if not args.resume:
        args.output.mkdir(parents=True, exist_ok=False)
    lock = (args.output / 'run.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if (args.output / 'complete.json').exists():
        p.error('Run is already complete')
    sys.path.insert(0, str(args.clinical_repo / 'src'))
    from clinical_skill_loop.agent.tools import ClinicalTools, ObservationRepository
    from clinical_skill_loop.data.archive import CDMArchive, sha256_file
    from clinical_skill_loop.outcome_guided.student import TOOL_SCHEMAS
    archive = CDMArchive(args.archive)
    index = archive.index()
    split = json.loads(args.split.read_text())
    plan = build_plan(index, split, args.seed)
    training_ids = {c['admission_id'] for c in plan if c['partition'] == 'train'}
    training_patients = {c.patient_id for c in index if c.admission_id in training_ids}
    patient_by_admission = {c.admission_id: c.patient_id for c in index}
    overlap = {partition: sum(patient_by_admission[c['admission_id']] in training_patients
                            for c in plan if c['partition'] == partition)
               for partition in ('holdout', 'remaining')}
    if overlap['holdout']:
        raise ValueError('Saved holdout shares patients with training')
    if len(plan) != len(index) or len({c['admission_id'] for c in plan}) != len(index):
        raise ValueError('Plan does not cover every archive admission exactly once')
    if args.limit is not None:
        plan = plan[:args.limit]
    arguments = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()
                 if k not in {'resume', 'migrate_execution'}}
    code = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in Path(__file__).parent.glob('*.py')}
    manifest = dict(protocol='all-dataset-fraction-listeners-v1', arguments=arguments,
        all_archive_cases=len(index), expected_cases=len(plan),
        scope='entire-dataset' if args.limit is None else 'preflight',
        archive_sha256=sha256_file(args.archive), split_sha256=sha256_file(args.split),
        model=args.model, endpoint=args.endpoint, hostname=socket.gethostname(), plan=plan,
        partitions=dict(Counter(c['partition'] for c in plan)), code_sha256=code,
        clinical_commit=subprocess.check_output(['git', '-C', str(args.clinical_repo), 'rev-parse', 'HEAD'], text=True).strip(),
        serving_record=json.loads(args.serving_record.read_text()),
        source_rounds=4, sequential=args.listener_workers == 1 and args.case_workers == 1,
        fractions=[25, 50, 75], feedback='consensus-only',
        frozen_evaluation=True, max_skills=args.max_skills, started_unix=time.time())
    manifest['admissions_sharing_training_patients'] = overlap
    args.execution_segment = configure_execution(manifest, args)
    repository = ObservationRepository(archive)
    client = Client(args.endpoint, args.model, args.output, args.max_tokens, resume=args.resume,
                    max_inflight=args.max_inflight, execution_segment=args.execution_segment)
    records, skills = [], []
    def checkpoint(result):
        record, after, created = result
        if created:
            print(json.dumps(dict(case=record['case'], partition=record['partition'],
                listeners=[r.get('answer', {}).get('disease_class') for r in record['listeners']],
                statuses=[r['status'] for r in record['listeners']],
                consensus=record['consensus']['disease_class'], correct=record['consensus']['disease_class'] == record['gold'],
                update=record['skill_update']['status'])), flush=True)
        records.append(record)
        write(args.output / 'progress.json', dict(processed_cases=len(records), expected_cases=len(plan),
            last_case=record['case'], updated_unix=time.time(), requests=client.sequence,
            skills_count=len(after), skill_hash=digest(after), execution_segment=args.execution_segment))
        if len(records) % args.report_every == 0:
            fraction_report(records, args.output, len(plan))
    for item in [c for c in plan if c['partition'] == 'train']:
        result = resolve_case(item, client, repository, TOOL_SCHEMAS, ClinicalTools, skills, args)
        skills = result[1]
        checkpoint(result)
    write(args.output / 'frozen-skills.json', skills)
    frozen = skills
    def evaluation_work(item):
        result = resolve_case(item, client, repository, TOOL_SCHEMAS, ClinicalTools, frozen, args)
        if result[1] != frozen:
            raise RuntimeError('Frozen evaluation changed skills')
        return result
    with ThreadPoolExecutor(max_workers=args.case_workers) as pool:
        for result in pool.map(evaluation_work, [c for c in plan if c['partition'] != 'train']):
            checkpoint(result)
    summary = fraction_report(records, args.output, len(plan), complete=True)
    write(args.output / 'final-skills.json', skills)
    write(args.output / 'complete.json', dict(completed_unix=time.time(), processed_cases=len(records),
        expected_cases=len(plan), final_skill_hash=digest(skills), summary=summary))
    from .full_dataset_audit import audit
    result = audit(args.output)
    if not result['passed']:
        raise RuntimeError(f'Artifact audit failed: {result["errors"][:10]}')
    print((args.output / 'fraction-results.md').read_text(), flush=True)


if __name__ == '__main__':
    main()
