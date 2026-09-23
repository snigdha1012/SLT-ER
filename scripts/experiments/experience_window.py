"""Run an isolated experience-search trajectory within a declared wall-time window.

One resident MoE trains sequentially. At each checkpoint, two fresh single-GPU
replicas evaluate seeds 0 and 1 concurrently. Training is idle during evaluation,
so its resident model's RNG stream is not consumed by holdouts.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
import shutil
from pathlib import Path
import subprocess
import time

from scripts.experiments.stronger_editor_window import (
    ROOT, PYTHON, live, ready, read, record_serving, run_logged, stop, write,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--split', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--control', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--model-provenance', type=Path, required=True)
    parser.add_argument('--embedding-identity', type=Path, required=True)
    parser.add_argument('--embedding-endpoint', default='http://127.0.0.1:8011')
    parser.add_argument('--pilot', type=Path, required=True)
    parser.add_argument('--window', type=Path, required=True)
    parser.add_argument('--training-gpu', type=int, default=1)
    parser.add_argument('--evaluation-gpus', type=int, nargs=2, default=[4,5])
    args = parser.parse_args()
    allocated = [args.training_gpu, *args.evaluation_gpus]
    if len(set(allocated)) != 3 or not set(allocated) <= {1,4,5}:
        parser.error('This concurrent experiment is allocated GPUs 1, 4, and 5 only')
    window = read(args.window)
    deadline = window['deadline_unix']
    owned = []
    args.control.mkdir(parents=True, exist_ok=True)
    results = []

    def status(phase, **fields):
        value = dict(phase=phase, unix=time.time(), gpu_ids=allocated, **fields)
        write(args.control / 'status.json', value)
        print(value, flush=True)

    def launch(gpu, port, seed, context, directory):
        rows = subprocess.check_output(['nvidia-smi','--query-gpu=index,memory.used',
                                       '--format=csv,noheader,nounits'], text=True)
        usage = {int(a):int(b) for a,b in (line.split(',') for line in rows.splitlines())}
        if usage[gpu] >= 100:
            raise RuntimeError(f'GPU {gpu} occupied; will not affect another job')
        command = [PYTHON, 'scripts/serving/start_local.py', 'solve', '--gpu-ids', str(gpu),
                   '--port', str(port), '--seed', str(seed), '--cache', args.cache,
                   '--context-window', str(context), '--cuda-graphs', '--output', directory]
        subprocess.run(list(map(str,command)), cwd=ROOT, check=True)
        record = read(directory / 'process.json'); owned.append(record)
        time.sleep(1)
        return record

    def release(records):
        stop(records)
        for record in records:
            owned.remove(record)
        deadline_release = time.monotonic() + 45
        while time.monotonic() < deadline_release:
            rows = subprocess.check_output(['nvidia-smi','--query-gpu=index,memory.used',
                                           '--format=csv,noheader,nounits'], text=True)
            usage={int(a):int(b) for a,b in (line.split(',') for line in rows.splitlines())}
            if all(usage[int(r['gpu_ids'])] < 100 for r in records): return
            time.sleep(1)

    def base(mode, output, serving, endpoints):
        return [PYTHON, '-m', 'clinical_skill_loop.experience.runner', mode, args.archive,
                '--split', args.split, '--embedding-identity', args.embedding_identity,
                '--embedding-endpoint', args.embedding_endpoint,
                '--serving-manifest', serving, '--output', output, '--endpoints', *endpoints]

    def audit(output, log):
        run_logged([PYTHON, '-m', 'clinical_skill_loop.experience.audit', output,
                    '--split', args.split], log)

    try:
        pilot = read(args.pilot / 'summary.json')
        assert pilot['training_cases'] == 2 and pilot['experiences'] == 2
        for number in (0,1):
            directory = args.pilot / 'steps' / f'{number:04d}' / 'solve'
            result = read(directory / 'prediction.json')
            assert result['status'] == 'completed'
            assert result['tool_calls'].get('mcp__experience__search_experience',0) > 0
        assert read(args.pilot / 'audit.json')['status'] == 'passed'
        status('starting_training_server')
        train = launch(args.training_gpu, 8010, 1, 65536, args.control / 'training-server')
        ready([train])
        serving = args.control / 'training-serving.json'
        record_serving('solve',[train],1,[args.pilot / 'audit.json',args.embedding_identity],serving,args.model_provenance)
        previous = 0
        estimated_case_seconds = max(pilot['cumulative_case_seconds']/2, 20)
        estimated_evaluation_seconds = 3600
        for checkpoint in (100,200,400,800):
            remaining = deadline - time.time()
            projected = (checkpoint-previous)*estimated_case_seconds + estimated_evaluation_seconds + 600
            if checkpoint > 200 and remaining < max(projected*1.25,7200):
                status('window_finished', completed_checkpoint=previous,
                       deferred_checkpoint=checkpoint, reason='Insufficient projected time for training and complete two-seed evaluation')
                break
            reserve = max(window.get('evaluation_reserve_seconds', 7200), estimated_evaluation_seconds * 1.25)
            if remaining <= reserve:
                status('window_finished', completed_checkpoint=previous, deferred_checkpoint=checkpoint,
                       reason='Wall-time window nearly exhausted')
                break
            status('training', target=checkpoint)
            run_logged(base('train',args.output,serving,[train['endpoint']]) + ['--stop-after',str(checkpoint),
                       '--stop-file',args.control / 'stop-training'], args.control / f'train-{checkpoint:04d}.log',
                       stop_file=args.control / 'stop-training', deadline=deadline-reserve)
            summary = read(args.output / 'summary.json')
            audit(args.output,args.control / f'audit-train-{checkpoint:04d}.log')
            if summary['training_cases'] != checkpoint:
                status('window_finished', completed_checkpoint=previous,
                       training_cases=summary['training_cases'], reason='Saved a case-boundary stop')
                break
            estimated_case_seconds = summary['cumulative_case_seconds']/checkpoint
            checkpoint_audit = args.control / f'training-audit-{checkpoint:04d}.json'
            shutil.copyfile(args.output / 'audit.json', checkpoint_audit)
            status('evaluating', checkpoint=checkpoint, seeds=[0,1])
            eval_servers = []
            eval_specs = []
            for seed,gpu in enumerate(args.evaluation_gpus):
                directory = args.control / f'after-{checkpoint:04d}-seed{seed}'
                server = launch(gpu,8012+seed,seed,16384,directory / 'server')
                eval_servers.append(server)
                eval_specs.append((seed,directory,server))
            ready(eval_servers)
            tick = time.time()

            def evaluate(spec):
                seed,directory,server = spec
                serving_eval=directory/'serving.json'
                record_serving('solve',[server],seed,[checkpoint_audit],serving_eval,args.model_provenance)
                output=args.output/'evaluations'/f'after-{checkpoint:04d}-seed{seed}'
                run_logged(base('evaluate',output,serving_eval,[server['endpoint']]) + [
                    '--snapshot', args.output/'snapshots'/f'after-{checkpoint:04d}.json'],directory/'evaluation.log')
                audit(output,directory/'audit.log')
                return dict(checkpoint=checkpoint, seed=seed, run=str(output),
                            serving=str(serving_eval), summary=read(output/'summary.json'),
                            timing=read(output/'timing.json'))

            with ThreadPoolExecutor(max_workers=2) as pool:
                completed=list(pool.map(evaluate,eval_specs))
            results.extend(completed)
            write(args.control/'results.json',results)
            estimated_evaluation_seconds=time.time()-tick
            release(eval_servers)
            previous=checkpoint
            status('checkpoint_complete', checkpoint=checkpoint,
                   mean_accuracy=sum(r['summary']['accuracy'] for r in completed)/2,
                   elapsed_window_seconds=time.time()-window['started_unix'])
        else:
            status('complete', completed_checkpoint=800)
    except BaseException as error:
        status('failed', error=repr(error))
        raise
    finally:
        stop(owned)


if __name__=='__main__':
    main()
