"""Only the exact owned process may be stopped by the window runner."""
import subprocess
import time
import unittest
from pathlib import Path
from scripts.experiments.stronger_editor_window import live

class WindowProcessTests(unittest.TestCase):
    def test_rejects_pid_reuse_and_detects_exit(self):
        process = subprocess.Popen(['/bin/sleep','30'])
        record = {'pid':process.pid, 'argv':['/bin/sleep','30']}
        try:
            # Popen may return before exec installs the child's final argv.
            # Synchronize the fixture without relaxing the identity guard.
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                actual = Path(f'/proc/{process.pid}/cmdline').read_bytes().rstrip(b'\0').decode().split('\0')
                if actual == record['argv']:
                    break
                time.sleep(.01)
            self.assertTrue(live(record))
            with self.assertRaisesRegex(RuntimeError, 'identity changed'):
                live({'pid':process.pid,'argv':['another-program']})
        finally:
            process.terminate()
            process.wait()
        self.assertFalse(live(record))


class EvaluationReportTests(unittest.TestCase):
    def test_recover_complete_report_and_reject_partial_or_changed_results(self):
        import json
        import tempfile
        from scripts.experiments.stronger_editor_window import write_evaluation_report
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            results = []
            for seed in [0, 1]:
                run = root / str(seed)
                run.mkdir()
                summary = {'cases': 400, 'correct': 360, 'accuracy': .9,
                           'statuses': {'completed': 399, 'error': 1},
                           'manifest_sha256': 'same-manifest'}
                (run/'summary.json').write_text(json.dumps(summary))
                (run/'audit.json').write_text(json.dumps({'verified_cases': 400,
                    'manifest_sha256': 'same-manifest'}))
                results.append({'seed': seed, 'run': str(run), 'cases': 400,
                                'correct': 360, 'accuracy': .9})
            selection = {'training_cases': 100, 'version': 23}
            write_evaluation_report(root, selection, results)
            self.assertAlmostEqual(json.loads((root/'result.json').read_text())['mean_accuracy'], .9)
            self.assertIn('Failed or incomplete', (root/'result.md').read_text())
            with self.assertRaisesRegex(ValueError, 'Both evaluation seeds'):
                write_evaluation_report(root, selection, results[:1])
            results[1]['correct'] = 399
            with self.assertRaisesRegex(ValueError, 'differs from its saved summary'):
                write_evaluation_report(root, selection, results)


class ServerHandoffTests(unittest.TestCase):
    def test_waits_for_exec_and_rejects_a_different_command(self):
        import sys
        from scripts.serving.start_local import wait_for_recorded_command
        command = ['/bin/sleep', '30']
        child = subprocess.Popen([sys.executable, '-c',
            "import os,time; time.sleep(.15); os.execv('/bin/sleep', ['/bin/sleep','30'])"])
        try:
            wait_for_recorded_command(child, command)
            self.assertTrue(live({'pid': child.pid, 'argv': command}))
            with self.assertRaises(TimeoutError):
                wait_for_recorded_command(child, ['/another/program'], timeout=.1)
        finally:
            child.terminate()
            child.wait()
        with self.assertRaises(RuntimeError):
            wait_for_recorded_command(child, command)
