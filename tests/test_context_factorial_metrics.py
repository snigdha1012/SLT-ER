import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from scripts.evaluation.collect_context_factorial import archived_metrics, condition_summary, outcome, paired_contrast


def row(position, state, label='appendicitis'):
    return {'position': position, 'label': label, 'correct': state == 'correct',
            'status': 'failed' if state == 'failed' else 'completed'}


class ContextFactorialMetricsTests(unittest.TestCase):
    def test_paired_changes_keep_failed_sessions_in_denominator(self):
        before = [row(0, 'failed'), row(1, 'correct'), row(2, 'wrong'), row(3, 'wrong', 'pancreatitis')]
        after = [row(0, 'correct'), row(1, 'wrong'), row(2, 'correct'), row(3, 'failed', 'pancreatitis')]
        result = paired_contrast(before, after)
        self.assertEqual(result['cases'], 4)
        self.assertEqual(result['accuracy_delta_pp'], 25)
        self.assertEqual(result['failed_count_delta'], 0)
        self.assertEqual(result['outcome_transitions'], {'failed->correct': 1, 'correct->wrong': 1, 'wrong->correct': 1, 'wrong->failed': 1})
        self.assertEqual(result['classes']['pancreatitis']['accuracy_delta_pp'], 0)

    def test_rejects_misaligned_pairs_and_impossible_correct_failure(self):
        with self.assertRaisesRegex(ValueError, 'order'):
            paired_contrast([row(0, 'wrong')], [row(1, 'correct')])
        bad = row(0, 'failed'); bad['correct'] = True
        with self.assertRaisesRegex(ValueError, 'cannot be correct'):
            outcome(bad)
        with self.assertRaises(ValueError):
            paired_contrast([], [])

    def fixture(self, folder):
        prediction = {'position': 0, 'expected_label': 'pancreatitis', 'score': {'correct': False, 'predicted_label': None, 'valid_format': False},
                      'status': 'failed', 'finish_reason': 'max_tokens', 'steps': 2, 'elapsed_seconds': 9,
                      'usage': {'inputTokens': 26000, 'outputTokens': 1}, 'tool_calls': {'skill': 2}}
        events = [{'type': 'assistant/message', 'data': {'usage': {'inputTokens': 13000, 'outputTokens': 1}}}]
        for i in range(2):
            events += [{'type': 'tool/call', 'data': {'callId': str(i), 'name': 'skill', 'step': i + 1, 'arguments': '{"name":"example"}'}},
                       {'type': 'tool/result', 'data': {'message': {'source': {'callId': str(i)}, 'content': [{'text': '<skill_content name="example">Synthetic fixture</skill_content>'}]}}}]
        content = {'prediction.json': json.dumps(prediction).encode(), 'events.jsonl': ('\n'.join(map(json.dumps, events)) + '\n').encode()}
        archive = folder / 'case.tar.gz'
        with tarfile.open(archive, 'w:gz') as stream:
            for name, data in content.items():
                member = tarfile.TarInfo('./' + name); member.size = len(data)
                stream.addfile(member, io.BytesIO(data))
        return archive, {name: hashlib.sha256(data).hexdigest() for name, data in content.items()}

    def test_reads_verified_archive_without_extraction(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory); archive, hashes = self.fixture(folder)
            metrics = archived_metrics(archive, hashes)
            self.assertEqual(metrics['loaded'], ['example', 'example'])
            self.assertEqual(metrics['repeat_loads'], 1)
            self.assertEqual(metrics['last_output_tokens'], 1)
            self.assertEqual([p.name for p in folder.iterdir()], ['case.tar.gz'])
            summary = condition_summary([metrics])
            self.assertEqual(summary['cases'], 1)
            self.assertEqual(summary['failed'], 1)
            self.assertEqual(summary['accuracy_percent'], 0)
            self.assertEqual(summary['failure_reasons'], {'max_tokens': 1})
            self.assertEqual(summary['confusion'], {'pancreatitis': {'failed': 1}})

    def test_rejects_archive_bytes_that_differ_from_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            archive, hashes = self.fixture(Path(directory))
            hashes['events.jsonl'] = '0' * 64
            with self.assertRaisesRegex(ValueError, 'Audited bytes changed'):
                archived_metrics(archive, hashes)


if __name__ == '__main__':
    unittest.main()
