"""Capture serving provenance without exposing unrelated environment variables."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

record_path = Path(sys.argv[1])
record = json.loads(record_path.read_text())
proc = Path('/proc') / str(record['pid'])
actual = proc.joinpath('cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
if actual != record['argv']:
    raise RuntimeError('Saved service PID no longer matches its command')
environment = dict(x.split('=', 1) for x in proc.joinpath('environ').read_text().split('\0') if '=' in x)
if environment.get('CUDA_VISIBLE_DEVICES') != str(record['gpu']):
    raise RuntimeError('Service GPU does not match the manifest')
packages = json.loads(subprocess.check_output([actual[0], '-c',
    'import json,importlib.metadata as m; print(json.dumps({k:m.version(k) for k in ["vllm","torch","transformers"]}))'], text=True))
weights = Path(actual[actual.index('--model') + 1])
capture = dict(captured_unix=time.time(), command_verified=True, service=record,
    cuda_visible_devices=environment['CUDA_VISIBLE_DEVICES'], packages=packages,
    model_config_sha256=hashlib.sha256((weights / 'config.json').read_bytes()).hexdigest(),
    gpu_state=subprocess.check_output(['nvidia-smi', '-i', str(record['gpu']),
        '--query-gpu=index,uuid,name,memory.used,utilization.gpu', '--format=csv'], text=True),
    gpu_processes=subprocess.check_output(['nvidia-smi', '-i', str(record['gpu']),
        '--query-compute-apps=pid,process_name,used_memory', '--format=csv'], text=True))
record_path.with_name('runtime-verified.json').write_text(json.dumps(capture, indent=2) + '\n')
print(json.dumps(capture, indent=2))
