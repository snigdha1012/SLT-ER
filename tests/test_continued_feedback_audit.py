"""Audit inherited feedback at its recorded path without weakening gold checks."""
import json
import tempfile
import unittest
from pathlib import Path
from scripts.evaluation.verify_score_only_feedback import verify


class ContinuedFeedbackAuditTests(unittest.TestCase):
    def make_run(self, root):
        def write(p, value):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(value))
        write(root / 'manifest.json', {'feedback': 'score-only-trajectory',
              'parent': {'training_cases': 1, 'path': '/original/parent',
                         'manifest': {'feedback': 'score-only-trajectory'}}})
        write(root / 'steps.json', [{}, {}])
        write(root / 'skills/v0/manifest.json', {'files': {}})
        for i in range(2):
            case = root / 'steps' / f'{i:04d}'
            write(case / 'solve/prediction.json', {'expected_label': 'private gold', 'score': {'correct': False}})
            base = Path('/original/parent') if i == 0 else root
            write(case / 'reflection/context.json', {'feedback_mode': 'score-only-trajectory',
                  'cases': [str(base / 'steps' / f'{j:04d}' / 'solve') for j in range(i + 1)]})
            write(case / 'reflection/events.jsonl', {'type': 'user/message', 'data': {'content': [
                  {'type': 'text', 'text': 'Reflect on completed training case at position ' + str(i) + '\n' +
                   json.dumps({'score': {'correct': False}})}]}})

    def test_inherited_and_new_case_paths_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_run(root)
            self.assertEqual(verify(root)['initial_messages'], 2)
            self.assertEqual(verify(root, limit=1)['training_cases'], 1)

    def test_gold_in_inherited_message_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_run(root)
            p = root / 'steps/0000/reflection/events.jsonl'
            event = json.loads(p.read_text())
            event['data']['content'][0]['text'] = 'Reflect on completed training case at position 0\n' + json.dumps(
                {'score': {'correct': False}, 'expected_label': 'private gold'})
            p.write_text(json.dumps(event))
            with self.assertRaises(AssertionError):
                verify(root)

    def test_gold_supervised_parent_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_run(root)
            p = root / 'manifest.json'; d = json.loads(p.read_text())
            d['parent']['manifest']['feedback'] = 'score-gold-trajectory'; p.write_text(json.dumps(d))
            with self.assertRaises(AssertionError):
                verify(root)
