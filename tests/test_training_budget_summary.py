import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from scripts.evaluation.summarize_training_budget import summarize


class TrainingBudgetSummaryTests(unittest.TestCase):
    def fixture(self, root):
        hashes = {}

        def save(name, value, jsonl=False):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            data = ('\n'.join(json.dumps(v) for v in value) if jsonl else json.dumps(value)).encode()
            path.write_bytes(data)
            hashes[name] = hashlib.sha256(data).hexdigest()

        save('manifest.json', dict(feedback='trajectory-only', settings=dict(max_tokens=4096),
                                   reflection_settings=dict(max_tokens=16384)))
        for position, update in enumerate(('accepted', 'unchanged', 'rejected')):
            prefix = f'steps/{position:04d}'
            save(f'{prefix}/step.json', dict(position=position, training_cases=position+1,
                                            update_status=update, elapsed_seconds=20))
            for phase in ('solve', 'reflection'):
                result = dict(status='completed', finish_reason='completed', elapsed_seconds=9)
                if position == 2 and phase == 'reflection':
                    result.update(status='error', finish_reason=None, error_type='StepBudgetExceeded')
                save(f'{prefix}/{phase}/result.json', result)
                outputs = [2, 5000] if phase == 'reflection' else [10]
                save(f'{prefix}/{phase}/events.jsonl', [dict(type='assistant/message',
                    data=dict(usage=dict(inputTokens=100, outputTokens=n))) for n in outputs], True)
        manifest_hash = hashes.pop('manifest.json')
        (root / 'audit.json').write_text(json.dumps(dict(verified_training_cases=3,
            manifest_sha256=manifest_hash, artifact_sha256=hashes)))

    def test_prefix_cost_and_update_outcomes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            result = summarize(root, 2)
            self.assertEqual(result['updates'], {'accepted': 1, 'unchanged': 1})
            self.assertEqual(result['phases']['reflection']['output_tokens'], 10004)
            self.assertEqual(result['phases']['reflection']['calls_above_4096'], 2)
            self.assertEqual(result['phases']['solve']['calls_above_4096'], 0)
            self.assertEqual(result['cumulative_case_seconds'], 40)
            full = summarize(root, 3)
            self.assertEqual(full['updates']['rejected'], 1)
            self.assertEqual(full['phases']['reflection']['error_types'], {'StepBudgetExceeded': 1})

    def test_changed_record_and_unaudited_prefix_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            with self.assertRaisesRegex(ValueError, 'fully audited'):
                summarize(root, 4)
            with (root / 'steps/0000/reflection/events.jsonl').open('a') as stream:
                stream.write('\n')
            with self.assertRaisesRegex(ValueError, 'changed'):
                summarize(root, 1)


if __name__ == '__main__':
    unittest.main()
