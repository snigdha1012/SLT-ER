"""Ensure occupied training GPUs cannot cause a queued condition to be skipped."""
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from scripts.experiments.run_library_appraisal import Window, training_tasks, evaluation_tasks


class AppraisalQueueTests(unittest.TestCase):
    def test_training_first_then_only_completed_parents(self):
        with tempfile.TemporaryDirectory() as directory:
            window = Window.__new__(Window)
            window.control = Path(directory)
            window.plan = dict(training=training_tasks(), evaluations=evaluation_tasks(),
                               allocation_end=time.time() + 10000)
            window.lock = threading.Lock()
            window.claimed = set()
            window.failed = False
            claimed = [window.next_task() for _ in range(8)]
            self.assertEqual([t['name'] for t in claimed], [t['name'] for t in training_tasks()])
            self.assertEqual(window.next_task(), 'wait')
            receipt = window.stage(claimed[1]) / 'verified.json'
            receipt.parent.mkdir(parents=True)
            receipt.write_text(json.dumps({'complete': True}))
            evaluations = [window.next_task() for _ in range(8)]
            self.assertTrue(all(t['training_name'] == claimed[1]['name'] for t in evaluations))
            self.assertEqual([(t['training_cases'], t['seed']) for t in evaluations],
                             [(c, s) for c in (50, 100, 150, 250) for s in (0, 1)])
            self.assertEqual(window.next_task(), 'wait')
            self.assertEqual(len(evaluation_tasks()), 64)
            self.assertEqual(len({t['name'] for t in evaluation_tasks()}), 64)
            window.failed = True
            self.assertIsNone(window.next_task())
