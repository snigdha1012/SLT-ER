"""Launch one pinned Vista server with explicit historical sampling and provenance."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('role', choices=['student', 'teacher'])
    p.add_argument('--weights', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--port', type=int, required=True)
    p.add_argument('--memory', type=float, required=True)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--cuda-graphs', action='store_true', help='Decode-only graph capture; preserve sampling and budgets')
    p.add_argument('--context-window', type=int, default=65536)
    p.add_argument('--max-num-seqs', type=int, default=1)
    args = p.parse_args()
    teacher = args.role == 'teacher'
    model, revision = (
        ('Qwen/Qwen3.8-27B-FP8', '017b9c7af6b5689d5dd426a76e0bc077eb5ca20a') if teacher else
        ('Qwen/Qwen3-30B-A3B-Instruct-2507-FP8', '5a5a776300a41aaa681dd7ff0106608ef2bc90db'))
    if not (args.weights / 'config.json').is_file():
        raise ValueError('Missing model configuration')
    args.output.mkdir(parents=True, exist_ok=False)
    environment = Path('/work/11873/yimingxiong321/nemotron_llm/envs/nemotron-vllm')
    cuda = environment / 'lib/python3.12/site-packages/nvidia/cu13'
    command = [str(environment / 'bin/python3.12'), str(environment / 'bin/vllm'), 'serve', str(args.weights),
        '--served-model-name', model, '--revision', revision, '--host', '127.0.0.1', '--port', str(args.port),
        '--tensor-parallel-size', '1', '--max-model-len', str(args.context_window), '--max-num-seqs', str(args.max_num_seqs),
        '--gpu-memory-utilization', str(args.memory), '--dtype', 'bfloat16', '--kv-cache-dtype', 'auto',
        '--seed', str(args.seed), '--enable-auto-tool-choice',
        '--tool-call-parser', 'qwen3_xml' if teacher else 'hermes',
        '--default-chat-template-kwargs', json.dumps({'enable_thinking': teacher}),
        '--override-generation-config', json.dumps({'temperature': 1.0, 'top_p': 0.95, 'top_k': 20}),
        '--trust-remote-code']
    if args.cuda_graphs:
        command += ['--compilation-config', json.dumps({'mode': 0, 'cudagraph_mode': 'FULL_DECODE_ONLY',
            'cudagraph_capture_sizes': list(range(1, args.max_num_seqs + 1)), 'max_cudagraph_capture_size': args.max_num_seqs})]
    else:
        command.append('--enforce-eager')
    if teacher:
        command += ['--reasoning-parser', 'qwen3', '--language-model-only']
    env = dict(os.environ, CUDA_VISIBLE_DEVICES='0', HF_HUB_OFFLINE='1',
        VLLM_USE_FLASHINFER_SAMPLER='0', VLLM_USE_DEEP_GEMM='0', CUDA_HOME=str(cuda),
        CC='/usr/bin/gcc', CXX='/usr/bin/g++', OMP_NUM_THREADS='1',
        VLLM_WORKER_MULTIPROC_METHOD='spawn', TOKENIZERS_PARALLELISM='false')
    env['PATH'] = f'{environment}/bin:{cuda}/bin:' + env['PATH']
    env['LD_LIBRARY_PATH'] = f'{cuda}/lib:{cuda}/lib64:' + env.get('LD_LIBRARY_PATH', '')
    with (args.output / 'server.log').open('w') as log:
        process = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    server = {'pid': process.pid, 'argv': command, 'gpu_ids': '0'}
    manifest = {'model_manifest': {'model': model, 'revision': revision, 'weights': str(args.weights.resolve())},
        'servers': [server], 'engine_seed': args.seed, 'gpu_count': 1, 'replicas': 1,
        'tensor_parallel_sizes': [1], 'generation_defaults': {
            'temperature': 1.0, 'top_p': .95, 'top_k': 20, 'enable_thinking': teacher},
        'packages': {name: importlib.metadata.version(name) for name in ['vllm', 'torch', 'transformers']},
        'driver': subprocess.check_output(['nvidia-smi', '--query-gpu=name,driver_version,memory.total', '--format=csv,noheader'], text=True).strip(),
        'environment': {k: env[k] for k in ['CUDA_HOME', 'VLLM_USE_FLASHINFER_SAMPLER', 'VLLM_USE_DEEP_GEMM']},
        'historical_differences': ['Vista GH200 ARM runtime; shared GPU memory allocation recorded in argv',
            'Teacher parser qwen3_xml matches the deployed model; previous archive used hermes'],
        'started_unix': time.time()}
    (args.output / 'serving.json').write_text(json.dumps(manifest, indent=2) + '\n')
    deadline = time.monotonic() + 1800
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f'Server exited {process.returncode}; inspect {args.output}/server.log')
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{args.port}/v1/models', timeout=5) as response:
                models = json.load(response)
            if model in {m['id'] for m in models['data']}:
                (args.output / 'ready.json').write_text(json.dumps(models, indent=2))
                print(json.dumps({'ready': model, 'pid': process.pid}), flush=True)
                return
        except (OSError, ValueError):
            pass
        time.sleep(5)
    raise TimeoutError('Server readiness timed out; inspect the recorded PID and logs')


if __name__ == '__main__':
    main()
