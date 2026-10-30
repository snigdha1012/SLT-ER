"""Run selected teacher-update conditions with a fresh bounded rule library.

Reuses existing vLLM services. Each matrix group runs sequentially; within-condition
parallelism is handled by the diagnostic runner. No prior skills are loaded.
"""
import argparse
from datetime import datetime
import fcntl
import json
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
GROUPS = (
    ('mixed', None, ('s8-l8-t8', 's8-l4-t8', 's8-l8-t4')),
    ('prefix-25', 25, ('s8-l8-t4', 's8-l8-t8')),
    ('prefix-50', 50, ('s8-l4-t4', 's8-l4-t8')),
    ('prefix-75', 75, ('s8-l8-t8',)),
)


def write(path, value):
    temporary = path.with_name('.' + path.name + '.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--skill-snapshots',action=argparse.BooleanOptionalAction,default=True)
    parser.add_argument('--max-skills', type=int, default=120)
    parser.add_argument('--thinking', action=argparse.BooleanOptionalAction, default=True,
                        help='Shared thinking switch for all roles; on by default')
    parser.add_argument('--clinical-repo', type=Path, default=ROOT.parent)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--split', type=Path, default=ROOT.parent / 'splits/pilot-seed42.json')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.max_skills < 1:
        parser.error('--max-skills must be positive')
    if args.resume and args.output is None:
        parser.error('--resume requires --output')
    tag = datetime.now(ZoneInfo('America/Chicago')).strftime('%Y%m%d-%H%M%S')
    root = (args.output or ROOT / 'runs' / f'rules{args.max_skills}-selected-{tag}').resolve()
    jobs = []
    for name, prefix, configs in GROUPS:
        folder = root / name
        command = [sys.executable, str(ROOT / 'scripts/run_agent_matrix.py'),
            '--configs', *configs, '--max-skills', str(args.max_skills),
            '--clinical-repo', str(args.clinical_repo.resolve()),
            '--archive', str(args.archive.resolve()), '--split', str(args.split.resolve()),
            '--window-size', '2', '--case-workers', '2', '--max-inflight', '4', '--seed', '42',
            '--gpu-4b', '7', '--gpu-8b', '6',
            '--endpoint-4b', 'http://127.0.0.1:20977/v1',
            '--endpoint-8b', 'http://127.0.0.1:8108/v1', '--output', str(folder)]
        command += ['--skill-snapshots' if args.skill_snapshots else '--no-skill-snapshots']
        command += ['--thinking' if args.thinking else '--no-thinking']
        if prefix is not None:
            command += ['--listener-prefix', str(prefix)]
        jobs.append(dict(name=name, prefix=prefix, configurations=list(configs),
                         output=str(folder), command=command))
    split = json.loads(args.split.read_text())
    manifest = dict(protocol='windowed-teacher-rule-store-v3', skill_snapshots=args.skill_snapshots, thinking=args.thinking, max_skills=args.max_skills, seed=42, training_cases=len(split['train']),
        holdout_cases=len(split['holdout']), initial_skills='empty-per-condition', groups=jobs,
        total_conditions=sum(len(j['configurations']) for j in jobs))
    # Validate every matrix command without contacting servers or creating files.
    plans = []
    for job in jobs:
        result = subprocess.run(job['command'] + ['--dry-run'], cwd=ROOT,
                                check=True, capture_output=True, text=True)
        plans.append(json.loads(result.stdout))
    if args.dry_run:
        print(json.dumps(dict(manifest=manifest, plans=plans), indent=2))
        return
    root.mkdir(parents=True, exist_ok=args.resume)
    with (root / 'ablation.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = root / 'ablation-manifest.json'
        if args.resume:
            if json.loads(path.read_text()) != manifest:
                raise ValueError('Resume requires the original ablation plan')
        else:
            write(path, manifest)
        finished = []
        try:
            for job in jobs:
                command = list(job['command'])
                if args.resume and Path(job['output']).exists():
                    command.append('--resume')
                write(root / 'progress.json', dict(status='running', current=job['name'],
                    finished=finished, total_conditions=manifest['total_conditions'],
                    matrix_progress=str(Path(job['output']) / 'matrix-progress.json')))
                print('Starting', job['name'], 'rules:', args.max_skills, flush=True)
                with (root / (job['name'] + '.log')).open('a') as log:
                    code = subprocess.run(command, cwd=ROOT, stdout=log,
                                          stderr=subprocess.STDOUT).returncode
                if code:
                    raise RuntimeError(f"{job['name']} failed with exit code {code}; inspect its log")
                finished.append(job['name'])
            write(root / 'progress.json', dict(status='complete', finished=finished,
                 total_conditions=manifest['total_conditions']))
        except BaseException as exc:
            write(root / 'progress.json', dict(status='stopped', finished=finished,
                 current=job['name'], total_conditions=manifest['total_conditions'], error=str(exc)))
            raise
    print('Completed:', root, flush=True)


if __name__ == '__main__':
    main()
