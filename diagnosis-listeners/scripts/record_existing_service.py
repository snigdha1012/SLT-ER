"""Verify an existing local vLLM model, port, process, and GPU; save provenance."""
import argparse
import json
from pathlib import Path
import subprocess
import time
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, build_opener


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--endpoint', required=True)
    p.add_argument('--model', required=True)
    p.add_argument('--gpu', type=int, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    url = urlsplit(a.endpoint)
    if url.scheme != 'http' or url.hostname not in {'127.0.0.1', 'localhost', '::1'} or url.username or url.password or url.query or url.fragment:
        p.error('Use an unauthenticated loopback HTTP endpoint')
    opener = build_opener(ProxyHandler({}))
    with opener.open(a.endpoint.rstrip('/') + '/models', timeout=10) as response:
        models = json.load(response)
    if a.model not in {m['id'] for m in models['data']}:
        raise RuntimeError('Endpoint does not serve the requested model')
    candidates = []
    for process in Path('/proc').iterdir():
        if not process.name.isdigit():
            continue
        try:
            argv = [x.decode() for x in (process / 'cmdline').read_bytes().split(b'\0') if x]
            if not any('vllm' in x for x in argv[:4]) or '--port' not in argv:
                continue
            if argv[argv.index('--port') + 1] != str(url.port):
                continue
            if '--served-model-name' not in argv or argv[argv.index('--served-model-name') + 1] != a.model:
                continue
            # Other users' server environments may be protected even when process
            # commands and GPU ancestry are readable. GPU verification below is
            # mandatory and does not depend on reading that environment.
            try:
                env = dict(x.split(b'=', 1) for x in (process / 'environ').read_bytes().split(b'\0') if b'=' in x)
                visible = env.get(b'CUDA_VISIBLE_DEVICES', b'').decode()
            except PermissionError:
                visible = None
            candidates.append((process, argv, visible))
        except (OSError, UnicodeError):
            continue
    if len(candidates) != 1:
        raise RuntimeError('Cannot uniquely verify the local server process; run this on Miata with process access')
    process, argv, visible = candidates[0]
    hardware = subprocess.check_output(['nvidia-smi', '-i', str(a.gpu), '--query-gpu=uuid,name,driver_version',
                                        '--format=csv,noheader'], text=True).strip()
    uuid = hardware.split(',')[0].strip()
    if visible is not None and visible not in {str(a.gpu), uuid}:
        raise RuntimeError('Server CUDA_VISIBLE_DEVICES does not match the requested GPU')
    gpu_pids = subprocess.check_output(['nvidia-smi', '-i', str(a.gpu), '--query-compute-apps=pid',
                                      '--format=csv,noheader,nounits'], text=True).split()
    belongs = False
    for value in gpu_pids:
        pid = int(value)
        for _ in range(8):
            if pid == int(process.name):
                belongs = True
                break
            if pid <= 1:
                break
            status = (Path('/proc') / str(pid) / 'status').read_text()
            pid = int(next(line.split(':', 1)[1] for line in status.splitlines() if line.startswith('PPid:')))
    if not belongs:
        raise RuntimeError('No GPU compute process belongs to the verified server')
    record = dict(pid=int(process.name), argv=argv, gpu=a.gpu, model=a.model, endpoint=a.endpoint.rstrip('/'),
                  hardware=hardware, captured_unix=time.time(), command_verified=True, gpu_process_verified=True,
                  cuda_environment_verified=visible is not None,
                  max_num_seqs=int(argv[argv.index('--max-num-seqs') + 1]) if '--max-num-seqs' in argv else None)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open('x') as stream:
        stream.write(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(record=str(a.output), pid=record['pid'], gpu=a.gpu, model=a.model)))


if __name__ == '__main__':
    main()
