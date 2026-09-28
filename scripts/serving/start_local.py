"""Start one pinned model server; save its command and process identity locally."""
import argparse
import json
import os
import subprocess
import time
from pathlib import Path

MODELS = {
    'solve': ('Qwen/Qwen3-30B-A3B-Instruct-2507-FP8', '5a5a776300a41aaa681dd7ff0106608ef2bc90db', 16384, 'hermes', False),
    'reflection': ('Qwen/Qwen3.8-27B-FP8', '017b9c7af6b5689d5dd426a76e0bc077eb5ca20a', 65536, 'qwen3_xml', True),
}

def wait_for_recorded_command(process, command, timeout=10):
    """Do not hand off a newly spawned PID until its exact command is visible."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("Server exited before installing its recorded command")
        try:
            actual = (Path('/proc') / str(process.pid) / 'cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
        except FileNotFoundError:
            actual = []
        if actual == command:
            return
        time.sleep(.05)
    raise TimeoutError("Server command identity did not stabilize; inspect the saved process record")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('role', choices=MODELS)
    parser.add_argument('--gpu-ids', required=True)
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--memory', type=float, default=0.90)
    parser.add_argument('--max-num-seqs', type=int, default=1)
    parser.add_argument('--context-window', type=int, help='Explicit server capacity; agent budgets remain separate')
    parser.add_argument('--cuda-graphs', action='store_true', help='Capture decode batches without changing token budgets')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    model, revision, context, tool_parser, thinking = MODELS[args.role]
    if args.context_window is not None:
        if args.context_window <= 0:
            parser.error('Context window must be positive')
        context = args.context_window
    snapshot = args.cache / ('models--' + model.replace('/', '--')) / 'snapshots' / revision
    if not (snapshot/'config.json').exists():
        raise ValueError('Pinned model snapshot is missing')
    args.output.mkdir(parents=True, exist_ok=False)
    # Resolve a node-local environment before Python builds sys.path. Traversing
    # a shared-filesystem symlink for every import can dominate cold startup.
    serving_environment = (root / '.venv-serving').resolve(strict=True)
    command = [str(serving_environment/'bin/python'), str(serving_environment/'bin/vllm'), 'serve', str(snapshot),
               '--served-model-name', model, '--revision', revision, '--host', '127.0.0.1', '--port', str(args.port),
               '--tensor-parallel-size', str(len(args.gpu_ids.split(','))), '--max-model-len', str(context),
               '--max-num-seqs', str(args.max_num_seqs), '--max-num-batched-tokens', '1024',
               '--gpu-memory-utilization', str(args.memory), '--dtype', 'bfloat16', '--kv-cache-dtype', 'auto',
               '--seed', str(args.seed), '--enable-auto-tool-choice', '--tool-call-parser', tool_parser,
               '--default-chat-template-kwargs', json.dumps({'enable_thinking': thinking}),
               '--override-generation-config', json.dumps({'temperature': 1.0, 'top_p': 0.95, 'top_k': 20})]
    if args.cuda_graphs:
        command += ['--compilation-config', json.dumps({'mode': 0, 'cudagraph_mode': 'FULL_DECODE_ONLY',
                    'cudagraph_capture_sizes': [args.max_num_seqs], 'max_cudagraph_capture_size': args.max_num_seqs})]
    else:
        command.append('--enforce-eager')
    if thinking:
        command += ['--reasoning-parser', 'qwen3', '--language-model-only']
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=args.gpu_ids, OMP_NUM_THREADS='1',
               VLLM_WORKER_MULTIPROC_METHOD='spawn', TOKENIZERS_PARALLELISM='false')
    cache_root = args.cache.parent / 'kernel-cache'
    env.update(VLLM_CACHE_ROOT=str(cache_root/'vllm'), TRITON_CACHE_DIR=str(cache_root/'triton'))
    env['PATH'] = str(serving_environment/'bin') + ':' + env['PATH']
    with (args.output/'server.log').open('w') as log:
        process = subprocess.Popen(command, cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    record = {'pid': process.pid, 'argv': command, 'gpu_ids': args.gpu_ids,
              'model': model, 'revision': revision, 'endpoint': f'http://127.0.0.1:{args.port}/v1'}
    (args.output/'process.json').write_text(json.dumps(record, indent=2)+'\n')
    wait_for_recorded_command(process, command)
    print(json.dumps(record))

if __name__ == '__main__':
    main()
