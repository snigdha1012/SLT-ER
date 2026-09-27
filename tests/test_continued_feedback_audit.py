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

    def make_unstarted(self, root):
        self.make_run(root)
        folder = root / 'steps/0001/reflection'
        (folder / 'events.jsonl').write_text('')
        result = dict(status='error', error_type='TimeoutError',
                      error='initialize timed out waiting for DeepSeek Harness runtime',
                      final_response='', finish_reason=None, steps=0, tool_calls={},
                      usage={'inputTokens': 0, 'outputTokens': 0, 'totalTokens': 0},
                      skill_hash_before='empty', skill_hash_after='empty')
        step = dict(reflection_status='error', update_status='rejected', version_before=0, version_after=0)
        (folder / 'result.json').write_text(json.dumps(result))
        (folder.parent / 'step.json').write_text(json.dumps(step))
        (root / 'steps.json').write_text(json.dumps([{}, step]))
        return folder, result, step

    def test_evidenced_unstarted_reflection_is_counted_separately(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_unstarted(root)
            counts = verify(root)
            self.assertEqual(counts['training_cases'], 2)
            self.assertEqual(counts['initial_messages'], 1)
            self.assertEqual(counts['unstarted_reflections'], 1)
            self.assertEqual(counts['unstarted_positions'], [1])

    def test_empty_log_does_not_hide_activity_or_other_failures(self):
        for field, value in [('status', 'completed'), ('error_type', 'OtherError'),
                             ('error', 'request timed out'), ('final_response', 'answer'),
                             ('finish_reason', 'max-tokens'), ('steps', 1),
                             ('tool_calls', {'read_case': 1}),
                             ('usage', {'inputTokens': 1, 'outputTokens': 0, 'totalTokens': 1}),
                             ('skill_hash_after', 'changed')]:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                folder, result, _ = self.make_unstarted(root)
                result[field] = value
                (folder / 'result.json').write_text(json.dumps(result))
                with self.assertRaises(AssertionError):
                    verify(root)

    def test_unstarted_reflection_cannot_publish_or_change_version(self):
        for field, value in [('reflection_status', 'completed'), ('update_status', 'accepted'),
                             ('version_after', 1)]:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                folder, _, step = self.make_unstarted(root)
                step[field] = value
                (folder.parent / 'step.json').write_text(json.dumps(step))
                (root / 'steps.json').write_text(json.dumps([{}, step]))
                with self.assertRaises(AssertionError):
                    verify(root)

    def test_nonempty_events_without_initial_feedback_still_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder, _, _ = self.make_unstarted(root)
            (folder / 'events.jsonl').write_text(json.dumps({'type': 'request/header', 'data': {}}))
            with self.assertRaises(AssertionError):
                verify(root)
