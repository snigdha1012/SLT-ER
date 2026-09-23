"""Train the validated dual-model condition, then evaluate a fixed checkpoint.

Checkpoint selection uses training progress and elapsed time only. Clinical
artifacts remain local. Only explicitly recorded server processes are stopped.
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
PYTHON = ROOT / '.venv-harness/bin/python'
SERVING_PYTHON = ROOT / '.venv-serving/bin/python'
CHECKPOINTS = [100, 250, 500, 1000]


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    path = Path(path)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n')
    temporary.replace(path)


def training_resume_command(base):
    command = list(map(str, base))
    if '--stop-file' in command:
        position = command.index('--stop-file')
        del command[position:position + 2]
    return command + ['--resume', '--stop-after', '1000']


def live(record):
    proc = Path('/proc') / str(record['pid'])
    try:
        stat = (proc/'stat').read_text().rsplit(')', 1)[1].split()
        if stat[0] == 'Z':
            return False
        argv = (proc/'cmdline').read_bytes().decode().rstrip('\0').split('\0')
    except FileNotFoundError:
        return False
    if argv != record['argv']:
        # Exit may occur between reading stat and cmdline. Recheck before
        # treating the now-empty command line as a different process.
        try:
            if (proc/'stat').read_text().rsplit(')', 1)[1].split()[0] in {'Z', 'X'}:
                return False
        except FileNotFoundError:
            return False
        raise RuntimeError('PID identity changed; refusing to operate on another process')
    return True


def stop(records):
    for record in records:
        if live(record):
            os.killpg(record['pid'], signal.SIGTERM)
    deadline = time.monotonic() + 35
    while any(live(r) for r in records) and time.monotonic() < deadline:
        time.sleep(1)
    for record in records:
        if live(record):
            os.killpg(record['pid'], signal.SIGKILL)
    time.sleep(2)


def start(role, gpu_ids, port, seed, cache, output, cuda_graphs=False):
    command = [str(PYTHON), 'scripts/serving/start_local.py', role, '--gpu-ids', gpu_ids,
                    '--port', str(port), '--seed', str(seed), '--cache', str(cache),
                    '--output', str(output)]
    if cuda_graphs:
        command.append('--cuda-graphs')
    subprocess.run(command, cwd=ROOT, check=True)
    return read(output/'process.json')


def ready(records):
    pending = list(records)
    deadline = time.monotonic() + 900
    while pending:
        for record in pending[:]:
            if not live(record):
                raise RuntimeError(f"Model server {record['pid']} exited")
            try:
                with urlopen(record['endpoint']+'/models', timeout=3) as stream:
                    models = json.load(stream)['data']
                if record['model'] in {m['id'] for m in models}:
                    pending.remove(record)
            except OSError:
                pass
        if time.monotonic() > deadline:
            raise TimeoutError('Model servers not ready')
        if pending:
            time.sleep(2)


def record_serving(role, records, seed, evidence, output, models_root):
    command = [str(SERVING_PYTHON), 'scripts/serving/record.py', '--model', records[0]['model'],
               '--model-manifest', str(models_root/f'{role}-model.json'), '--validation', *map(str, evidence),
               '--output', str(output), '--engine-seed', str(seed), '--gpu-ids', *[r['gpu_ids'] for r in records]]
    if role == 'solve':
        command.append('--no-thinking')
    subprocess.run(command, cwd=ROOT, env={**os.environ, 'PYTHONPATH': str(ROOT/'src')}, check=True)


def run_logged(command, log, stop_file=None, deadline=None):
    with log.open('a') as stream:
        process = subprocess.Popen(list(map(str, command)), cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        write(log.with_suffix('.process.json'), {'pid': process.pid, 'argv': list(map(str, command))})
        while process.poll() is None:
            if deadline is not None and time.time() >= deadline:
                stop_file.touch(exist_ok=True)
            time.sleep(2)
        if process.returncode:
            raise RuntimeError(f'Command failed ({process.returncode}); inspect {log}')


def evaluate(args, selection):
    library = args.output / 'skills' / f"v{selection['version']}"
    results = []
    for seed in [0, 1]:
        directory = args.control/f'evaluation-seed{seed}'
        directory.mkdir()
        records = []
        try:
            for gpu, port in [(0, 8000), (1, 8002), (2, 8003)]:
                records.append(start('solve', str(gpu), port, seed, args.cache, directory/f'gpu{gpu}', args.cuda_graphs))
            ready(records)
            serving = directory/'serving.json'
            record_serving('solve', records, seed, [args.pilot, args.output/'audit.json'], serving, args.evidence)
            output = args.output/'evaluations'/f"after-{selection['training_cases']:04d}-seed{seed}"
            output.mkdir(parents=True)
            command = [str(PYTHON), '-m', 'clinical_skill_loop.experiments.baseline', str(args.archive),
                       '--split', str(args.split), '--config', 'configs/learning.toml', '--partition', 'holdout',
                       '--skills-snapshot', str(library), '--serving-manifest', str(serving),
                       '--workers-per-endpoint', '1', '--output', str(output),
                       '--endpoints', *[r['endpoint'] for r in records]]
            with (directory/'evaluation.log').open('w') as log, (directory/'timing.log').open('w') as timer_log:
                process = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                write(directory/'evaluation-process.json', {'pid': process.pid, 'argv': command})
                timer = subprocess.Popen([str(PYTHON), 'scripts/experiments/time_run.py', str(output), '--pid', str(process.pid)],
                                         cwd=ROOT, stdout=timer_log, stderr=subprocess.STDOUT)
                if process.wait():
                    raise RuntimeError(f'Holdout failed; inspect {directory}')
                if timer.wait():
                    raise RuntimeError(f'Timing failed; inspect {directory}')
            run_logged([PYTHON, 'scripts/evaluation/audit.py', output, args.archive, '--split', args.split], directory/'audit.log')
            summary = read(output/'summary.json')
            results.append({'seed': seed, 'run': str(output), 'accuracy': summary['accuracy'],
                            'correct': summary['correct'], 'cases': summary['cases'],
                            'timing': read(output/'timing.json'), 'hardware': read(serving)})
            write(args.control/'evaluation-results.json', results)
            if len(results) == 2:
                write_evaluation_report(args.control, selection, results)
        finally:
            stop(records)


def write_evaluation_report(control, selection, results):
    """Rebuild the report from complete audited evaluations without model calls."""
    if len(results) != 2 or {r["seed"] for r in results} != {0, 1}:
        raise ValueError("Both evaluation seeds are required")
    for result in results:
        run = Path(result["run"])
        summary, audit = read(run/"summary.json"), read(run/"audit.json")
        if result["cases"] != 400 or audit["verified_cases"] != 400:
            raise ValueError("Each evaluation must cover all 400 holdouts")
        if any(result[k] != summary[k] for k in ("cases", "correct", "accuracy")):
            raise ValueError("Evaluation result differs from its saved summary")
        if audit["manifest_sha256"] != summary["manifest_sha256"]:
            raise ValueError("Audit and summary refer to different manifests")
        result["statuses"] = summary["statuses"]
    mean = sum(r['accuracy'] for r in results)/2
    report = {'checkpoint': selection, 'evaluations': results, 'mean_accuracy': mean,
              'historical_empty_baseline': 0.805, 'difference_percentage_points': 100*(mean-0.805),
              'baseline_evidence': 'Repository reported historical result; original baseline artifacts unavailable locally',
              'limitations': ['One learning trajectory', 'Two seeds on the same 400 patients',
                             'Historical self-editor used 16K reflection context for its first 100 cases',
                             'A matched MoE editor control at 64K from case one remains necessary']}
    write(control/'result.json', report)
    lines = ['# Stronger-editor experiment', '',
             f"Evaluated fixed checkpoint: {selection['training_cases']} training cases, v{selection['version']}.", '',
             '| Seed | Correct / cases | Accuracy | Failed or incomplete |', '| --- | --- | --- | --- |']
    lines.extend(f"| {r['seed']} | {r['correct']}/{r['cases']} | {r['accuracy']:.2%} | {sum(n for status, n in r['statuses'].items() if status != 'completed')} |" for r in results)
    lines += ['', f'Mean accuracy: **{mean:.3%}**. Difference from the reported historical 80.5% empty baseline: **{100*(mean-.805):+.3f} pp**.', '',
              'Exploratory comparison: original baseline artifacts were not available locally; historical reflection budgets differed for the first 100 cases. A matched control is needed before attributing differences to the editor model.', '',
              'All skill versions, case records, serving provenance, and both 400-case holdout audits are retained locally.']
    (control/'result.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({'status': 'evaluated', 'checkpoint': selection, 'mean_accuracy': mean}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--split', type=Path, default=Path('splits/train1000-holdout400-seed42.json'))
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--pilot', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--stop-processes', nargs='+', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--control', type=Path, required=True)
    parser.add_argument('--train-until', type=float, required=True, help='Unix time; preserves time for evaluation')
    parser.add_argument('--cuda-graphs', action='store_true', help='Use the independently validated decode graph configuration')
    args = parser.parse_args()
    for name in ['archive', 'split', 'cache', 'pilot', 'evidence', 'output', 'control']:
        setattr(args, name, getattr(args, name).resolve())
    pilot = read(args.pilot)
    if not (pilot['verified_cases'] >= 3 and pilot['resume_preserved_first_case'] and pilot['subsequent_skill_load']):
        raise ValueError('Complete the independent real-case pilot before formal training')
    if args.cuda_graphs and not pilot.get('decode_graphs_verified'):
        raise ValueError('Validate decode graphs with a long-context request and a real learning case first')
    args.control.mkdir(parents=True, exist_ok=False)
    if args.output.exists():
        raise FileExistsError('Use the saved explicit resume command for an existing trajectory')
    write(args.control/'plan.json', {'checkpoints': CHECKPOINTS, 'training_seed': 1, 'evaluation_seeds': [0,1],
                                  'training_deadline_unix': args.train_until,
                                  'selection_rule': 'Largest reached predefined checkpoint; elapsed time only',
                                  'argv': sys.argv, 'source_commit': subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()})
    stop([read(p) for p in args.stop_processes])
    records = []
    try:
        records.append(start('solve', '0', 8000, 1, args.cache, args.control/'solve', args.cuda_graphs))
        records.append(start('reflection', '1,2', 8001, 1, args.cache, args.control/'reflection', args.cuda_graphs))
        ready(records)
        for role, record in zip(['solve','reflection'], records):
            record_serving(role, [record], 1, [args.pilot], args.control/f'{role}-serving.json', args.evidence)
        stop_file = args.control/'stop-training'
        base = [PYTHON, '-m', 'clinical_skill_loop.experiments.learning', args.archive,
                '--split', args.split, '--config', 'configs/learning.toml',
                '--feedback-config', 'configs/feedback-qwen38-64k.toml', '--endpoint', records[0]['endpoint'],
                '--serving-manifest', args.control/'solve-serving.json', '--reflection-endpoint', records[1]['endpoint'],
                '--reflection-serving-manifest', args.control/'reflection-serving.json',
                '--output', args.output, '--stop-file', stop_file, '--checkpoints', *map(str, CHECKPOINTS)]
        for cutoff in CHECKPOINTS:
            command = base + ['--stop-after', str(cutoff)]
            if (args.output/'manifest.json').exists():
                command.append('--resume')
                steps = read(args.output/'steps.json')
                recent = steps[-min(50,len(steps)):]
                seconds = sum(s['elapsed_seconds'] for s in recent)/len(recent)
                projected = (cutoff-len(steps))*seconds*1.2
                decision = {'completed':len(steps), 'next_cutoff':cutoff, 'seconds_per_case':seconds,
                            'projected_seconds':projected, 'seconds_until_deadline':args.train_until-time.time()}
                write(args.control/f'decision-after-{len(steps):04d}.json', decision)
                if time.time()+projected > args.train_until:
                    break
            write(args.control/'resume-command.json', training_resume_command(base))
            run_logged(command, args.control/f'train-to-{cutoff}.log', stop_file, args.train_until)
            run_logged([PYTHON, 'scripts/evaluation/audit_learning.py', args.output, args.archive,
                        '--split', args.split, '--partial'], args.control/f'audit-{cutoff}.log')
            if len(read(args.output/'steps.json')) < cutoff:
                break
        steps = read(args.output/'steps.json')
        reached = [c for c in CHECKPOINTS if c <= len(steps)]
        if not reached:
            raise RuntimeError('No predefined checkpoint reached; training retained for continuation')
        cutoff = max(reached)
        selected = steps[cutoff-1]
        selection = {'training_cases':cutoff, 'version':selected['version_after'], 'tree_sha256':selected['tree_sha256']}
        write(args.control/'selected-checkpoint.json', selection)
    finally:
        stop(records)
    evaluate(args, selection)

if __name__ == '__main__':
    main()
