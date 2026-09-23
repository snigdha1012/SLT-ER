"""Keep shutdown races distinct from a different live process."""
import unittest
from unittest.mock import patch

from scripts.experiments.stronger_editor_window import live


class ProcessIdentityTests(unittest.TestCase):
    record = {'pid': 123, 'argv': ['python', 'owned-server']}

    def test_exit_between_stat_and_cmdline_is_not_pid_reuse(self):
        with patch('pathlib.Path.read_text', side_effect=['123 (python) S', '123 (python) Z']), \
             patch('pathlib.Path.read_bytes', return_value=b''):
            self.assertFalse(live(self.record))

    def test_disappearance_during_identity_recheck_is_finished(self):
        with patch('pathlib.Path.read_text', side_effect=['123 (python) S', FileNotFoundError()]), \
             patch('pathlib.Path.read_bytes', return_value=b''):
            self.assertFalse(live(self.record))

    def test_different_live_command_is_still_rejected(self):
        with patch('pathlib.Path.read_text', return_value='123 (python) S'), \
             patch('pathlib.Path.read_bytes', return_value=b'python\0unrelated-job\0'):
            with self.assertRaisesRegex(RuntimeError, 'PID identity changed'):
                live(self.record)


if __name__ == '__main__':
    unittest.main()
