"""Launch a dedicated local vLLM service only when the requested GPU is idle."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--python', required=True)
    p.add_argument('--weights', required=True)
    p.add_argument('--model', default='Qwen/Qwen3-4B')
    p.add_argument('--gpu', type=int, default=7)
    p.add_argument('--port', type=int, default=20977)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--cuda-graphs', action='store_true')
    p.add_argument('--max-num-seqs', type=int, default=1)
    p.add_argument('--max-num-batched-tokens', type=int, default=2048)
    p.add_argument('--reasoning-parser', default='qwen3')
    a = p.parse_args()
    used = int(subprocess.check_output(['nvidia-smi', '-i', str(a.gpu),
        '--query-gpu=memory.used', '--format=csv,noheader,nounits'], text=True).strip())
    if used > 1000:
        raise RuntimeError(f'GPU {a.gpu} is occupied: {used} MiB')
    a.output.mkdir(parents=True, exist_ok=False)
    command = [a.python, '-m', 'vllm.entrypoints.openai.api_server', '--model', a.weights,
        '--served-model-name', a.model, '--host', '127.0.0.1', '--port', str(a.port),
        '--tensor-parallel-size', '1', '--max-model-len', '32768', '--max-num-seqs', str(a.max_num_seqs),
        '--max-num-batched-tokens', str(a.max_num_batched_tokens), '--gpu-memory-utilization', '0.85',
        '--dtype', 'bfloat16', '--seed', '42', '--enable-auto-tool-choice',
        '--tool-call-parser', 'hermes',
        '--reasoning-parser', a.reasoning_parser,
        '--default-chat-template-kwargs', '{"enable_thinking": false}']
    if a.cuda_graphs:
        sizes = [i for i in (1, 2, 4, 8, 16, 32) if i <= a.max_num_seqs]
        if a.max_num_seqs not in sizes:
            sizes.append(a.max_num_seqs)
        command += ['--compilation-config', json.dumps(dict(mode=0, cudagraph_mode='FULL_DECODE_ONLY',
            cudagraph_capture_sizes=sizes, max_cudagraph_capture_size=a.max_num_seqs))]
    else:
        command += ['--enforce-eager']
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(a.gpu), HF_HUB_OFFLINE='1',
        PATH=str(Path(a.python).parent) + ':' + os.environ.get('PATH', ''),
        VLLM_USE_FLASHINFER_SAMPLER='0',
        OMP_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false',
        VLLM_WORKER_MULTIPROC_METHOD='spawn',
        VLLM_CACHE_ROOT=str(a.output / 'cache/vllm'),
        TRITON_CACHE_DIR=str(a.output / 'cache/triton'))
    with (a.output / 'server.log').open('x') as log:
        proc = subprocess.Popen(command, env=env, stdout=log,
            stderr=subprocess.STDOUT, start_new_session=True)
    record = dict(pid=proc.pid, argv=command, gpu=a.gpu,
        endpoint=f'http://127.0.0.1:{a.port}/v1', model=a.model,
        started_unix=time.time(), initial_gpu_memory_mib=used,
        hardware=subprocess.check_output(['nvidia-smi', '-i', str(a.gpu),
            '--query-gpu=uuid,name,driver_version', '--format=csv,noheader'], text=True).strip())
    (a.output / 'process.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))


if __name__ == '__main__':
    main()
