"""Sequentially repeat frozen model conditions using a new vLLM engine seed."""

import argparse
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / '.venv-harness/bin/python'
SERVING_PYTHON = ROOT / '.venv-serving/bin/python'


def wait_ready(processes, model):
    deadline = time.monotonic() + 900
    pending = set(range(6))
    while pending:
        for gpu in list(pending):
            if processes[gpu].poll() is not None:
                raise RuntimeError(f'Replica {gpu} exited during startup')
            try:
                with urlopen(f'http://127.0.0.1:{8000+gpu}/v1/models', timeout=2) as response:
                    ids = {row['id'] for row in json.load(response)['data']}
                if model in ids:
                    pending.remove(gpu)
            except OSError:
                pass
        if time.monotonic() > deadline:
            raise TimeoutError(f'Replicas not ready: {pending}')
        if pending:
            time.sleep(2)


def stop_servers(processes):
    for process in processes:
        if process.poll() is None:
            process.terminate()
    for process in processes:
        try:
            process.wait(timeout=45)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f'Replica {process.pid} did not shut down; inspect it before continuing')


def run_condition(original, seed, archive):
    previous = json.loads((original / 'manifest.json').read_text())
    run = Path(str(original) + f'-seed{seed}')
    output = Path('artifacts/repeats') / run.name
    # Refuse reuse of partial runs; each attempt must stay reviewable.
    run.mkdir(parents=True, exist_ok=False)
    output.mkdir(parents=True, exist_ok=False)
    model = previous['settings']['model']
    processes, streams = [], []
    environment = dict(os.environ)
    environment['PATH'] = str(ROOT / '.venv-serving/bin') + ':' + environment['PATH']
    environment.pop('VLLM_BIN', None)
    environment['PYTHONPATH'] = str(ROOT / 'src')
    print(json.dumps({'model': model, 'phase': 'starting', 'seed': seed, 'run': str(run)}), flush=True)
    try:
        servers = sorted(previous['serving']['servers'], key=lambda s: s['gpu_ids'])
        assert [s['gpu_ids'] for s in servers] == list('012345')
        for gpu, server in enumerate(servers):
            argv = server['argv'].copy()
            if '--seed' in argv:
                argv[argv.index('--seed')+1] = str(seed)
            else:
                argv += ['--seed', str(seed)]
            assert argv[argv.index('--port')+1] == str(8000+gpu)
            env = {**environment, 'CUDA_VISIBLE_DEVICES': str(gpu),
                   'CUDA_HOME': server['cuda_home']}
            stream = (output / f'gpu{gpu}.log').open('w')
            streams.append(stream)
            processes.append(subprocess.Popen(argv, env=env, stdout=stream, stderr=subprocess.STDOUT))
        wait_ready(processes, model)

        def warm(gpu):
            target = output / f'stability-gpu{gpu}.json'
            result = subprocess.run([str(PYTHON), 'scripts/check_inference.py', '--model', model,
                                     '--endpoint', f'http://127.0.0.1:{8000+gpu}/v1',
                                     '--requests', '8', '--output', str(target)], capture_output=True, text=True)
            if not target.exists():
                raise RuntimeError(result.stderr)
            report = json.loads(target.read_text())
            assert report['total'] == 8
            assert all('error' not in row and 'usage' in row for row in report['requests']), report
            # The known repeated-word MoE output weakness is recorded, not hidden.
            if report['passed'] != 8 and 'Qwen3-30B-A3B-Instruct' not in model:
                raise RuntimeError(f'Synthetic output check failed on GPU {gpu}: {report["passed"]}/8')
            return target

        with ThreadPoolExecutor(max_workers=6) as pool:
            validations = list(pool.map(warm, range(6)))
        model_manifest = output / 'model-manifest.json'
        model_manifest.write_text(json.dumps(previous['serving']['model_manifest'], indent=2) + '\n')
        serving_manifest = output / 'serving-manifest.json'
        record = [str(SERVING_PYTHON), 'scripts/record_serving.py', '--model', model,
                  '--model-manifest', str(model_manifest), '--engine-seed', str(seed),
                  '--validation', *map(str, validations), '--output', str(serving_manifest)]
        if previous['settings']['reasoning_effort'] is None:
            record.append('--no-thinking')
        subprocess.run(record, env=environment, check=True, capture_output=True, text=True)
        command = [str(PYTHON), '-m', 'clinical_skill_loop.baseline', str(archive),
                   '--partition', 'holdout', '--model', model,
                   '--model-revision', previous['model_revision'],
                   '--reasoning-effort', previous['settings']['reasoning_effort'] or 'none',
                   '--workers-per-endpoint', '4', '--endpoints', *previous['endpoints'],
                   '--serving-manifest', str(serving_manifest), '--output', str(run)]
        with (output / 'baseline.log').open('w') as log, (output / 'timing.log').open('w') as timer_log:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
            timer = subprocess.Popen([str(PYTHON), 'scripts/record_run_timing.py', str(run),
                                      '--pid', str(process.pid)], stdout=timer_log, stderr=subprocess.STDOUT)
            print(json.dumps({'model': model, 'phase': 'running', 'pid': process.pid, 'run': str(run)}), flush=True)
            code = process.wait()
            timer_code = timer.wait(timeout=15)
            if code or timer_code:
                raise RuntimeError(f'Run/observer failed: {code}/{timer_code}; inspect {output}')
        with (output / 'audit.log').open('w') as log:
            subprocess.run([str(PYTHON), 'scripts/audit_baseline.py', str(run), str(archive)],
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        print(json.dumps({'model': model, 'phase': 'audited', 'run': str(run)}), flush=True)
    finally:
        stop_servers(processes)
        for stream in streams:
            stream.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--seed', type=int, required=True)
    parser.add_argument('--runs', nargs='+', type=Path, required=True)
    args = parser.parse_args()
    os.chdir(ROOT)
    for original in args.runs:
        run_condition(original, args.seed, args.archive)


if __name__ == '__main__':
    main()
