"""Run 50/150/250 training cases across four teacher-owned role configurations.

Each of the 12 independent runs starts with empty skills, learns with mixed
25/50/75% listeners, then evaluates its frozen library on the same 400 holdouts.
Defaults match the 40-rule pilot: seed 42, thinking off, snapshots off, 2048
output tokens, 4B on GPU 6 (:8104), and 8B on GPU 7 (:20977).
"""
import argparse
import csv
from datetime import datetime
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ('s4-l4-t8', 's4-l8-t8', 's8-l4-t8', 's8-l8-t8')
SIZES = (50, 150, 250)


def write(path, value):
    temporary = path.with_name('.' + path.name + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def validate_splits(directory):
    source_path = directory / 'train1000-holdout400-seed42.json'
    source = json.loads(source_path.read_text())
    hashes = {source_path.name: hashlib.sha256(source_path.read_bytes()).hexdigest()}
    if source['seed'] != 42 or len(source['holdout']) != 400:
        raise ValueError('Expected the original seed-42 training pool and 400 holdouts')
    for size in SIZES:
        path = directory / f'train{size}-holdout400-seed42.json'
        split = json.loads(path.read_text())
        if (split['seed'] != 42 or split['train'] != source['train'][:size]
                or len(split['train']) != size or split['holdout'] != source['holdout']):
            raise ValueError(f'{path.name}: expected nested training prefix and unchanged 400 holdouts')
        for key in ('patient_id', 'admission_id'):
            train = [str(x[key]) for x in split['train']]
            holdout = [str(x[key]) for x in split['holdout']]
            if len(set(train)) != size or len(set(holdout)) != 400 or set(train) & set(holdout):
                raise ValueError(f'{path.name}: duplicate or overlapping {key}')
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def matrix_command(args, root, size):
    command = [sys.executable, str(ROOT / 'scripts/run_agent_matrix.py'),
        '--configs', *CONFIGS, '--clinical-repo', str(args.clinical_repo),
        '--archive', str(args.archive),
        '--split', str(args.split_dir / f'train{size}-holdout400-seed42.json'),
        '--endpoint-4b', args.endpoint_4b, '--gpu-4b', str(args.gpu_4b),
        '--endpoint-8b', args.endpoint_8b, '--gpu-8b', str(args.gpu_8b),
        '--max-skills', '40', '--seed', '42', '--no-thinking',
        '--max-tokens', '2048', '--window-size', '2', '--case-workers', '2',
        '--max-inflight', '4', '--output', str(root / f'train-{size}')]
    command.append('--skill-snapshots' if args.skill_snapshots else '--no-skill-snapshots')
    return command


def collect(root):
    rows = []
    for size in SIZES:
        path = root / f'train-{size}/comparison.csv'
        if path.exists():
            with path.open() as stream:
                rows.extend(dict(row, training_size=size) for row in csv.DictReader(stream))
    fields = ['training_size', 'configuration', 'status', 'train_correct', 'train_cases',
              'holdout_correct', 'holdout_cases', 'holdout_accuracy', 'max_skills',
              'final_active_rules', 'skipped_updates', 'run']
    with (root / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--dry-run', action='store_true', help='Validate and print all 12 commands; no inference or files')
    parser.add_argument('--skill-snapshots', action=argparse.BooleanOptionalAction, default=False,
                        help='Per-case/window skill snapshots; disabled by default')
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
    for key in ('clinical_repo', 'archive', 'split_dir'):
        setattr(args, key, getattr(args, key).resolve())
    hashes = validate_splits(args.split_dir)
    tag = datetime.now(ZoneInfo('America/Chicago')).strftime('%Y%m%d-%H%M%S')
    root = (args.output or ROOT / 'runs' / f'training-sizes-seed42-{tag}').resolve()
    jobs = [dict(training_size=size, command=matrix_command(args, root, size)) for size in SIZES]
    settings = dict(protocol='training-size-comparison-v1', training_sizes=SIZES,
                    configurations=CONFIGS, split_sha256=hashes,
                    matrix_commands=[job['command'] for job in jobs])
    # Normalize tuples to their persisted JSON representation for resume checks.
    settings = json.loads(json.dumps(settings))
    plans = []
    for job in jobs:
        result = subprocess.run(job['command'] + ['--dry-run'], cwd=ROOT, check=True,
                                capture_output=True, text=True)
        plans.append(dict(training_size=job['training_size'], matrix=json.loads(result.stdout)))
    if args.dry_run:
        print(json.dumps(dict(output=str(root),total=12,experiments=plans), indent=2))
        return
    root.mkdir(parents=True, exist_ok=args.resume)
    with (root / 'batch.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        manifest = root / 'batch-manifest.json'
        if args.resume:
            if json.loads(manifest.read_text()) != settings:
                raise ValueError('Resume requires the original splits, endpoints, and settings')
        else:
            write(manifest, settings)
        current = None
        try:
            for job in jobs:
                current = job['training_size']
                folder = root / f'train-{current}'
                rows = collect(root)
                write(root / 'progress.json', dict(status='running', current_training_size=current,
                    finished=sum(r['status'] == 'complete' for r in rows), total=12,
                    matrix_progress=str(folder / 'matrix-progress.json')))
                command = job['command'] + (['--resume'] if args.resume and folder.exists() else [])
                print(f'Running {current} training + 400 holdout: {", ".join(CONFIGS)}', flush=True)
                with (root / f'train-{current}.log').open('a') as log:
                    result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                collect(root)
                if result.returncode:
                    raise RuntimeError(f'Training size {current} failed; inspect {root / f"train-{current}.log"}')
            rows = collect(root)
            if len(rows) != 12 or any(r['status'] != 'complete' for r in rows):
                raise RuntimeError('Expected 12 completed and audited conditions')
            write(root / 'progress.json', dict(status='complete', finished=12, total=12,
                                                comparison=str(root / 'comparison.csv')))
        except BaseException as exc:
            rows = collect(root)
            write(root / 'progress.json', dict(status='stopped', current_training_size=current,
                finished=sum(r['status'] == 'complete' for r in rows), total=12, error=str(exc)))
            raise


if __name__ == '__main__':
    main()
