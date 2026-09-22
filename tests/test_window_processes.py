"""Only the exact owned process may be stopped by the window runner."""
import subprocess
import unittest
from pathlib import Path
from scripts.experiments.stronger_editor_window import live

class WindowProcessTests(unittest.TestCase):
    def test_rejects_pid_reuse_and_detects_exit(self):
        process = subprocess.Popen(['/bin/sleep','30'])
        record = {'pid':process.pid, 'argv':['/bin/sleep','30']}
        try:
            self.assertTrue(live(record))
            with self.assertRaisesRegex(RuntimeError, 'identity changed'):
                live({'pid':process.pid,'argv':['another-program']})
        finally:
            process.terminate()
            process.wait()
        self.assertFalse(live(record))
