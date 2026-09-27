import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from scripts.experiments.single_gpu_learning import PhaseSwitcher, RestartSolverSwitcher


class SingleGpuSwitchTests(unittest.TestCase):
    def test_direct_script_can_import_restart_helpers_outside_repo(self):
        root = Path(__file__).resolve().parents[1]
        script = root / 'scripts/experiments/single_gpu_learning.py'
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, '-c',
                 'import runpy,sys; runpy.run_path(sys.argv[1]); '
                 'from scripts.experiments.stronger_editor_window import live,stop',
                 str(script)], cwd=tmp,
                env=dict(os.environ, PYTHONPATH=str(root / 'src')),
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_restart_recovery_waits_for_existing_server_readiness(self):
        with tempfile.TemporaryDirectory() as tmp:
            template = Path(tmp) / 'template.json'
            template.write_text(json.dumps({'argv': ['solver'], 'endpoint': 's'}))
            replies = [OSError('still starting'), {'data': [{'id': 'model'}]}]
            def call(endpoint, path, post=False):
                response = replies.pop(0)
                if isinstance(response, Exception):
                    raise response
                return response
            switch = RestartSolverSwitcher({'solve': 's', 'reflection': 'r'},
                                           Path(tmp) / 'switch.jsonl', template, call)
            switch.active.write_text(json.dumps({'pid': 123, 'argv': ['solver'], 'model': 'model'}))
            with patch('scripts.experiments.stronger_editor_window.live', return_value=True), \
                 patch('scripts.experiments.single_gpu_learning.time.sleep'), \
                 patch('scripts.experiments.single_gpu_learning.subprocess.Popen') as spawn:
                switch.start_solver()
                spawn.assert_not_called()
            self.assertEqual(replies, [])

    def test_restart_stops_solver_before_waking_editor(self):
        with tempfile.TemporaryDirectory() as tmp:
            template = Path(tmp) / 'template.json'
            template.write_text(json.dumps({'argv': ['solver'], 'endpoint': 's'}))
            actions = []
            asleep = True
            def call(endpoint, path, post=False):
                nonlocal asleep
                if path == '/is_sleeping':
                    return {'is_sleeping': asleep}
                actions.append(path)
                if path == '/wake_up':
                    asleep = False
            switch = RestartSolverSwitcher({'solve': 's', 'reflection': 'r'},
                                           Path(tmp) / 'switch.jsonl', template, call)
            with patch.object(switch, 'stop_solver', side_effect=lambda: actions.append('stop')), \
                 patch('scripts.experiments.single_gpu_learning.subprocess.check_output', return_value='713\n'):
                switch.activate('reflection')
            self.assertEqual(actions, ['stop', '/wake_up'])

    def test_restart_stop_failure_prevents_editor_wake(self):
        with tempfile.TemporaryDirectory() as tmp:
            template = Path(tmp) / 'template.json'
            template.write_text(json.dumps({'argv': ['solver'], 'endpoint': 's'}))
            switch = RestartSolverSwitcher({'solve': 's', 'reflection': 'r'},
                                           Path(tmp) / 'switch.jsonl', template,
                                           lambda *args: self.fail('Editor must not be called'))
            with patch.object(switch, 'stop_solver', side_effect=RuntimeError('identity mismatch')):
                with self.assertRaisesRegex(RuntimeError, 'identity mismatch'):
                    switch.activate('reflection')

    def test_discarded_solver_is_reloaded_before_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            states = {'s': True, 'r': False}
            actions = []
            def call(endpoint, path, post=False):
                if path == '/is_sleeping':
                    return {'is_sleeping': states[endpoint]}
                actions.append((endpoint, path))
                if path.startswith('/sleep'):
                    states[endpoint] = True
                elif path == '/wake_up':
                    states[endpoint] = False
                elif path == '/collective_rpc':
                    self.assertEqual(post['method'], 'reload_weights')
            switch = PhaseSwitcher({'solve': 's', 'reflection': 'r'},
                                   Path(tmp) / 'switch.jsonl', call,
                                   discard_phases=['solve'])
            switch.wrap('solve', lambda: actions.append(('case', 'start')))()
            self.assertEqual(actions, [('r', '/sleep?level=1'), ('s', '/wake_up'),
                                       ('s', '/collective_rpc'), ('case', 'start')])
            switch.activate('reflection')
            self.assertIn(('s', '/sleep?level=2'), actions)

    def test_releases_editor_before_waking_solver_and_invoking_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            states = {'s': True, 'r': False}
            actions = []
            def call(endpoint, path, post=False):
                if path == '/is_sleeping':
                    return {'is_sleeping': states[endpoint]}
                actions.append((endpoint, path))
                states[endpoint] = path.startswith('/sleep')
            log = Path(tmp) / 'switch.jsonl'
            switch = PhaseSwitcher({'solve': 's', 'reflection': 'r'}, log, call)
            def case(value):
                actions.append(('case', value))
                return value
            self.assertEqual(switch.wrap('solve', case)(42), 42)
            self.assertEqual(actions, [('r', '/sleep?level=1'), ('s', '/wake_up'), ('case', 42)])
            self.assertEqual(json.loads(log.read_text())['status'], 'ready')

    def test_failed_release_prevents_wake_and_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            actions = []
            def call(endpoint, path, post=False):
                actions.append((endpoint, path))
                return {'is_sleeping': False}
            log = Path(tmp) / 'switch.jsonl'
            switch = PhaseSwitcher({'solve': 's', 'reflection': 'r'}, log, call)
            with self.assertRaisesRegex(RuntimeError, 'did not release'):
                switch.wrap('solve', lambda: self.fail('Case must not start'))()
            self.assertFalse(any(endpoint == 's' for endpoint, _ in actions))
            self.assertEqual(json.loads(log.read_text())['status'], 'failed')

    def test_failed_wake_prevents_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            switch = PhaseSwitcher({'solve': 's', 'reflection': 'r'},
                                   Path(tmp) / 'switch.jsonl',
                                   lambda *args: {'is_sleeping': True})
            with self.assertRaisesRegex(RuntimeError, 'did not wake'):
                switch.wrap('solve', lambda: self.fail('Case must not start'))()


if __name__ == '__main__':
    unittest.main()
