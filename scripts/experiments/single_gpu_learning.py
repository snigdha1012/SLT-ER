"""Run unchanged learning phases with explicit, recorded vLLM sleep/wake switches.

Pass wrapper options before ``--`` and ordinary learning arguments after it.
Model switching occurs before the original session timer. Its elapsed time is
recorded separately and remains included in the enclosing training-step time.
"""
import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

# Direct script invocation otherwise exposes only scripts/experiments on
# sys.path; restart mode imports sibling repository helpers at phase changes.
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def request(endpoint, path, post=False):
    base = endpoint.removesuffix('/v1').rstrip('/')
    body = json.dumps(post if isinstance(post, dict) else {}).encode() if post else None
    req = urllib.request.Request(base + path, data=body,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=900 if path == '/collective_rpc' else 180) as response:
        body = response.read()
        return json.loads(body) if body else None


class PhaseSwitcher:
    def __init__(self, endpoints, log, call=request, discard_phases=()):
        if len(set(endpoints.values())) != 2:
            raise ValueError('Two distinct local model servers are required')
        self.endpoints, self.log, self.call = endpoints, Path(log), call
        self.discard_phases = frozenset(discard_phases)
        if not self.discard_phases <= endpoints.keys():
            raise ValueError('Unknown discard phase')

    def activate(self, phase):
        target = self.endpoints[phase]
        other_phase = 'reflection' if phase == 'solve' else 'solve'
        other = self.endpoints[other_phase]
        started = time.time()
        event = {'phase': phase, 'started_unix': started, 'endpoint': target,
                 'discard_phases': sorted(self.discard_phases)}
        try:
            # A failed release must prevent waking another model or starting a case.
            if not self.call(other, '/is_sleeping')['is_sleeping']:
                level = 2 if other_phase in self.discard_phases else 1
                self.call(other, f'/sleep?level={level}', True)
            if not self.call(other, '/is_sleeping')['is_sleeping']:
                raise RuntimeError('Inactive model did not release its allocations')
            if self.call(target, '/is_sleeping')['is_sleeping']:
                self.call(target, '/wake_up', True)
            if phase in self.discard_phases:
                # Also reload after a prior interrupted wake/reload sequence.
                self.call(target, '/collective_rpc',
                          {'method': 'reload_weights', 'timeout': 900})
            if self.call(target, '/is_sleeping')['is_sleeping']:
                raise RuntimeError('Selected model did not wake up')
            event['status'] = 'ready'
        except Exception as exc:
            event.update(status='failed', error=repr(exc))
            raise
        finally:
            event['seconds'] = time.time() - started
            self.log.parent.mkdir(parents=True, exist_ok=True)
            with self.log.open('a') as stream:
                stream.write(json.dumps(event) + '\n')

    def wrap(self, phase, function):
        def run(*args, **kwargs):
            self.activate(phase)
            return function(*args, **kwargs)
        return run


class RestartSolverSwitcher(PhaseSwitcher):
    """Restart a normal allocator solver; retain only the editor's CPU backup."""
    def __init__(self, endpoints, log, template, call=request):
        super().__init__(endpoints, log, call)
        self.template = json.loads(Path(template).read_text())
        if '--enable-sleep-mode' in self.template['argv']:
            raise ValueError('Restart mode requires the normal solver allocator')
        if self.template['endpoint'] != endpoints['solve']:
            raise ValueError('Solver template endpoint mismatch')
        self.records = self.log.parent / 'solver-lifecycle'
        self.records.mkdir(parents=True, exist_ok=True)
        self.active = self.records / 'active.json'

    def start_solver(self):
        from scripts.experiments.stronger_editor_window import live
        record = json.loads(self.active.read_text()) if self.active.exists() else None
        if record is None or not live(record):
            directory = self.records / str(time.time_ns())
            directory.mkdir()
            env = dict(os.environ, **self.template['environment'])
            with (directory / 'server.log').open('w') as output:
                proc = subprocess.Popen(self.template['argv'], env=env, stdout=output,
                                        stderr=subprocess.STDOUT, start_new_session=True)
            record = {**self.template, 'pid': proc.pid, 'started_unix': time.time()}
            for path in [directory / 'process.json', self.active]:
                path.write_text(json.dumps(record, indent=2) + '\n')
            # Popen can return before exec installs the final command line.
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline and proc.poll() is None:
                actual = Path(f'/proc/{proc.pid}/cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
                if actual == record['argv']:
                    break
                time.sleep(.05)
            if not live(record):
                raise RuntimeError('Solver exited during launch')
        deadline = time.monotonic() + 1800
        while time.monotonic() < deadline:
            if not live(record):
                raise RuntimeError('Solver exited before becoming ready')
            try:
                models = self.call(self.endpoints['solve'], '/v1/models')
                if record['model'] not in {m['id'] for m in models['data']}:
                    raise ValueError('Unexpected solver model identity')
                return
            except OSError:
                time.sleep(1)
        raise TimeoutError('Solver startup timed out; inspect its saved process record')

    def stop_solver(self):
        from scripts.experiments.stronger_editor_window import stop
        if self.active.exists():
            stop([json.loads(self.active.read_text())])

    def activate(self, phase):
        started = time.time()
        event = {'phase': phase, 'started_unix': started, 'mode': 'restart-solver',
                 'solver_rng_reinitialized_per_start': True}
        editor = self.endpoints['reflection']
        try:
            if phase == 'solve':
                if not self.call(editor, '/is_sleeping')['is_sleeping']:
                    self.call(editor, '/sleep?level=1', True)
                if not self.call(editor, '/is_sleeping')['is_sleeping']:
                    raise RuntimeError('Editor did not sleep before solver startup')
                self.start_solver()
            elif phase == 'reflection':
                self.stop_solver()
                if self.call(editor, '/is_sleeping')['is_sleeping']:
                    deadline = time.monotonic() + 60
                    while True:
                        used = int(subprocess.check_output([
                            'nvidia-smi', '--query-gpu=memory.used',
                            '--format=csv,noheader,nounits'], text=True).strip())
                        if used < 2048:
                            break
                        if time.monotonic() > deadline:
                            raise RuntimeError('Solver allocations remain; editor not woken')
                        time.sleep(1)
                    self.call(editor, '/wake_up', True)
                if self.call(editor, '/is_sleeping')['is_sleeping']:
                    raise RuntimeError('Editor failed to wake')
            else:
                raise ValueError('Unknown phase')
            event['status'] = 'ready'
        except Exception as exc:
            event.update(status='failed', error=repr(exc))
            raise
        finally:
            event['seconds'] = time.time() - started
            with self.log.open('a') as stream:
                stream.write(json.dumps(event) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--switch-log', required=True, type=Path)
    parser.add_argument('--lock-file', required=True, type=Path)
    parser.add_argument('--discard-weights', choices=['solve', 'reflection'], nargs='*',
                        default=['solve'], help='Reload these phases from pinned disk weights after sleep')
    parser.add_argument('--solver-restart-template', type=Path,
                        help='Use normal solver processes with recorded argv/environment instead of solver sleep')
    parser.add_argument('learning_args', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    values = args.learning_args
    if values and values[0] == '--':
        values = values[1:]
    def option(name):
        return values[values.index(name) + 1]
    endpoints = {'solve': option('--endpoint'),
                 'reflection': option('--reflection-endpoint')}
    args.lock_file.parent.mkdir(parents=True, exist_ok=True)
    with args.lock_file.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        from clinical_skill_loop.experiments import learning
        switcher = (RestartSolverSwitcher(endpoints, args.switch_log, args.solver_restart_template)
                    if args.solver_restart_template else
                    PhaseSwitcher(endpoints, args.switch_log, discard_phases=args.discard_weights))
        args.switch_log.parent.mkdir(parents=True, exist_ok=True)
        record = {'wrapper_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  'learning_args': values, 'endpoints': endpoints,
                  'discard_phases': [] if args.solver_restart_template else args.discard_weights,
                  'solver_restart_template_sha256': (hashlib.sha256(args.solver_restart_template.read_bytes()).hexdigest()
                                                     if args.solver_restart_template else None),
                  'switching_outside_session_timeout': True,
                  'phase_implementations': 'Unmodified learning.run_case and learning.reflect',
                  'started_unix': time.time()}
        provenance = args.switch_log.with_name(f'wrapper-{time.time_ns()}.json')
        provenance.write_text(json.dumps(record, indent=2) + '\n')
        learning.run_case = switcher.wrap('solve', learning.run_case)
        learning.reflect = switcher.wrap('reflection', learning.reflect)
        sys.argv = ['single_gpu_learning', *values]
        learning.main()


if __name__ == '__main__':
    main()
