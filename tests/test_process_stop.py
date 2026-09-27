"""Shutdown may change argv without changing the owned process identity."""
import subprocess
import sys
import unittest
from scripts.experiments.process_stop import stop_owned


class ProcessStopTests(unittest.TestCase):
    def launch(self, source):
        command = [sys.executable, '-c', source]
        child = subprocess.Popen(command, start_new_session=True,
                                 stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.cleanup, child)
        self.assertEqual(child.stdout.readline().strip(), 'ready')
        return child, {'pid': child.pid, 'argv': command}

    @staticmethod
    def cleanup(child):
        if child.poll() is None:
            child.kill()
        child.wait()
        child.stdout.close()

    def test_normal_shutdown(self):
        child, record = self.launch('import time; print("ready",flush=True); time.sleep(30)')
        stop_owned([record], timeout=3)
        self.assertIsNotNone(child.poll())

    def test_command_can_change_after_owned_shutdown_begins(self):
        child, record = self.launch(
            'import os,signal,time; '
            'signal.signal(signal.SIGTERM,lambda *args: '
            'os.execv("/bin/sleep",["/bin/sleep","0.2"])); '
            'print("ready",flush=True); time.sleep(30)')
        stop_owned([record], timeout=3)
        self.assertEqual(child.wait(), 0)

    def test_mismatched_identity_is_not_signalled(self):
        child, record = self.launch('import time; print("ready",flush=True); time.sleep(30)')
        with self.assertRaisesRegex(RuntimeError, 'identity changed'):
            stop_owned([{**record, 'argv': ['not-the-owned-server']}], timeout=1)
        self.assertIsNone(child.poll())
