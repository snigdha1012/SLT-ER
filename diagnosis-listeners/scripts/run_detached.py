"""Run an experiment independently of the tool session and retain its exit status."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path(sys.argv[1]).resolve()
command = sys.argv[2:]
worker = bool(command and command[0] == '--worker')
if worker:
    command = command[1:]
    status = subprocess.run(command).returncode
    (root / 'runner-exit.json').write_text(json.dumps(dict(exit_code=status, ended_unix=time.time())))
    sys.exit(status)
root.mkdir(parents=True, exist_ok=True)
if (root / 'runner.json').exists():
    raise RuntimeError('Use a fresh job directory; inspect the existing runner before resuming')
with (root / 'runner.log').open('a') as log:
    child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), str(root), '--worker', *command],
        stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
record = dict(pid=child.pid, command=command, started_unix=time.time())
(root / 'runner.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record))
