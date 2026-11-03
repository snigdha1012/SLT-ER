"""Matched FIFO/FIFO-Balanced pilot: 16 training runs and 32 frozen evaluations.

Four configurations, split/training seeds 42/43, inference seeds 0/1. Mixed
listeners, 100 training / 400 holdout, 40-rule cap, thinking and snapshots off.
Uses existing Qwen3-4B GPU 6 (:8104) and Qwen3-8B GPU 7 (:20977) services.
No EBRS runs or model servers are launched. Dry-run is read-only and offline.
"""
import argparse
import csv
from datetime import datetime
import fcntl
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_agent_matrix import ROOT, MODELS, record_services, write

CONFIGS = ('s4-l4-t8', 's4-l8-t8', 's8-l4-t8', 's8-l8-t8')
POLICIES = ('fifo', 'fifo-balanced')


def verify_service_bindings(args, root):
    """Journal placement/transport changes; preserve original scientific manifests.

    Commands retain their original logical endpoints. A separately managed local
    forwarder can route an old port to the relocated service. Original serving
    records remain historical; the binding journal records the verified current
    servers. Weights, generation-relevant flags, and service capacities must match.
    """
    from urllib.request import ProxyHandler, build_opener
    bindings = json.loads(args.service_bindings.read_text())
    capture = root / 'service-migrations' / str(time.time_ns())
    capture.mkdir(parents=True)
    records = {}
    for size in ('4', '8'):
        old_path = root / f'service-{size}b.json'
        old = json.loads(old_path.read_text())
        binding = bindings[size]
        new_path = capture / f'service-{size}b.json'
        subprocess.run([sys.executable, str(ROOT / 'scripts/record_existing_service.py'),
            '--endpoint', binding['endpoint'], '--model', MODELS[size], '--gpu', str(binding['gpu']),
            '--output', str(new_path)], cwd=ROOT, check=True)
        new = json.loads(new_path.read_text())
        for flag in ('--model', '--served-model-name', '--dtype', '--seed', '--tensor-parallel-size',
                     '--max-model-len', '--tool-call-parser', '--reasoning-parser',
                     '--default-chat-template-kwargs', '--max-num-seqs', '--max-num-batched-tokens',
                     '--compilation-config'):
            def value(record):
                argv = record['argv']
                result = argv[argv.index(flag) + 1] if flag in argv else None
                return json.loads(result) if result and flag in {'--default-chat-template-kwargs', '--compilation-config'} else result
            if value(old) != value(new):
                raise ValueError(f'{size}B service migration would change {flag}')
        # Logical endpoints used by all saved commands must resolve to the same model.
        endpoint = args.endpoint_4b if size == '4' else args.endpoint_8b
        opener = build_opener(ProxyHandler({}))
        with opener.open(endpoint + '/models', timeout=10) as response:
            models = json.load(response)
        if MODELS[size] not in {m['id'] for m in models['data']}:
            raise ValueError(f'Logical {size}B endpoint serves the wrong model')
        records[size] = old_path
        write(capture / f'binding-{size}b.json', dict(logical_endpoint=endpoint,
            actual_endpoint=binding['endpoint'], original_record=str(old_path),
            current_record=str(new_path), gpu=binding['gpu'],
            reason='User authorized resuming the interrupted experiment using the GPU 4 services'))
    write(capture / 'verified.json', dict(bindings=bindings, observed_unix=time.time()))
    return records


def split_hashes(directory):
    hashes = {}
    for seed in (42, 43):
        path = directory / f'pilot-seed{seed}.json'
        data = json.loads(path.read_text())
        if data['seed'] != seed or len(data['train']) != 100 or len(data['holdout']) != 400:
            raise ValueError(f'{path}: expected seed {seed}, 100 train and 400 holdout')
        for key in ('patient_id', 'admission_id'):
            left = [str(r[key]) for r in data['train']]
            right = [str(r[key]) for r in data['holdout']]
            if len(set(left)) != 100 or len(set(right)) != 400 or set(left) & set(right):
                raise ValueError(f'{path}: duplicate or overlapping {key}')
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def make_jobs(args, root):
    jobs = []
    for policy in POLICIES:
        for training_seed in (42, 43):
            for config in CONFIGS:
                folder = root / policy / f'split-{training_seed}' / config
                training = folder / 'training'
                common = [sys.executable, '-m', 'diagnosis_listeners.full_dataset',
                    '--clinical-repo', str(args.clinical_repo), '--archive', str(args.archive),
                    '--split', str(args.split_dir / f'pilot-seed{training_seed}.json'),
                    '--case-scope', 'split', '--evaluation-listeners', 'none',
                    '--feedback-mode', 'gold-supervised', '--rule-selection', policy,
                    '--window-size', '2', '--case-workers', '2', '--listener-workers', '3',
                    '--max-inflight', '4', '--max-skills', '40', '--max-steps', '8',
                    '--max-tokens', '2048', '--teacher-max-tokens', '2048',
                    '--no-thinking', '--no-skill-snapshots']
                for role, size in zip(('', 'listener-', 'teacher-'), (config[1], config[4], config[7])):
                    endpoint = args.endpoint_4b if size == '4' else args.endpoint_8b
                    common += ['--' + role + 'model', MODELS[size],
                               '--' + role + 'endpoint', endpoint,
                               '--' + role + 'serving-record', str(root / f'service-{size}b.json')]
                for inference_seed in (None, 0, 1):
                    output = training if inference_seed is None else folder / f'holdout-seed{inference_seed}'
                    phase = ['--training-only'] if inference_seed is None else ['--frozen-from', str(training)]
                    cmd = common + phase + ['--seed', str(training_seed if inference_seed is None else inference_seed),
                                             '--output', str(output)]
                    jobs.append(dict(policy=policy, configuration=config, training_seed=training_seed,
                                     inference_seed=inference_seed, phase='training' if inference_seed is None else 'holdout',
                                     output=str(output), command=cmd))
    return jobs


def completed_row(job):
    """Only report a phase after successful completion and artifact auditing."""
    folder = Path(job['output'])
    complete = folder / 'complete.json'
    if not complete.exists():
        return None
    audit = json.loads((folder / 'audit.json').read_text())
    if not audit['passed'] or audit.get('errors'):
        raise ValueError(f'Failed audit: {folder}')
    end = json.loads(complete.read_text())
    summary = json.loads((folder / 'fraction-summary.json').read_text())
    manifest = json.loads((folder / 'manifest.json').read_text())
    phase = 'train' if job['phase'] == 'training' else 'holdout'
    counts = summary['main_agent'][phase]
    expected = 100 if phase == 'train' else 400
    if counts['cases'] != expected or end['processed_cases'] != expected:
        raise ValueError(f'Unexpected phase size: {folder}')
    if manifest['arguments'].get('rule_selection') != job['policy']:
        raise ValueError(f'Rule policy changed: {folder}')
    skills = json.loads((folder / 'final-skills.json').read_text())
    from diagnosis_listeners.core import digest
    if digest(skills) != end['final_skill_hash']:
        raise ValueError(f'Skills changed after completion: {folder}')
    return dict(policy=job['policy'], configuration=job['configuration'],
                training_seed=job['training_seed'], inference_seed=job['inference_seed'],
                phase=job['phase'], correct=counts['correct'], cases=counts['cases'],
                accuracy=counts['accuracy'], failures=counts['failures'],
                active_rules=len(skills), skill_hash=digest(skills), run=str(folder))


def save_results(root, rows):
    if rows:
        with (root / 'per-phase.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
    summaries = []
    for policy in POLICIES:
        for config in CONFIGS:
            evaluations = [r for r in rows if r['policy'] == policy and r['configuration'] == config and r['phase'] == 'holdout']
            if len(evaluations) != 4:
                continue
            values = [100 * r['accuracy'] for r in evaluations]
            training = [r for r in rows if r['policy'] == policy and r['configuration'] == config and r['phase'] == 'training']
            summaries.append(dict(policy=policy, configuration=config, evaluations=4,
                mean_accuracy_percent=statistics.mean(values), sample_sd_percent=statistics.stdev(values),
                rules_split42=next(r['active_rules'] for r in training if r['training_seed'] == 42),
                rules_split43=next(r['active_rules'] for r in training if r['training_seed'] == 43)))
    if summaries:
        with (root / 'comparison.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(summaries[0]))
            writer.writeheader(); writer.writerows(summaries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--service-bindings', type=Path,
                        help='Explicit verified relocation map for resume; original logical endpoints stay fixed')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--no-skill-snapshots', dest='skill_snapshots', action='store_false', default=False,
                        help='Disable per-case/window skill snapshots (already disabled for this ablation)')
    parser.add_argument('--clinical-repo', type=Path, default=ROOT.parent)
    parser.add_argument('--archive', type=Path, default=ROOT.parent / 'data/mimic-cdm.zip')
    parser.add_argument('--split-dir', type=Path, default=ROOT.parent / 'splits')
    parser.add_argument('--endpoint-4b', default='http://127.0.0.1:8104/v1')
    parser.add_argument('--endpoint-8b', default='http://127.0.0.1:20977/v1')
    parser.add_argument('--gpu-4b', type=int, default=6)
    parser.add_argument('--gpu-8b', type=int, default=7)
    args = parser.parse_args()
    if args.resume and args.output is None:
        parser.error('--resume requires --output')
    if args.service_bindings and not args.resume:
        parser.error('--service-bindings requires --resume')
    for key in ('clinical_repo', 'archive', 'split_dir'):
        setattr(args, key, getattr(args, key).resolve())
    for key in ('endpoint_4b', 'endpoint_8b'):
        setattr(args, key, getattr(args, key).rstrip('/'))
    tag = datetime.now(ZoneInfo('America/Chicago')).strftime('%Y%m%d-%H%M%S')
    root = (args.output or ROOT / 'runs' / f'fifo-ablation-{tag}').resolve()
    jobs = make_jobs(args, root)
    settings = dict(protocol='matched-fifo-selection-v1', split_sha256=split_hashes(args.split_dir),
        gpu_4b=args.gpu_4b, gpu_8b=args.gpu_8b, jobs=jobs,
        code_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                     for p in (ROOT / 'diagnosis_listeners').glob('*.py')})
    if args.dry_run:
        print(json.dumps(dict(output=str(root), training_runs=16, holdout_evaluations=32,
                              **settings), indent=2))
        return
    root.mkdir(parents=True, exist_ok=args.resume)
    with (root / 'batch.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = root / 'batch-manifest.json'
        if args.resume:
            if json.loads(path.read_text()) != settings:
                raise ValueError('Resume requires original code, splits, and settings')
        else:
            write(path, settings)
        records = (verify_service_bindings(args, root) if args.service_bindings
                   else record_services(args, root, args.resume))
        if any((json.loads(p.read_text()).get('max_num_seqs') or 4) < 4 for p in records.values()):
            raise ValueError('Matched protocol requires serving capacity of at least four sequences')
        rows = []; current = None
        try:
            for job in jobs:
                current = job
                folder = Path(job['output'])
                write(root / 'progress.json', dict(status='running', finished=len(rows), total=48,
                    current={k:v for k,v in job.items() if k != 'command'},
                    phase_progress=str(folder / 'progress.json')))
                exit_path = folder.with_name(folder.name + '-exit.json')
                if args.resume and exit_path.exists() and json.loads(exit_path.read_text())['exit_code'] == 0:
                    row = completed_row(job)
                    if row is not None:
                        rows.append(row); save_results(root, rows); continue
                command = job['command'] + (['--resume'] if folder.exists() else [])
                folder.parent.mkdir(parents=True, exist_ok=True)
                print(f"{job['policy']} split {job['training_seed']} {job['configuration']} {folder.name}", flush=True)
                with folder.with_name(folder.name + '.log').open('a') as log:
                    code = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
                write(exit_path, dict(exit_code=code))
                if code:
                    raise RuntimeError(f'Phase failed: see {folder.with_name(folder.name + ".log")}')
                row = completed_row(job)
                if row is None:
                    raise RuntimeError(f'Missing completed phase: {folder}')
                rows.append(row); save_results(root, rows)
            write(root / 'progress.json', dict(status='complete', finished=48, total=48,
                training_runs=16, holdout_evaluations=32, comparison=str(root / 'comparison.csv')))
        except BaseException as exc:
            write(root / 'progress.json', dict(status='stopped', finished=len(rows), total=48,
                current=current, error=str(exc)))
            raise


if __name__ == '__main__':
    # Make package imports available when running this script directly.
    sys.path.insert(0, str(ROOT))
    main()
